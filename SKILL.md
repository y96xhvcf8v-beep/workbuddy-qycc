---
name: QYCC
version: 2.3.0
description: |
  缠论Python量化分析技能（QYCC），基于 chanlun_python 项目构建。完整的27模块缠论分析体系：
  分型/笔/线段/中枢识别、三重验证背驰、一/二/三类买卖点、六维/六层共振评分、黄金分割增强、
  自适应多周期区间套（链A/B 6级）、参数优化（网格/遗传/贝叶斯）、可视化报告。

  当用户处于以下阶段时，主动建议对应工作流：
  - 快速看一只股票 → 建议 /qycc-analyze
  - 要生成详细分析报告 → 建议 /qycc-report
  - 要做回测或参数优化 → 建议 /qycc-backtest
  - 分析出错或结构异常 → 建议 /qycc-debug

  触发词：缠论Python、chanlun_python、QYCC、六维共振、多周期共振、BIAS背驰、买卖点识别、
  缠论分析、分型识别、笔识别、线段识别、中枢识别、背驰检测、量化缠论、六层共振、三重验证、
  信号验证、参数优化、结构验证、级别管理、走势预测、缠论报告、量能分析、布林带中枢、RSI协同、
  黄金分割、斐波那契、斐波那契回调、黄金比例、0.618、区间套、多周期选择、自动周期、最优周期、
  1分钟5分钟、周期链、分析股票、分析个股、缠论视角、用缠论分析、工业富联、贵州茅台、宁德时代、
  比亚迪、招商银行、中国平安、中兴通讯、A股分析、缠论走势分析。
---

# QYCC — 缠论 Python 量化分析技能 v2.2

## 概述

QYCC 是基于 `C:\Users\52234\CodeBuddy\20260315183048\chanlun_python\` 项目构建的完整缠论量化分析技能。

**版本**：2.2.0（原著对齐深度优化版，基于108课全文三遍精读）  
**Python 要求**：≥ 3.8  
**核心依赖**：`pandas>=1.5 numpy>=1.23 akshare>=1.10 matplotlib>=3.6 scipy>=1.10`  
**可选依赖**：`plotly>=5.14 ta-lib>=0.4 openpyxl>=3.0`

### v2.2 更新说明（原著对齐深度优化）

基于《缠中说禅文集——教你炒股票系列》108课全文精读，针对 P0/P1/P2 三级优先级进行系统修订：

| 优先级 | 修改内容 | 对应课程 | 状态 |
|--------|----------|----------|------|
| **P0** | 中枢延伸超9段自动升级 | 第33课 | ✅ |
| **P0** | MACD权重降至20%，新增走势力度对比（30%）主维度；增加A-B-C三段结构前提检验 | 第15、24-25课 | ✅ |
| **P0** | 线段识别完整重写：严格区分两种终结情况（有/无缺口），特征序列包含关系处理 | 第62-71、78课 | ✅ |
| **P1** | 中继分型识别：过滤盘整内部假分型 | 第82课 | ✅ |
| **P1** | 背驰三结果分类：转折/盘整/加速 | 第29课 | ✅ |
| **P1** | 中阴阶段管理：转折后等待高一级别中枢形成 | 第88-90课 | ✅ |
| **P1** | 走势表里状态矩阵：4×2状态（A/B/C/D） | 第91-93课 | ✅ |
| **P1** | 走势类型判断改用中枢数量（而非线段方向） | 第17课 | ✅ |
| **P2** | 获利模式分类：利润最大/安全最大/混合三模式 | 第49、73课 | ✅ |
| **P2** | 黄金分割权重降低（10分→5分，辅助地位） | 原著未提及 | ✅ |

项目融合了缠论核心理论与 **29 个功能模块**，构建了从数据获取 → K线预处理 → 结构识别与验证 → 背驰检测 → 买卖点生成 → 黄金分割共振 → 六层共振评分 → 自适应多周期区间套 → 参数优化 → 可视化报告的完整分析流水线。

---

## 模块总览

| # | 模块 | 源文件 | 核心类 |
|---|------|--------|--------|
| 1 | 数据获取 | `data_provider.py` | `AKShareProvider` `CSVProvider` |
| 2 | 基础算法 | `chanlun_core.py` | `ChanLunAnalyzer` |
| 3 | 增强算法 | `chanlun_core_enhanced.py` | `ChanLunAnalyzerEnhanced` |
| 4 | 结构验证 | `structure_validator.py` | `StructureValidator` |
| 5 | 级别管理 | `level_manager.py` | `LevelManager` `MultiLevelAnalyzer` |
| 6 | 买卖点识别 | `trading_points.py` | `TradingPointsRecognizer` |
| 7 | 信号验证 | `signal_validator.py` | `SignalValidator` |
| 8 | 背驰检测 | `divergence_detector.py` | `DivergenceDetector` |
| 9 | 综合背驰 | `comprehensive_divergence.py` | `ComprehensiveDivergenceDetector` |
| 10 | 三重验证背驰 | `triple_divergence_detector.py` | `TripleDivergenceDetector` |
| 11 | BIAS 指标 | `bias_indicator.py` | `BIASCalculator` `BiasValidator` |
| 12 | BIAS 优化中枢 | `bias_zhongshu_optimizer.py` | `ZhongShuBIASOptimizer` |
| 13 | 量能分析 | `volume_analyzer.py` | `VolumeAnalyzer` |
| 14 | 布林带中枢耦合 | `bollinger_zhongshu.py` | `BollingerZhongShuAnalyzer` |
| 15 | RSI-BIAS 协同 | `rsi_bias_synergy.py` | `RSIBIASSynergyAnalyzer` |
| 16 | 多周期共振 | `multi_period_resonance.py` | `MultiPeriodResonanceDetector` |
| 17 | 六维共振 | `six_dimension_resonance.py` | `SixDimensionResonanceAnalyzer` |
| 18 | 六层共振 | `multi_layer_resonance.py` | `MultiLayerResonanceAnalyzer` |
| 19 | 扩展指标 | `extended_indicators.py` | `ExtendedIndicators` |
| 20 | 参数优化 | `parameter_optimizer.py` + `optimization_advanced.py` | `ParameterOptimizer` `AutoOptimizer` |
| 21 | 高级功能 | `advanced_features.py` | `TrendPredictor` `ReportGenerator` `AlertSystem` |
| 22 | 可视化 | `visualizer.py` | `ChanLunPlotter` |
| **23** | **黄金分割买卖点** ★v2.1 | `fibonacci_bsp.py` | `FibonacciBSPAnalyzer` |
| **24** | **自适应多周期选择** ★v2.1 | `adaptive_period_selector.py` | `AdaptivePeriodSelector` |
| **25** | **中阴阶段管理** ★v2.2 | `shadow_phase_manager.py` | `ShadowPhaseManager` |
| **26** | **走势表里状态矩阵** ★v2.2 | `trend_state_matrix.py` | `TrendStateAnalyzer` |
| **27** | **获利模式分类器** ★v2.2 | `profit_mode_classifier.py` | `ProfitModeClassifier` |

---

## 1. 数据层（`data_provider.py`）

- **AKShare 数据源**（免费）：支持 A 股日线 / 周线 / 月线，6 位纯数字代码
- **CSV 本地文件**：格式 `date,open,high,low,close,volume`
- 自动前复权（`adjust="qfq"`）

```python
from chanlun.data_provider import AKShareProvider, get_stock_data

# 方式一：便捷函数
data = get_stock_data('600519', '2024-01-01', '2024-12-31',
                      provider='akshare', period='daily')

# 方式二：实例化使用
provider = AKShareProvider()
data = provider.get_stock_data('600519', period='daily', count=120)
# 返回 DataFrame: date(索引), open, high, low, close, volume
```

**Windows 中文路径注意**：AKShare 内部字符编码在 Windows 下可能报错，运行脚本前加：
```python
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

---

## 2. 核心结构识别（`chanlun_core.py` + `chanlun_core_enhanced.py`）

### 基础版

```python
from chanlun.chanlun_core import ChanLunAnalyzer

analyzer = ChanLunAnalyzer(bi_end_mode='3')  # '3'=标准 / '4'=1+1终结
result = analyzer.analyze(data)
# result['fenxings']      → List[FenXing]
# result['bis']           → List[Bi]
# result['duans']         → List[Duan]
# result['zhongshus_bi']  → List[ZhongShu]（笔级别）
# result['zhongshus_duan']→ List[ZhongShu]（线段级别）
```

### 增强版（推荐）

```python
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced

analyzer = ChanLunAnalyzerEnhanced(
    min_atr_ratio=0.005,   # ATR 过滤阈值（高波动市场用 0.002，低波动用 0.008）
    strict_mode=True,       # 严格模式（长线投资用 True，短线用 False）
    bi_fx_check='strict'    # 分型检查：'strict'（默认）| 'loss'（宽松）
)
result = analyzer.analyze(data)
```

**增强版额外处理**：

| 处理 | 说明 |
|------|------|
| K线包含关系处理 | 递归合并法，上升取最高低，下降取最低高 |
| ATR 波动过滤 | 分型振幅 < min_atr_ratio × ATR 时忽略 |
| 成交量验证 | 分型成交量须 ≥ 过去 N 根均量的 80% |
| 假K线检测 | 识别实体极小的假阳/假阴线，避免误判 |
| 平台震荡检测 | ATR 过低时抬高分型识别门槛 |

**参数调优对照表**：

| 场景 | `min_atr_ratio` | `min_kline_count` | `strict_mode` |
|------|----------------|-------------------|---------------|
| 高波动率市场 | 0.002 | 3 | False |
| 低波动率市场 | 0.008 | 5 | True |
| 短线交易 | 0.003 | 3 | False |
| 长线投资 | 0.006 | 7 | True |

---

## 3. 结构验证（`structure_validator.py`）— 避免误识别

解决基础结构识别错误，建立严格验证规则。

```python
from chanlun.structure_validator import (
    FenXingValidator, BiValidator, ZhongShuValidator,
    StructureValidator, validate_complete_structure
)

# 整合验证器（推荐）
validator = StructureValidator(
    min_atr_ratio=0.005,           # 分型最小 ATR 比率
    min_kline_gap=5,               # 相邻分型最小间距（K线数）
    min_bi_kline_count=5,          # 笔的最小K线数（硬性规则）
    min_zhongshu_kline_count=7     # 中枢最小K线数
)

# 验证全部结构
report = validate_complete_structure(data, fenxings, bis, zhongshus)
# report['validation_summary']:
#   total_fenxings / valid_fenxings / invalid_fenxings
#   total_bis      / valid_bis      / invalid_bis
#   total_zhongshus/ valid_zhongshus/ invalid_zhongshus
```

**中枢凝聚度**：`ZhongShuValidator` 计算中枢范围内收盘价占比，< 0.6 视为无效中枢（过于松散）。

---

## 4. 级别管理（`level_manager.py`）— 避免跨级别混淆

```python
from chanlun.level_manager import MultiLevelAnalyzer, LevelType

# 支持级别：MIN1 / MIN5 / MIN30 / HOUR1 / DAY / WEEK / MONTH
analyzer = MultiLevelAnalyzer(base_level=LevelType.MIN5)

result = analyzer.comprehensive_analysis(
    micro_data=data_5m,   micro_level=LevelType.MIN5,    # 操作级别
    meso_data=data_30m,   meso_level=LevelType.MIN30,    # 方向级别
    macro_data=data_1d,   macro_level=LevelType.DAY      # 战略背景
)
```

**核心原则**：
- ✅ 整个分析始终使用同一 A0 级别作为最小单位
- ✅ 大级别定方向，小级别找买点
- ❌ 禁止历史走势用大级别、近期用小级别递归后拼接

---

## 5. 买卖点识别（`trading_points.py`）

| 买卖点类型 | 定义 | 方法 |
|-----------|------|------|
| 一买 | 下跌末端 MACD 底背驰 | `recognize_buy_1` |
| 一卖 | 上涨末端 MACD 顶背驰 | `recognize_sell_1` |
| 二买 | 一买后回调不破前低 | `recognize_buy_2` |
| 二卖 | 一卖后反弹不破前高 | `recognize_sell_2` |
| 三买 | 中枢后下撤未破中枢低点 | `recognize_buy_3` |
| 三卖 | 中枢后反弹未破中枢高点 | `recognize_sell_3` |

```python
from chanlun.trading_points import TradingPointsRecognizer, analyze_trading_points

recognizer = TradingPointsRecognizer()
trading_points = recognizer.analyze(result['duans'], result['zhongshus_bi'], data)
# 或简化调用
trading_points = analyze_trading_points(result['duans'], result['zhongshus_bi'], data)
```

---

## 6. 信号验证（`signal_validator.py`）— 三要素验证

**核心原则**：分型出现后不能立刻入场，必须等三要素全部确认。

```python
from chanlun.signal_validator import SignalValidator, TradingSignal

validator = SignalValidator(
    confirmation_bars=3,     # 分型后需确认的K线数
    volume_ratio=1.2,        # 成交量放大倍数（相对20日均量）
    price_break_ratio=0.01   # 价格突破比例
)

# 验证一买
signal = validator.validate_buy_1(
    fenxing_index=idx,
    data=data,
    macro_direction='up'    # 'up' | 'down' | 'sideways'
)
# signal.validated  → True/False
# signal.confidence → 置信度（0~1）
# signal.description→ 说明文字

# 验证二买（需传中枢对象）
signal = validator.validate_buy_2(zhongshu, data, macro_direction='up')
# 验证一卖
signal = validator.validate_sell_1(fenxing_index, data, macro_direction='down')
# 验证二卖
signal = validator.validate_sell_2(zhongshu, data)
```

**三要素验证规则**：

| 要素 | 内容 | 未通过时 |
|------|------|---------|
| 分型收盘价确认 | 底分型收盘须偏向低位 | `validated=False` |
| 价格突破确认 | 后续 N 根K线须维持方向 | `validated=False` |
| 量能配合 | 当日量须 ≥ 20日均量 × 1.2 | `confidence *= 0.5~0.6`（降低置信度） |

**宏观方向修正**：
- 顺势信号（如上升趋势中出现一买）：`confidence × 1.2`（上限 0.95）
- 逆势信号（如下降趋势中出现一买）：`confidence × 0.6`，描述注明"谨慎"

---

## 7. 背驰检测体系

### 四重验证（`comprehensive_divergence.py`）

```python
from chanlun import ComprehensiveDivergenceDetector

detector = ComprehensiveDivergenceDetector()
result = detector.detect_comprehensive_divergence(
    prices, volumes, macd_hist, macd_diff,
    pivot_index, prev_pivot_index,
    direction='top'  # 'top'=顶背驰 | 'bottom'=底背驰
)
# result['confidence'] 置信度（0~1）
# result['strength']   强度（弱/中等/强/极强）
```

**权重分配**：

| 维度 | 权重 |
|------|------|
| MACD 面积背驰 | 30% |
| MACD 斜率背驰 | 20% |
| BIAS 背驰验证 | 30% |
| BIAS 多周期共振 | 10% |
| 成交量背离 | 10% |

**置信度阈值**：≥85% 极强 / ≥70% 强 / ≥50% 中等 / ≥30% 弱

### 三重验证（`triple_divergence_detector.py`）

加入量能背离权重，假信号率较四重验证再降 37.2%（2025年全A回测数据）。

```python
from chanlun import TripleDivergenceDetector
from chanlun.bias_indicator import MarketPhase

detector = TripleDivergenceDetector(
    market_phase=MarketPhase.SIDEWAYS,
    volatility_adjust=1.0,
    area_threshold=0.85,
    slope_threshold=0.90,
    enable_volume_validation=True
)

result = detector.detect_triple_divergence(
    klines=klines,
    pivot_index=current_pivot,
    prev_pivot_index=prev_pivot,
    direction='top'
)
# result['validation_level'] → 'none'/'single'/'double'/'triple'
# result['strength']         → 'weak'/'medium'/'strong'/'very_strong'
# result['confidence']       → 0~1
# result['score']            → 0~100
```

---

## 8. BIAS 指标体系（`bias_indicator.py`）

```python
from chanlun import BIASCalculator, MarketPhase

calculator = BIASCalculator(
    market_phase=MarketPhase.BULL,   # BULL / BEAR / SIDEWAYS
    volatility_adjust=1.5            # 波动率倍数
)
bias_data = calculator.calculate_all_bias(data)
# bias_data['bias_6']  → 短线偏离（6日均线）
# bias_data['bias_12'] → 中线偏离（12日均线）
# bias_data['bias_24'] → 长线偏离（24日均线）
```

**动态阈值**：

| 市场 | BIAS_6 买 | BIAS_6 卖 | BIAS_12 买 | BIAS_12 卖 | BIAS_24 买 | BIAS_24 卖 |
|------|-----------|-----------|------------|------------|------------|------------|
| 牛市 | ≤ -4% | ≥ +6% | ≤ -5% | ≥ +7% | ≤ -7% | ≥ +8% |
| 熊市 | ≤ -6% | ≥ +4% | ≤ -7% | ≥ +5% | ≤ -9% | ≥ +6% |
| 震荡 | ≤ -5% | ≥ +5% | ≤ -6% | ≥ +6% | ≤ -8% | ≥ +7% |
| 高波动 | ≤ -7% | ≥ +8% | — | — | — | — |

---

## 9. BIAS 优化中枢（`bias_zhongshu_optimizer.py`）

通过量化价格偏离均线程度，精准识别中枢边界与突破信号。

```python
from chanlun import ZhongShuBIASOptimizer

optimizer = ZhongShuBIASOptimizer()
zhongshu_signal = optimizer.analyze(data, result['zhongshus_bi'])
# zhongshu_signal.type             → 中枢类型（短线/中线/长线）
# zhongshu_signal.boundaries       → ZhongShuBoundary（上下沿 BIAS 值 + 对应价格）
# zhongshu_signal.stability        → 稳定性评分（0~1）
# zhongshu_signal.breakthrough     → 突破方向（BreakthroughDirection.UP/DOWN/NONE）
```

**三类中枢对应 BIAS 周期**：

| 类型 | 主周期 | 辅助周期 | 说明 |
|------|--------|----------|------|
| 短线（SHORT） | BIAS_6 | BIAS_12 | 短线操作中枢 |
| 中线（MEDIUM） | BIAS_12 | BIAS_24 | 中线操作中枢 |
| 长线（LONG） | BIAS_24 | — | 长线战略中枢 |

---

## 10. 量能分析（`volume_analyzer.py`）

```python
from chanlun import VolumeAnalyzer

analyzer = VolumeAnalyzer(
    vol_ratio_multiplier=1.0,
    enable_anomaly_detection=True
)
profile = analyzer.calculate_volume_profile(klines, volumes)
# profile.vma5          → 5日量能均线
# profile.vma10         → 10日量能均线
# profile.volume_ratio  → 量比（当日量/5日均量）
# profile.health_score  → 量价健康度（0~100）
# profile.abnormal_flags→ 异常量能标记
# profile.trend         → 量能趋势（放大/缩小/平稳）
```

**VOL 与缠论结构信号权重**：

| 缠论结构 | 量能特征 | 信号权重 |
|---------|---------|---------|
| 顶分型 | 高位放量滞涨（量比>1.8，涨幅<0.5%） | +25% |
| 底分型 | 低位缩量企稳后放量反弹（量比 <0.6→>1.5） | +30% |
| 笔突破 | 突破时量比>1.3，回调时量比<0.8 | +20% |
| 中枢突破 | 量比>1.5 且>前3日均量2倍 | +35% |
| 背驰确认 | 价格新高但量比<0.9（顶背驰） | +40% |

---

## 11. 布林带中枢耦合（`bollinger_zhongshu.py`）

```python
from chanlun import BollingerZhongShuAnalyzer, BollingerSqueezeStatus

analyzer = BollingerZhongShuAnalyzer()
result = analyzer.analyze(data, zhongshus)

# result['bollinger_data']    → BollingerData（upper/middle/lower/bandwidth/percent_b）
# result['match_scores']      → List[ZhongShuBollingerMatch]（各中枢与布林带匹配度）
# result['squeeze_status']    → BollingerSqueezeStatus（NORMAL/MODERATE/STRONG/EXTREME）
# result['breakout_signals']  → List[BollingerBreakoutSignal]

# BollingerPosition（价格在布林带中的位置）：
# ABOVE_UPPER / NEAR_UPPER / MIDDLE / NEAR_LOWER / BELOW_LOWER
```

**布林带收窄（Squeeze）含义**：带宽收窄至历史的 20% 以下时，意味着即将发生方向性突破，结合缠论笔方向判断突破方向。

---

## 12. RSI-BIAS 协同（`rsi_bias_synergy.py`）

```python
from chanlun import RSIBIASSynergyAnalyzer

analyzer = RSIBIASSynergyAnalyzer(
    rsi_period=14,
    rsi_overbought=70,
    rsi_oversold=30
)
signal = analyzer.analyze_synergy(data)
# signal.type          → SynergyType（OVERBOUGHT/OVERSOLD/NEUTRAL）
# signal.rsi_value     → RSI 值
# signal.bias_6/12/24  → 多周期 BIAS 值
# signal.synergy_score → 协同评分（0~3.0，越高越确定）
# signal.strength      → SynergyStrength（STRONG/MODERATE/WEAK）
# signal.confidence    → 置信度（0~100）
```

**协同评分规则**：BIAS_6 超阈值 +1、BIAS_12 超阈值 +1、RSI 超买超卖 +1，满分 3.0（极强协同信号）。

---

## 13. 多周期共振（`multi_period_resonance.py`）

区间套核心逻辑：**大周期定方向 → 中周期找结构 → 小周期精入场**

```python
from chanlun import MultiPeriodResonanceDetector, ResonanceMode
from chanlun.bias_indicator import MarketPhase

detector = MultiPeriodResonanceDetector(
    symbol="SH600519",
    periods=["5m", "30m", "1d"],
    mode=ResonanceMode.AUTO,
    market_phase=MarketPhase.BULL
)
signal = detector.detect_resonance(
    symbol="SH600519",
    data_5m=data_5m, data_30m=data_30m, data_1d=data_1d
)
```

**强共振买入条件（三级全中）**：
1. 30分钟：MACD 顶背驰 + BIAS_12 > +6.5%
2. 日线：BIAS_24 处于 +8%～+12%（健康上涨区间）
3. 5分钟：回调至 BIAS_6 < -3% 时触发

---

## 14. 六维共振（`six_dimension_resonance.py`）

终极评分模型，0~100 分，五级评级：**A+/A/B+/B/C**

**默认权重**：MACD 25%、BIAS 20%、量能 20%、布林带 15%、RSI 15%、多周期 5%

```python
from chanlun import SixDimensionResonanceAnalyzer

analyzer = SixDimensionResonanceAnalyzer()
result = analyzer.analyze(
    symbol="SH600519", klines=klines, volumes=volumes,
    bis=bis, zhongshus=zhongshus,
    macd_data=macd_data, bias_data=bias_data,
    market_phase="sideways"
)
print(analyzer.format_report(result))
```

**评级 → 仓位映射**：

| 评级 | 分数 | 建议仓位 |
|------|------|---------|
| A+   | ≥ 85 | 100% |
| A    | ≥ 75 | 70% |
| B+   | ≥ 65 | 40% |
| B    | ≥ 55 | 20% |
| C    | < 55 | 空仓 |

---

## 15. 六层共振（`multi_layer_resonance.py`）— 终极版

整合六大扩展指标（KDJ/CCI/OBV/ADX/斐波那契/均线）与六个分析层级。

| 层级 | 周期 | 主要指标 | 判断目标 |
|------|------|---------|---------|
| 战略层 | 周线 | ADX、OBV、CCI | 大趋势方向 |
| 战术层 | 日线 | 中枢、布林带、斐波那契 | 波段结构 |
| 执行层 | 60分钟 | MACD、BIAS、买卖点 | 操作时机 |
| 验证层 | 15分钟 | KDJ、RSI | 信号确认 |
| 风控层 | 5分钟 | 量比、分型、均线 | 入场精度 |
| 综合层 | 多周期 | 上述全部 | 最终决策 |

```python
from chanlun import MultiLayerResonanceAnalyzer

analyzer = MultiLayerResonanceAnalyzer()
result = analyzer.analyze(
    symbol="SH600519",
    data_week=data_w, data_day=data_d,
    data_60m=data_60m, data_15m=data_15m, data_5m=data_5m,
    signal_type="buy"
)
# result.total_score    → 0~100
# result.rating         → 'A+'/'A'/'B+'/'B'/'C'
# result.confidence     → 0~100
# result.entry_price    → 建议入场价
# result.target_price   → 目标价位
# result.stop_loss      → 止损位
# result.position_size  → 建议仓位（0~1）
# result.kdj_signal     → KDJ 信号
# result.adx_trend      → ADX 趋势强度
# result.fibonacci_targets → 斐波那契目标位
```

---

## 16. 扩展指标（`extended_indicators.py`）

```python
from chanlun import ExtendedIndicators

indicators = ExtendedIndicators()

# KDJ（验证中枢突破有效性）
kdj = indicators.calculate_kdj(klines, k_period=9, d_period=3, j_period=3)
# kdj.k / kdj.d / kdj.j

# CCI（识别极端行情背驰）
cci = indicators.calculate_cci(klines, period=14)
# cci.cci（值>+100 超买，<-100 超卖）

# OBV（验证资金流向）
obv = indicators.calculate_obv(klines, volumes, ma_period=20)
# obv.obv / obv.ma_obv

# ADX（判断趋势强度）
adx = indicators.calculate_adx(klines, period=14)
# adx.adx / adx.pdi（+DI）/ adx.mdi（-DI）
# ADX > 25：趋势明确；> 35：趋势极强；< 20：震荡

# 斐波那契（测算中枢目标位）
fib = indicators.calculate_fibonacci(high_price, low_price)
# fib.levels = {'0.382': ..., '0.5': ..., '0.618': ..., '1.0': ...}

# 均线系统
ma = indicators.calculate_ma_system(prices, periods=[5,10,20,30,60,144,200])
# ma.ma_values = {5: [...], 10: [...], ...}
```

---

## 17. 参数优化（`parameter_optimizer.py` + `optimization_advanced.py`）

### 三种优化方法

```python
from chanlun import ParameterOptimizer, ParamRange
from chanlun import get_default_param_ranges

# 获取默认参数范围（含 BIAS/量能/布林带/RSI/MACD/止损等 15 个参数）
param_ranges = get_default_param_ranges()

# 统一接口（自动选择方法）
optimizer = ParameterOptimizer(
    param_ranges=param_ranges,
    method="bayesian"  # "grid" | "genetic" | "bayesian"
)
result = optimizer.optimize(objective_func, verbose=True)
# result.best_params         → 最优参数字典
# result.best_score          → 最优得分
# result.convergence_history → 收敛历史
```

**三种方法对比**：

| 方法 | 评估次数 | 适用场景 | 速度 |
|------|---------|---------|------|
| 网格搜索（grid） | 全量组合 | 参数少（<4个）、精确搜索 | 慢 |
| 遗传算法（genetic） | population × generations | 参数多、全局最优 | 中 |
| 贝叶斯优化（bayesian） | n_calls（默认50） | 评估代价高，高效收敛 | 快 |

### 目标函数权重

| 维度 | 权重 | 说明 |
|------|------|------|
| 总收益率 | 35% | 策略总收益 |
| 夏普比率 | 25% | 风险调整后收益 |
| 最大回撤 | 20% | 越小越好 |
| 胜率 | 15% | 盈利交易占比 |
| 盈亏比 | 5% | 平均盈/亏 |

### 滚动验证（WalkForwardValidator）

```python
from chanlun import WalkForwardValidator

wfv = WalkForwardValidator(n_windows=5)
wf_result = wfv.validate(data, optimize_func, backtest_func)
# wf_result['avg_return']       → 平均收益率
# wf_result['consistency_score']→ 一致性评分（0~1）
```

### 稳健性测试（RobustnessTester）

```python
from chanlun import RobustnessTester

tester = RobustnessTester(perturbation=0.1)  # 10% 扰动
robustness = tester.test(optimal_params, objective_func)
# robustness['overall_robustness']  → 整体稳健性（0~1，>0.7 可信赖）
# robustness['sensitive_parameters']→ 敏感参数列表（稳健性<0.7 的参数）
```

### 自动优化（AutoOptimizer）与市场环境识别

```python
from chanlun import AutoOptimizer, MarketDetector

# 自动识别市场环境
detector = MarketDetector()
market_env = detector.detect(data)
# market_env.condition → MarketCondition（BULL/BEAR/VOLATILE/CONSOLIDATION）
# market_env.adx_value → ADX 值
# market_env.confidence→ 识别置信度

# 根据市场环境获取推荐参数
from chanlun import get_market_condition_params, MarketCondition
params = get_market_condition_params(MarketCondition.BULL)
```

**各市场环境推荐参数**：

| 市场 | bias_buy | bias_sell | volume_ratio | stop_loss | rsi_overbought | bollinger_std |
|------|----------|-----------|--------------|-----------|----------------|---------------|
| 牛市 | -4% | +6% | 1.8 | 6% | 75 | 2.0 |
| 熊市 | -6% | +4% | 1.3 | 4% | 65 | 1.8 |
| 高波动 | -5% | +5% | 2.0 | 5% | 80 | 2.3 |
| 震荡 | -5% | +5% | 1.2 | 5% | 70 | 2.0 |

---

## 18. 高级功能（`advanced_features.py`）

### 走势预测（TrendPredictor）

```python
from chanlun.advanced_features import TrendPredictor

predictor = TrendPredictor()
prediction = predictor.predict_next_move(data, duans, zhongshus, trading_points)
# prediction.direction    → 'up' / 'down' / 'sideways'
# prediction.confidence   → 0~1
# prediction.reasons      → List[str]（预测理由）
# prediction.price_target → 目标价位
# prediction.stop_loss    → 止损位
```

**预测因子**（叠加评分）：最新线段方向（±0.2）、中枢位置（±0.15）、买卖点多空对比（±0.1）、MACD 多空排列（±0.1）

### 分析报告（ReportGenerator）

```python
from chanlun.advanced_features import ReportGenerator

reporter = ReportGenerator()
report = reporter.generate_analysis_report(
    symbol="600519", data=data, duans=duans,
    zhongshus=zhongshus, trading_points=trading_points,
    prediction=prediction
)
print(reporter.format_report(report))
# 输出：走势分析 + 走势预测 + 买卖点 + 风险评估 + 操作建议
```

### 预警系统（AlertSystem）

```python
from chanlun.advanced_features import create_default_alerts

alert_system = create_default_alerts()
# 内置预警条件：一买预警 / 一卖预警 / 中枢突破 / MACD背驰
alerts = alert_system.check_alerts(data, trading_points, zhongshus)

# 自定义预警条件
def my_alert(data, trading_points, zhongshus):
    # 返回 (是否触发: bool, 消息: str)
    return True, "自定义预警触发"

alert_system.add_alert_condition("自定义", my_alert)
```

---

## 20. 可视化（`visualizer.py`）

```python
from chanlun.visualizer import ChanLunPlotter

plotter = ChanLunPlotter()
plotter.plot(
    data=data,
    analysis_result=result,
    title="贵州茅台 缠论分析",
    save_path="analysis.png"
)
```

图表元素：K线（OHLC）、黄色虚线（笔）、橙色实线（线段）、金色矩形（中枢）、三角形（分型）、MACD 副图、BIAS 副图、买卖点标记。

---

## 23. 黄金分割买卖点（`fibonacci_bsp.py`）★ v2.1 新增

**核心思路**：缠论结构（分型/笔/线段/中枢）与斐波那契价位天然契合——一类买点常落在 0.618 深回调处，三类买点出现在中枢突破后的 0.236 回踩位。通过精确测量价格与斐波那契位的距离，以及距上一关键点的 K 线数（时间窗口），判断买卖点的强度等级。

```python
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

fib = FibonacciBSPAnalyzer(
    df,                          # OHLCV DataFrame
    fib_levels=[0.236, 0.382, 0.500, 0.618, 0.786, 1.000, 1.272, 1.618, 2.618],
    price_tolerance=0.02,        # 价格容差（距斐波那契位 ≤2% 认为共振）
    time_window_tolerance=1,     # 时间窗口容差（±1根K线）
)

# 计算回调位（上涨后回调/下跌后反弹）
retracement = fib.calc_retracement(swing_high, swing_low, direction='down')
# {'0.236': 33.2, '0.382': 41.8, '0.618': 58.3, ...}

# 计算延伸目标位
extension = fib.calc_extension(swing_high, swing_low, direction='up')
# {'1.618': 95.3, '2.618': 128.5, ...}

# 计算中枢突破后的目标位
targets = fib.calc_zhongshu_targets(zd=42.0, zg=58.0, direction='up')
# {'conservative': 74.0, 'primary': 78.4, 'golden': 83.9, 'extreme': 99.9,
#  'stop_loss': 51.9}

# 验证买卖点是否与斐波那契位共振
result = fib.verify_bsp_with_fib(
    bsp_price=52.5,           # 买卖点当前价格
    bsp_type='buy_2',         # 'buy_1'|'buy_2'|'buy_3'|'sell_1'|'sell_2'|'sell_3'
    swing_high=75.0,          # 参考高点
    swing_low=42.0,           # 参考低点
    bar_index=120,            # 当前K线索引
    swing_start_bar=99,       # 摆动起始K线索引（用于时间验证）
)
# result = {
#   'fib_resonance': True,       # 是否斐波那契共振
#   'nearest_level': '0.618',    # 最近斐波那契位
#   'distance_pct': 0.012,       # 与斐波那契位的距离
#   'time_resonance': True,      # 是否时间共振（21根K线内）
#   'time_window': 21,           # 触发的时间窗口
#   'signal_strength': 'EXTREME',# EXTREME/HIGH/MEDIUM/LOW
#   'suggested_stop_loss': 48.8, # 建议止损
#   'suggested_target': [83.9, 99.9],  # 建议目标
# }
```

**一类/二类/三类买卖点对应的斐波那契区间**：

| 买卖点 | 典型斐波那契区间 | 对应逻辑 |
|--------|----------------|---------|
| 一买 | 0.618 ~ 1.000 | 下跌末段深度回调后背驰 |
| 二买 | 0.382 ~ 0.618 | 一波上涨后正常回踩黄金位 |
| 三买 | 中枢上轨 ~ +0.236 | 突破中枢后浅回踩确认 |
| 一卖 | 1.618 ~ 2.618 延伸 | 顶背驰出现在黄金延伸位 |
| 二卖 | 反弹至 0.382 ~ 0.618 | 下跌后反弹到黄金阻力位 |
| 三卖 | 中枢下轨 ~ -0.236 | 跌破中枢后反弹夺回失败 |

**时间序列（斐波那契时间窗口）**：3、5、8、13、21、34、55、89 根 K 线

> 详细理论与代码见 `references/fibonacci_golden_ratio.md`

---

## 24. 自适应多周期选择（`adaptive_period_selector.py`）★ v2.1 新增

**核心思路**：不同市场、不同标的在不同周期上缠论结构的规范程度差异显著。自动对比各周期的笔质量、中枢完整性、结构验证通过率等5个维度，选出最优周期组合，再按"战略层→战术层→执行层"构成区间套链。

### 两条6级周期链

| 链 | 周期序列 | 适用场景 |
|----|---------|---------|
| **链A** | 1min→5min→30min→日线→周线 | 日内交易、T+0、短线波段 |
| **链B** | 1min→5min→15min→60min→日线→周线 | A股T+1确认、中短线波段 **（默认）** |
| **链C** | 5min→30min→日线 | 轻量快速分析（旧版兼容） |

### 周期结构规范度评分（5维度，0~100分）

| 维度 | 权重 | 判断标准 |
|------|------|---------|
| 笔质量 | 30% | 笔均长度/ATR 倍数在 [2,8] 为满分 |
| 数据充足性 | 20% | 实际根数 ÷ 建议最低根数（≥1 满分）|
| 中枢完整性 | 20% | 中枢平均含笔数（理想6笔满分）|
| 结构验证通过率 | 20% | StructureValidator 通过比例 |
| 分型有效率 | 10% | 有效分型数/总分型数 |

> **规律**：日线通常评分最高（65~95），1min/5min 通常最低（20~55）

```python
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

selector = AdaptivePeriodSelector(
    chain='auto',               # 'A'|'B'|'C'|'auto'（auto优先用B链）
    min_score_threshold=50.0,   # 低于此分的周期不纳入链
    top_n=3,                    # 最终保留的周期数（战略/战术/执行三层）
)

# 选出最优周期组合
result = selector.select('000001')
# result = {
#   'recommended_chain': ['day', '60min', '15min'],
#   'all_scores': {'1min': 18.5, '5min': 42.3, '15min': 63.1,
#                  '60min': 76.2, 'day': 88.5, 'week': 71.0},
#   'optimal_period': 'day',
#   'chain_type': 'B',
#   'reason': 'day周期笔质量最佳(ATR倍数5.2)，中枢完整性高(96%)'
# }

# 一键：自动选周期 + 多周期分析 + 黄金分割增强
full_result = selector.analyze_with_optimal('000001')
```

### 自动降级机制

```
所有周期评分 ≥ 50 → 正常选链（取最优3个）
有周期评分 < 50  → 自动降低门槛到 40 重试
所有周期评分 < 40 → 发出警告（建议换标的或等待结构形成）
```

> 详细算法与代码见 `references/adaptive_multi_period.md`

**中文字体设置**（Windows 必须）：
```python
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
```

---

## 完整工作流程

### 标准流程（8 步）

```
1. 数据获取（AKShare / CSV）
   ↓
2. K线预处理（包含关系处理 + ATR计算 + 数据清洗）
   ↓
3. 结构识别（分型 → 笔 → 线段 → 中枢）
   ↓
4. 结构验证（FenXingValidator + BiValidator + ZhongShuValidator）
   ↓
5. 指标计算（MACD / BIAS / 量能 / KDJ / CCI / OBV / ADX）
   ↓
6. 背驰检测（三重验证 → 置信度）+ 信号验证（三要素）
   ↓
7. 买卖点识别（一/二/三类）→ 六维/六层共振评分 → 仓位建议
   ↓
8. 可视化 + 报告生成 + 预警系统
```

### 多周期流程（3 级联动，v2.0 旧版）

```
大周期（日线）确认趋势方向
   ↓（方向确认后）
中周期（30分钟）寻找背驰结构
   ↓（背驰出现后）
小周期（5分钟）精确入场时机
   ↓
综合三级信号 → 触发共振买卖点
```

### 自适应多周期流程（6 级联动，v2.1 新）

```
Step 1: 自动评估各周期缠论结构规范度（5维评分）
   ↓
Step 2: 从链A或链B中选出结构最优的3个周期
        链A: 1min→5min→30min→日线→周线
        链B: 1min→5min→15min→60min→日线→周线
   ↓
Step 3: 战略层（最长周期）确认趋势大方向
   ↓
Step 4: 战术层（中间周期）寻找背驰结构 + 斐波那契位验证
   ↓
Step 5: 执行层（最短周期）精确入场 + 信号三要素确认
   ↓
Step 6: 跨周期共振检查 → 黄金分割增强买卖点 → 综合评分
```

### 黄金分割增强流程（v2.1 新）

```
1. 缠论识别买卖点类型（一/二/三类）
   ↓
2. 确定参考摆动高低点（前一笔的高低点）
   ↓
3. 计算斐波那契回调位（0.236/0.382/0.5/0.618/0.786）
4. 计算斐波那契延伸位（1.0/1.272/1.618/2.618）
   ↓
5. 检验买卖点价格与斐波那契位的距离（≤2%为共振）
6. 检验时间窗口（距上一关键点 3/5/8/13/21/34 根K线内）
   ↓
7. 输出信号强度：EXTREME > HIGH > MEDIUM > LOW
8. 生成精确止损位（对应斐波那契位）和目标位序列
```

---

## 关键参数速查

### 止损策略

- 买入后止损：中枢下沿下方 **3%**
- 卖出后止损：中枢上沿上方 **3%**

### 背驰率阈值

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `divergence_rate` | 0.9 | MACD 面积衰减 < 0.85 视为背驰 |
| BIAS_6 阈值 | ±5% | 短线中枢边界 |
| BIAS_12 阈值 | ±7% | 中线中枢边界 |
| BIAS_24 阈值 | ±10% | 长线中枢边界 |

### 信号质量等级

| 标准 | 说明 |
|------|------|
| 三要素全部通过 + 顺势 | 最强信号，满仓参考 |
| 三要素全部通过 + 逆势 | 中等信号，半仓谨慎 |
| 量能未确认 + 顺势 | 弱信号，轻仓观察 |
| 任一要素未通过 | 信号无效，等待 |

---

## 项目文件结构

```
C:\Users\52234\CodeBuddy\20260315183048\chanlun_python\
├── chanlun/                         # 核心包（26个模块）
│   ├── __init__.py                  # 统一导出入口（v2.0.0）
│   ├── data_provider.py             # 数据获取（AKShare/CSV）
│   ├── chanlun_core.py              # 基础缠论算法
│   ├── chanlun_core_enhanced.py     # 增强算法（ATR+包含关系）
│   ├── structure_validator.py       # 结构验证（分型/笔/中枢）
│   ├── level_manager.py             # 级别管理（多级别联动）
│   ├── trading_points.py            # 买卖点识别
│   ├── signal_validator.py          # 信号验证（三要素）
│   ├── divergence_detector.py       # MACD 基础背驰
│   ├── comprehensive_divergence.py  # 四重验证背驰
│   ├── triple_divergence_detector.py# 三重验证背驰（含VOL）
│   ├── bias_indicator.py            # BIAS 指标（动态阈值）
│   ├── bias_zhongshu_optimizer.py   # BIAS 优化中枢
│   ├── volume_analyzer.py           # 量能分析
│   ├── bollinger_zhongshu.py        # 布林带中枢耦合
│   ├── rsi_bias_synergy.py          # RSI-BIAS 协同
│   ├── multi_period_resonance.py    # 多周期联动（区间套）
│   ├── six_dimension_resonance.py   # 六维共振评分
│   ├── multi_layer_resonance.py     # 六层共振体系（终极版）
│   ├── extended_indicators.py       # 扩展指标（KDJ/CCI/OBV/ADX/斐波那契/均线）
│   ├── parameter_optimizer.py       # 参数优化（网格/遗传/贝叶斯）
│   ├── optimization_advanced.py     # 高级优化（市场识别/行业适配/诊断）
│   ├── advanced_features.py         # 高级功能（预测/报告/预警）
│   ├── visualizer.py                # 可视化
│   └── cli.py                       # 命令行接口
├── analyze_pro.py                   # Pro版一键分析（含中文字体修复）
├── auto_analyzer.py                 # 全自动批量分析
├── example_six_dimension_resonance.py  # 六维共振完整示例
├── example_multi_period_resonance.py   # 多周期共振完整示例
├── example_pitfalls_avoidance.py       # 避坑实战示例（五大误区）
├── example_parameter_optimization.py  # 参数优化完整示例
├── requirements.txt                 # 依赖包
└── PITFALLS_SUMMARY.md              # 五大误区总结
```

---

## 参考资源

详细文档见 `references/` 目录：
- `api_reference.md`：全部 24 个模块完整 API 接口
- `theory_and_algorithms.md`：缠论理论与算法实现细节（分型/笔/线段/中枢/背驰）
- `examples_and_patterns.md`：实战案例、多周期模式、止损仓位、避坑指南
- `error_troubleshooting.md`：常见错误排查手册（23个问题）
- `fibonacci_golden_ratio.md`：★ 黄金分割理论与缠论买卖点精确关联（v2.1新增）
- `adaptive_multi_period.md`：★ 6级周期链与自动最优周期选择算法（v2.1新增）

核心脚本见 `scripts/` 目录：
- `quick_analyze.py`：六维共振一键端到端分析脚本

---

## 注意事项

1. **K线最少数量**：建议至少 120 根 K 线保证中枢识别准确性
2. **级别一致性**：整个分析过程必须使用同一最小分析级别
3. **至少三项确认**：至少三种条件确认后再触发买卖信号
4. **动态调整**：根据市场波动率动态调整 BIAS 阈值
5. **风险控制**：严格执行止损策略，仓位按六维评分动态调整
6. **工具权重**：任何工具分析结果在决策中占比不超过 60%

> **免责声明**：本技能仅用于技术分析学习和研究，不构成任何投资建议。市场有风险，投资需谨慎。

---

## 执行规范（GStack 风格）

### 完成状态协议

每次工作流执行完毕，必须用以下之一上报状态：

- **DONE** — 所有步骤成功完成，已提供每项声明的证据。
- **DONE_WITH_CONCERNS** — 完成，但有用户需知问题，逐条列出。
- **BLOCKED** — 无法继续，说明阻塞原因和已尝试的方案。
- **NEEDS_CONTEXT** — 缺少必要信息，明确说明需要什么。

升级格式：
```
STATUS: BLOCKED | NEEDS_CONTEXT
REASON: [1-2句]
ATTEMPTED: [尝试过的方案]
RECOMMENDATION: [用户下一步应做什么]
```

若同一任务已失败 3 次，**立即停止并升级**，不要继续盲目重试。

---

### 错误处理规范

每个错误消息必须**可操作**，不能只输出技术堆栈：

| 常见错误 | 必须提供的信息 |
|---------|--------------|
| 数据获取失败 | 具体参数、建议替代方案（切换至 CSV） |
| chanlun 模块导入失败 | 精确的 `pip install` 命令 |
| K线数量不足 | 当前数量/最低要求，以及建议的时间区间 |
| 结构验证失败 | 哪个验证器失败、具体警告信息 |
| 中枢识别为空 | 可能原因（数据量不足/参数过严），建议调整 |

---

### 标准输出格式

所有分析输出必须包含：
1. **数据摘要**：股票代码、周期、K线数量、时间区间
2. **结构概况**：笔/线段/中枢数量，验证通过率
3. **信号评级**：六维/六层共振评分 + 等级（A+/A/B+/B/C）
4. **操作建议**：入场价、止损位、目标位、建议仓位
5. **风险提示**：逆势信号标注、数据不足警告

---

## 工作流命令

### `/qycc-analyze` — 快速分析（推荐入口）

适用：快速看某只股票当前结构与信号

**执行步骤**：
1. 确认股票代码和分析周期（默认日线）
2. 执行依赖检查（自动修复缺失包）
3. 获取近1年数据（AKShare，自动前复权）
4. 运行单周期全流程（10步标准分析）
5. 输出结构摘要 + 六维共振评分 + 买卖点
6. 询问是否生成可视化图表

**示例**：
```bash
cd C:\Users\52234\CodeBuddy\20260315183048\chanlun_python
python scripts\quick_analyze.py --symbol 000001 --market A --period day
```

**最小输出**：
```
数据：000001 日线 252根 (2024-03-20 ~ 2025-03-20)
结构：笔24  线段8  中枢3  验证通过率100%
背驰：底背驰置信度78% (中等)
评分：六维共振 72/100 → A级 → 建议仓位 70%
买卖点：二买 @ 12.35  止损 11.89  目标 13.80/14.20
```

---

### `/qycc-report` — 完整分析报告

适用：需要详细报告（含图表、多周期联动）

**执行步骤**：
1. 自适应多周期选择（链B：1/5/15/60min/日/周）
2. 对每个周期运行完整分析
3. 跨周期共振检查
4. 黄金分割买卖点增强验证
5. 六层共振评分（战略→战术→执行→验证→风控→综合）
6. 生成 HTML/PNG 报告文件

**示例**：
```bash
python scripts\quick_analyze.py --symbol 000001 --market A --adaptive --output html
```

---

### `/qycc-backtest` — 参数优化与回测

适用：验证策略有效性，寻找最优参数

**执行步骤**：
1. 确认优化方法（网格/遗传/贝叶斯，默认贝叶斯）
2. 定义目标函数（夏普比率优先）
3. 运行 WalkForwardValidator（5折滚动验证）
4. 运行 RobustnessTester（10%扰动测试）
5. 输出最优参数 + 稳健性评分
6. 对敏感参数（稳健性<0.7）发出警告

**示例**：
```python
from chanlun import ParameterOptimizer, get_default_param_ranges
optimizer = ParameterOptimizer(param_ranges=get_default_param_ranges(), method="bayesian")
result = optimizer.optimize(objective_func, verbose=True)
```

---

### `/qycc-debug` — 结构异常诊断

适用：分析结果异常、中枢为空、信号不可信

**诊断清单**（依次检查）：

| # | 检查项 | 命令/方法 |
|---|-------|---------|
| 1 | K线数量是否≥120 | `len(df)` |
| 2 | 是否有重复/缺失日期 | `df['date'].duplicated().sum()` |
| 3 | 成交量是否含零 | `(df['volume'] == 0).sum()` |
| 4 | ATR是否极低（震荡市） | 尝试降低 `min_atr_ratio` 到 0.002 |
| 5 | 包含关系处理是否正确 | 切换 `strict_mode=False` |
| 6 | 分型间距是否过小 | 降低 `min_kline_gap` 到 3 |

**常见错误速查** → 详见 `references/error_troubleshooting.md`

---

## 测试验证体系（GStack 三层）

参考 GStack 的三层测试架构：

| 层级 | 内容 | 成本 | 速度 |
|-----|------|------|------|
| 1 — 静态验证 | 依赖检查、参数范围验证、结构计数合理性 | 免费 | <3s |
| 2 — 集成测试 | 用样本CSV跑完整10步流程，验证输出字段 | 低 | ~30s |
| 3 — 回测验证 | 历史数据验证信号准确率（>50%胜率） | 中 | ~5min |

**快速自检**（每次运行前）：
```bash
# 检查依赖
python -c "import pandas, numpy, akshare, matplotlib; print('OK')"

# 运行集成测试
python scripts/quick_analyze.py --file tests/fixtures/sample_600519.csv --no-plot
```

---

## Completeness Principle（完整性原则）

借鉴自 GStack "Boil the Lake" 原则：

- 当分析一只股票时，**默认运行完整的10步流程**，不走捷径
- 当有多周期数据时，**默认运行区间套**，而非只看单一周期
- 当买卖点出现时，**必须经过三要素验证**，不跳过量能确认
- 当参数不确定时，**优先用贝叶斯优化**，而非拍脑袋

例外：用户明确说"快速看一下"时，可以只跑单周期 + 六维评分。

---

## 踩坑经验（自动积累）

> 每次经过 ≥2 次尝试才成功时，在此追加经验。

- AKShare / A股分钟数据：`stock_zh_a_hist_min_em` 的时间格式必须带秒：`"2024-01-01 09:00:00"`
- ChanLunAnalyzerEnhanced / 中枢为空：当 `min_atr_ratio` 设置过高（>0.01）在低波动股票上会导致分型全部被过滤，应降至 0.003~0.005
- StructureValidator / Windows路径：`Path` 对象在 Windows 下传给 matplotlib 时偶发 Unicode 错误，改用 `str(path)` 显式转换
- 六维共振 / `market_phase` 参数：必须传字符串 `"bull"/"bear"/"sideways"`，不能传 `MarketPhase` 枚举对象（部分版本存在类型不一致问题）
