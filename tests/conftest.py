#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QYCC 测试框架 — 全局夹具与辅助函数
参考 GStack 三层测试体系：
  Tier 1 — 静态验证（依赖检查、参数范围、结构计数合理性）
  Tier 2 — 集成测试（CSV样本跑完整分析流程）
  Tier 3 — 回测验证（历史数据验证信号准确率）
"""
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

# ── 项目路径 ──────────────────────────────────
SKILL_DIR    = Path(__file__).parent.parent
SCRIPTS_DIR  = SKILL_DIR / "scripts"
FIXTURES_DIR = Path(__file__).parent / "fixtures"
CHANLUN_PATH = Path(r"C:\Users\52234\CodeBuddy\20260315183048\chanlun_python")

sys.path.insert(0, str(SCRIPTS_DIR))
if CHANLUN_PATH.exists():
    sys.path.insert(0, str(CHANLUN_PATH))


# ─────────────────────────────────────────────
#  样本数据生成器
# ─────────────────────────────────────────────
def make_ohlcv(n: int = 200, seed: int = 42,
               base_price: float = 10.0,
               trend: float = 0.001) -> pd.DataFrame:
    """生成仿真 OHLCV 数据（带随机游走趋势）"""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", periods=n, freq="B")
    closes = base_price * np.exp(
        np.cumsum(rng.normal(trend, 0.015, n))
    )
    highs  = closes * (1 + np.abs(rng.normal(0, 0.008, n)))
    lows   = closes * (1 - np.abs(rng.normal(0, 0.008, n)))
    opens  = np.roll(closes, 1)
    opens[0] = base_price
    volumes = rng.integers(1_000_000, 5_000_000, n).astype(float)

    return pd.DataFrame({
        "date": dates,
        "open": opens, "high": highs,
        "low": lows,   "close": closes,
        "volume": volumes,
    })


def make_bull_market(n: int = 200) -> pd.DataFrame:
    """牛市数据（强上涨趋势）"""
    return make_ohlcv(n, seed=1, trend=0.003)


def make_bear_market(n: int = 200) -> pd.DataFrame:
    """熊市数据（下跌趋势）"""
    return make_ohlcv(n, seed=2, trend=-0.002)


def make_sideways_market(n: int = 200) -> pd.DataFrame:
    """震荡市数据（极小趋势）"""
    return make_ohlcv(n, seed=3, trend=0.0001)


def make_minimal_data(n: int = 30) -> pd.DataFrame:
    """边界条件：极少量K线"""
    return make_ohlcv(n, seed=99)


def make_data_with_gaps(n: int = 200) -> pd.DataFrame:
    """含缺口的数据（模拟停牌后复牌）"""
    df = make_ohlcv(n, seed=10)
    # 插入一个价格跳空
    gap_idx = 100
    df.loc[gap_idx:, "open"]  *= 1.05
    df.loc[gap_idx:, "close"] *= 1.05
    df.loc[gap_idx:, "high"]  *= 1.05
    df.loc[gap_idx:, "low"]   *= 1.05
    return df


# ─────────────────────────────────────────────
#  Pytest Fixtures
# ─────────────────────────────────────────────
@pytest.fixture(scope="session")
def sample_df() -> pd.DataFrame:
    """标准 200 根日线样本数据（会话级缓存）"""
    return make_ohlcv(200)


@pytest.fixture(scope="session")
def bull_df() -> pd.DataFrame:
    return make_bull_market(200)


@pytest.fixture(scope="session")
def bear_df() -> pd.DataFrame:
    return make_bear_market(200)


@pytest.fixture(scope="session")
def sideways_df() -> pd.DataFrame:
    return make_sideways_market(200)


@pytest.fixture
def minimal_df() -> pd.DataFrame:
    """极少量K线（边界条件测试）"""
    return make_minimal_data(30)


@pytest.fixture
def tmp_csv(tmp_path: Path, sample_df: pd.DataFrame) -> Path:
    """临时CSV文件夹（函数级，用后自动清理）"""
    f = tmp_path / "sample.csv"
    sample_df.to_csv(f, index=False)
    return f


@pytest.fixture(scope="session")
def chanlun_available() -> bool:
    """检测 chanlun 模块是否可用"""
    try:
        import chanlun
        return True
    except ImportError:
        return False


@pytest.fixture(scope="session")
def logger_instance():
    """Logger 测试实例（不写磁盘）"""
    try:
        from logger import Logger, Level
        log = Logger(log_dir="/tmp/qycc_test_logs",
                     console_output=False, file_output=False)
        log.start()
        yield log
        log.stop()
    except ImportError:
        yield None


# ─────────────────────────────────────────────
#  Mock 工厂
# ─────────────────────────────────────────────
def make_mock_bi(n: int = 10) -> List[Dict]:
    """生成 n 根模拟笔"""
    return [{"type": "up" if i % 2 == 0 else "down",
             "length": 5 + i, "index": i * 5,
             "start_price": 10.0 + i * 0.5,
             "end_price": 10.0 + (i + 1) * 0.5} for i in range(n)]


def make_mock_zhongshu(n: int = 2) -> List[Dict]:
    """生成 n 个模拟中枢"""
    return [{"zd": 9.0 + i, "zg": 11.0 + i,
             "bi_list": make_mock_bi(3),
             "start_index": i * 20, "end_index": i * 20 + 15} for i in range(n)]


def make_mock_bsp(n: int = 3) -> List[Dict]:
    """生成 n 个模拟买卖点"""
    types = ["buy_1", "buy_2", "buy_3", "sell_1", "sell_2", "sell_3"]
    return [{"type": types[i % len(types)],
             "price": 10.0 + i * 0.3,
             "bar_index": 50 + i * 20,
             "date": f"2024-0{1+i}-01",
             "confidence": 0.6 + i * 0.05} for i in range(n)]


# ─────────────────────────────────────────────
#  辅助断言
# ─────────────────────────────────────────────
def assert_ohlcv_valid(df: pd.DataFrame) -> None:
    """断言 DataFrame 是合法 OHLCV 格式"""
    required = {"date", "open", "high", "low", "close", "volume"}
    assert required.issubset(df.columns), f"缺少列：{required - set(df.columns)}"
    assert len(df) > 0, "DataFrame 不能为空"
    assert (df["high"] >= df["low"]).all(), "存在 high < low 的异常K线"
    assert not df["close"].isnull().any(), "close 列存在 NaN"
    assert not df["date"].duplicated().any(), "存在重复日期"


def assert_result_has_keys(result: Dict, keys: List[str]) -> None:
    """断言分析结果包含必要字段"""
    for k in keys:
        assert k in result, f"分析结果缺少字段：{k}"


def assert_score_valid(score: Any, low: float = 0, high: float = 100) -> None:
    """断言评分在合法范围"""
    assert isinstance(score, (int, float)), f"评分类型错误：{type(score)}"
    assert low <= score <= high, f"评分 {score} 超出范围 [{low}, {high}]"
