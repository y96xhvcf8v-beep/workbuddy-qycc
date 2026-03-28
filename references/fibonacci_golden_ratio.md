# QYCC 黄金分割理论与缠论买卖点关联

> 对应扩展源码：`chanlun/extended_indicators.py` → `FibonacciLevels`  
> 新增模块：`chanlun/fibonacci_bsp.py`（集成买卖点关联逻辑）  
> 版本：v2.1.0

---

## 一、黄金分割理论基础

### 1.1 斐波那契数列与黄金比例

斐波那契数列：1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144 ...

随着数列增长，相邻两项之比趋近于**黄金比例 φ = 0.618034...**

| 关系 | 比值 | 含义 |
|------|------|------|
| F(n-1)/F(n) | 0.618 | 黄金分割（最重要） |
| F(n-2)/F(n) | 0.382 | 1 - 0.618 |
| F(n-3)/F(n) | 0.236 | 0.382 × 0.618 |
| 延伸 | 1.618 | 黄金延伸（1/0.618） |
| 延伸 | 2.618 | 黄金延伸（1.618²） |

### 1.2 在价格分析中的核心用途

```
方向   用途               典型比例
------  -----------------  ----------------------------------------
回调位  判断支撑/阻力位    0.236 / 0.382 / 0.500 / 0.618 / 0.786
延伸位  测算目标/止盈位    1.000 / 1.272 / 1.414 / 1.618 / 2.618
时间位  预判转折时间       3/5/8/13/21/34/55/89 个周期
```

---

## 二、缠论结构与黄金分割的天然契合

### 2.1 笔内回调：0.382~0.618 是有效笔的"生命线"

```
上升笔：high ──────────────────┐
                                │ 笔内回调
                         0.236  │ ← 浅回调（强势）
                         0.382  │ ← 黄金支撑（最常见买点）
                         0.500  │ ← 半程支撑
                         0.618  │ ← 深回调极限（一类买点附近）
                         0.786  │ ← 深度修复（危险区）
low   ─────────────────────────┘
```

**缠论对应**：
- 回调 0.382~0.500 → 通常是**三类买点**或**二类买点**位置
- 回调到 0.618 → 与**一类买点**（底背驰完成位）高度重合
- 回调超过 0.786 → 笔的有效性存疑，可能形成新的下跌笔

### 2.2 中枢震荡：黄金分割定义中枢内部结构

```python
# 中枢区间：[ZD, ZG]
# 中枢内部黄金划分
zhongshu_height = ZG - ZD

# 中枢内部黄金支撑（买入区）
golden_support_1 = ZG - zhongshu_height * 0.382   # 中枢上方黄金位
golden_support_2 = ZG - zhongshu_height * 0.618   # 中枢中位黄金位
golden_support_3 = ZD + zhongshu_height * 0.236   # 中枢底部黄金位

# 中枢突破后目标（延伸）
target_1 = ZG + zhongshu_height * 0.618           # 一波延伸目标
target_2 = ZG + zhongshu_height * 1.000           # 等幅延伸目标
target_3 = ZG + zhongshu_height * 1.618           # 黄金延伸目标
```

### 2.3 线段与黄金回调关系矩阵

| 线段方向 | 回调深度 | 缠论意义 | 操作建议 |
|---------|---------|---------|---------|
| 上升线段 | 0.236~0.382 | 小级别调整，趋势强 | 可追买 |
| 上升线段 | 0.382~0.500 | 正常回调，三类买点区 | **标准买点** |
| 上升线段 | 0.500~0.618 | 深回调，二类买点区 | **主要买点** |
| 上升线段 | 0.618~0.786 | 强支撑测试，一类买点附近 | 谨慎买入 |
| 上升线段 | > 0.786 | 线段可能反转为下跌 | 观望或止损 |
| 下降线段 | 0.236~0.382 | 小级别反弹，趋势弱 | 可追卖 |
| 下降线段 | 0.382~0.500 | 正常反弹，三类卖点区 | **标准卖点** |
| 下降线段 | 0.500~0.618 | 深度反弹，二类卖点区 | **主要卖点** |

---

## 三、买卖点与斐波那契精确关联

### 3.1 一类买卖点（底/顶背驰）

**一类买点**：下跌趋势末段，小级别背驰确认后的第一个买点

```
斐波那契精确区：
  - 位于整个下跌段（从起始高点到底部）的 100% 位置
  - 若下跌多段，关注每段与前段高点的 0.618 ~ 1.000 关系
  - 底部背驰 + 收盘在斐波那契支撑位附近 → 信号强度 ×1.5

判断公式：
  如果 abs(current_low - fib_support) / fib_support < 0.02（2%误差内）:
      一类买点黄金共振 = True
```

**一类卖点**：上涨趋势末段，小级别背驰确认后的第一个卖点

```
斐波那契精确区：
  - 位于前期下跌段的 1.618 或 2.618 延伸位附近
  - 价格触及黄金延伸位 + 顶背驰 → 最强卖出信号

典型位置：
  target_1 = low + (high - low) * 1.618   # 首要目标
  target_2 = low + (high - low) * 2.618   # 极限目标
```

### 3.2 二类买卖点（中枢形成后第一次回踩）

**二类买点**：第一段上涨后回调，不破前低，在黄金回调位确认

```
核心判断：
  前低 = previous_low
  前高 = previous_high（一类买点后的第一段高点）
  
  黄金回调区间 = [
      previous_high - (previous_high - previous_low) * 0.618,  # 上边界
      previous_high - (previous_high - previous_low) * 0.786,  # 下边界
  ]
  
  if current_price in 黄金回调区间 AND current_price > previous_low:
      二类买点黄金共振 = True
      信号强度 = "HIGH"
```

**二类卖点**：第一段下跌后反弹，不破前高，在黄金反弹位确认

```
黄金反弹区间 = [
    previous_low + (previous_high - previous_low) * 0.382,
    previous_low + (previous_high - previous_low) * 0.618,
]
```

### 3.3 三类买卖点（中枢第三类离开）

**三类买点**：中枢上方第一次回踩，不破中枢上轨（ZG）

```
中枢上轨黄金验证：
  entry_zone_high = ZG + (ZG - ZD) * 0.236   # 最佳入场上限
  entry_zone_low  = ZG - (ZG - ZD) * 0.146   # 最佳入场下限（ZG附近）

  if entry_zone_low <= current_price <= entry_zone_high:
      三类买点黄金验证 = True
      止损位 = ZG - (ZG - ZD) * 0.382   # 破此止损
```

---

## 四、斐波那契时间序列与缠论节奏

### 4.1 斐波那契时间窗口

在缠论结构中，转折点往往出现在以关键位为起点的斐波那契时间窗口内：

```python
FIB_TIME_WINDOWS = [3, 5, 8, 13, 21, 34, 55, 89]  # K线根数

def fibonacci_time_alert(start_bar_index: int, current_bar_index: int) -> bool:
    """
    判断当前是否处于斐波那契时间窗口
    start_bar_index: 上一个重要低点/高点的K线索引
    """
    elapsed = current_bar_index - start_bar_index
    for fib_n in FIB_TIME_WINDOWS:
        if abs(elapsed - fib_n) <= 1:  # ±1根容差
            return True, fib_n
    return False, None
```

### 4.2 时间+价格双重共振

| 条件 | 信号强度 |
|------|---------|
| 仅价格触及黄金位 | 中 |
| 仅时间处于斐波那契窗口 | 弱 |
| 价格+时间双重共振 | **强（建议重仓）** |
| 价格+时间+背驰三重共振 | **极强（最高优先级）** |

---

## 五、FibonacciBSP 模块 API

### 5.1 核心类

```python
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

analyzer = FibonacciBSPAnalyzer(
    df,                          # OHLCV DataFrame
    fib_levels=[0.236, 0.382, 0.500, 0.618, 0.786, 1.000, 1.272, 1.618, 2.618],
    time_window_tolerance=1,     # 时间窗口容差（±N根）
    price_tolerance=0.02,        # 价格容差（2%）
)
```

### 5.2 计算回调位

```python
# 基于笔计算斐波那契回调位
fib_levels = analyzer.calc_retracement(
    swing_high=high_price,   # 摆动高点
    swing_low=low_price,     # 摆动低点
    direction='down',        # 'up'（上涨后回调）| 'down'（下跌后反弹）
)

# 返回示例：
# {
#   '0.236': 45.2,
#   '0.382': 43.8,
#   '0.500': 42.5,
#   '0.618': 41.2,
#   '0.786': 39.5,
#   '1.000': 37.0,    # 等幅回调
# }
```

### 5.3 计算延伸目标位

```python
fib_extensions = analyzer.calc_extension(
    swing_high=high_price,
    swing_low=low_price,
    direction='up',   # 'up'（上涨目标）| 'down'（下跌目标）
)

# 返回示例：
# {
#   '1.000': 52.0,
#   '1.272': 54.8,
#   '1.414': 56.2,
#   '1.618': 58.3,
#   '2.618': 68.5,
# }
```

### 5.4 买卖点斐波那契共振验证

```python
# 验证买点是否落在斐波那契支撑位
result = analyzer.verify_bsp_with_fib(
    bsp_price=current_price,         # 买卖点价格
    bsp_type='buy_1',                # 'buy_1'|'buy_2'|'buy_3'|'sell_1'|'sell_2'|'sell_3'
    swing_high=ref_high,             # 参考高点
    swing_low=ref_low,               # 参考低点
    bar_index=current_bar,           # 当前K线索引
    swing_start_bar=swing_start,     # 摆动起始K线索引（用于时间验证）
)

# 返回：
# {
#   'fib_resonance': True,           # 是否斐波那契共振
#   'nearest_level': '0.618',        # 最近的斐波那契位
#   'distance_pct': 0.008,           # 与斐波那契位的距离百分比
#   'time_resonance': True,          # 是否时间窗口共振
#   'time_window': 21,               # 触发的时间窗口
#   'signal_strength': 'EXTREME',    # EXTREME/HIGH/MEDIUM/LOW
#   'suggested_stop_loss': 40.8,     # 建议止损位
#   'suggested_target': [52.0, 58.3],# 建议目标位列表
# }
```

### 5.5 中枢黄金目标位

```python
# 计算中枢突破后的黄金目标位
targets = analyzer.calc_zhongshu_targets(
    zd=zhongshu_bottom,   # 中枢下轨
    zg=zhongshu_top,      # 中枢上轨
    direction='up',       # 突破方向
)

# 返回：
# {
#   'conservative': 52.0,    # 保守目标（+100%中枢高度）
#   'primary': 54.8,         # 主要目标（+127.2%）
#   'golden': 58.3,          # 黄金目标（+161.8%）
#   'extreme': 68.5,         # 极限目标（+261.8%）
#   'stop_loss': 43.6,       # 止损位（-38.2%中枢高度）
# }
```

### 5.6 完整分析流程

```python
from chanlun import ChanLunAnalyzerEnhanced, TradingPointsRecognizer
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

# 1. 缠论分析
chan = ChanLunAnalyzerEnhanced(df)
chan.process()
tp = TradingPointsRecognizer(chan)
bsp_list = tp.get_all_bsp()

# 2. 斐波那契初始化
fib = FibonacciBSPAnalyzer(df)

# 3. 对每个买卖点进行黄金分割验证
enhanced_bsp = []
for bsp in bsp_list:
    # 找参考摆动高低点
    ref_high, ref_low = fib.find_swing_points(bsp['bar_index'])
    
    # 验证共振
    fib_result = fib.verify_bsp_with_fib(
        bsp_price=bsp['price'],
        bsp_type=bsp['type'],
        swing_high=ref_high,
        swing_low=ref_low,
        bar_index=bsp['bar_index'],
        swing_start_bar=bsp['bar_index'] - 34,  # 估算摆动起点
    )
    
    enhanced_bsp.append({
        **bsp,
        'fib_resonance': fib_result['fib_resonance'],
        'fib_level': fib_result['nearest_level'],
        'signal_strength': fib_result['signal_strength'],
        'stop_loss': fib_result['suggested_stop_loss'],
        'targets': fib_result['suggested_target'],
    })

# 4. 筛选强度 >= HIGH 的买卖点
strong_bsp = [b for b in enhanced_bsp if b['signal_strength'] in ('EXTREME', 'HIGH')]
```

---

## 六、黄金分割可视化标注

### 6.1 在缠论图表上叠加斐波那契线

```python
from chanlun import ChanLunPlotter
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

plotter = ChanLunPlotter(chan_analyzer)
fib = FibonacciBSPAnalyzer(df)

# 计算最近一段完整笔的斐波那契回调位
recent_bi = chan_analyzer.get_bi_list()[-2]  # 取倒数第二笔（已完成）
fib_dict = fib.calc_retracement(
    swing_high=recent_bi['high'],
    swing_low=recent_bi['low'],
    direction='up' if recent_bi['direction'] == 'down' else 'down'
)

# 叠加到图表
fig = plotter.plot(
    title='缠论+斐波那契分析',
    fib_levels=fib_dict,                    # 斐波那契水平线
    show_targets=True,                       # 显示目标位
    highlight_fib_bsp=True,                  # 高亮斐波那契共振买卖点
)
```

### 6.2 输出格式示例

```
╔══════════════════════════════════════════════════╗
║  600519 日线  斐波那契买卖点分析                   ║
╠══════════════════════════════════════════════════╣
║  参考区间：1688.0 ~ 1498.0（近期下跌笔）           ║
╠══════════════════════════════════════════════════╣
║  关键回调位：                                      ║
║    0.236 → 1533.2  （浅回调，趋势强区间）          ║
║    0.382 → 1560.3  ★（主要支撑，标准买点区）       ║
║    0.500 → 1593.0  ☆（中性支撑）                  ║
║  ▶ 0.618 → 1625.7  ★★（当前价格触及！深度支撑）   ║
║    0.786 → 1637.4  （危险区，接近止损位）          ║
╠══════════════════════════════════════════════════╣
║  延伸目标位：                                      ║
║    1.618 → 1995.2  黄金目标                       ║
║    2.618 → 2185.4  极限目标                       ║
╠══════════════════════════════════════════════════╣
║  买卖点黄金共振评估：                              ║
║    当前位置：二类买点区（0.618回调 + 缠论背驰）     ║
║    信号强度：★★★★ EXTREME                        ║
║    建议止损：1610.0（0.786位下方）                 ║
║    建议目标：1995.2 / 2185.4                      ║
╚══════════════════════════════════════════════════╝
```

---

## 七、实战使用口诀

```
一类买点寻底部：
  618下方背驰现，黄金时间窗口到，三要素全满足，满仓可入场。

二类买点看回踩：
  一段上涨后回调，618~786区间，不破前低是关键，黄金支撑加仓好。

三类买点中枢上：
  突破中枢上轨后，回踩上轨黄金位，236之内算正常，破中枢则止损。

目标位怎么定：
  保守目标100%，主要目标127%，黄金目标618延，极限目标261.8%。

时间共振加分项：
  3/5/8/13/21/34，距上一个关键点，数根K线验时间，价时双共振最强。
```

---

## 八、黄金分割与六维共振整合

在六维共振评分体系中，斐波那契作为**结构定位维度**加入：

```python
# 修改后的六维共振权重（含斐波那契）
SIX_DIMENSION_WEIGHTS_V2 = {
    'macd':        0.22,   # MACD动能（从25%降至22%）
    'bias':        0.18,   # BIAS偏离（从20%降至18%）
    'volume':      0.18,   # 量能（从20%降至18%）
    'bollinger':   0.12,   # 布林带（从15%降至12%）
    'rsi':         0.12,   # RSI（从15%降至12%）
    'fibonacci':   0.10,   # 黄金分割新增（+10%）
    'multi_period':0.08,   # 多周期（从5%升至8%）
}

# 斐波那契维度评分逻辑
def score_fibonacci_dimension(fib_result: dict) -> float:
    """返回 0~100 分"""
    base = {
        'EXTREME': 95,
        'HIGH':    80,
        'MEDIUM':  60,
        'LOW':     35,
        None:       0,
    }.get(fib_result.get('signal_strength'), 0)
    
    # 时间共振额外加分
    if fib_result.get('time_resonance'):
        base = min(100, base + 10)
    
    return float(base)
```
