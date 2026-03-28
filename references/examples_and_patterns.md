# QYCC 实战案例与模式库

> 覆盖：完整分析流程、多周期区间套、信号验证、参数优化、止损仓位管理、六维共振、六层共振

---

## 一、完整基础分析流程

### 示例1：贵州茅台一键缠论分析

```python
"""
完整的缠论分析流程（标准8步）
对应源码：C:\Users\52234\CodeBuddy\20260315183048\chanlun_python\analyze_pro.py
"""
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

from chanlun.data_provider import get_stock_data
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun.structure_validator import validate_complete_structure
from chanlun.trading_points import TradingPointsRecognizer, analyze_trading_points
from chanlun.signal_validator import SignalValidator
from chanlun import BIASCalculator, MarketPhase
from chanlun.visualizer import ChanLunPlotter

# Step 1: 获取数据
data = get_stock_data('600519', '2024-01-01', '2024-12-31',
                      provider='akshare', period='daily')
print(f"获取 {len(data)} 根 K 线")

# Step 2: 增强版缠论分析（含包含处理、ATR过滤）
analyzer = ChanLunAnalyzerEnhanced(min_atr_ratio=0.005, strict_mode=True)
result = analyzer.analyze(data)
print(f"分型: {len(result['fenxings'])} | 笔: {len(result['bis'])} | "
      f"线段: {len(result['duans'])} | 中枢: {len(result['zhongshus_bi'])}")

# Step 3: 结构验证
report = validate_complete_structure(
    data, result['fenxings'], result['bis'], result['zhongshus_bi']
)
print(f"有效笔: {report['validation_summary']['valid_bis']} / "
      f"{report['validation_summary']['total_bis']}")

# Step 4: BIAS 计算
bias_calc = BIASCalculator(market_phase=MarketPhase.SIDEWAYS)
bias_data = bias_calc.calculate_all_bias(data)

# Step 5: 识别买卖点
recognizer = TradingPointsRecognizer()
trading_points = recognizer.analyze(result['duans'], result['zhongshus_bi'], data)
for pt_type, pts in trading_points.items():
    if pts:
        print(f"  {pt_type}: {len(pts)} 个")

# Step 6: 信号验证（最新买点）
validator = SignalValidator(confirmation_bars=3, volume_ratio=1.2)
for fenxing in result['fenxings'][-10:]:
    if fenxing.type.value == 'bottom':
        signal = validator.validate_buy_1(fenxing.index, data, macro_direction='sideways')
        if signal.validated:
            print(f"有效买点: {signal.date.date()} 价格={signal.price:.2f} "
                  f"置信度={signal.confidence:.0%}")

# Step 7: 可视化
plotter = ChanLunPlotter()
plotter.plot(data, result, title="贵州茅台 缠论分析 2024", save_path="moutai_2024.png")
print("图表已保存")
```

---

## 二、多周期区间套分析（三级联动）

### 示例2：5分钟 + 30分钟 + 日线 共振入场

```python
"""
三周期区间套实战：用日线定大方向，30分钟找背驰，5分钟精确入场
对应源码：example_multi_period_resonance.py
"""
from chanlun.data_provider import get_stock_data
from chanlun import MultiPeriodResonanceDetector, ResonanceMode
from chanlun.bias_indicator import MarketPhase

symbol = '600036'  # 招商银行

# 获取三个周期数据（实盘中应当分别获取真实分钟数据）
data_1d  = get_stock_data(symbol, '2023-01-01', '2024-12-31', period='daily')
data_30m = get_stock_data(symbol, '2024-06-01', '2024-12-31', period='daily')  # 示例简化
data_5m  = get_stock_data(symbol, '2024-10-01', '2024-12-31', period='daily')  # 示例简化

# 创建多周期共振探测器
detector = MultiPeriodResonanceDetector(
    symbol=f"SH{symbol}",
    periods=["5m", "30m", "1d"],
    mode=ResonanceMode.STRICT,      # 严格：三级全中才触发
    market_phase=MarketPhase.BULL
)

signal = detector.detect_resonance(
    symbol=f"SH{symbol}",
    data_5m=data_5m,
    data_30m=data_30m,
    data_1d=data_1d
)

print(f"信号类型: {signal.signal_type}")
print(f"共振级别: {signal.resonance_level}/3")
print(f"置信度: {signal.confidence:.0%}")
print(f"操作建议: {signal.entry_suggestion}")
```

**判断逻辑说明**：

| 级别 | 通过条件 | 意义 |
|------|---------|------|
| 日线层 | 价格在中枢上方 + BIAS_24 < +12% | 大方向做多，未过热 |
| 30分钟层 | MACD 顶背驰 + BIAS_12 > +6.5% | 中级别出现回调背驰 |
| 5分钟层 | 底分型 + BIAS_6 < -3% | 短线超卖，精确入场 |

---

## 三、六维共振评分实战

### 示例3：宁德时代六维评级判断仓位

```python
"""
六维共振评分全流程
对应源码：example_six_dimension_resonance.py
"""
from chanlun.data_provider import get_stock_data
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun import (SixDimensionResonanceAnalyzer,
                     BIASCalculator, MarketPhase,
                     VolumeAnalyzer)

symbol = '300750'  # 宁德时代
data = get_stock_data(symbol, '2024-01-01', '2024-12-31', period='daily')

# 缠论分析
analyzer = ChanLunAnalyzerEnhanced()
result = analyzer.analyze(data)

# 指标计算
bias_calc = BIASCalculator(market_phase=MarketPhase.SIDEWAYS)
bias_data = bias_calc.calculate_all_bias(data)

vol_analyzer = VolumeAnalyzer()
vol_profile = vol_analyzer.calculate_volume_profile(
    data.to_dict('records'),
    data['volume'].tolist()
)

# MACD 计算（使用A股常用参数 6/13/5）
ema6  = data['close'].ewm(span=6,  adjust=False).mean()
ema13 = data['close'].ewm(span=13, adjust=False).mean()
dif   = ema6 - ema13
dea   = dif.ewm(span=5, adjust=False).mean()
macd_hist = dif - dea
macd_data = {'dif': dif, 'dea': dea, 'hist': macd_hist}

# 六维共振分析
resonance = SixDimensionResonanceAnalyzer()
score_result = resonance.analyze(
    symbol=f"SZ{symbol}",
    klines=data.to_dict('records'),
    volumes=data['volume'].tolist(),
    bis=result['bis'],
    zhongshus=result['zhongshus_bi'],
    macd_data=macd_data,
    bias_data=bias_data,
    market_phase="sideways"
)

print(resonance.format_report(score_result))
# 输出示例：
# ============================================================
# 六维共振分析报告 - SZ300750
# 综合评分: 78.5 / 100
# 信号评级: A  （推荐仓位：70%）
# 信号强度: 强
# ============================================================
# 各维度得分：
#   MACD维度  (25%): 82.0 分
#   BIAS维度  (20%): 75.0 分
#   量能维度  (20%): 80.0 分
#   布林带    (15%): 70.0 分
#   RSI维度   (15%): 78.0 分
#   多周期    (5%):  65.0 分
```

---

## 四、信号验证三要素实战

### 示例4：识别有效买点 vs 假信号

```python
"""
信号验证：区分有效买点和假信号
"""
from chanlun.signal_validator import SignalValidator
from chanlun.structure_validator import StructureValidator

validator = SignalValidator(
    confirmation_bars=3,    # 等待 3 根 K 线确认
    volume_ratio=1.2,       # 放量 1.2 倍以上
    price_break_ratio=0.01  # 价格突破 1%
)

# 假设已完成缠论分析，遍历所有底分型
valid_signals = []
for fenxing in result['fenxings']:
    if fenxing.type.value == 'bottom':
        # 大级别方向判断（此处假设日线中判定为震荡）
        signal = validator.validate_buy_1(
            fenxing_index=fenxing.index,
            data=data,
            macro_direction='sideways'
        )
        if signal.validated:
            valid_signals.append(signal)
            print(f"✅ 有效买点 {signal.date.date()} "
                  f"价格={signal.price:.2f} 置信度={signal.confidence:.0%} "
                  f"说明: {signal.description}")
        else:
            print(f"❌ 无效买点 {signal.date.date()} 原因: {signal.description}")

print(f"\n有效买点: {len(valid_signals)} 个")
```

---

## 五、止损仓位管理模式

### 模式一：固定比例止损（简单）

```python
def calculate_stop_loss_simple(entry_price, zhongshu, direction='buy'):
    """基于中枢的固定比例止损"""
    if direction == 'buy':
        stop_loss = zhongshu.low * 0.97   # 中枢下沿下方 3%
        target    = zhongshu.high * 1.05  # 中枢上沿上方 5%
    else:
        stop_loss = zhongshu.high * 1.03
        target    = zhongshu.low * 0.95

    risk       = abs(entry_price - stop_loss) / entry_price
    reward     = abs(target - entry_price) / entry_price
    rr_ratio   = reward / risk

    print(f"入场: {entry_price:.2f}")
    print(f"止损: {stop_loss:.2f}（-{risk:.1%}）")
    print(f"目标: {target:.2f}（+{reward:.1%}）")
    print(f"盈亏比: {rr_ratio:.1f}:1")
    return stop_loss, target, rr_ratio
```

### 模式二：六维评分动态仓位

```python
def dynamic_position_size(score_result, max_position=1.0):
    """根据六维评分动态确定仓位"""
    rating_position = {
        'A+': 1.0,   # 100%
        'A':  0.7,   # 70%
        'B+': 0.4,   # 40%
        'B':  0.2,   # 20%
        'C':  0.0    # 空仓
    }
    rating = score_result.rating.value
    base_position = rating_position.get(rating, 0.0)
    actual_position = base_position * max_position

    print(f"评级: {rating} → 建议仓位: {actual_position:.0%}")
    return actual_position
```

### 模式三：凯利公式仓位优化

```python
def kelly_position(win_rate, avg_win_ratio, avg_loss_ratio, max_position=0.5):
    """凯利公式计算最优仓位（加上半凯利保守系数）"""
    # 凯利值 = W - (1-W)/R
    # W = 胜率，R = 盈亏比
    R = avg_win_ratio / avg_loss_ratio
    kelly = win_rate - (1 - win_rate) / R

    # 半凯利（保守）
    half_kelly = kelly * 0.5
    actual_position = min(max(half_kelly, 0.0), max_position)

    print(f"凯利值: {kelly:.1%} → 半凯利仓位: {actual_position:.1%}")
    return actual_position

# 示例：胜率55%，平均盈利8%，平均亏损4%
pos = kelly_position(win_rate=0.55, avg_win_ratio=0.08, avg_loss_ratio=0.04)
```

---

## 六、参数优化实战

### 示例5：贝叶斯优化 BIAS 参数

```python
"""
参数优化实战
对应源码：example_parameter_optimization.py
"""
from chanlun import ParameterOptimizer, ParamRange, ObjectiveFunction, BacktestResult
from chanlun.data_provider import get_stock_data

# 准备历史数据
data = get_stock_data('600519', '2022-01-01', '2024-06-30', period='daily')

# 定义参数范围（仅优化 BIAS 和量能参数）
param_ranges = {
    'bias_buy_6':   ParamRange(-7, -3, is_integer=True),
    'bias_sell_6':  ParamRange(4, 9, is_integer=True),
    'bias_buy_12':  ParamRange(-9, -5, is_integer=True),
    'volume_ratio': ParamRange(1.0, 2.5, step=0.1),
    'stop_loss':    ParamRange(3, 8, is_integer=True),
}

# 目标函数（此处需自行实现回测逻辑）
def objective(params):
    """返回综合评分（越高越好）"""
    # 模拟回测（实际应替换为真实回测引擎）
    win_rate     = 0.55 + params['bias_buy_6'] * (-0.01)
    max_drawdown = 0.15 - params['stop_loss'] * 0.005
    total_return = 0.25 + params['volume_ratio'] * 0.02
    sharpe       = total_return / max_drawdown * 0.5

    obj = ObjectiveFunction()
    result = BacktestResult(
        total_return=total_return, sharpe_ratio=sharpe,
        max_drawdown=max_drawdown, win_rate=win_rate,
        profit_factor=1.5, total_trades=50, avg_return_per_trade=0.005
    )
    return obj.calculate(result)

# 贝叶斯优化
optimizer = ParameterOptimizer(param_ranges, method='bayesian',
                               n_calls=50, n_random_starts=10)
result = optimizer.optimize(objective, verbose=True)
print(f"\n最优参数: {result.best_params}")
print(f"最优得分: {result.best_score:.2f}")

# 稳健性测试
from chanlun import RobustnessTester
tester = RobustnessTester(perturbation=0.1)
robustness = tester.test(result.best_params, objective)
print(f"整体稳健性: {robustness['overall_robustness']:.2%}")
if robustness['sensitive_parameters']:
    print(f"敏感参数: {[p['parameter'] for p in robustness['sensitive_parameters']]}")
```

---

## 七、自动批量分析

### 示例6：多股票自动扫描（仿 auto_analyzer.py）

```python
"""
批量扫描多只股票，筛选六维评分 ≥ 75 的标的
"""
from chanlun.data_provider import get_stock_data
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun import SixDimensionResonanceAnalyzer, BIASCalculator, MarketPhase

symbols = ['600519', '000858', '300750', '601318', '600036']
high_score_stocks = []

for symbol in symbols:
    try:
        data = get_stock_data(symbol, '2024-01-01', '2024-12-31', period='daily')
        if len(data) < 60:
            continue

        analyzer = ChanLunAnalyzerEnhanced()
        result = analyzer.analyze(data)

        bias_calc = BIASCalculator(market_phase=MarketPhase.SIDEWAYS)
        bias_data = bias_calc.calculate_all_bias(data)

        resonance = SixDimensionResonanceAnalyzer()
        score = resonance.analyze(
            symbol=symbol, klines=data.to_dict('records'),
            volumes=data['volume'].tolist(),
            bis=result['bis'], zhongshus=result['zhongshus_bi'],
            macd_data={}, bias_data=bias_data
        )

        if score.total_score >= 75:
            high_score_stocks.append((symbol, score.total_score, score.rating.value))
            print(f"✅ {symbol}: {score.total_score:.1f}分 ({score.rating.value})")
        else:
            print(f"   {symbol}: {score.total_score:.1f}分 ({score.rating.value})")

    except Exception as e:
        print(f"   {symbol}: 分析失败 - {e}")

print(f"\n高评分标的: {len(high_score_stocks)} 只")
for s, sc, r in sorted(high_score_stocks, key=lambda x: -x[1]):
    print(f"  {s}: {sc:.1f}分 ({r})")
```

---

## 八、避坑实战模式

### 模式1：正确的三层级别分析

```python
"""
避免跨级别混淆的正确做法
对应源码：example_pitfalls_avoidance.py
"""
from chanlun.level_manager import MultiLevelAnalyzer, LevelType
from chanlun.data_provider import get_stock_data

# 获取三级数据（实际应用中应获取真实的不同周期数据）
data_daily  = get_stock_data('600519', '2023-01-01', '2024-12-31', period='daily')
data_weekly = get_stock_data('600519', '2022-01-01', '2024-12-31', period='weekly')

analyzer = MultiLevelAnalyzer(base_level=LevelType.MIN5)

# 三层分析（微观=日线操作，中观=周线方向，宏观=月线背景）
analysis = analyzer.comprehensive_analysis(
    micro_data=data_daily,  micro_level=LevelType.DAY,
    meso_data=data_weekly,  meso_level=LevelType.WEEK,
    macro_data=data_weekly, macro_level=LevelType.MONTH
)
print(f"综合方向: {analysis.get('direction', '未知')}")
```

### 模式2：结构验证后再识别买卖点

```python
# ❌ 错误做法：直接用未验证的结构识别买卖点
raw_result = basic_analyzer.analyze(data)
trading_points = recognize_trading_points(raw_result['bis'], data)  # 可能包含大量假结构

# ✅ 正确做法：先验证结构，用干净的笔和中枢识别买卖点
enhanced_result = ChanLunAnalyzerEnhanced().analyze(data)
validated = validate_complete_structure(
    data, enhanced_result['fenxings'],
    enhanced_result['bis'], enhanced_result['zhongshus_bi']
)
# 用验证后的有效结构识别买卖点
trading_points = TradingPointsRecognizer().analyze(
    enhanced_result['duans'],
    validated['valid_zhongshus'],
    data
)
```

### 模式3：信号等待与确认

```python
# ❌ 错误做法：分型刚形成就入场
if fenxing.type == 'bottom':
    execute_buy(data.iloc[fenxing.index]['close'])  # 危险！分型可能假突破

# ✅ 正确做法：等待三要素确认
validator = SignalValidator(confirmation_bars=3)
signal = validator.validate_buy_1(fenxing.index, data, macro_direction='up')

if signal.validated and signal.confidence >= 0.7:
    entry_price = data.iloc[fenxing.index + validator.confirmation_bars]['close']
    execute_buy(entry_price)  # 确认后入场，成本稍高但安全性大幅提升
else:
    print(f"信号未通过验证: {signal.description}，等待下一个机会")
```

---

## 九、预警系统配置

### 示例7：自定义预警监控

```python
"""
配置自定义预警条件，实时监控买卖信号
"""
from chanlun.advanced_features import AlertSystem, create_default_alerts

# 获取内置预警（一买/一卖/中枢突破/MACD背驰）
alert_system = create_default_alerts()

# 添加自定义预警：六维评分突破75分
def score_alert(data, trading_points, zhongshus):
    # 此处应集成六维共振计算
    # 简化示例：检查买点数量
    buy_count = sum(len(pts) for k, pts in trading_points.items() if 'buy' in k)
    if buy_count >= 3:
        return True, f"多类型买点共振出现（{buy_count}个）"
    return False, ""

alert_system.add_alert_condition("买点共振", score_alert)

# 检查预警
alerts = alert_system.check_alerts(data, trading_points, zhongshus)
if alerts:
    print(f"⚠️  触发 {len(alerts)} 条预警：")
    for a in alerts:
        alert_system.send_alert(a)
else:
    print("无预警触发")
```

---

## 十、分析报告生成

### 示例8：生成完整文字报告

```python
"""
生成完整的缠论分析报告
"""
from chanlun.advanced_features import TrendPredictor, ReportGenerator

predictor = TrendPredictor()
prediction = predictor.predict_next_move(data, result['duans'],
                                         result['zhongshus_bi'], trading_points)

reporter = ReportGenerator()
report = reporter.generate_analysis_report(
    symbol='600519',
    data=data,
    duans=result['duans'],
    zhongshus=result['zhongshus_bi'],
    trading_points=trading_points,
    prediction=prediction
)
print(reporter.format_report(report))
# 输出格式：
# ============================================================
# 缠论分析报告 - 600519
# 分析时间：2024-12-31 10:30:00
# ============================================================
# 【走势分析】
# 走势类型: 上涨走势
# 当前位置: 在中枢上方 (1680.00)
# 【走势预测】
# 预测方向: up
# 置信度: 72.5%
# 预测理由:
#   - 最新线段为向上，趋势偏多
#   - 价格在中枢上方，看多
# 目标价位: 1820.00
# 止损价位: 1620.00
# ...
```

---

## 十一、常见参数速查模板

### 模板1：短线快速分析（5分钟数据）

```python
config_short = {
    'min_atr_ratio': 0.003,
    'strict_mode': False,
    'bi_fx_check': 'loss',
    'confirmation_bars': 2,
    'volume_ratio': 1.5,
    'bias_market': MarketPhase.VOLATILE
}
```

### 模板2：中线稳健分析（日线数据）

```python
config_medium = {
    'min_atr_ratio': 0.005,
    'strict_mode': True,
    'bi_fx_check': 'strict',
    'confirmation_bars': 3,
    'volume_ratio': 1.2,
    'bias_market': MarketPhase.SIDEWAYS
}
```

### 模板3：长线价值分析（周线数据）

```python
config_long = {
    'min_atr_ratio': 0.008,
    'strict_mode': True,
    'bi_fx_check': 'strict',
    'confirmation_bars': 5,
    'volume_ratio': 1.0,
    'bias_market': MarketPhase.BULL,
    'min_bi_kline_count': 7
}
```

---

## 十二、黄金分割买卖点实战案例（v2.1 新增）

### 示例1：一类买点斐波那契共振验证

```python
"""
场景：发现疑似一类买点，用斐波那契验证是否位于黄金支撑区
"""
import pandas as pd
from chanlun.data_provider import get_stock_data
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun.trading_points import TradingPointsRecognizer
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

# 获取数据
df = get_stock_data('000001', '2024-01-01', '2025-03-01', period='daily')

# 缠论分析
chan = ChanLunAnalyzerEnhanced(df)
chan.process()

bi_list  = chan.get_bi_list()
bsp_list = TradingPointsRecognizer(chan).get_all_bsp()

# 斐波那契分析器初始化
fib = FibonacciBSPAnalyzer(
    df,
    price_tolerance=0.02,      # 2%容差
    time_window_tolerance=1,   # ±1根K线
)

# 对每个买卖点做黄金分割验证
print(f"{'类型':<8} {'价格':>8} {'斐波那契位':>10} {'距离':>6} {'时间共振':>8} {'强度':>10}")
print("─" * 60)

for bsp in bsp_list[-10:]:  # 取最近10个
    ref_high, ref_low = fib.find_swing_points(bsp['bar_index'])
    result = fib.verify_bsp_with_fib(
        bsp_price=bsp['price'],
        bsp_type=bsp['type'],
        swing_high=ref_high,
        swing_low=ref_low,
        bar_index=bsp['bar_index'],
        swing_start_bar=bsp['bar_index'] - 34,
    )
    
    resonance_mark = "★★★★" if result['signal_strength'] == 'EXTREME' else \
                     "★★★ " if result['signal_strength'] == 'HIGH'    else \
                     "★★  " if result['signal_strength'] == 'MEDIUM'  else "★   "
    
    print(f"{bsp['type']:<8} {bsp['price']:>8.2f} "
          f"{result['nearest_level']:>10} "
          f"{result['distance_pct']*100:>5.1f}% "
          f"{'是' if result['time_resonance'] else '否':>8} "
          f"{resonance_mark} {result['signal_strength']:>8}")
    
    # 打印高强度买卖点的详情
    if result['signal_strength'] in ('EXTREME', 'HIGH'):
        print(f"  └ 止损位：{result['suggested_stop_loss']:.2f}  "
              f"目标：{' / '.join(f'{t:.2f}' for t in result['suggested_target'])}")
```

**典型输出示例**：
```
类型     价格    斐波那契位   距离   时间共振   强度
────────────────────────────────────────────────────────────
buy_2   45.28     0.618     1.2%       是   ★★★★ EXTREME
  └ 止损位：43.10  目标：58.32 / 68.45
sell_1  78.56     1.618     0.8%       是   ★★★★ EXTREME
  └ 止损位：80.20  目标：--
buy_3   52.10     0.236     3.1%       否   ★★   MEDIUM
sell_2  64.30     0.500     2.3%       是   ★★★  HIGH
  └ 止损位：66.00  目标：45.10 / 38.20
```

---

### 示例2：中枢突破后目标位预测

```python
"""
场景：价格突破中枢上轨，预测后续目标位
"""
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

# 假设已完成缠论分析，取最新中枢
zhongshu_list = chan.get_zhongshu_list()
latest_zs = zhongshu_list[-1]
zd = latest_zs['zd']   # 中枢下轨
zg = latest_zs['zg']   # 中枢上轨

fib = FibonacciBSPAnalyzer(df)
targets = fib.calc_zhongshu_targets(zd=zd, zg=zg, direction='up')

print(f"\n中枢区间：{zd:.2f} ~ {zg:.2f}（高度：{zg-zd:.2f}）")
print(f"\n突破后斐波那契目标位：")
print(f"  保守目标（100%）：{targets['conservative']:.2f}")
print(f"  主要目标（127%）：{targets['primary']:.2f}")
print(f"  黄金目标（162%）：{targets['golden']:.2f}  ← 主要目标")
print(f"  极限目标（262%）：{targets['extreme']:.2f}")
print(f"\n  建议止损：{targets['stop_loss']:.2f}（回撤 38.2% 中枢高度）")
```

---

### 示例3：时间+价格双重共振扫描

```python
"""
场景：批量扫描股票池，找出时间+价格双重共振的高胜率信号
"""
import pandas as pd
from chanlun.data_provider import get_stock_data
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun.trading_points import TradingPointsRecognizer
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

STOCKS = ['000001', '600519', '300750', '000858', '600036']  # 示例股票池

extreme_signals = []

for code in STOCKS:
    try:
        df = get_stock_data(code, '2024-06-01', '2025-03-01', period='daily')
        if len(df) < 60:
            continue
        
        chan = ChanLunAnalyzerEnhanced(df)
        chan.process()
        bsp_list = TradingPointsRecognizer(chan).get_all_bsp()
        if not bsp_list:
            continue
        
        fib = FibonacciBSPAnalyzer(df)
        
        # 只检查最新3个买卖点
        for bsp in bsp_list[-3:]:
            ref_h, ref_l = fib.find_swing_points(bsp['bar_index'])
            r = fib.verify_bsp_with_fib(
                bsp['price'], bsp['type'], ref_h, ref_l, bsp['bar_index']
            )
            
            # 筛选：价格+时间双重共振
            if r['fib_resonance'] and r['time_resonance']:
                extreme_signals.append({
                    'code': code,
                    'type': bsp['type'],
                    'price': bsp['price'],
                    'fib_level': r['nearest_level'],
                    'strength': r['signal_strength'],
                    'stop_loss': r['suggested_stop_loss'],
                    'targets': r['suggested_target'],
                })
    except Exception as e:
        print(f"{code} 处理失败：{e}")

# 按信号强度排序
strength_order = {'EXTREME': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
extreme_signals.sort(key=lambda x: strength_order.get(x['strength'], 9))

print(f"\n发现 {len(extreme_signals)} 个双重共振信号：")
for s in extreme_signals:
    print(f"  {s['code']} | {s['type']} | 价格：{s['price']:.2f} "
          f"| 斐波那契位：{s['fib_level']} | 强度：{s['strength']}")
```

---

## 十三、自适应多周期区间套实战案例（v2.1 新增）

### 示例1：自动选择最优周期链

```python
"""
场景：分析平安银行，让系统自动从链B中选出结构最规范的三级周期
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

selector = AdaptivePeriodSelector(
    chain='B',                  # 使用链B（1/5/15/60min/日/周）
    min_score_threshold=50.0,
    top_n=3,
)

result = selector.select('000001')

print(f"各周期结构评分：")
for period, score in sorted(result['all_scores'].items(),
                             key=lambda x: x[1], reverse=True):
    bar = '█' * int(score / 5) + '░' * (20 - int(score / 5))
    print(f"  {period:>6}  {bar}  {score:.1f}/100")

print(f"\n推荐周期链：{' → '.join(result['recommended_chain'])}")
print(f"  战略层：{result['recommended_chain'][0]}（结构得分最高的长周期）")
print(f"  战术层：{result['recommended_chain'][1]}")
print(f"  执行层：{result['recommended_chain'][2]}")
print(f"\n选用原因：{result['reason']}")
```

**典型输出**：
```
各周期结构评分：
    week  ████████████████░░░░  71.0/100
     day  █████████████████████  88.5/100  ← 最高
   60min  ███████████████░░░░░░  76.2/100
   15min  ████████████░░░░░░░░░  63.1/100
    5min  ████████░░░░░░░░░░░░░  42.3/100
    1min  ███░░░░░░░░░░░░░░░░░░  18.5/100

推荐周期链：day → 60min → 15min
  战略层：day（笔ATR倍数5.2，中枢完整性96%）
  战术层：60min
  执行层：15min

选用原因：day周期笔质量最佳(ATR倍数5.2)，中枢完整性高，验证通过率96%
```

---

### 示例2：链A vs 链B 对比分析

```python
"""
场景：同一标的，比较链A和链B哪个更适合
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

symbol = '600519'   # 贵州茅台

# 评估链A
sel_a = AdaptivePeriodSelector(chain='A')
result_a = sel_a.select(symbol)

# 评估链B
sel_b = AdaptivePeriodSelector(chain='B')
result_b = sel_b.select(symbol)

print("=" * 50)
print(f"  链A：{' → '.join(result_a['recommended_chain'])}")
print(f"  链B：{' → '.join(result_b['recommended_chain'])}")

# 比较两条链的平均结构分
def chain_avg_score(result):
    chain = result['recommended_chain']
    scores = result['all_scores']
    return sum(scores.get(p, 0) for p in chain) / len(chain)

score_a = chain_avg_score(result_a)
score_b = chain_avg_score(result_b)

print(f"\n  链A平均结构得分：{score_a:.1f}")
print(f"  链B平均结构得分：{score_b:.1f}")
winner = 'B' if score_b >= score_a else 'A'
print(f"\n  推荐使用：链{winner}")
```

---

### 示例3：自适应多周期 + 黄金分割 联合分析

```python
"""
场景：全自动多周期区间套，每个周期的买卖点都经过黄金分割增强
这是最完整的联合分析流程
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun.trading_points import TradingPointsRecognizer
from chanlun.data_provider import get_stock_data
from chanlun import SixDimensionResonanceAnalyzer
import numpy as np

def full_adaptive_analysis(symbol: str, chain: str = 'auto') -> dict:
    """
    多周期区间套 + 黄金分割联合分析
    返回综合报告
    """
    # Step1：自动选周期
    selector = AdaptivePeriodSelector(chain=chain)
    period_result = selector.select(symbol)
    chain_used = period_result['recommended_chain']
    
    print(f"\n{'='*55}")
    print(f"  {symbol} 自适应多周期分析")
    print(f"  周期链：{' → '.join(chain_used)}")
    print(f"{'='*55}")
    
    period_details = {}
    
    # Step2：逐周期分析
    for i, period in enumerate(chain_used):
        role = ['战略层', '战术层', '执行层'][i] if i < 3 else f'第{i+1}层'
        print(f"\n[{role} | {period}]")
        
        df = get_stock_data(symbol, '2024-01-01', '2025-03-17', period=period)
        if len(df) < 30:
            print(f"  数据不足，跳过")
            continue
        
        chan = ChanLunAnalyzerEnhanced(df)
        chan.process()
        bsp_list = TradingPointsRecognizer(chan).get_all_bsp()
        fib = FibonacciBSPAnalyzer(df)
        
        # 黄金分割增强
        enhanced_bsp = []
        for bsp in bsp_list[-5:]:   # 只取最近5个
            ref_h, ref_l = fib.find_swing_points(bsp['bar_index'])
            r = fib.verify_bsp_with_fib(
                bsp['price'], bsp['type'],
                ref_h, ref_l, bsp['bar_index']
            )
            enhanced_bsp.append({**bsp, **r})
        
        strong = [b for b in enhanced_bsp
                  if b.get('signal_strength') in ('EXTREME', 'HIGH')]
        
        struct_score = period_result['all_scores'].get(period, 0)
        
        print(f"  结构评分：{struct_score:.0f}/100  "
              f"笔：{len(chan.get_bi_list())}  "
              f"中枢：{len(chan.get_zhongshu_list())}")
        print(f"  强信号买卖点：{len(strong)} 个")
        for s in strong:
            print(f"    {s['type']} @ {s['price']:.2f} "
                  f"| 斐波那契{s['nearest_level']} "
                  f"| {s['signal_strength']}"
                  f"{'（时间共振）' if s.get('time_resonance') else ''}")
        
        period_details[period] = {
            'role': role,
            'struct_score': struct_score,
            'bsp_count': len(bsp_list),
            'strong_bsp': strong,
            'bi_count': len(chan.get_bi_list()),
            'zs_count': len(chan.get_zhongshu_list()),
        }
    
    # Step3：跨周期共振判断
    resonance_count = sum(
        1 for p in chain_used
        if p in period_details and len(period_details[p]['strong_bsp']) > 0
    )
    total_layers = len([p for p in chain_used if p in period_details])
    resonance_ratio = resonance_count / total_layers if total_layers > 0 else 0
    
    print(f"\n{'─'*55}")
    print(f"  跨周期共振：{resonance_count}/{total_layers} 层有强信号")
    
    if resonance_ratio >= 1.0:
        conclusion = "✅ 三层全共振！高胜率机会，建议重点关注"
    elif resonance_ratio >= 0.67:
        conclusion = "⚠️ 两层共振，等待第三层确认"
    else:
        conclusion = "❌ 仅单层信号，共振不足，建议观望"
    
    print(f"  结论：{conclusion}")
    
    # Step4：综合评分
    avg_struct = np.mean([
        period_details[p]['struct_score']
        for p in chain_used if p in period_details
    ])
    print(f"  平均结构质量：{avg_struct:.1f}/100")
    print(f"{'='*55}\n")
    
    return {
        'symbol': symbol,
        'chain_used': chain_used,
        'period_details': period_details,
        'resonance_ratio': resonance_ratio,
        'avg_struct_score': avg_struct,
        'conclusion': conclusion,
    }


# 执行分析
result = full_adaptive_analysis('000001', chain='auto')
```

---

### 示例4：链A 日内短线模式（1min→5min→30min）

```python
"""
场景：期货/港股日内交易，用链A寻找精确入场时机
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

# 链A适合日内/T+0品种
selector = AdaptivePeriodSelector(
    chain='A',           # 强制使用链A
    min_score_threshold=35.0,  # 短线周期分数门槛可适当降低
    top_n=3,
)

result = selector.select('rb2505')  # 螺纹钢期货

print(f"链A周期链：{' → '.join(result['recommended_chain'])}")

# 执行分析时，各层职责明确：
# - 30min/日线：确认主趋势方向（多/空）
# - 5min：寻找背驰信号和买卖点
# - 1min：精确入场（背驰确认 + 量能配合）
```

---

## 十四、黄金分割口诀速记

```
一类买点深回调：
  0.618 回调处背驰，加上时间窗口到（21根内），
  分型收盘再确认，三重共振最强效。

二类买点中间位：
  0.382 到 0.618，不破前低是关键，
  斐波那契支撑到，量能缩小再放量。

三类买点中枢上：
  突破上轨 ZG 之后，回踩 ZG + 0.236 高度内，
  破中枢则止损走，目标位看 1.618 延伸。

目标位三档：
  保守目标等幅到（100%），主要目标 127% 开，
  黄金目标 161.8%，极限目标 261.8%。

时间共振加成：
  3/5/8/13/21/34 根，距前高前低数K线，
  价格时间双共振，信号强度上极限。
```

---

## 十二、黄金分割买卖点实战（v2.1 新增）

### 示例1：完整斐波那契增强买卖点分析

```python
"""
黄金分割理论 + 缠论买卖点联合分析
目标：找出与斐波那契位共振的高强度买卖点
"""
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
from chanlun.data_provider import get_stock_data
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
from chanlun.trading_points import TradingPointsRecognizer
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

# ── 1. 获取数据 ──
data = get_stock_data('000001', '2025-01-01', '2026-03-01',
                      provider='akshare', period='daily')
print(f"获取 {len(data)} 根日线K线")

# ── 2. 缠论分析 ──
chan = ChanLunAnalyzerEnhanced(min_atr_ratio=0.005, strict_mode=True)
result = chan.analyze(data)

bi_list = result['bis']
duan_list = result['duans']
zhongshu_list = result['zhongshus_bi']
print(f"笔: {len(bi_list)}  线段: {len(duan_list)}  中枢: {len(zhongshu_list)}")

# ── 3. 获取买卖点 ──
tp = TradingPointsRecognizer()
bsp_list = tp.analyze(duan_list, zhongshu_list, data)
print(f"识别买卖点: {len(bsp_list)} 个")

# ── 4. 斐波那契初始化 ──
fib = FibonacciBSPAnalyzer(
    data,
    fib_levels=[0.236, 0.382, 0.500, 0.618, 0.786, 1.000, 1.272, 1.618, 2.618],
    price_tolerance=0.02,        # 价格距斐波那契位 ≤ 2% 认为共振
    time_window_tolerance=1,     # 时间窗口容差 ±1 根
)

# ── 5. 对每个买卖点进行黄金分割增强 ──
enhanced_bsp = []
for bsp in bsp_list:
    bar_idx = bsp.get('bar_index', 0)
    
    # 找参考摆动高低点（自动从最近一笔获取）
    ref_high, ref_low = fib.find_swing_points(bar_idx)
    
    # 估算摆动起始位置
    swing_start = bar_idx - 34  # 默认34根K线前（斐波那契数）
    
    # 验证共振
    fib_result = fib.verify_bsp_with_fib(
        bsp_price=bsp['price'],
        bsp_type=bsp['type'],
        swing_high=ref_high,
        swing_low=ref_low,
        bar_index=bar_idx,
        swing_start_bar=swing_start,
    )
    
    enhanced_bsp.append({
        **bsp,
        'fib_resonance':  fib_result['fib_resonance'],
        'fib_level':      fib_result['nearest_level'],
        'fib_distance':   fib_result['distance_pct'],
        'time_resonance': fib_result['time_resonance'],
        'time_window':    fib_result['time_window'],
        'signal_strength':fib_result['signal_strength'],
        'stop_loss':      fib_result['suggested_stop_loss'],
        'targets':        fib_result['suggested_target'],
    })

# ── 6. 筛选高强度信号 ──
extreme_signals = [b for b in enhanced_bsp if b['signal_strength'] == 'EXTREME']
high_signals    = [b for b in enhanced_bsp if b['signal_strength'] == 'HIGH']

print(f"\n极强信号 (EXTREME): {len(extreme_signals)} 个")
for s in extreme_signals:
    print(f"  [{s['type']}] 价格: {s['price']:.2f}  斐波那契位: {s['fib_level']}"
          f"  时间共振: {'是' if s['time_resonance'] else '否'}"
          f"  止损: {s['stop_loss']:.2f}  目标: {s['targets']}")

print(f"\n强信号 (HIGH): {len(high_signals)} 个")
for s in high_signals:
    print(f"  [{s['type']}] 价格: {s['price']:.2f}  斐波那契位: {s['fib_level']}"
          f"  止损: {s['stop_loss']:.2f}")
```

### 示例2：中枢突破目标位计算

```python
"""
实战场景：某股突破中枢上轨后，计算黄金目标价
"""
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

fib = FibonacciBSPAnalyzer(data)

# 假设最近一个中枢：ZD=42.0, ZG=58.0
zd, zg = 42.0, 58.0

# 上涨突破目标
targets = fib.calc_zhongshu_targets(zd=zd, zg=zg, direction='up')
print("中枢突破后黄金目标位：")
print(f"  保守目标 (+100%中枢高度): {targets['conservative']:.2f}")
print(f"  主要目标 (+127.2%):      {targets['primary']:.2f}")
print(f"  黄金目标 (+161.8%): ⭐  {targets['golden']:.2f}")
print(f"  极限目标 (+261.8%):      {targets['extreme']:.2f}")
print(f"  止损位   (-38.2%中枢):   {targets['stop_loss']:.2f}")

# 输出示例：
# 中枢突破后黄金目标位：
#   保守目标 (+100%中枢高度): 74.00
#   主要目标 (+127.2%):      78.35
#   黄金目标 (+161.8%): ⭐  83.89
#   极限目标 (+261.8%):      99.89
#   止损位   (-38.2%中枢):   51.88
```

### 示例3：斐波那契时间预警

```python
"""
基于斐波那契时间序列，预判下一个关键转折时间窗口
"""
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer
import pandas as pd

data = get_stock_data('000001', '2025-06-01', '2026-03-01',
                      provider='akshare', period='daily')
fib = FibonacciBSPAnalyzer(data)

# 获取最近一个重要低点的索引（假设已知）
# 实际使用中从 bsp_list 获取
last_key_bar = 80   # 最近重要低点的K线索引
current_bar = len(data) - 1

is_resonance, window = fib.check_time_resonance(
    start_bar=last_key_bar,
    current_bar=current_bar,
    tolerance=1
)

if is_resonance:
    date_str = str(data.index[current_bar])[:10]
    print(f"⚡ 时间共振警报！")
    print(f"  当前日期: {date_str}")
    print(f"  触发窗口: {window} 根K线后关键点")
    print(f"  建议：结合价格斐波那契位与背驰信号，优先关注入场")
else:
    elapsed = current_bar - last_key_bar
    upcoming = [w for w in [3,5,8,13,21,34,55,89] if w > elapsed]
    if upcoming:
        next_win = upcoming[0]
        remaining = next_win - elapsed
        print(f"距下一个时间窗口 ({next_win}) 还有 {remaining} 根K线")
```

---

## 十三、6级周期链自适应区间套实战（v2.1 新增）

### 示例1：全自动最优周期选择

```python
"""
自动评估各周期结构规范度，选出最优3级周期链执行区间套
无需手动指定周期
"""
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from chanlun.adaptive_period_selector import AdaptivePeriodSelector

# ── 1. 初始化（默认链B：1/5/15/60min/日/周）──
selector = AdaptivePeriodSelector(
    chain='auto',               # auto 模式：A股优先链B
    min_score_threshold=50.0,
    top_n=3,
    data_source='akshare',
)

# ── 2. 评分所有周期 ──
print("正在评估各周期缠论结构规范度...")
result = selector.select('000001')

print(f"\n各周期结构评分：")
for period, score in sorted(result['all_scores'].items(),
                             key=lambda x: x[1], reverse=True):
    bar = '█' * int(score // 5)
    print(f"  {period:6s}: {score:5.1f} {bar}")

print(f"\n推荐周期链: {' → '.join(result['recommended_chain'])}")
print(f"最优周期: {result['optimal_period']}")
print(f"选择原因: {result['reason']}")

# ── 3. 执行完整分析 ──
print("\n开始多周期区间套分析...")
full_result = selector.analyze_with_optimal('000001')

# ── 4. 输出结果 ──
chain = full_result['selected_periods']
print(f"\n{'='*50}")
print(f"分析周期链: {' → '.join(chain)}")
print(f"跨周期共振: {'✅ 是' if full_result['cross_resonance'] else '❌ 否'}")
print(f"综合建议: {full_result['recommendation']}")

for period, detail in full_result['period_details'].items():
    strong = detail.get('strong_bsp', [])
    score = detail.get('structure_score', 0)
    print(f"\n  [{period}] 结构评分: {score:.1f}")
    if strong:
        for bsp in strong[-3:]:  # 最近3个强买卖点
            print(f"    {bsp.get('type','')}: 价格 {bsp.get('price',0):.2f}"
                  f"  强度 {bsp.get('signal_strength','')}"
                  f"  止损 {bsp.get('stop_loss',0):.2f}")
```

### 示例2：手动指定链A（短线日内交易）

```python
"""
链A：1min→5min→30min→日线→周线
适合日内/超短线交易，需要精确1min/5min时机
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

# 明确使用链A
selector = AdaptivePeriodSelector(chain='A', top_n=3)
result = selector.select('000001')

print(f"链A评分结果：")
for p in ['1min', '5min', '30min', 'day', 'week']:
    score = result['all_scores'].get(p, 0)
    print(f"  {p}: {score:.1f}")

# 如果1min评分 < 30，说明1min结构太碎，建议用链B
if result['all_scores'].get('1min', 0) < 30:
    print("\n⚠️ 1min结构过于碎片化（评分<30），建议切换到链B")
    selector = AdaptivePeriodSelector(chain='B')
    result = selector.select('000001')
    print(f"切换后推荐链: {result['recommended_chain']}")
```

### 示例3：比较两条链，选择更优方案

```python
"""
同时评估链A和链B，选择整体结构更优的方案
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

symbol = '600519'   # 贵州茅台

results = {}
for chain_name in ['A', 'B']:
    sel = AdaptivePeriodSelector(chain=chain_name, top_n=3)
    r = sel.select(symbol)
    # 取推荐链3个周期的评分均值作为链质量
    avg_score = sum(
        r['all_scores'].get(p, 0) for p in r['recommended_chain']
    ) / len(r['recommended_chain'])
    results[chain_name] = {
        'chain': r['recommended_chain'],
        'avg_score': avg_score,
        'scores': r['all_scores'],
    }

print(f"链A 推荐: {results['A']['chain']}  均分: {results['A']['avg_score']:.1f}")
print(f"链B 推荐: {results['B']['chain']}  均分: {results['B']['avg_score']:.1f}")

# 选最优链
best_chain = 'A' if results['A']['avg_score'] > results['B']['avg_score'] else 'B'
print(f"\n最优链: 链{best_chain}  ({results[best_chain]['chain']})")
```

### 示例4：结构评分低时的降级处理

```python
"""
当日线评分过低（横盘整理期），自动降级寻找有结构的周期
"""
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

selector = AdaptivePeriodSelector(
    chain='B',
    min_score_threshold=55.0,   # 标准门槛
)
result = selector.select('000001')

# 检查日线评分
day_score = result['all_scores'].get('day', 0)

if day_score < 55:
    print(f"⚠️ 日线结构评分偏低: {day_score:.1f}")
    print("    日线可能处于横盘整理期，结构不规范")
    
    # 降级：用60min/15min替代日线，寻找次级别结构
    selector_fallback = AdaptivePeriodSelector(
        chain='B',
        min_score_threshold=40.0,  # 降低门槛
    )
    result2 = selector_fallback.select('000001')
    print(f"降级后推荐链: {result2['recommended_chain']}")
    print("    建议：等待日线结构成型，或在次级别操作控制仓位")
else:
    print(f"✅ 日线结构评分: {day_score:.1f}，结构规范，可正常操作")
    print(f"推荐周期链: {result['recommended_chain']}")
```

### 最优周期链操作要点

```
执行原则（三步入场法）：

Step 1. 战略层（最长周期，如日线/周线）
  → 判断大方向（多头/空头/震荡）
  → 定位中枢位置（价格在中枢内/上方/下方）
  → 计算日线斐波那契支撑/阻力位

Step 2. 战术层（中间周期，如60min）
  → 等待该周期出现背驰信号（三重验证）
  → 确认买卖点类型（一/二/三类）
  → 验证价格是否落在战略层斐波那契支撑位附近

Step 3. 执行层（最短周期，如15min/5min）
  → 等待执行层分型完成
  → 确认三要素：分型收盘价 + 价格突破 + 量能配合
  → 斐波那契时间窗口验证（可选加分项）
  → 入场，以战略层斐波那契止损位为止损

加仓条件：三个周期同时出现同向买卖点（极高胜率信号）
```
