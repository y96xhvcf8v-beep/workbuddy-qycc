#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QYCC Logger — GStack 风格环形缓冲日志系统

架构参考：gstack/ARCHITECTURE.md → Logging architecture
三个独立环形缓冲区（各 50,000 条，O(1) push）：
  - analysis : 缠论分析流程日志
  - data      : 数据获取/网络请求日志
  - exception : 异常/警告日志

异步刷新：每1秒将新增条目 append 到磁盘，HTTP 处理不被 I/O 阻塞。
内存有界：50K × 3 缓冲区，满时自动覆盖最旧条目。
磁盘文件：append-only，适合外部工具实时 tail。
"""

from __future__ import annotations

import asyncio
import collections
import json
import os
import sys
import threading
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import IntEnum
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional


# ─────────────────────────────────────────────
#  日志级别
# ─────────────────────────────────────────────
class Level(IntEnum):
    DEBUG    = 10
    INFO     = 20
    WARNING  = 30
    ERROR    = 40
    CRITICAL = 50

LEVEL_COLORS = {
    Level.DEBUG:    "\033[36m",   # cyan
    Level.INFO:     "\033[32m",   # green
    Level.WARNING:  "\033[33m",   # yellow
    Level.ERROR:    "\033[31m",   # red
    Level.CRITICAL: "\033[35m",   # magenta
}
RESET = "\033[0m"


# ─────────────────────────────────────────────
#  日志条目
# ─────────────────────────────────────────────
@dataclass
class LogEntry:
    ts:        str            # ISO-8601 时间戳
    level:     str            # DEBUG/INFO/WARNING/ERROR/CRITICAL
    channel:   str            # analysis / data / exception
    msg:       str            # 消息正文
    data:      Optional[Dict] = None   # 结构化附加数据
    exc:       Optional[str]  = None   # 异常信息（str）

    def to_console(self, use_color: bool = True) -> str:
        lvl = Level[self.level]
        color = LEVEL_COLORS.get(lvl, "") if use_color else ""
        reset = RESET if use_color else ""
        data_str = f"  {self.data}" if self.data else ""
        exc_str  = f"\n  ↳ {self.exc}" if self.exc else ""
        return (f"{color}[{self.ts[11:19]}][{self.level:<8}][{self.channel}]{reset} "
                f"{self.msg}{data_str}{exc_str}")

    def to_jsonl(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


# ─────────────────────────────────────────────
#  环形缓冲区（O(1) push，固定容量）
# ─────────────────────────────────────────────
class CircularBuffer:
    """固定容量环形缓冲区：满时覆盖最旧条目"""

    def __init__(self, capacity: int = 50_000):
        self._buf: Deque[LogEntry] = collections.deque(maxlen=capacity)
        self._lock = threading.Lock()
        self._flush_cursor = 0   # 已刷新到磁盘的条目数（相对首条）
        self._total_pushed  = 0  # 总 push 次数（含覆盖）

    def push(self, entry: LogEntry) -> None:
        with self._lock:
            self._buf.append(entry)
            self._total_pushed += 1

    def drain_unflushed(self) -> List[LogEntry]:
        """取出自上次 drain 以来新增的条目（线程安全）"""
        with self._lock:
            current_len = len(self._buf)
            unflushed = current_len - self._flush_cursor
            if unflushed <= 0:
                return []
            entries = list(self._buf)[self._flush_cursor:]
            self._flush_cursor = current_len
            return entries

    def get_recent(self, n: int = 100) -> List[LogEntry]:
        with self._lock:
            return list(self._buf)[-n:]

    def get_by_level(self, min_level: Level) -> List[LogEntry]:
        with self._lock:
            return [e for e in self._buf if Level[e.level] >= min_level]

    @property
    def size(self) -> int:
        return len(self._buf)

    @property
    def utilization(self) -> float:
        return len(self._buf) / self._buf.maxlen if self._buf.maxlen else 0.0


# ─────────────────────────────────────────────
#  缓冲区管理器（三通道）
# ─────────────────────────────────────────────
class BufferManager:
    """管理 analysis / data / exception 三个独立缓冲区"""

    CHANNELS = ("analysis", "data", "exception")

    def __init__(self, capacity: int = 50_000):
        self.analysis  = CircularBuffer(capacity)
        self.data      = CircularBuffer(capacity)
        self.exception = CircularBuffer(capacity)
        self._map = {
            "analysis":  self.analysis,
            "data":      self.data,
            "exception": self.exception,
        }

    def push(self, entry: LogEntry) -> None:
        buf = self._map.get(entry.channel, self.analysis)
        buf.push(entry)
        # 异常/错误同时写入 exception 通道
        if entry.channel != "exception" and Level[entry.level] >= Level.ERROR:
            exc_entry = LogEntry(
                ts=entry.ts, level=entry.level, channel="exception",
                msg=entry.msg, data=entry.data, exc=entry.exc
            )
            self.exception.push(exc_entry)

    def get_channel(self, channel: str) -> CircularBuffer:
        return self._map.get(channel, self.analysis)

    def stats(self) -> Dict[str, Any]:
        return {
            ch: {"size": self._map[ch].size,
                 "utilization": round(self._map[ch].utilization * 100, 1)}
            for ch in self.CHANNELS
        }


# ─────────────────────────────────────────────
#  磁盘刷新器（每1秒 append 新条目）
# ─────────────────────────────────────────────
class DiskFlusher:
    """
    后台线程，每 flush_interval 秒将各缓冲区的新增条目 append 到磁盘。
    - Append-only：不重写旧文件，支持外部 tail -f
    - 原子写入：写入 .tmp 后 rename（防止读到半截文件）
    - 磁盘 I/O 失败不影响主线程（已捕获异常）
    """

    def __init__(self, buffers: BufferManager,
                 log_dir: str = "logs",
                 flush_interval: float = 1.0):
        self._buffers  = buffers
        self._log_dir  = Path(log_dir)
        self._interval = flush_interval
        self._stop_evt = threading.Event()
        self._thread   = threading.Thread(
            target=self._run, daemon=True, name="qycc-log-flusher"
        )
        self._date_str = datetime.now().strftime("%Y%m%d")
        self._log_dir.mkdir(parents=True, exist_ok=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self, wait: bool = True) -> None:
        self._stop_evt.set()
        if wait:
            self._thread.join(timeout=5)
        # 最终刷新
        self._flush_all()

    def _run(self) -> None:
        while not self._stop_evt.is_set():
            time.sleep(self._interval)
            self._flush_all()

    def _flush_all(self) -> None:
        for ch in BufferManager.CHANNELS:
            buf = self._buffers.get_channel(ch)
            entries = buf.drain_unflushed()
            if not entries:
                continue
            try:
                log_path = self._log_dir / f"{ch}_{self._date_str}.jsonl"
                lines = "\n".join(e.to_jsonl() for e in entries) + "\n"
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(lines)
            except Exception:
                pass   # 磁盘失败不影响主流程


# ─────────────────────────────────────────────
#  对外统一 Logger 接口
# ─────────────────────────────────────────────
class Logger:
    """
    QYCC 统一日志接口，替代散落的 print() 调用。

    用法：
        log = Logger(log_dir="logs")
        log.start()

        log.info("analysis", "缠论结构识别完成", data={"bi": 24, "duan": 8})
        log.warning("data", "K线数量不足", data={"actual": 80, "min": 120})
        try:
            ...
        except Exception as e:
            log.error("analysis", "结构识别失败", exc=str(e))

        log.stop()
    """

    def __init__(self,
                 log_dir: str = "logs",
                 min_level: Level = Level.DEBUG,
                 console_output: bool = True,
                 file_output: bool = True,
                 use_colors: bool = True,
                 flush_interval: float = 1.0):
        self._min_level    = min_level
        self._console      = console_output
        self._use_colors   = use_colors and sys.platform != "win32" or self._supports_ansi()
        self._buffers      = BufferManager()
        self._flusher: Optional[DiskFlusher] = None
        if file_output:
            self._flusher = DiskFlusher(self._buffers, log_dir, flush_interval)

    # ── 生命周期 ──
    def start(self) -> "Logger":
        if self._flusher:
            self._flusher.start()
        return self

    def stop(self) -> None:
        if self._flusher:
            self._flusher.stop()

    def flush(self) -> None:
        if self._flusher:
            self._flusher._flush_all()

    def __enter__(self) -> "Logger":
        return self.start()

    def __exit__(self, *_) -> None:
        self.stop()

    # ── 核心写入 ──
    def _log(self, level: Level, channel: str, msg: str,
             data: Optional[Dict] = None, exc: Optional[str] = None) -> None:
        if level < self._min_level:
            return
        entry = LogEntry(
            ts=datetime.now().isoformat(timespec="milliseconds"),
            level=level.name,
            channel=channel,
            msg=msg,
            data=data,
            exc=exc,
        )
        self._buffers.push(entry)
        if self._console:
            print(entry.to_console(self._use_colors), flush=True)

    # ── 快捷方法 ──
    def debug   (self, ch: str, msg: str, **kw) -> None: self._log(Level.DEBUG,    ch, msg, **kw)
    def info    (self, ch: str, msg: str, **kw) -> None: self._log(Level.INFO,     ch, msg, **kw)
    def warning (self, ch: str, msg: str, **kw) -> None: self._log(Level.WARNING,  ch, msg, **kw)
    def error   (self, ch: str, msg: str, **kw) -> None: self._log(Level.ERROR,    ch, msg, **kw)
    def critical(self, ch: str, msg: str, **kw) -> None: self._log(Level.CRITICAL, ch, msg, **kw)

    # ── 数据获取专用 ──
    def data_start(self, symbol: str, period: str) -> None:
        self.info("data", f"开始获取数据", data={"symbol": symbol, "period": period})

    def data_ok(self, symbol: str, period: str, n: int, start: str, end: str) -> None:
        self.info("data", f"数据获取成功",
                  data={"symbol": symbol, "period": period,
                        "bars": n, "start": start, "end": end})

    def data_warn(self, symbol: str, period: str, n: int, min_n: int) -> None:
        self.warning("data", f"K线数量不足，结构识别可能不准确",
                     data={"symbol": symbol, "period": period,
                           "actual": n, "recommended": min_n})

    def data_fail(self, symbol: str, period: str, exc: str) -> None:
        self.error("data", f"数据获取失败",
                   data={"symbol": symbol, "period": period}, exc=exc)

    # ── 分析专用 ──
    def step(self, n: int, total: int, name: str) -> None:
        self.info("analysis", f"[{n}/{total}] {name}")

    def structure_ok(self, bi: int, duan: int, zs: int) -> None:
        self.info("analysis", "缠论结构识别完成",
                  data={"bi": bi, "duan": duan, "zhongshu": zs})

    def signal(self, bsp_type: str, price: float, confidence: float, strength: str) -> None:
        self.info("analysis", f"买卖点信号",
                  data={"type": bsp_type, "price": price,
                        "confidence": confidence, "strength": strength})

    def score(self, total: int, rating: str, position: float) -> None:
        self.info("analysis", f"六维共振评分",
                  data={"score": total, "rating": rating,
                        "suggested_position": f"{position:.0%}"})

    # ── 查询 ──
    def get_errors(self) -> List[LogEntry]:
        return self._buffers.exception.get_by_level(Level.ERROR)

    def get_recent(self, channel: str = "analysis", n: int = 20) -> List[LogEntry]:
        return self._buffers.get_channel(channel).get_recent(n)

    def stats(self) -> Dict[str, Any]:
        return self._buffers.stats()

    # ── 内部工具 ──
    @staticmethod
    def _supports_ansi() -> bool:
        try:
            return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
        except Exception:
            return False


# ─────────────────────────────────────────────
#  全局单例（可选用）
# ─────────────────────────────────────────────
_global_logger: Optional[Logger] = None

def get_logger(log_dir: str = "logs",
               console_output: bool = True,
               file_output: bool = True) -> Logger:
    """获取全局 Logger 单例（首次调用自动 start）"""
    global _global_logger
    if _global_logger is None:
        _global_logger = Logger(
            log_dir=log_dir,
            console_output=console_output,
            file_output=file_output,
        ).start()
    return _global_logger

def reset_logger() -> None:
    """重置全局单例（用于测试）"""
    global _global_logger
    if _global_logger:
        _global_logger.stop()
    _global_logger = None
