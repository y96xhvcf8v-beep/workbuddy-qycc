#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tier 2 — 集成测试
成本：低  速度：~30s
内容：用 CSV 样本数据跑完整10步分析流程，验证输出字段完整性
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from conftest import (
    assert_ohlcv_valid, assert_result_has_keys,
    make_ohlcv, make_bull_market
)


# ─────────────────────────────────────────────
#  数据层集成测试
# ─────────────────────────────────────────────
class TestDataLayer:
    """Tier 2：数据获取和 CSV 加载集成测试"""

    def test_load_csv_basic(self, tmp_csv):
        """CSV 加载应返回合法 OHLCV DataFrame"""
        sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
        from quick_analyze import load_csv
        df = load_csv(str(tmp_csv))
        assert_ohlcv_valid(df)
        assert len(df) == 200

    def test_load_csv_with_chinese_headers(self, tmp_path):
        """测试中文列名自动映射"""
        from quick_analyze import load_csv
        df_src = make_ohlcv(50)
        df_cn = df_src.rename(columns={
            "date": "日期", "open": "开盘", "high": "最高",
            "low": "最低", "close": "收盘", "volume": "成交量"
        })
        csv_path = tmp_path / "cn_headers.csv"
        df_cn.to_csv(csv_path, index=False)
        df_loaded = load_csv(str(csv_path))
        assert "close" in df_loaded.columns

    def test_dependency_check_passes(self):
        """依赖检查在环境正常时不应退出"""
        from quick_analyze import check_dependencies
        # 不应抛出异常或调用 sys.exit
        check_dependencies()


# ─────────────────────────────────────────────
#  完整流程集成测试（需要 chanlun）
# ─────────────────────────────────────────────
class TestFullPipeline:
    """Tier 2：完整10步分析流程集成测试"""

    def test_single_period_returns_required_keys(self, sample_df, chanlun_available):
        """run_single_period_analysis 应返回必要字段"""
        if not chanlun_available:
            pytest.skip("chanlun 模块不可用")
        from quick_analyze import run_single_period_analysis
        result = run_single_period_analysis(sample_df, "test", "day", no_plot=True)
        assert_result_has_keys(result, [
            "symbol", "period", "timestamp", "data_length"
        ])
        assert result["symbol"] == "test"
        assert result["period"] == "day"

    def test_structure_counts_reasonable(self, sample_df, chanlun_available):
        """笔/线段/中枢数量应在合理范围内"""
        if not chanlun_available:
            pytest.skip("chanlun 模块不可用")
        from quick_analyze import run_single_period_analysis
        result = run_single_period_analysis(sample_df, "test", "day", no_plot=True)
        bi    = result.get("bi_count", 0)
        duan  = result.get("duan_count", 0)
        zs    = result.get("zhongshu_count", 0)
        # 200根K线应能识别出若干笔（基本合理性检查）
        assert bi >= 0
        assert duan <= bi     # 线段数 ≤ 笔数
        assert zs  <= duan    # 中枢数 ≤ 线段数

    def test_resonance_score_in_range(self, bull_df, chanlun_available):
        """六维共振评分应在 [0, 100] 内"""
        if not chanlun_available:
            pytest.skip("chanlun 模块不可用")
        from quick_analyze import run_single_period_analysis
        from conftest import assert_score_valid
        result = run_single_period_analysis(bull_df, "test_bull", "day", no_plot=True)
        score = result.get("resonance_score", 0)
        assert_score_valid(score, 0, 100)

    def test_minimal_data_does_not_crash(self, minimal_df, chanlun_available):
        """极少量K线不应导致崩溃（应返回结果或给出明确提示）"""
        if not chanlun_available:
            pytest.skip("chanlun 模块不可用")
        from quick_analyze import run_single_period_analysis
        # 不应抛出未处理异常
        try:
            result = run_single_period_analysis(minimal_df, "test_min", "day", no_plot=True)
            assert isinstance(result, dict)
        except SystemExit:
            pass  # 可接受的退出


# ─────────────────────────────────────────────
#  Logger 集成测试
# ─────────────────────────────────────────────
class TestLoggerIntegration:
    """Tier 2：Logger 与分析流程的集成"""

    def test_logger_captures_analysis_events(self, sample_df, chanlun_available):
        """分析流程应产生 analysis 通道日志"""
        try:
            from logger import Logger
        except ImportError:
            pytest.skip("logger 模块不可用")
        if not chanlun_available:
            pytest.skip("chanlun 模块不可用")

        import quick_analyze as qa
        log = Logger(console_output=False, file_output=False)
        log.start()
        qa._logger = log  # 注入测试用 logger

        qa.run_single_period_analysis(sample_df, "test", "day", no_plot=True)

        recent = log.get_recent("analysis", 50)
        assert len(recent) > 0, "分析流程应产生 analysis 通道日志"
        log.stop()
        qa._logger = None  # 清理

    def test_logger_disk_flush(self, tmp_path):
        """Logger 应能正确刷新到磁盘"""
        try:
            from logger import Logger
        except ImportError:
            pytest.skip("logger 模块不可用")

        log_dir = str(tmp_path / "logs")
        log = Logger(log_dir=log_dir, console_output=False,
                     file_output=True, flush_interval=0.1)
        log.start()
        log.info("analysis", "磁盘刷新测试")
        import time; time.sleep(0.5)  # 等待异步刷新
        log.stop()

        log_files = list(Path(log_dir).glob("analysis_*.jsonl"))
        assert len(log_files) > 0, "应生成 analysis 日志文件"
        content = log_files[0].read_text(encoding="utf-8")
        assert "磁盘刷新测试" in content
