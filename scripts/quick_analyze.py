#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QYCC 快速分析脚本 v2.1
六维共振 + 黄金分割 + 自适应多周期区间套 一键端到端分析

功能：
  1. 数据获取（AKShare / CSV）
  2. 缠论结构分析（分型→笔→线段→中枢）
  3. 结构有效性验证
  4. 六维共振评分（含斐波那契维度）
  5. 黄金分割买卖点强化验证（价格+时间双重共振）
  6. 自适应多周期区间套（自动从链A/B选出最优周期）
  7. 中枢目标位/止损位预测
  8. 报告输出

用法：
  # 单周期分析（日线）
  python quick_analyze.py --symbol 000001 --market A --period day

  # 自适应多周期（自动选链B最优三级）
  python quick_analyze.py --symbol 000001 --market A --adaptive

  # 指定链A（适合日内/T+0）
  python quick_analyze.py --symbol 000001 --market A --adaptive --chain A

  # 固定三级周期（旧版兼容）
  python quick_analyze.py --symbol 000001 --market A --multi-period

  # 从CSV分析 + 输出HTML报告
  python quick_analyze.py --file data.csv --output html

参数：
  --symbol       股票/期货代码
  --market       A（A股）/ HK（港股）/ index（指数）/ futures（期货）
  --period       min1/min5/min15/min30/min60/day/week
  --start        开始日期 YYYY-MM-DD（默认近1年）
  --end          结束日期 YYYY-MM-DD（默认今天）
  --file         CSV数据文件路径
  --adaptive     自适应多周期模式（自动选最优周期链）
  --chain        周期链：A（1/5/30min/日/周）/ B（1/5/15/60min/日/周，默认）
  --multi-period 固定三级周期模式（日线+60min+15min，兼容旧版）
  --output       print / report / html / json
  --no-plot      不生成可视化图表
  --fib-only     只输出黄金分割信号（快速模式）
"""

import argparse
import sys
import os
import json
from datetime import datetime, timedelta
from pathlib import Path

# ──────────────────────────────────────────────
# Windows 编码修复（必须在所有 I/O 之前）
# ──────────────────────────────────────────────
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ──────────────────────────────────────────────
# GStack 风格日志系统（环形缓冲 + 异步磁盘刷新）
# ──────────────────────────────────────────────
_SCRIPTS_DIR = Path(__file__).parent
sys.path.insert(0, str(_SCRIPTS_DIR))
try:
    from logger import Logger, Level, get_logger
    _LOG_AVAILABLE = True
except ImportError:
    _LOG_AVAILABLE = False

# 全局 logger，分析全程使用
_logger: "Logger | None" = None

def _get_log() -> "Logger | None":
    return _logger

def _log_info(channel: str, msg: str, **kw):
    if _logger:
        _logger.info(channel, msg, **kw)
    else:
        data_str = f"  {kw.get('data', '')}" if kw.get('data') else ""
        print(f"[INFO][{channel}] {msg}{data_str}")

def _log_warn(channel: str, msg: str, **kw):
    if _logger:
        _logger.warning(channel, msg, **kw)
    else:
        print(f"[WARNING][{channel}] {msg}")

def _log_error(channel: str, msg: str, **kw):
    if _logger:
        _logger.error(channel, msg, **kw)
    else:
        print(f"[ERROR][{channel}] {msg}")


# ──────────────────────────────────────────────
# 完成状态协议（GStack 风格）
# ──────────────────────────────────────────────
class AnalysisStatus:
    """GStack 完成状态上报工具"""
    DONE               = "DONE"
    DONE_WITH_CONCERNS = "DONE_WITH_CONCERNS"
    BLOCKED            = "BLOCKED"
    NEEDS_CONTEXT      = "NEEDS_CONTEXT"

    @staticmethod
    def report(status: str, symbol: str = "",
               concerns: list | None = None,
               reason: str = "",
               attempted: str = "",
               recommendation: str = "") -> None:
        sep = "─" * 60
        print(f"\n{sep}")
        if status == AnalysisStatus.DONE:
            print(f"STATUS: ✅ DONE  [{symbol}]")
        elif status == AnalysisStatus.DONE_WITH_CONCERNS:
            print(f"STATUS: ⚠️  DONE_WITH_CONCERNS  [{symbol}]")
            for c in (concerns or []):
                print(f"  • {c}")
        elif status == AnalysisStatus.BLOCKED:
            print(f"STATUS: ❌ BLOCKED")
            print(f"REASON: {reason}")
            print(f"ATTEMPTED: {attempted}")
            print(f"RECOMMENDATION: {recommendation}")
        elif status == AnalysisStatus.NEEDS_CONTEXT:
            print(f"STATUS: ❓ NEEDS_CONTEXT")
            print(f"REASON: {reason}")
            print(f"RECOMMENDATION: {recommendation}")
        print(sep)


# ──────────────────────────────────────────────
# 依赖检查（GStack 风格可操作错误）
# ──────────────────────────────────────────────
REQUIRED_PACKAGES = ['pandas', 'numpy', 'matplotlib', 'akshare']

def check_dependencies():
    missing = []
    for pkg in REQUIRED_PACKAGES:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        _log_error("data", f"缺少必要依赖包：{', '.join(missing)}",
                   data={"missing": missing,
                         "fix": f"pip install {' '.join(missing)}"})
        print(f"\n  ► 修复方法：pip install {' '.join(missing)}\n")
        AnalysisStatus.report(
            AnalysisStatus.BLOCKED,
            reason=f"缺少依赖：{', '.join(missing)}",
            attempted="尝试 import 各依赖包",
            recommendation=f"运行: pip install {' '.join(missing)}"
        )
        sys.exit(1)

check_dependencies()

import pandas as pd
import numpy as np

# chanlun 模块导入
try:
    from chanlun import (
        ChanLunAnalyzer,
        ChanLunAnalyzerEnhanced,
        StructureValidator,
        SignalValidator,
        BIASCalculator,
        MarketPhase,
        ComprehensiveDivergenceDetector,
        TripleDivergenceDetector,
        SixDimensionResonanceAnalyzer,
        MultiLayerResonanceAnalyzer,
        MultiLevelAnalyzer,
        ExtendedIndicators,
        TradingPointsRecognizer,
        ChanLunPlotter,
        ReportGenerator,
        AlertSystem,
    )
    CHANLUN_AVAILABLE = True
except ImportError as e:
    print(f"[警告] chanlun 核心模块导入部分失败：{e}")
    CHANLUN_AVAILABLE = False

# v2.1 新模块导入
try:
    from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer
    FIB_AVAILABLE = True
except ImportError:
    FIB_AVAILABLE = False

try:
    from chanlun.adaptive_period_selector import AdaptivePeriodSelector
    ADAPTIVE_AVAILABLE = True
except ImportError:
    ADAPTIVE_AVAILABLE = False


# ──────────────────────────────────────────────
# 数据获取层
# ──────────────────────────────────────────────
def fetch_data_akshare(symbol: str, market: str, period: str,
                        start: str, end: str) -> pd.DataFrame:
    """通过 AKShare 获取行情数据，返回标准 OHLCV DataFrame"""
    import akshare as ak

    try:
        if market == 'A':
            if period == 'day':
                df = ak.stock_zh_a_hist(
                    symbol=symbol, period='daily',
                    start_date=start.replace('-', ''),
                    end_date=end.replace('-', ''), adjust='qfq')
                df = df.rename(columns={'日期':'date','开盘':'open','最高':'high',
                                        '最低':'low','收盘':'close','成交量':'volume'})
            elif period == 'week':
                df = ak.stock_zh_a_hist(
                    symbol=symbol, period='weekly',
                    start_date=start.replace('-', ''),
                    end_date=end.replace('-', ''), adjust='qfq')
                df = df.rename(columns={'日期':'date','开盘':'open','最高':'high',
                                        '最低':'low','收盘':'close','成交量':'volume'})
            else:
                freq_map = {'min1':'1','min5':'5','min15':'15','min30':'30','min60':'60'}
                freq = freq_map.get(period, '60')
                df = ak.stock_zh_a_hist_min_em(
                    symbol=symbol, period=freq,
                    start_date=f"{start} 09:00:00",
                    end_date=f"{end} 15:00:00", adjust='qfq')
                df = df.rename(columns={'时间':'date','开盘':'open','最高':'high',
                                        '最低':'low','收盘':'close','成交量':'volume'})

        elif market == 'index':
            df = ak.index_zh_a_hist(
                symbol=symbol, period='daily',
                start_date=start.replace('-', ''),
                end_date=end.replace('-', ''))
            df = df.rename(columns={'日期':'date','开盘':'open','最高':'high',
                                    '最低':'low','收盘':'close','成交量':'volume'})

        elif market == 'HK':
            df = ak.stock_hk_hist(
                symbol=symbol, period='daily',
                start_date=start.replace('-', ''),
                end_date=end.replace('-', ''), adjust='qfq')
            df = df.rename(columns={'日期':'date','开盘':'open','最高':'high',
                                    '最低':'low','收盘':'close','成交量':'volume'})
        else:
            raise ValueError(f"暂不支持的市场类型：{market}")

        df['date'] = pd.to_datetime(df['date'])
        df = df[['date','open','high','low','close','volume']].dropna()
        df = df.sort_values('date').reset_index(drop=True)

        min_bars = {'min1':240,'min5':120,'min15':100,'min30':80,'min60':60,'day':60,'week':40}
        recommended = min_bars.get(period, 60)
        start_str = str(df['date'].iloc[0].date())
        end_str   = str(df['date'].iloc[-1].date())
        if len(df) < recommended:
            _log_warn("data", "K线数量不足，结构识别可能不准确",
                      data={"symbol": symbol, "period": period,
                            "actual": len(df), "recommended": recommended})
        else:
            _log_info("data", "数据获取成功",
                      data={"symbol": symbol, "period": period,
                            "bars": len(df), "start": start_str, "end": end_str})
        return df

    except Exception as e:
        _log_error("data", f"AKShare 数据获取失败",
                   data={"symbol": symbol, "period": period}, exc=str(e))
        raise


def load_csv(filepath: str) -> pd.DataFrame:
    """从 CSV 加载数据，自动识别列名"""
    df = pd.read_csv(filepath)
    col_map = {}
    for col in df.columns:
        cl = col.lower().strip()
        if cl in ['date','日期','time','时间','datetime']:  col_map[col] = 'date'
        elif cl in ['open','开盘','o']:    col_map[col] = 'open'
        elif cl in ['high','最高','h']:    col_map[col] = 'high'
        elif cl in ['low','最低','l']:     col_map[col] = 'low'
        elif cl in ['close','收盘','c']:   col_map[col] = 'close'
        elif cl in ['volume','成交量','vol','v']: col_map[col] = 'volume'
    df = df.rename(columns=col_map)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    _log_info("data", "CSV 数据加载成功",
              data={"file": filepath, "bars": len(df)})
    return df


# ──────────────────────────────────────────────
# 黄金分割增强模块
# ──────────────────────────────────────────────
def run_fibonacci_analysis(df: pd.DataFrame, chan_analyzer,
                            bsp_list: list) -> dict:
    """
    对缠论买卖点做黄金分割共振验证
    返回增强后的买卖点列表和中枢目标位
    """
    if not FIB_AVAILABLE:
        return {'available': False, 'enhanced_bsp': bsp_list, 'zhongshu_targets': []}

    fib = FibonacciBSPAnalyzer(df, price_tolerance=0.02, time_window_tolerance=1)
    enhanced_bsp = []

    for bsp in bsp_list:
        try:
            ref_h, ref_l = fib.find_swing_points(bsp.get('bar_index', len(df) - 1))
            r = fib.verify_bsp_with_fib(
                bsp_price=bsp['price'],
                bsp_type=bsp.get('type', 'buy_1'),
                swing_high=ref_h,
                swing_low=ref_l,
                bar_index=bsp.get('bar_index', len(df) - 1),
                swing_start_bar=bsp.get('bar_index', len(df) - 1) - 34,
            )
            enhanced_bsp.append({**bsp, **r})
        except Exception:
            enhanced_bsp.append(bsp)

    # 最新中枢目标位
    zhongshu_targets = []
    try:
        zs_list = chan_analyzer.get_zhongshu_list()
        if zs_list:
            latest_zs = zs_list[-1]
            zd = latest_zs.get('zd', 0)
            zg = latest_zs.get('zg', 0)
            if zg > zd:
                # 根据最新走势方向判断突破方向
                duans = chan_analyzer.get_duan_list()
                direction = 'up'
                if duans:
                    last_duan = duans[-1]
                    direction = last_duan.get('direction', 'up')
                targets = fib.calc_zhongshu_targets(zd=zd, zg=zg, direction=direction)
                zhongshu_targets.append({
                    'zd': zd, 'zg': zg, 'direction': direction, **targets
                })
    except Exception:
        pass

    return {
        'available': True,
        'enhanced_bsp': enhanced_bsp,
        'zhongshu_targets': zhongshu_targets,
        'strong_bsp': [b for b in enhanced_bsp
                       if b.get('signal_strength') in ('EXTREME', 'HIGH')],
    }


def print_fibonacci_summary(fib_result: dict):
    """打印黄金分割分析摘要"""
    if not fib_result.get('available'):
        print("    [提示] fibonacci_bsp 模块未安装，跳过黄金分割分析")
        return

    strong = fib_result.get('strong_bsp', [])
    all_bsp = fib_result.get('enhanced_bsp', [])
    fib_resonance_count = sum(1 for b in all_bsp if b.get('fib_resonance'))

    print(f"    买卖点总数：{len(all_bsp)}  "
          f"斐波那契共振：{fib_resonance_count}  "
          f"高强度信号：{len(strong)}")

    if strong:
        print(f"\n    ── 高强度买卖点（EXTREME/HIGH）──")
        for b in strong[-5:]:   # 最多显示5个
            strength_mark = "★★★★" if b.get('signal_strength') == 'EXTREME' else "★★★ "
            time_tag = "（时间共振）" if b.get('time_resonance') else ""
            print(f"    {strength_mark} {b.get('type','?'):<8} "
                  f"@ {b.get('price', 0):>8.2f}  "
                  f"斐波那契位：{b.get('nearest_level','?')}{time_tag}")
            if b.get('suggested_stop_loss'):
                targets = b.get('suggested_target', [])
                target_str = ' / '.join(f"{t:.2f}" for t in targets[:2]) if targets else '-'
                print(f"         止损：{b['suggested_stop_loss']:.2f}  "
                      f"目标：{target_str}")

    zs_targets = fib_result.get('zhongshu_targets', [])
    if zs_targets:
        t = zs_targets[0]
        print(f"\n    ── 中枢斐波那契目标位 "
              f"（{t.get('direction','up')}方向突破 ZD={t['zd']:.2f} / ZG={t['zg']:.2f}）──")
        print(f"    保守目标（100%）：{t.get('conservative', 0):.2f}")
        print(f"    主要目标（127%）：{t.get('primary', 0):.2f}")
        print(f"    黄金目标（162%）：{t.get('golden', 0):.2f}  ← 主要参考")
        print(f"    极限目标（262%）：{t.get('extreme', 0):.2f}")
        print(f"    建议止损位       ：{t.get('stop_loss', 0):.2f}")


# ──────────────────────────────────────────────
# 单周期全流程分析
# ──────────────────────────────────────────────
def run_single_period_analysis(df: pd.DataFrame, symbol: str, period: str,
                                no_plot: bool = False,
                                show_fib: bool = True) -> dict:
    """
    标准10步分析流程（v2.2 GStack优化版）：
    1. K线预处理
    2. 缠论结构识别
    3. 结构验证
    4. 三重验证背驰
    5. 六维共振评分
    6. 买卖点识别
    7. 黄金分割增强验证 ★新
    8. 信号三要素验证
    9. 市场阶段判断
    10. 可视化
    """
    global _logger
    if _LOG_AVAILABLE and _logger is None:
        _logger = Logger(log_dir="logs", console_output=False, file_output=True).start()

    print(f"\n{'='*60}")
    print(f"  QYCC 缠论分析 v2.2 — {symbol} [{period}]")
    print(f"{'='*60}")
    _log_info("analysis", f"开始缠论分析", data={"symbol": symbol, "period": period,
                                                  "bars": len(df)})

    results = {
        'symbol': symbol, 'period': period,
        'timestamp': datetime.now().isoformat(),
        'data_length': len(df),
        '_status': AnalysisStatus.DONE,
        '_concerns': [],
    }

    if not CHANLUN_AVAILABLE:
        _log_error("analysis", "chanlun 模块不可用，无法执行分析",
                   data={"fix": "请确认 chanlun_python 目录在 sys.path 中"})
        AnalysisStatus.report(
            AnalysisStatus.BLOCKED, symbol=symbol,
            reason="chanlun 核心模块导入失败",
            attempted="import chanlun",
            recommendation="检查路径：C:\\Users\\52234\\CodeBuddy\\20260315183048\\chanlun_python"
        )
        return results

    # ── Step 1-2: 缠论结构分析 ──
    print("\n[1/10] 缠论结构识别...")
    _log_info("analysis", "[1/10] 缠论结构识别开始")
    try:
        analyzer = ChanLunAnalyzerEnhanced(df)
        analyzer.process()
        bi_list       = analyzer.get_bi_list()
        duan_list     = analyzer.get_duan_list()
        zhongshu_list = analyzer.get_zhongshu_list()
        results.update({'bi_count': len(bi_list),
                        'duan_count': len(duan_list),
                        'zhongshu_count': len(zhongshu_list)})
        _log_info("analysis", "缠论结构识别完成",
                  data={"bi": len(bi_list), "duan": len(duan_list), "zhongshu": len(zhongshu_list)})
        print(f"    笔：{len(bi_list)}  线段：{len(duan_list)}  中枢：{len(zhongshu_list)}")
        if len(bi_list) < 3:
            results['_concerns'].append(f"笔数量过少（{len(bi_list)}），可能数据不足或参数过严")
    except Exception as e:
        _log_error("analysis", "缠论结构识别失败", exc=str(e))
        print(f"    [错误] {e}")
        AnalysisStatus.report(
            AnalysisStatus.BLOCKED, symbol=symbol,
            reason=f"缠论结构识别失败：{e}",
            attempted="ChanLunAnalyzerEnhanced.process()",
            recommendation="检查K线数据格式；尝试降低 min_atr_ratio 参数"
        )
        return results

    # ── Step 3: 结构验证 ──
    print("\n[2/10] 结构有效性验证...")
    _log_info("analysis", "[2/10] 结构验证开始")
    try:
        validator = StructureValidator(analyzer)
        struct_report = validator.validate_all()
        results['structure_valid']   = struct_report.get('overall_valid', True)
        results['structure_warnings'] = struct_report.get('warnings', [])
        warnings = struct_report.get('warnings', [])
        if warnings:
            for w in warnings[:3]:
                _log_warn("analysis", f"结构警告: {w}")
                print(f"    ⚠ {w}")
            results['_concerns'].extend(warnings[:3])
        else:
            _log_info("analysis", "结构验证通过，无异常")
            print("    ✓ 结构验证通过，无异常")
    except Exception as e:
        _log_warn("analysis", f"结构验证跳过", exc=str(e))
        print(f"    [警告] 结构验证跳过：{e}")

    # ── Step 4: 三重验证背驰 ──
    print("\n[3/10] 三重验证背驰检测...")
    try:
        divergence    = TripleDivergenceDetector(analyzer)
        div_result    = divergence.detect()
        results['divergence'] = div_result
        if div_result:
            print(f"    发现背驰：{div_result.get('type','')}  "
                  f"评分：{div_result.get('score', 0):.1f}/100  "
                  f"置信度：{div_result.get('confidence','')}")
        else:
            print("    未发现明显背驰信号")
    except Exception as e:
        print(f"    [警告] 背驰检测跳过：{e}")

    # ── Step 5: 六维共振评分 ──
    print("\n[4/10] 六维共振评分...")
    try:
        resonance     = SixDimensionResonanceAnalyzer(analyzer)
        res_result    = resonance.analyze()
        total_score   = res_result.get('total_score', 0)
        grade         = res_result.get('grade', 'C')
        dim_scores    = res_result.get('dimensions', {})
        results.update({'resonance_score': total_score,
                        'resonance_grade': grade,
                        'dimension_scores': dim_scores})
        grade_emoji = {'A+':'🟢','A':'🟩','B+':'🟡','B':'🟠','C':'🔴'}.get(grade,'⚪')
        print(f"    {grade_emoji} 综合评分：{total_score:.1f}/100  等级：{grade}")
        print(f"    MACD:{dim_scores.get('macd',0):.0f}  "
              f"BIAS:{dim_scores.get('bias',0):.0f}  "
              f"量能:{dim_scores.get('volume',0):.0f}  "
              f"布林:{dim_scores.get('bollinger',0):.0f}  "
              f"RSI:{dim_scores.get('rsi',0):.0f}  "
              f"多周期:{dim_scores.get('multi_period',0):.0f}")
    except Exception as e:
        print(f"    [警告] 六维共振评分跳过：{e}")

    # ── Step 6: 买卖点识别 ──
    print("\n[5/10] 买卖点识别...")
    bsp_list = []
    try:
        tp_recognizer = TradingPointsRecognizer(analyzer)
        bsp_list      = tp_recognizer.get_all_bsp()
        results['bsp_list'] = bsp_list
        if bsp_list:
            latest = bsp_list[-1]
            print(f"    最新买卖点：{latest.get('type','')} "
                  f"@ {latest.get('price', 0):.2f}  "
                  f"日期：{latest.get('date','')}")
            print(f"    历史共识别 {len(bsp_list)} 个买卖点")
        else:
            print("    未识别到明确买卖点")
    except Exception as e:
        print(f"    [警告] 买卖点识别跳过：{e}")

    # ── Step 7: 黄金分割增强验证 ★ v2.1 新增 ──
    print("\n[6/10] 黄金分割买卖点增强验证...")
    fib_result = run_fibonacci_analysis(df, analyzer, bsp_list)
    results['fibonacci'] = fib_result
    print_fibonacci_summary(fib_result)

    # ── Step 8: 信号三要素验证 ──
    print("\n[7/10] 信号三要素验证...")
    try:
        sig_validator = SignalValidator(analyzer)
        sig_result    = sig_validator.validate_latest_signal()
        results['signal_valid'] = sig_result
        if sig_result:
            fractal_ok = sig_result.get('fractal_confirmed', False)
            price_ok   = sig_result.get('price_breakthrough', False)
            volume_ok  = sig_result.get('volume_confirmed', False)
            all_ok     = fractal_ok and price_ok and volume_ok
            status = "✓ 三要素全部满足" if all_ok else "⚠ 部分要素未满足"
            print(f"    {status}")
            print(f"    分型收盘确认：{'✓' if fractal_ok else '✗'}  "
                  f"价格突破：{'✓' if price_ok else '✗'}  "
                  f"量能配合：{'✓' if volume_ok else '✗'}")
    except Exception as e:
        print(f"    [警告] 信号验证跳过：{e}")

    # ── Step 9: 市场阶段判断 ──
    print("\n[8/10] 市场阶段判断...")
    try:
        phase_detector = MarketPhase(df)
        phase          = phase_detector.detect()
        market_condition = phase.get('phase', '震荡市')
        trend_strength   = phase.get('trend_strength', 0)
        results.update({'market_phase': market_condition,
                        'trend_strength': trend_strength})
        print(f"    市场阶段：{market_condition}  趋势强度：{trend_strength:.2f}")
    except Exception as e:
        print(f"    [警告] 市场阶段判断跳过：{e}")

    # ── Step 10: 可视化 ──
    if not no_plot:
        print("\n[9/10] 生成可视化图表...")
        try:
            import matplotlib
            matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
            matplotlib.rcParams['axes.unicode_minus'] = False
            plotter = ChanLunPlotter(analyzer)
            fig     = plotter.plot(title=f"{symbol} {period} 缠论分析 v2.1")
            ts      = datetime.now().strftime('%Y%m%d_%H%M%S')
            plot_path = Path(f"qycc_{symbol}_{period}_{ts}.png")
            fig.savefig(plot_path, dpi=150, bbox_inches='tight')
            print(f"    图表已保存：{plot_path.absolute()}")
            results['plot_path'] = str(plot_path.absolute())
        except Exception as e:
            print(f"    [警告] 图表生成跳过：{e}")
    else:
        print("\n[9/10] 跳过可视化（--no-plot）")

    return results


# ──────────────────────────────────────────────
# 自适应多周期分析（v2.1 新增）
# ──────────────────────────────────────────────
def run_adaptive_analysis(symbol: str, market: str, chain: str,
                           start: str, end: str,
                           no_plot: bool = False) -> dict:
    """
    自适应多周期区间套分析
    - 自动评估两条周期链的各周期结构规范度
    - 选出最优三级（战略/战术/执行）
    - 每个周期均进行黄金分割增强验证
    - 输出跨周期共振结论
    """
    print(f"\n{'='*60}")
    print(f"  QYCC 自适应多周期分析 v2.1 — {symbol}  链{chain.upper()}")
    print(f"{'='*60}")

    # ── 周期链定义 ──
    ALL_CHAINS = {
        'A': ['week', 'day', 'min30', 'min5', 'min1'],
        'B': ['week', 'day', 'min60', 'min15', 'min5', 'min1'],
    }
    test_periods = ALL_CHAINS.get(chain.upper(), ALL_CHAINS['B'])

    # ── 评估各周期结构规范度 ──
    print("\n[1/5] 评估各周期缠论结构规范度...")
    MIN_BARS = {'min1':240,'min5':120,'min15':100,'min30':80,
                'min60':60,'day':60,'week':40}
    scores = {}
    dfs    = {}

    for period in test_periods:
        try:
            df = fetch_data_akshare(symbol, market, period, start, end)
            dfs[period] = df
            if len(df) < 20:
                scores[period] = 0.0
                continue

            if not CHANLUN_AVAILABLE:
                scores[period] = 50.0
                continue

            chan = ChanLunAnalyzerEnhanced(df)
            chan.process()

            score = 0.0
            bi_list = chan.get_bi_list()

            # 维度1：笔质量（30分）
            if len(bi_list) >= 5:
                atr_vals = df['high'].rolling(14).max() - df['low'].rolling(14).min()
                atr_val  = float(atr_vals.iloc[-1]) if len(atr_vals) > 0 else 0
                avg_bi_len = float(np.mean([b.get('length', 0) for b in bi_list]))
                ratio = avg_bi_len / atr_val if atr_val > 0 else 0
                if 2 <= ratio <= 8:        score += 30
                elif 1 <= ratio < 2 or 8 < ratio <= 12: score += 18
                else:                      score += 5

            # 维度2：数据充足性（20分）
            required = MIN_BARS.get(period, 60)
            score += 20 * min(len(df) / required, 1.0)

            # 维度3：中枢完整性（20分）
            zs_list = chan.get_zhongshu_list()
            if zs_list:
                avg_bi_per_zs = float(np.mean([
                    len(zs.get('bi_list', [])) for zs in zs_list
                ]))
                score += 20 * min(avg_bi_per_zs / 6.0, 1.0)

            # 维度4：结构验证通过率（20分）
            try:
                v = StructureValidator(chan)
                rpt = v.validate_all()
                score += 20 * rpt.get('pass_rate', 0.5)
            except Exception:
                score += 10

            # 维度5：分型有效率（10分）
            try:
                fx_list  = chan.get_fen_xing_list()
                total_fx = len(fx_list)
                valid_fx = sum(1 for fx in fx_list if fx.get('valid', True))
                if total_fx > 0:
                    score += 10 * (valid_fx / total_fx)
            except Exception:
                score += 5

            scores[period] = round(score, 1)

        except Exception as e:
            print(f"    {period} 获取/分析失败：{e}")
            scores[period] = 0.0

    # ── 输出评分 ──
    print(f"\n    各周期结构评分：")
    PERIOD_ORDER = ['week','day','min60','min30','min15','min5','min1']
    for period in PERIOD_ORDER:
        if period not in scores:
            continue
        s = scores[period]
        bar = '█' * int(s / 5) + '░' * (20 - int(s / 5))
        marker = " ←" if s == max(scores.values()) else ""
        print(f"    {period:>6}  {bar}  {s:.1f}/100{marker}")

    # ── 选出最优周期链 ──
    print("\n[2/5] 选择最优周期链...")
    threshold = 50.0
    usable = {p: s for p, s in scores.items() if s >= threshold}

    if len(usable) < 2:
        threshold = 35.0
        usable = {p: s for p, s in scores.items() if s >= threshold}
        print(f"    [降级] 门槛降至 {threshold}，可用周期：{list(usable.keys())}")

    if len(usable) < 2:
        # 强制取评分最高的2个
        usable = dict(sorted(scores.items(), key=lambda x: x[1], reverse=True)[:2])
        print(f"    [警告] 可用周期不足，建议换标的或等待结构形成")

    # 按时间维度排序（长→短 = 战略→执行）
    sorted_usable = sorted(usable.keys(),
                           key=lambda p: PERIOD_ORDER.index(p) if p in PERIOD_ORDER else 99)

    # 取3个：首/中/尾
    if len(sorted_usable) >= 3:
        mid   = len(sorted_usable) // 2
        chain_selected = [sorted_usable[0], sorted_usable[mid], sorted_usable[-1]]
    else:
        chain_selected = sorted_usable

    roles = ['战略层', '战术层', '执行层']
    print(f"\n    推荐周期链：{' → '.join(chain_selected)}")
    for i, p in enumerate(chain_selected):
        role = roles[i] if i < len(roles) else f'第{i+1}层'
        print(f"    {role}：{p}（评分 {scores.get(p, 0):.1f}）")

    # ── 各周期完整分析 ──
    print("\n[3/5] 逐层缠论+黄金分割分析...")
    period_results = {}
    for i, period in enumerate(chain_selected):
        role = roles[i] if i < len(roles) else f'第{i+1}层'
        if period not in dfs:
            continue

        print(f"\n  ┌── {role} [{period}] ──────────────────────────")
        df = dfs[period]
        result = run_single_period_analysis(df, symbol, period, no_plot=True, show_fib=True)
        period_results[period] = {**result, 'role': role, 'struct_score': scores.get(period, 0)}

    # ── 跨周期共振判断 ──
    print(f"\n[4/5] 跨周期共振判断...")
    resonance_count = 0
    total_layers    = len(chain_selected)

    for period in chain_selected:
        pr = period_results.get(period, {})
        fib = pr.get('fibonacci', {})
        has_strong = len(fib.get('strong_bsp', [])) > 0
        if has_strong:
            resonance_count += 1

    resonance_ratio = resonance_count / total_layers if total_layers > 0 else 0

    if resonance_ratio >= 1.0:
        conclusion = "✅ 全层共振！多周期+黄金分割高度一致，建议重点关注"
        conclusion_short = "FULL_RESONANCE"
    elif resonance_ratio >= 0.67:
        conclusion = "⚠️ 两层共振，等待第三层信号确认后入场"
        conclusion_short = "PARTIAL_RESONANCE"
    else:
        conclusion = "❌ 共振不足（仅单层有强信号），建议观望"
        conclusion_short = "NO_RESONANCE"

    avg_struct = float(np.mean([scores.get(p, 0) for p in chain_selected]))

    print(f"    共振层数：{resonance_count}/{total_layers}")
    print(f"    平均结构质量：{avg_struct:.1f}/100")
    print(f"\n    结论：{conclusion}")

    # ── 可视化（仅战略层）──
    if not no_plot and chain_selected and chain_selected[0] in dfs:
        print(f"\n[5/5] 生成战略层（{chain_selected[0]}）图表...")
        try:
            import matplotlib
            matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
            matplotlib.rcParams['axes.unicode_minus'] = False
            chan = ChanLunAnalyzerEnhanced(dfs[chain_selected[0]])
            chan.process()
            plotter = ChanLunPlotter(chan)
            fig = plotter.plot(title=f"{symbol} 自适应多周期 — {chain_selected[0]}")
            ts  = datetime.now().strftime('%Y%m%d_%H%M%S')
            plot_path = Path(f"qycc_{symbol}_adaptive_{ts}.png")
            fig.savefig(plot_path, dpi=150, bbox_inches='tight')
            print(f"    图表已保存：{plot_path.absolute()}")
        except Exception as e:
            print(f"    [警告] 图表生成跳过：{e}")

    return {
        'symbol': symbol,
        'chain': chain.upper(),
        'chain_selected': chain_selected,
        'all_scores': scores,
        'avg_struct_score': avg_struct,
        'resonance_count': resonance_count,
        'resonance_ratio': resonance_ratio,
        'conclusion': conclusion_short,
        'period_results': period_results,
    }


# ──────────────────────────────────────────────
# 固定三级多周期分析（旧版兼容）
# ──────────────────────────────────────────────
def run_multi_period_analysis(symbol: str, market: str,
                               start: str, end: str,
                               no_plot: bool = False) -> dict:
    """固定三级：日线+60min+15min（旧版兼容模式）"""
    print(f"\n{'='*60}")
    print(f"  QYCC 固定三级多周期分析 — {symbol}")
    print(f"{'='*60}")

    periods = [('day','战略层'), ('min60','战术层'), ('min15','执行层')]
    period_results = {}

    for period_code, period_name in periods:
        print(f"\n── {period_name} [{period_code}] ──")
        try:
            df = fetch_data_akshare(symbol, market, period_code, start, end)
            result = run_single_period_analysis(df, symbol, period_code, no_plot)
            period_results[period_code] = result
        except Exception as e:
            print(f"    失败，跳过：{e}")

    # 汇总
    print(f"\n{'='*60}")
    print(f"  多周期综合结论")
    print(f"{'='*60}")
    for pc, pr in period_results.items():
        grade = pr.get('resonance_grade', 'N/A')
        strong_fib = len(pr.get('fibonacci', {}).get('strong_bsp', []))
        print(f"  {pc:>6}：六维等级={grade}  高强度黄金分割信号={strong_fib}个")

    return period_results


# ──────────────────────────────────────────────
# 输出报告
# ──────────────────────────────────────────────
def output_report(results: dict, output_format: str, symbol: str):
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    if output_format == 'json':
        path = Path(f"qycc_report_{symbol}_{timestamp}.json")
        clean = {}
        for k, v in results.items():
            try:
                json.dumps({k: v})
                clean[k] = v
            except TypeError:
                clean[k] = str(v)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(clean, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n[输出] JSON 报告：{path.absolute()}")

    elif output_format == 'report':
        if not CHANLUN_AVAILABLE:
            _print_summary(results)
            return
        try:
            gen = ReportGenerator()
            report_text = gen.generate(results)
            path = Path(f"qycc_report_{symbol}_{timestamp}.txt")
            with open(path, 'w', encoding='utf-8') as f:
                f.write(report_text)
            print(f"\n[输出] 分析报告：{path.absolute()}")
        except Exception as e:
            print(f"[警告] ReportGenerator 失败（{e}），输出文本摘要")
            _print_summary(results)

    elif output_format == 'html':
        _generate_html_report(results, symbol, timestamp)

    else:
        _print_summary(results)


def _print_summary(results: dict):
    print(f"\n{'─'*50}")
    print("  分析摘要")
    print(f"{'─'*50}")
    skip_keys = ('dimension_scores','bsp_list','signal_valid',
                 'structure_warnings','fibonacci','period_results')
    for k, v in results.items():
        if k not in skip_keys:
            print(f"  {k}: {v}")


def _generate_html_report(results: dict, symbol: str, timestamp: str):
    grade  = results.get('resonance_grade', 'N/A')
    score  = results.get('resonance_score', 0)
    phase  = results.get('market_phase', 'N/A')
    div    = results.get('divergence') or {}
    fib    = results.get('fibonacci') or {}
    strong_bsp = fib.get('strong_bsp', [])
    zs_targets = fib.get('zhongshu_targets', [])

    grade_color = {'A+':'#00c853','A':'#69f0ae','B+':'#ffeb3b',
                   'B':'#ff9800','C':'#f44336'}.get(grade,'#9e9e9e')

    # 黄金分割信号 HTML
    fib_rows = ''
    for b in strong_bsp[-5:]:
        mark = '★★★★' if b.get('signal_strength') == 'EXTREME' else '★★★'
        fib_rows += (f"<tr><td>{mark}</td><td>{b.get('type','')}</td>"
                     f"<td>{b.get('price',0):.2f}</td>"
                     f"<td>{b.get('nearest_level','')}</td>"
                     f"<td>{'是' if b.get('time_resonance') else '否'}</td>"
                     f"<td>{b.get('signal_strength','')}</td>"
                     f"<td>{b.get('suggested_stop_loss','-')}</td></tr>")

    # 中枢目标位 HTML
    target_html = ''
    if zs_targets:
        t = zs_targets[0]
        target_html = f"""
        <div class="card">
          <h3>中枢斐波那契目标位</h3>
          <p>中枢：{t['zd']:.2f} ~ {t['zg']:.2f}（{t.get('direction','up')}方向突破）</p>
          <table><tr><th>档位</th><th>价格</th></tr>
            <tr><td>保守（100%）</td><td>{t.get('conservative',0):.2f}</td></tr>
            <tr><td>主要（127%）</td><td>{t.get('primary',0):.2f}</td></tr>
            <tr style="background:#1a3a1a"><td><b>黄金（162%）★</b></td>
                <td><b>{t.get('golden',0):.2f}</b></td></tr>
            <tr><td>极限（262%）</td><td>{t.get('extreme',0):.2f}</td></tr>
            <tr style="color:#f44336"><td>止损位</td><td>{t.get('stop_loss',0):.2f}</td></tr>
          </table>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<title>QYCC 缠论分析报告 v2.1 — {symbol}</title>
<style>
  body{{font-family:'Segoe UI',sans-serif;background:#1a1a2e;color:#e0e0e0;padding:20px}}
  .card{{background:#16213e;border-radius:12px;padding:20px;margin:10px 0}}
  .score{{font-size:48px;font-weight:bold;color:{grade_color}}}
  .grade{{font-size:24px;color:{grade_color}}}
  table{{width:100%;border-collapse:collapse}}
  th{{background:#0f3460;padding:8px;text-align:left}}
  td{{padding:8px;border-bottom:1px solid #333}}
  h1,h2,h3{{color:#a8d8ff}}
</style>
</head>
<body>
<h1>📊 QYCC 缠论分析报告 v2.1</h1>
<div class="card">
  <h2>{symbol} — {results.get('period','')} 周期</h2>
  <p>分析时间：{timestamp}  |  数据量：{results.get('data_length',0)} 根K线</p>
</div>
<div class="card">
  <h3>六维共振评分</h3>
  <div class="score">{score:.1f}</div>
  <div class="grade">等级：{grade}</div>
</div>
<div class="card">
  <h3>关键指标</h3>
  <table>
    <tr><th>指标</th><th>值</th></tr>
    <tr><td>市场阶段</td><td>{phase}</td></tr>
    <tr><td>笔/线段/中枢</td>
        <td>{results.get('bi_count','?')}/{results.get('duan_count','?')}/{results.get('zhongshu_count','?')}</td></tr>
    <tr><td>背驰类型</td><td>{div.get('type','未检测到')}</td></tr>
  </table>
</div>
{ f'''<div class="card">
  <h3>黄金分割高强度信号（{len(strong_bsp)} 个）</h3>
  <table>
    <tr><th>强度</th><th>类型</th><th>价格</th><th>斐波那契位</th>
        <th>时间共振</th><th>强度</th><th>止损</th></tr>
    {fib_rows}
  </table>
</div>''' if strong_bsp else '' }
{target_html}
<div class="card">
  <p style="font-size:12px;color:#888">
    ⚠️ 本报告仅供技术分析参考，不构成投资建议。投资有风险，入市需谨慎。<br>
    Generated by QYCC v2.1 @ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
  </p>
</div>
</body>
</html>"""
    path = Path(f"qycc_report_{symbol}_{timestamp}.html")
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"\n[输出] HTML 报告：{path.absolute()}")


# ──────────────────────────────────────────────
# CLI 入口
# ──────────────────────────────────────────────
def parse_args():
    parser = argparse.ArgumentParser(
        description='QYCC 缠论快速分析工具 v2.1',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python quick_analyze.py --symbol 000001 --market A --period day
  python quick_analyze.py --symbol 000001 --market A --adaptive
  python quick_analyze.py --symbol 000001 --market A --adaptive --chain A
  python quick_analyze.py --symbol 000001 --market A --multi-period --output html
  python quick_analyze.py --file data.csv --output json
        """
    )
    parser.add_argument('--symbol',  type=str, help='股票/期货代码')
    parser.add_argument('--market',  type=str, default='A',
                        choices=['A','HK','index','futures'], help='市场类型')
    parser.add_argument('--period',  type=str, default='day',
                        choices=['min1','min5','min15','min30','min60','day','week'],
                        help='K线周期（单周期模式）')
    parser.add_argument('--start',   type=str,
                        default=(datetime.now()-timedelta(days=365)).strftime('%Y-%m-%d'),
                        help='开始日期 YYYY-MM-DD')
    parser.add_argument('--end',     type=str,
                        default=datetime.now().strftime('%Y-%m-%d'),
                        help='结束日期 YYYY-MM-DD')
    parser.add_argument('--file',    type=str, help='CSV数据文件路径')
    parser.add_argument('--adaptive', action='store_true',
                        help='自适应多周期模式（自动选最优周期链）')
    parser.add_argument('--chain',   type=str, default='B',
                        choices=['A','B'], help='周期链类型（配合 --adaptive）')
    parser.add_argument('--multi-period', action='store_true',
                        help='固定三级多周期（日线+60min+15min，旧版兼容）')
    parser.add_argument('--output',  type=str, default='print',
                        choices=['print','report','html','json'], help='输出格式')
    parser.add_argument('--no-plot', action='store_true', help='不生成图表')
    parser.add_argument('--fib-only', action='store_true',
                        help='只扫描黄金分割信号（快速模式）')
    return parser.parse_args()


def main():
    global _logger

    args = parse_args()

    # ── GStack Logger 初始化 ──
    if _LOG_AVAILABLE:
        _logger = Logger(
            log_dir="logs",
            console_output=False,    # 控制台只显示格式化输出，不显示 JSON 日志
            file_output=True,
        ).start()
        _log_info("analysis", "QYCC v2.2 启动",
                  data={"args": vars(args)})

    _attempt_count = 0   # 失败重试计数（超3次自动升级）

    if not args.file and not args.symbol:
        AnalysisStatus.report(
            AnalysisStatus.NEEDS_CONTEXT,
            reason="缺少股票代码或CSV文件参数",
            recommendation="添加 --symbol 000001 或 --file data.csv"
        )
        sys.exit(1)

    try:
        # ── 自适应多周期模式（v2.1 新增）──
        if args.adaptive:
            if not args.symbol:
                AnalysisStatus.report(
                    AnalysisStatus.NEEDS_CONTEXT,
                    reason="自适应模式需要指定股票代码",
                    recommendation="添加 --symbol 000001"
                )
                sys.exit(1)
            results = run_adaptive_analysis(
                args.symbol, args.market, args.chain,
                args.start, args.end, args.no_plot
            )
            output_report(results, args.output, args.symbol)
            concerns = []
            if results.get('conclusion') == 'NO_RESONANCE':
                concerns.append("多周期共振不足，建议观望")
            if results.get('avg_struct_score', 0) < 50:
                concerns.append(f"平均结构质量偏低（{results.get('avg_struct_score',0):.1f}/100）")
            if concerns:
                AnalysisStatus.report(AnalysisStatus.DONE_WITH_CONCERNS,
                                       symbol=args.symbol, concerns=concerns)
            else:
                AnalysisStatus.report(AnalysisStatus.DONE, symbol=args.symbol)
            return

        # ── 固定三级多周期模式（旧版兼容）──
        if args.multi_period:
            if not args.symbol:
                AnalysisStatus.report(
                    AnalysisStatus.NEEDS_CONTEXT,
                    reason="多周期模式需要指定股票代码",
                    recommendation="添加 --symbol 000001"
                )
                sys.exit(1)
            results = run_multi_period_analysis(
                args.symbol, args.market, args.start, args.end, args.no_plot
            )
            output_report(results, args.output, args.symbol)
            AnalysisStatus.report(AnalysisStatus.DONE, symbol=args.symbol)
            return

        # ── 单周期模式 ──
        if args.file:
            df     = load_csv(args.file)
            symbol = Path(args.file).stem
        else:
            df     = fetch_data_akshare(args.symbol, args.market,
                                         args.period, args.start, args.end)
            symbol = args.symbol

        results  = run_single_period_analysis(df, symbol, args.period, args.no_plot)
        output_report(results, args.output, symbol)

        # ── 状态上报 ──
        concerns = results.get('_concerns', [])
        if concerns:
            AnalysisStatus.report(AnalysisStatus.DONE_WITH_CONCERNS,
                                   symbol=symbol, concerns=concerns)
        else:
            AnalysisStatus.report(AnalysisStatus.DONE, symbol=symbol)

    except KeyboardInterrupt:
        print("\n[中断] 用户手动停止分析")
        AnalysisStatus.report(
            AnalysisStatus.BLOCKED,
            symbol=getattr(args, 'symbol', ''),
            reason="用户中断",
            attempted="分析过程中被 Ctrl+C 中断",
            recommendation="重新运行命令"
        )
    except Exception as e:
        _attempt_count += 1
        _log_error("analysis", f"分析失败（第{_attempt_count}次尝试）", exc=str(e))
        AnalysisStatus.report(
            AnalysisStatus.BLOCKED,
            symbol=getattr(args, 'symbol', ''),
            reason=str(e),
            attempted=f"已尝试 {_attempt_count} 次",
            recommendation="检查 logs/ 目录下的 exception_*.jsonl 获取详细错误"
        )
        if _attempt_count >= 3:
            print("\n  ⚠ 已失败3次，建议检查错误日志后再重试。")
        raise
    finally:
        # 确保日志刷新到磁盘
        if _logger:
            _logger.flush()
            _logger.stop()
            errors = _logger.get_errors()
            if errors:
                print(f"\n  [日志] 本次分析共有 {len(errors)} 条错误，"
                      f"详见 logs/exception_{datetime.now().strftime('%Y%m%d')}.jsonl")


if __name__ == '__main__':
    main()

