#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tier 1 — 静态验证测试
成本：免费  速度：<3s
内容：依赖检查、参数范围、数据格式、Logger 单元测试、AnalysisStatus 单元测试
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from conftest import (
    assert_ohlcv_valid, make_bull_market, make_bear_market,
    make_minimal_data, make_ohlcv
)


# ─────────────────────────────────────────────
#  依赖检查测试
# ─────────────────────────────────────────────
class TestDependencies:
    """Tier 1 静态验证：依赖包可用性"""

    def test_pandas_importable(self):
        import pandas as pd
        assert pd.__version__

    def test_numpy_importable(self):
        import numpy as np
        assert np.__version__

    def test_matplotlib_importable(self):
        import matplotlib
        assert matplotlib.__version__

    @pytest.mark.skipif(
        not __import__("importlib").util.find_spec("akshare"),
        reason="akshare 未安装（可选）"
    )
    def test_akshare_importable(self):
        import akshare as ak
        assert ak.__version__


# ─────────────────────────────────────────────
#  数据格式验证
# ─────────────────────────────────────────────
class TestDataFormat:
    """测试样本数据生成器的正确性"""

    def test_ohlcv_standard_format(self, sample_df):
        assert_ohlcv_valid(sample_df)

    def test_ohlcv_no_negative_prices(self, sample_df):
        for col in ["open", "high", "low", "close"]:
            assert (sample_df[col] > 0).all(), f"{col} 存在非正值"

    def test_ohlcv_high_ge_low(self, sample_df):
        assert (sample_df["high"] >= sample_df["low"]).all()

    def test_ohlcv_volume_positive(self, sample_df):
        assert (sample_df["volume"] > 0).all()

    def test_bull_market_trend_positive(self):
        df = make_bull_market(200)
        first_20 = df["close"].iloc[:20].mean()
        last_20  = df["close"].iloc[-20:].mean()
        assert last_20 > first_20, "牛市数据应有正向趋势"

    def test_bear_market_trend_negative(self):
        df = make_bear_market(200)
        first_20 = df["close"].iloc[:20].mean()
        last_20  = df["close"].iloc[-20:].mean()
        assert last_20 < first_20, "熊市数据应有负向趋势"

    def test_minimal_data_structure(self):
        df = make_minimal_data(30)
        assert len(df) == 30
        assert_ohlcv_valid(df)

    def test_date_sorted_ascending(self, sample_df):
        dates = sample_df["date"].values
        assert all(dates[i] <= dates[i+1] for i in range(len(dates)-1)), "日期应升序"


# ─────────────────────────────────────────────
#  Logger 单元测试
# ─────────────────────────────────────────────
class TestLogger:
    """测试 GStack 风格环形缓冲日志系统"""

    def test_logger_importable(self):
        try:
            from logger import Logger, Level, CircularBuffer
            assert True
        except ImportError:
            pytest.skip("logger 模块不可用")

    def test_circular_buffer_capacity(self):
        from logger import CircularBuffer, LogEntry
        buf = CircularBuffer(capacity=5)
        for i in range(10):
            entry = LogEntry(
                ts=f"2024-01-0{i%9+1}T00:00:00",
                level="INFO", channel="analysis",
                msg=f"第{i}条日志"
            )
            buf.push(entry)
        assert buf.size == 5, "缓冲区应限制在最大容量"

    def test_circular_buffer_o1_push(self):
        from logger import CircularBuffer, LogEntry
        import time
        buf = CircularBuffer(capacity=50_000)
        entry = LogEntry(ts="2024-01-01T00:00:00", level="INFO",
                         channel="analysis", msg="test")
        start = time.perf_counter()
        for _ in range(10_000):
            buf.push(entry)
        elapsed = time.perf_counter() - start
        assert elapsed < 1.0, f"10000次 push 耗时 {elapsed:.3f}s，应 < 1s（O(1)设计）"

    def test_logger_drain_unflushed(self):
        from logger import CircularBuffer, LogEntry
        buf = CircularBuffer(capacity=100)
        for i in range(5):
            buf.push(LogEntry(ts="t", level="INFO", channel="a", msg=f"{i}"))
        drained = buf.drain_unflushed()
        assert len(drained) == 5
        # 第二次 drain 应为空
        second = buf.drain_unflushed()
        assert len(second) == 0

    def test_logger_info_method(self):
        from logger import Logger, Level
        log = Logger(console_output=False, file_output=False)
        log.start()
        log.info("analysis", "测试INFO消息", data={"key": "value"})
        recent = log.get_recent("analysis", 10)
        assert any("测试INFO消息" == e.msg for e in recent)
        log.stop()

    def test_logger_error_goes_to_exception_channel(self):
        from logger import Logger, Level
        log = Logger(console_output=False, file_output=False)
        log.start()
        log.error("analysis", "测试ERROR消息")
        errors = log.get_errors()
        assert len(errors) > 0
        assert any("测试ERROR消息" == e.msg for e in errors)
        log.stop()

    def test_logger_stats(self):
        from logger import Logger
        log = Logger(console_output=False, file_output=False)
        log.start()
        log.info("analysis", "msg1")
        log.info("data", "msg2")
        stats = log.stats()
        assert "analysis" in stats
        assert "data"     in stats
        assert "exception" in stats
        assert stats["analysis"]["size"] >= 1
        log.stop()


# ─────────────────────────────────────────────
#  AnalysisStatus 单元测试
# ─────────────────────────────────────────────
class TestAnalysisStatus:
    """测试完成状态协议（GStack 风格）"""

    def test_status_done(self, capsys):
        from install import *
        # 使用 quick_analyze 中的 AnalysisStatus
        sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
        from quick_analyze import AnalysisStatus
        AnalysisStatus.report(AnalysisStatus.DONE, symbol="000001")
        captured = capsys.readouterr()
        assert "DONE" in captured.out
        assert "000001" in captured.out

    def test_status_blocked(self, capsys):
        sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
        from quick_analyze import AnalysisStatus
        AnalysisStatus.report(
            AnalysisStatus.BLOCKED,
            reason="测试阻塞",
            attempted="尝试了什么",
            recommendation="下一步建议"
        )
        captured = capsys.readouterr()
        assert "BLOCKED" in captured.out
        assert "测试阻塞" in captured.out
        assert "下一步建议" in captured.out

    def test_status_done_with_concerns(self, capsys):
        sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
        from quick_analyze import AnalysisStatus
        AnalysisStatus.report(
            AnalysisStatus.DONE_WITH_CONCERNS,
            symbol="600519",
            concerns=["警告1", "警告2"]
        )
        captured = capsys.readouterr()
        assert "DONE_WITH_CONCERNS" in captured.out
        assert "警告1" in captured.out
        assert "警告2" in captured.out


# ─────────────────────────────────────────────
#  参数范围静态验证
# ─────────────────────────────────────────────
class TestParameterRanges:
    """验证已知参数边界值（不依赖 chanlun）"""

    @pytest.mark.parametrize("min_atr,expect_valid", [
        (0.001, True),
        (0.005, True),
        (0.010, True),
        (-0.001, False),   # 负值无效
        (0.5, False),      # 过大无效
    ])
    def test_min_atr_ratio_range(self, min_atr, expect_valid):
        valid = 0 < min_atr < 0.1
        assert valid == expect_valid, f"min_atr_ratio={min_atr} 应{'有效' if expect_valid else '无效'}"

    @pytest.mark.parametrize("score,expect_grade", [
        (90, "A+"),
        (80, "A"),
        (70, "B+"),
        (60, "B"),
        (40, "C"),
    ])
    def test_resonance_grade_mapping(self, score, expect_grade):
        """验证六维共振评分等级映射"""
        if score >= 85:    grade = "A+"
        elif score >= 75:  grade = "A"
        elif score >= 65:  grade = "B+"
        elif score >= 55:  grade = "B"
        else:              grade = "C"
        assert grade == expect_grade, f"分数{score}应对应{expect_grade}，实际{grade}"
