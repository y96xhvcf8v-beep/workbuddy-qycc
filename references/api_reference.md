# QYCC 完整 API 参考手册

> 源码位置：`C:\Users\52234\CodeBuddy\20260315183048\chanlun_python\chanlun\`  
> 版本：v2.0.0  
> 统一导入入口：`from chanlun import <ClassName>`

---

## 一、数据获取（`data_provider.py`）

### `get_stock_data()` — 便捷函数

```python
from chanlun.data_provider import get_stock_data

data = get_stock_data(
    symbol='600519',          # 6位股票代码（不带市场前缀）
    start_date='2024-01-01',  # 开始日期 YYYY-MM-DD
    end_date='2024-12-31',    # 结束日期 YYYY-MM-DD
    provider='akshare',       # 'akshare' | 'csv'
    period='daily'            # 'daily' | 'weekly' | 'monthly'
)
# 返回 DataFrame，以 date 为索引
# 列：open, high, low, close, volume
```

### `AKShareProvider`

```python
from chanlun.data_provider import AKShareProvider

provider = AKShareProvider()
data = provider.get_stock_data(
    symbol='600519',   # 6位纯数字代码，自动添加 sh/sz 前缀
    period='daily',    # 'daily' | 'weekly' | 'monthly'
    count=120          # 最近 N 根 K 线（与 start_date 二选一）
)
```

### `CSVProvider`

```python
from chanlun.data_provider import CSVProvider

provider = CSVProvider()
data = provider.load(filepath='my_data.csv')
# CSV 格式要求：date,open,high,low,close,volume
# date 格式：YYYY-MM-DD
```

---

## 二、基础结构识别（`chanlun_core.py`）

### `ChanLunAnalyzer`

```python
from chanlun.chanlun_core import ChanLunAnalyzer

analyzer = ChanLunAnalyzer(
    bi_end_mode='3'   # '3'=标准终结 | '4'=1+1终结
)
result = analyzer.analyze(data)
```

**result 字典内容**：

| 键 | 类型 | 说明 |
|----|------|------|
| `fenxings` | `List[FenXing]` | 所有分型（顶/底） |
| `bis` | `List[Bi]` | 所有笔 |
| `duans` | `List[Duan]` | 所有线段 |
| `zhongshus_bi` | `List[ZhongShu]` | 笔级别中枢 |
| `zhongshus_duan` | `List[ZhongShu]` | 线段级别中枢 |

### `FenXing` 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | int | K线索引 |
| `type` | `FenXingType` | TOP（顶）/ BOTTOM（底） |
| `price` | float | 分型价格 |
| `volume` | float | 分型成交量 |
| `atr_ratio` | float | ATR 比率 |

### `Bi` 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| `start_index` | int | 起始K线索引 |
| `end_index` | int | 终止K线索引 |
| `type` | `BiType` | UP / DOWN |
| `high` | float | 笔高点 |
| `low` | float | 笔低点 |
| `macd_area` | float | MACD 面积（增强版） |
| `macd_slope` | float | MACD 斜率（增强版） |

### `ZhongShu` 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| `start_index` | int | 起始K线索引 |
| `end_index` | int | 终止K线索引 |
| `high` | float | 中枢上沿（ZG） |
| `low` | float | 中枢下沿（ZD） |
| `level` | int | 中枢级别（1=笔，2=线段） |

---

## 三、增强算法（`chanlun_core_enhanced.py`）

### `ChanLunAnalyzerEnhanced`

```python
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced

analyzer = ChanLunAnalyzerEnhanced(
    min_atr_ratio=0.005,     # 分型最小 ATR 比率过滤
    strict_mode=True,         # True=严格模式，False=宽松模式
    bi_fx_check='strict',     # 'strict' | 'loss'
    volume_validate=False     # 是否开启成交量验证
)
result = analyzer.analyze(data)
# 同 ChanLunAnalyzer.analyze() 返回结构
```

**与基础版差异**：

| 功能 | 基础版 | 增强版 |
|------|--------|--------|
| K线包含关系处理 | ❌ | ✅ 递归合并法 |
| ATR 过滤 | ❌ | ✅ |
| 成交量验证 | ❌ | ✅（可选） |
| 假K线检测 | ❌ | ✅ |
| 平台震荡检测 | ❌ | ✅ |
| MACD 面积/斜率 | ❌ | ✅ |

---

## 四、结构验证（`structure_validator.py`）

### `StructureValidator`（整合验证器）

```python
from chanlun.structure_validator import StructureValidator

validator = StructureValidator(
    min_atr_ratio=0.005,
    min_kline_gap=5,
    min_bi_kline_count=5,
    min_zhongshu_kline_count=7
)

# 验证分型列表
valid_fenxings, fenxing_results = validator.validate_fenxings(fenxings, data)

# 验证笔列表
valid_bis, bi_results = validator.validate_bis(bis, fenxings, data)

# 验证中枢列表
valid_zhongshus, zhongshu_results = validator.validate_zhongshus(zhongshus, data)
```

### `validate_complete_structure()` — 一键验证

```python
from chanlun.structure_validator import validate_complete_structure

report = validate_complete_structure(data, fenxings, bis, zhongshus)
# report['valid_fenxings']     → 有效分型列表
# report['valid_bis']          → 有效笔列表
# report['valid_zhongshus']    → 有效中枢列表
# report['validation_summary'] → 统计摘要：
#   {total_fenxings, valid_fenxings, invalid_fenxings,
#    total_bis, valid_bis, invalid_bis,
#    total_zhongshus, valid_zhongshus, invalid_zhongshus}
```

### `ValidationResult` 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| `is_valid` | bool | 是否有效 |
| `error_message` | str | 无效原因 |
| `confidence` | float | 置信度（0~1） |

### `FenXingValidator` 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `min_atr_ratio` | 0.005 | 最小 ATR 比率 |
| `min_kline_gap` | 5 | 相邻分型最小间距 |
| `volume_required` | False | 是否强制成交量验证 |

### `ZhongShuValidator` 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `min_overlap_price` | 0.01 | 最小重叠价格比例 |
| `min_kline_count` | 7 | 最小K线数量 |
| `min_cohesion` | 0.6 | 最小凝聚度（收盘价在中枢范围内的占比） |

---

## 五、级别管理（`level_manager.py`）

### `LevelType` 枚举

```python
from chanlun.level_manager import LevelType

# MIN1 / MIN5 / MIN30 / HOUR1 / DAY / WEEK / MONTH
```

### `MultiLevelAnalyzer`

```python
from chanlun.level_manager import MultiLevelAnalyzer, LevelType

analyzer = MultiLevelAnalyzer(base_level=LevelType.MIN5)

result = analyzer.comprehensive_analysis(
    micro_data=data_5m,   micro_level=LevelType.MIN5,
    meso_data=data_30m,   meso_level=LevelType.MIN30,
    macro_data=data_1d,   macro_level=LevelType.DAY
)
# result['micro'] → 操作级别分析结果
# result['meso']  → 方向级别分析结果
# result['macro'] → 战略级别分析结果
# result['direction'] → 综合方向判断
```

---

## 六、买卖点识别（`trading_points.py`）

### `TradingPointsRecognizer`

```python
from chanlun.trading_points import TradingPointsRecognizer

recognizer = TradingPointsRecognizer()
trading_points = recognizer.analyze(duans, zhongshus_bi, data)
# trading_points['buy_1']  → List[TradingPoint]
# trading_points['buy_2']  → List[TradingPoint]
# trading_points['buy_3']  → List[TradingPoint]
# trading_points['sell_1'] → List[TradingPoint]
# trading_points['sell_2'] → List[TradingPoint]
# trading_points['sell_3'] → List[TradingPoint]
```

### `analyze_trading_points()` — 便捷函数

```python
from chanlun.trading_points import analyze_trading_points

trading_points = analyze_trading_points(duans, zhongshus_bi, data)
```

### `TradingPoint` 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `TradingPointType` | BUY_1 / BUY_2 / BUY_3 / SELL_1 / SELL_2 / SELL_3 |
| `index` | int | K线索引 |
| `date` | pd.Timestamp | 日期 |
| `price` | float | 价格 |
| `description` | str | 说明文字 |

---

## 七、信号验证（`signal_validator.py`）

### `SignalValidator`

```python
from chanlun.signal_validator import SignalValidator, TradingSignal, SignalType

validator = SignalValidator(
    confirmation_bars=3,     # 分型后确认K线数
    volume_ratio=1.2,        # 成交量放大倍数
    price_break_ratio=0.01   # 价格突破比例
)

# 验证一买（底分型确认）
signal = validator.validate_buy_1(
    fenxing_index=idx, data=data,
    macro_direction='up'   # 'up' | 'down' | 'sideways'
)

# 验证一卖（顶分型确认）
signal = validator.validate_sell_1(fenxing_index, data, macro_direction='down')

# 验证二买（中枢支撑确认）
signal = validator.validate_buy_2(zhongshu, data, macro_direction='up')

# 验证二卖（中枢压力确认）
signal = validator.validate_sell_2(zhongshu, data, macro_direction='down')
```

### `TradingSignal` 数据类

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | `SignalType` | BUY_1/2/3 / SELL_1/2/3 |
| `index` | int | K线索引 |
| `date` | pd.Timestamp | 日期 |
| `price` | float | 信号价格 |
| `confidence` | float | 置信度（0~1） |
| `validated` | bool | 是否通过三要素验证 |
| `description` | str | 说明（含"逆势"/"顺势"/"无效"等标注） |

---

## 八、背驰检测（`divergence_detector.py`）

### `DivergenceDetector`

```python
from chanlun.divergence_detector import DivergenceDetector, DivergenceType

detector = DivergenceDetector(
    area_threshold=0.85,   # MACD 面积衰减阈值（<0.85 为背驰）
    slope_threshold=0.90,  # MACD 斜率衰减阈值
    min_bars=5             # 背驰区间最小K线数
)

divergence_type, desc = detector.detect_comprehensive_divergence(
    price_high1, price_high2,
    macd_area1, macd_area2,
    macd_slope1, macd_slope2,
    is_top=True            # True=顶背驰，False=底背驰
)
# DivergenceType: AREA_ONLY / SLOPE_ONLY / BOTH / NONE
```

---

## 九、综合背驰（`comprehensive_divergence.py`）

### `ComprehensiveDivergenceDetector`

```python
from chanlun import ComprehensiveDivergenceDetector

detector = ComprehensiveDivergenceDetector()
result = detector.detect_comprehensive_divergence(
    prices=prices,            # 价格序列
    volumes=volumes,          # 成交量序列
    macd_hist=macd_hist,      # MACD 柱状图
    macd_diff=macd_diff,      # MACD DIF 线
    pivot_index=current_idx,  # 当前转折点索引
    prev_pivot_index=prev_idx,# 前一转折点索引
    direction='top'           # 'top'=顶背驰 | 'bottom'=底背驰
)
# result['confidence'] → 置信度（0~1）
# result['strength']   → 'weak' | 'medium' | 'strong' | 'very_strong'
# result['details']    → 各维度得分详情
```

**权重**：MACD 面积 30% + MACD 斜率 20% + BIAS 背驰 30% + BIAS 多周期 10% + 成交量 10%

---

## 十、三重验证背驰（`triple_divergence_detector.py`）

### `TripleDivergenceDetector`

```python
from chanlun import TripleDivergenceDetector, TripleValidationLevel
from chanlun.bias_indicator import MarketPhase

detector = TripleDivergenceDetector(
    market_phase=MarketPhase.SIDEWAYS,
    volatility_adjust=1.0,
    area_threshold=0.85,
    slope_threshold=0.90,
    vol_ratio_multiplier=1.0,
    enable_volume_validation=True
)

result = detector.detect_triple_divergence(
    klines=klines,
    pivot_index=current_pivot,
    prev_pivot_index=prev_pivot,
    direction='top'   # 'top' | 'bottom'
)
```

**result 字典**：

| 键 | 类型 | 说明 |
|----|------|------|
| `validation_level` | `TripleValidationLevel` | NONE / SINGLE / DOUBLE / TRIPLE |
| `strength` | str | 'weak' / 'medium' / 'strong' / 'very_strong' |
| `confidence` | float | 综合置信度（0~1） |
| `score` | float | 综合得分（0~100） |
| `validations` | dict | 各项验证结果详情 |

---

## 十一、BIAS 指标（`bias_indicator.py`）

### `BIASCalculator`

```python
from chanlun import BIASCalculator, MarketPhase

calculator = BIASCalculator(
    market_phase=MarketPhase.BULL,   # BULL / BEAR / SIDEWAYS
    volatility_adjust=1.5             # 波动率调整系数
)
bias_data = calculator.calculate_all_bias(data)
# bias_data['bias_6']  → pd.Series（6日 BIAS）
# bias_data['bias_12'] → pd.Series（12日 BIAS）
# bias_data['bias_24'] → pd.Series（24日 BIAS）
# bias_data['thresholds'] → {'buy_6', 'sell_6', 'buy_12', ...} 当前阈值
```

### `BiasValidator`

```python
from chanlun import BiasValidator

bv = BiasValidator(market_phase=MarketPhase.BULL)
is_buy = bv.is_buy_signal(bias_6=-5.0, bias_12=-6.5)
is_sell = bv.is_sell_signal(bias_6=6.5, bias_12=8.0)
```

---

## 十二、BIAS 优化中枢（`bias_zhongshu_optimizer.py`）

### `ZhongShuBIASOptimizer`

```python
from chanlun import ZhongShuBIASOptimizer, ZhongShuType, BreakthroughDirection

optimizer = ZhongShuBIASOptimizer()
signal = optimizer.analyze(data, zhongshus)
# signal.type           → ZhongShuType（SHORT/MEDIUM/LONG）
# signal.boundaries     → ZhongShuBoundary
#   .upper_bias / .lower_bias （上下沿 BIAS 值）
#   .upper_price / .lower_price（对应价格）
#   .ma_period / .confirm_count
# signal.stability      → 稳定性（0~1）
# signal.breakthrough   → BreakthroughDirection（UP/DOWN/NONE）
```

### `ZhongShuBoundary` 字段

| 字段 | 说明 |
|------|------|
| `upper_bias` | 上沿 BIAS 值 |
| `lower_bias` | 下沿 BIAS 值 |
| `upper_price` | 上沿对应价格 |
| `lower_price` | 下沿对应价格 |
| `ma_period` | 均线周期 |
| `confirm_count` | 确认次数（在此位置反弹的次数，越多越可信） |

---

## 十三、量能分析（`volume_analyzer.py`）

### `VolumeAnalyzer`

```python
from chanlun import VolumeAnalyzer, VolumeHealthLevel

analyzer = VolumeAnalyzer(
    vol_ratio_multiplier=1.0,       # 量比倍数调整系数
    enable_anomaly_detection=True    # 是否启用异常检测
)
profile = analyzer.calculate_volume_profile(klines, volumes)
```

### `VolumeProfile` 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `vma5` | List[float] | 5日量能均线 |
| `vma10` | List[float] | 10日量能均线 |
| `volume_ratio` | List[float] | 量比（当日量/5日均量） |
| `health_score` | float | 量价健康度（0~100） |
| `abnormal_flags` | List[bool] | 异常量能标记 |
| `trend` | str | '放大' / '缩小' / '平稳' |

### `VolumeHealthLevel` 枚举

```python
VolumeHealthLevel.EXCELLENT  # 健康评分 > 80
VolumeHealthLevel.GOOD       # 60~80
VolumeHealthLevel.MODERATE   # 40~60
VolumeHealthLevel.POOR       # < 40
```

---

## 十四、布林带中枢耦合（`bollinger_zhongshu.py`）

### `BollingerZhongShuAnalyzer`

```python
from chanlun import BollingerZhongShuAnalyzer, BollingerSqueezeStatus, BollingerPosition

analyzer = BollingerZhongShuAnalyzer(std_multiplier=2.0, ma_period=20)
result = analyzer.analyze(data, zhongshus)
# result['bollinger_data']   → BollingerData（upper/middle/lower/bandwidth/percent_b）
# result['match_scores']     → List[ZhongShuBollingerMatch]
# result['squeeze_status']   → BollingerSqueezeStatus
# result['breakout_signals'] → List[BollingerBreakoutSignal]
# result['position']         → BollingerPosition（当前价格所在位置）
```

### `BollingerData` 字段

| 字段 | 说明 |
|------|------|
| `upper` | 上轨（中轨 + N×std） |
| `middle` | 中轨（MA20） |
| `lower` | 下轨（中轨 - N×std） |
| `bandwidth` | 带宽（(upper-lower)/middle） |
| `percent_b` | %B 指标（(price-lower)/(upper-lower)） |

### `BollingerSqueezeStatus` 枚举

| 值 | 说明 |
|----|------|
| `NORMAL` | 正常 |
| `MODERATE_SQUEEZE` | 中等收窄 |
| `STRONG_SQUEEZE` | 强收窄（带宽 < 历史30%） |
| `EXTREME_SQUEEZE` | 极端收窄（带宽 < 历史20%，即将爆发） |

---

## 十五、RSI-BIAS 协同（`rsi_bias_synergy.py`）

### `RSIBIASSynergyAnalyzer`

```python
from chanlun import RSIBIASSynergyAnalyzer, SynergyType, SynergyStrength

analyzer = RSIBIASSynergyAnalyzer(
    rsi_period=14,
    rsi_overbought=70,
    rsi_oversold=30
)
signal = analyzer.analyze_synergy(data)
```

### `SynergySignal` 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | int | K线索引 |
| `type` | `SynergyType` | OVERBOUGHT / OVERSOLD / NEUTRAL |
| `rsi_value` | float | 当前 RSI 值 |
| `bias_6/12/24` | float | 多周期 BIAS 值 |
| `synergy_score` | float | 协同评分（0~3.0） |
| `strength` | `SynergyStrength` | STRONG / MODERATE / WEAK |
| `confidence` | float | 置信度（0~100） |

---

## 十六、多周期共振（`multi_period_resonance.py`）

### `MultiPeriodResonanceDetector`

```python
from chanlun import MultiPeriodResonanceDetector, ResonanceMode

detector = MultiPeriodResonanceDetector(
    symbol="SH600519",
    periods=["5m", "30m", "1d"],
    mode=ResonanceMode.AUTO,        # AUTO / STRICT / LOOSE
    market_phase=MarketPhase.BULL
)
signal = detector.detect_resonance(
    symbol="SH600519",
    data_5m=data_5m,
    data_30m=data_30m,
    data_1d=data_1d
)
```

### `ResonanceSignal` 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `signal_type` | `SignalType` | BUY / SELL / NONE |
| `resonance_level` | int | 共振级别（1=单级，2=双级，3=三级全中） |
| `confidence` | float | 置信度（0~1） |
| `period_analyses` | List[PeriodAnalysis] | 各周期独立分析结果 |
| `entry_suggestion` | str | 入场建议文字 |

---

## 十七、六维共振（`six_dimension_resonance.py`）

### `SixDimensionResonanceAnalyzer`

```python
from chanlun import SixDimensionResonanceAnalyzer, SignalRating

analyzer = SixDimensionResonanceAnalyzer(
    weights={
        'macd': 0.25, 'bias': 0.20, 'volume': 0.20,
        'bollinger': 0.15, 'rsi': 0.15, 'multi_period': 0.05
    }
)
result = analyzer.analyze(
    symbol="SH600519",
    klines=klines, volumes=volumes,
    bis=bis, zhongshus=zhongshus,
    macd_data=macd_data, bias_data=bias_data,
    market_phase="sideways"
)
print(analyzer.format_report(result))
```

### `SixDimensionResult` 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `total_score` | float | 综合评分（0~100） |
| `rating` | `SignalRating` | A+ / A / B+ / B / C |
| `position_advice` | float | 建议仓位（0~1） |
| `dimension_scores` | List[DimensionScore] | 各维度得分详情 |
| `signal_strength` | `SignalStrength` | VERY_STRONG / STRONG / MODERATE / WEAK |

---

## 十八、六层共振（`multi_layer_resonance.py`）

### `MultiLayerResonanceAnalyzer`

```python
from chanlun import MultiLayerResonanceAnalyzer, ResonanceLayer

analyzer = MultiLayerResonanceAnalyzer()
result = analyzer.analyze(
    symbol="SH600519",
    data_week=data_w, data_day=data_d,
    data_60m=data_60m, data_15m=data_15m, data_5m=data_5m,
    signal_type="buy"  # "buy" | "sell"
)
```

### `MultiLayerResonanceResult` 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `total_score` | float | 总分（0~100） |
| `rating` | str | A+ / A / B+ / B / C |
| `resonance_strength` | str | 极强 / 强 / 中等 / 弱 |
| `confidence` | float | 0~100 |
| `entry_price` | float | 建议入场价 |
| `target_price` | float | 目标价位 |
| `stop_loss` | float | 止损价位 |
| `position_size` | float | 建议仓位（0~1） |
| `layer_analyses` | List[LayerAnalysis] | 各层分析结果 |
| `kdj_signal` | dict | KDJ 信号 |
| `cci_signal` | dict | CCI 信号 |
| `obv_divergence` | dict | OBV 背离信号 |
| `adx_trend` | str | ADX 趋势强度 |
| `fibonacci_targets` | dict | 斐波那契目标位 |
| `ma_support` | dict | 均线支撑阻力 |
| `warning_message` | str | 风险警告（若有） |

### `LayerAnalysis` 字段

| 字段 | 说明 |
|------|------|
| `layer` | `ResonanceLayer`（STRATEGY/TACTICAL/EXECUTION/VALIDATION/RISK_CONTROL/INTEGRATED） |
| `layer_name` | 层级名称 |
| `score` | 层级得分 |
| `max_score` | 最大可得分 |
| `percentage` | 百分比（`score/max_score×100`） |
| `confirmed` | 该层信号是否确认 |
| `signals` | 层内信号列表 |

---

## 十九、扩展指标（`extended_indicators.py`）

### `ExtendedIndicators`

```python
from chanlun import ExtendedIndicators

indicators = ExtendedIndicators()
```

#### `calculate_kdj()`

```python
kdj = indicators.calculate_kdj(klines, k_period=9, d_period=3, j_period=3)
# KDJData.k / .d / .j → List[float]
# 超买：K>80 且 D>80；超卖：K<20 且 D<20
# J>100 极度超买；J<0 极度超卖
```

#### `calculate_cci()`

```python
cci = indicators.calculate_cci(klines, period=14)
# CCIData.cci → List[float]
# > +100：超买（异常偏高，看卖）；< -100：超卖（异常偏低，看买）
# 常用：结合分型判断顶背驰/底背驰
```

#### `calculate_obv()`

```python
obv = indicators.calculate_obv(klines, volumes, ma_period=20)
# OBVData.obv    → List[float]（能量潮）
# OBVData.ma_obv → List[float]（OBV 均线）
# OBV 上升但价格下跌 → 资金流入，底部信号
# OBV 下跌但价格上升 → 资金流出，顶部信号
```

#### `calculate_adx()`

```python
adx = indicators.calculate_adx(klines, period=14)
# ADXData.adx → List[float]（趋势强度）
# ADXData.pdi → List[float]（+DI，多头力量）
# ADXData.mdi → List[float]（-DI，空头力量）
# ADX > 25：趋势明确；> 35：趋势极强；< 20：震荡盘整
# +DI 上穿 -DI + ADX>25：强势上涨确认
```

#### `calculate_fibonacci()`

```python
fib = indicators.calculate_fibonacci(high_price=118.0, low_price=80.0)
# FibonacciLevels.high / .low
# FibonacciLevels.levels = {
#   '0.236': ..., '0.382': ..., '0.5': ..., '0.618': ..., '0.786': ..., '1.0': ...
# }
```

#### `calculate_ma_system()`

```python
ma = indicators.calculate_ma_system(prices, periods=[5,10,20,30,60,144,200])
# MASystem.ma_values = {5: [...], 10: [...], 20: [...], ...}
```

---

## 二十、参数优化（`parameter_optimizer.py` + `optimization_advanced.py`）

### `ParameterOptimizer`（统一接口）

```python
from chanlun import ParameterOptimizer, ParamRange

param_ranges = {
    'bias_bull_buy_6':  ParamRange(-5, -3, is_integer=True),
    'volume_ratio':     ParamRange(1.2, 2.0, step=0.1),
    'bollinger_std':    ParamRange(1.8, 2.5, step=0.1),
    'rsi_overbought':   ParamRange(70, 85, is_integer=True),
    'stop_loss':        ParamRange(3, 8, is_integer=True),
}

optimizer = ParameterOptimizer(param_ranges, method="bayesian",
                                n_calls=50, n_random_starts=10)
result = optimizer.optimize(objective_func, verbose=True)
# OptimizationResult.best_params         → 最优参数字典
# OptimizationResult.best_score          → 最优得分
# OptimizationResult.method              → 优化方法名称
# OptimizationResult.total_evaluations   → 总评估次数
# OptimizationResult.convergence_history → 收敛历史得分列表
```

### `ParamRange` 数据类

| 字段 | 说明 |
|------|------|
| `min_val` | 最小值 |
| `max_val` | 最大值 |
| `is_integer` | 是否整数参数 |
| `step` | 步长（网格搜索用） |

### `ObjectiveFunction`（目标函数）

```python
from chanlun import ObjectiveFunction, BacktestResult

obj_func = ObjectiveFunction(
    weights={'total_return':0.35, 'sharpe_ratio':0.25,
             'max_drawdown':0.20, 'win_rate':0.15, 'profit_factor':0.05},
    constraints={'max_drawdown': 0.20, 'min_win_rate': 0.45}
)
score = obj_func.calculate(backtest_result)  # 返回 0~100 综合评分
```

### `WalkForwardValidator`（滚动验证）

```python
from chanlun import WalkForwardValidator

wfv = WalkForwardValidator(n_windows=5)
result = wfv.validate(data, optimize_func, backtest_func)
# result['window_results']    → 各窗口详情
# result['avg_return']        → 平均验证收益率
# result['consistency_score'] → 一致性评分（0~1）
```

### `RobustnessTester`（稳健性测试）

```python
from chanlun import RobustnessTester

tester = RobustnessTester(perturbation=0.1)
result = tester.test(optimal_params, objective_func)
# result['overall_robustness']   → 整体稳健性（0~1）
# result['sensitive_parameters'] → 敏感参数列表（稳健性<0.7的参数）
```

### `MarketDetector`（市场环境识别）

```python
from chanlun import MarketDetector, MarketCondition

detector = MarketDetector(
    adx_trend_threshold=25,
    adx_strong_threshold=35,
    volatility_high_threshold=0.03,
    volatility_low_threshold=0.01
)
env = detector.detect(data)
# MarketEnvironment.condition  → MarketCondition（BULL/BEAR/VOLATILE/CONSOLIDATION）
# MarketEnvironment.adx_value  → ADX 值
# MarketEnvironment.volatility → 波动率
# MarketEnvironment.confidence → 识别置信度
```

### `get_default_param_ranges()` — 默认参数范围

```python
from chanlun import get_default_param_ranges

ranges = get_default_param_ranges()
# 包含：bias_bull_buy_6/sell_6, bias_bull_buy_12/sell_12,
#       volume_ratio, volume_shrink, bollinger_std, bollinger_squeeze,
#       rsi_overbought, rsi_oversold, macd_fast/slow/signal,
#       adx_threshold, stop_loss, take_profit
```

### `save_optimization_result()` / `load_optimization_result()`

```python
from chanlun import save_optimization_result, load_optimization_result

save_optimization_result(result, 'best_params.json', metadata={'symbol':'600519'})
data = load_optimization_result('best_params.json')
```

---

## 二十一、高级功能（`advanced_features.py`）

### `TrendPredictor`

```python
from chanlun.advanced_features import TrendPredictor

predictor = TrendPredictor()
prediction = predictor.predict_next_move(data, duans, zhongshus, trading_points)
# Prediction.direction    → 'up' | 'down' | 'sideways'
# Prediction.confidence   → 0~1
# Prediction.reasons      → List[str]
# Prediction.price_target → float | None
# Prediction.stop_loss    → float | None
```

### `ReportGenerator`

```python
from chanlun.advanced_features import ReportGenerator

reporter = ReportGenerator()
report = reporter.generate_analysis_report(
    symbol, data, duans, zhongshus, trading_points, prediction
)
# AnalysisReport.symbol / analysis_date / trend_type / current_position
# AnalysisReport.trading_points / prediction / risk_level / suggestions

text = reporter.format_report(report)
print(text)
# 输出：走势分析 + 走势预测 + 买卖点 + 风险评估 + 操作建议
```

### `AlertSystem`

```python
from chanlun.advanced_features import AlertSystem, create_default_alerts

# 使用默认预警（一买/一卖/中枢突破/MACD背驰）
alert_system = create_default_alerts()

# 添加自定义预警
def my_condition(data, trading_points, zhongshus):
    return True, "触发消息"

alert_system.add_alert_condition("我的预警", my_condition)

# 检查预警
alerts = alert_system.check_alerts(data, trading_points, zhongshus)
# alerts → List[{'name': str, 'message': str, 'time': datetime}]

for alert in alerts:
    alert_system.send_alert(alert)  # 打印预警信息
```

---

## 二十二、可视化（`visualizer.py`）

### `ChanLunPlotter`

```python
from chanlun.visualizer import ChanLunPlotter

plotter = ChanLunPlotter()
plotter.plot(
    data=data,
    analysis_result=result,
    title="贵州茅台 缠论分析",
    show_macd=True,         # 显示 MACD 副图
    show_bias=True,         # 显示 BIAS 副图
    show_trading_points=True,
    save_path="analysis.png"   # None=直接显示，str=保存到文件
)
```

也可使用便捷函数：

```python
from chanlun.visualizer import plot_chanlun

plot_chanlun(data, result, title="贵州茅台", save_path="output.png")
```

---

## 附：快捷导入速查

```python
# 一次性导入最常用类
from chanlun import (
    # 基础
    ChanLunAnalyzer, ChanLunAnalyzerEnhanced,
    # 验证
    StructureValidator, SignalValidator,
    # 指标
    BIASCalculator, MarketPhase,
    # 背驰
    ComprehensiveDivergenceDetector, TripleDivergenceDetector,
    # 共振
    SixDimensionResonanceAnalyzer, MultiLayerResonanceAnalyzer,
    MultiPeriodResonanceDetector,
    # 量能
    VolumeAnalyzer,
    # 优化
    ParameterOptimizer, AutoOptimizer, MarketDetector,
    # 其它
    ExtendedIndicators, TradingPointsRecognizer, ChanLunPlotter,
)
```
