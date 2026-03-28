# QYCC 缠论理论与算法实现细节

> 对应源码：`C:\Users\52234\CodeBuddy\20260315183048\chanlun_python\chanlun\`

---

## 一、K线预处理：包含关系处理（`chanlun_core_enhanced.py`）

### 理论定义

相邻两根 K 线若一根完全包含另一根（高低价范围重叠），须按趋势方向合并，否则会产生假分型。

| 趋势方向 | 合并规则 |
|---------|---------|
| 上升趋势 | 取两者最高点的最大值、最低点的最大值（高高合并） |
| 下降趋势 | 取两者最高点的最小值、最低点的最小值（低低合并） |

### 算法实现

```
输入：原始K线序列 klines
输出：处理后K线序列 processed

FOR i = 1 TO len(klines)-1:
    prev = processed[-1]
    curr = klines[i]

    IF curr.high <= prev.high AND curr.low >= prev.low:   # 当前被前一根包含
        IF 当前趋势 == UP:
            prev.high = max(prev.high, curr.high)
            prev.low  = max(prev.low,  curr.low)
        ELSE:
            prev.high = min(prev.high, curr.high)
            prev.low  = min(prev.low,  curr.low)
        # 不推入 processed，继续循环

    ELIF curr.high >= prev.high AND curr.low <= prev.low: # 当前包含前一根
        # 同上处理

    ELSE:
        processed.append(curr)
```

### ATR 计算（增强版）

```python
ATR(n) = EMA(TR, n)
TR = max(high-low, |high-prev_close|, |low-prev_close|)
```

分型振幅 < `min_atr_ratio × ATR(14)` 时，该分型被过滤。

---

## 二、分型识别算法（`chanlun_core.py`）

### 基础定义

经包含关系处理后，三根连续 K 线（i-1, i, i+1）：

- **顶分型**：`high[i] > high[i-1]` 且 `high[i] > high[i+1]`
- **底分型**：`low[i] < low[i-1]` 且 `low[i] < low[i+1]`

### 严格性参数

| 参数 | 说明 |
|------|------|
| `bi_fx_check='strict'` | 顶底分型之间必须有不少于 1 根独立 K 线（不含包含关系） |
| `bi_fx_check='loss'` | 宽松模式，仅要求方向相反 |

### 增强版额外校验（`FenXingValidator`）

1. **ATR 比率过滤**：分型振幅 / ATR < `min_atr_ratio` → 无效
2. **时间窗口限制**：与前一有效分型间距 < `min_kline_gap`（默认5）→ 无效
3. **成交量验证**（可选）：分型K线成交量 < 均量 × 50% → 无效
4. **假K线检测**：K线实体 < 振幅 × 50%（实线被上下影线双向穿越）→ 可疑，打折置信度

---

## 三、笔识别算法（`chanlun_core.py`）

### 笔的构成条件（硬性规则）

1. 一个顶分型和一个底分型之间（方向：顶→底为下降笔，底→顶为上升笔）
2. 两分型之间**不存在更高的顶分型（下降笔）或更低的底分型（上升笔）**
3. 两分型之间包含的原始 K 线数 ≥ 5（不含两端分型的K线）

### `bi_end_mode` 参数

| 模式 | 说明 |
|------|------|
| `'3'`（标准） | 笔的终结：出现反向分型即终结当前笔 |
| `'4'`（1+1终结） | 笔的终结：需要两个相邻的反向分型确认 |

### 增强版增加

- 笔的 MACD 面积计算：`bi.macd_area = Σ |MACD_histogram| over bi`
- 笔的 MACD 斜率计算：线性回归斜率

---

## 四、线段识别算法（`chanlun_core.py`）

### 线段的构成条件

1. 至少由 **3 笔**构成（同向延伸）
2. 第 1、3 笔有重叠区间（价格层面），或第 3 笔突破第 1 笔的极值

### 线段延伸条件

当第 4、5、6、... 笔继续同向延伸时，线段继续延长，直到：
- 出现**特征序列分型**（反向线段的起点特征）
- 或某反向笔突破了线段起点

### `bi_end_mode='3'` vs `'4'` 对线段的影响

- `'3'`：笔更短，线段识别更灵敏，适合短线
- `'4'`：笔更长，线段识别更稳定，减少误判，适合中长线

---

## 五、中枢识别算法（`chanlun_core.py`）

### 中枢定义

笔级别中枢（level=1）：在一组连续的笔中，至少 3 笔的高低点区间有公共重叠部分。

```
ZD（中枢下沿）= max(所有笔的最低点) 的前三笔的最大值
ZG（中枢上沿）= min(所有笔的最高点) 的前三笔的最小值

有效中枢：ZD < ZG（有真实重叠区间）
```

### 中枢扩张

当后续笔仍在 [ZD, ZG] 区间内运动时，中枢扩张（吸收更多笔）；当某笔完全突破 ZG 或 ZD 后，中枢结束。

### 增强版验证规则（`ZhongShuValidator`）

| 验证项 | 阈值 | 说明 |
|--------|------|------|
| 重叠区间大小 | `overlap_ratio ≥ 0.01` | 过小则为噪声中枢 |
| K线数量 | `kline_count ≥ 7` | 过短为单日脉冲 |
| 中枢凝聚度 | `cohesion ≥ 0.6` | 收盘价在中枢范围内的K线占比 |

**凝聚度计算**：
```
cohesion = count(close ∈ [ZD, ZG]) / total_klines_in_zhongshu
```

---

## 六、背驰检测算法

### 6.1 MACD 面积背驰（`divergence_detector.py`）

**核心公式**：
```
Area = Σ |MACD_histogram[i]| for i in [start_bi, end_bi]
area_ratio = Area_current / Area_previous
若 area_ratio < area_threshold（默认 0.85）→ 面积背驰成立
```

### 6.2 MACD 斜率背驰

```
对 MACD 红绿柱序列做线性回归，取斜率绝对值
slope_ratio = |slope_current| / |slope_previous|
若 slope_ratio < slope_threshold（默认 0.90）→ 斜率背驰成立
```

### 6.3 BIAS 背驰验证（`bias_indicator.py`）

BIAS（乖离率）= (收盘价 - MA_n) / MA_n × 100%

**背驰验证逻辑**：
- 顶背驰：价格新高，但 BIAS_12 低于前一高点的 BIAS_12
- 底背驰：价格新低，但 BIAS_12 高于前一低点的 BIAS_12（负值绝对值更小）

**多周期共振**：BIAS_6、BIAS_12、BIAS_24 同时超阈值，则共振强度更高。

### 6.4 成交量背离验证（`volume_analyzer.py`）

```
顶背驰 VOL 特征：price_new_high 且 volume_ratio < 0.9（缩量）
底背驰 VOL 特征：price_new_low 且 (volume_ratio[-2] < 0.6 → volume_ratio[-1] > 1.5)（缩量后放量）
```

### 6.5 四重验证综合置信度（`comprehensive_divergence.py`）

```
confidence = (
    macd_area_score   × 0.30 +
    macd_slope_score  × 0.20 +
    bias_score        × 0.30 +
    bias_multi_period × 0.10 +
    volume_score      × 0.10
)

强度等级：
    ≥ 0.85 → 极强
    ≥ 0.70 → 强
    ≥ 0.50 → 中等
    ≥ 0.30 → 弱
    < 0.30 → 无效
```

---

## 七、信号验证算法（`signal_validator.py`）

### 三要素验证流程

```
Step 1: 分型收盘价确认
    底分型：收盘价须接近当日低点（看多意愿强）
    结果：通过/不通过 → 不通过直接返回 validated=False

Step 2: 价格突破确认
    在 confirmation_bars（默认3）根后续K线内：
    买入：所有K线收盘价 ≥ 分型收盘价 × (1 - price_break_ratio)
    卖出：所有K线收盘价 ≤ 分型收盘价 × (1 + price_break_ratio)
    结果：通过/不通过

Step 3: 量能配合验证
    当日成交量 ≥ 过去20日均量 × volume_ratio
    通过：基础 confidence = 0.85
    不通过：基础 confidence = 0.50（降低，但不直接失效）

Step 4: 宏观方向修正
    顺势（上升趋势中买入 or 下降趋势中卖出）：confidence × 1.2（上限0.95）
    逆势（上升趋势中卖出 or 下降趋势中买入）：confidence × 0.6 + 描述注明"谨慎"
    中性：confidence 不变
```

---

## 八、BIAS 优化中枢算法（`bias_zhongshu_optimizer.py`）

### 三类中枢 BIAS 对应关系

```
短线中枢（SHORT）：由 BIAS_6 量化边界
    上沿：BIAS_6 连续 N 次触及并回落的最高值
    下沿：BIAS_6 连续 N 次触及并反弹的最低值

中线中枢（MEDIUM）：由 BIAS_12 量化边界
长线中枢（LONG）：由 BIAS_24 量化边界
```

### 中枢稳定性评估

```
stability = (1 - price_volatility / avg_price) × confirm_count_weight
confirm_count_weight：触及边界次数越多，稳定性越高（上限1.0）
```

### 突破信号逻辑

```
向上突破：close > upper_bias 对应的价格 × (1 + 0.003)，且持续 2 根K线以上
向下跌破：close < lower_bias 对应的价格 × (1 - 0.003)，且持续 2 根K线以上
```

---

## 九、六维共振评分算法（`six_dimension_resonance.py`）

### 各维度评分规则

#### MACD 维度（权重 25%）
```
基础分：
    DIF > DEA 且 MACD > 0 → 60分（多头排列）
    DIF 上穿 DEA           → +20分（金叉）
    MACD 底背驰确认        → +20分
    顶背驰（卖出时）        → 60 + 20 + 20 = 100
```

#### BIAS 维度（权重 20%）
```
BIAS_6 触及买入阈值（如 ≤-5%） → 40分
BIAS_12 触及阈值               → +30分
BIAS_24 触及阈值               → +30分
多周期同时触及 = 100分（极强信号）
```

#### 量能维度（权重 20%）
```
volume_ratio > 1.5 → 100分
volume_ratio 1.2~1.5 → 70分
volume_ratio < 1.0 → 30分（缩量，弱信号）
```

#### 布林带维度（权重 15%）
```
price ≤ 下轨 (BELOW_LOWER) → 100分（超跌）
price 靠近下轨 (NEAR_LOWER) → 70分
price 在中轨 (MIDDLE)       → 50分
price 靠近上轨 (NEAR_UPPER) → 30分（超买）
price ≥ 上轨 (ABOVE_UPPER) → 0分（极度超买，不宜买入）

挤压状态 EXTREME_SQUEEZE + 方向确认 → +15分
```

#### RSI 维度（权重 15%）
```
RSI < 30（超卖） → 80分
RSI < 20（极端超卖） → 100分
RSI > 70（超买） → 20分（买入时减分）
RSI 30~50（中性偏空） → 50分
```

#### 多周期维度（权重 5%）
```
三周期共振（5m+30m+1d 均同向） → 100分
两周期共振 → 60分
单周期     → 20分
```

### 最终评分

```
total_score = Σ (dimension_score × weight)

评级：
    ≥ 85 → A+（满仓参考，置信度极高）
    ≥ 75 → A（七成仓位）
    ≥ 65 → B+（四成仓位）
    ≥ 55 → B（二成仓位）
    < 55 → C（空仓观望）
```

---

## 十、多周期区间套算法（`multi_period_resonance.py`）

### 三级联动逻辑

```
Level 1（战略层）：日线
    → 判断当前中枢位置与趋势方向
    → 仅当日线方向明确时才进行中层分析

Level 2（战术层）：30分钟
    → 在日线方向确认的情况下
    → 识别 30 分钟级别的背驰结构
    → 仅当30分钟背驰出现时才进行操作层分析

Level 3（操作层）：5分钟
    → 在 30 分钟背驰确认的基础上
    → 寻找 5 分钟级别的精确入场分型
    → 触发实际交易信号
```

### 强共振买入条件（三级全中）

| 级别 | 条件 |
|------|------|
| 日线 | `BIAS_24 ∈ [+8%, +12%]`（健康上涨区间，未过热） |
| 30分钟 | MACD 顶背驰 且 `BIAS_12 > +6.5%` |
| 5分钟 | 出现底分型 且 `BIAS_6 < -3%`（短线超卖回调） |

### `ResonanceMode` 参数说明

| 模式 | 说明 |
|------|------|
| `AUTO` | 自动根据市场状态选择严格或宽松判断 |
| `STRICT` | 三级全部达标才触发 |
| `LOOSE` | 两级达标即可触发（信号较多，假信号率偏高） |

---

## 十一、六层共振体系算法（`multi_layer_resonance.py`）

### 六层分工与指标配置

```
┌─ 战略层（周线）─────────────────────────────────────────────────┐
│  ADX > 25 → 趋势确认                                            │
│  OBV 上升 → 资金净流入                                          │
│  CCI > 100 或 CCI < -100 → 极端行情识别                        │
├─ 战术层（日线）─────────────────────────────────────────────────┤
│  中枢位置（上方/内部/下方）                                      │
│  布林带位置（NEAR_LOWER 超卖 / NEAR_UPPER 超买）                │
│  斐波那契回调位支撑（0.382/0.618）                               │
├─ 执行层（60分钟）────────────────────────────────────────────────┤
│  MACD 背驰确认                                                   │
│  BIAS 阈值触及                                                   │
│  买卖点识别（一/二/三买）                                        │
├─ 验证层（15分钟）────────────────────────────────────────────────┤
│  KDJ 低位金叉（K<20 时 K 上穿 D）                              │
│  RSI 超卖 + BIAS 协同                                            │
├─ 风控层（5分钟）─────────────────────────────────────────────────┤
│  量比 > 1.5（放量确认）                                          │
│  底分型形成 + 收盘价确认                                         │
│  均线系统（MA5 > MA10 > MA20 多头排列）                          │
└─ 综合层（多周期合并）────────────────────────────────────────────┘
   上述五层中 4 层及以上同时确认 → 最强信号 A+
   3 层确认 → A
   2 层确认 → B+
   1 层确认 → B
   0 层确认 → C
```

### 止损价位计算

```
买入情景：
    entry_price = 当前收盘价
    target_price = 最近中枢上沿 × 1.05（或斐波那契 1.618 延伸位）
    stop_loss = 最近中枢下沿 × 0.97（中枢下沿下方3%）

卖出情景：
    target_price = 最近中枢下沿 × 0.95
    stop_loss = 最近中枢上沿 × 1.03
```

---

## 十二、参数优化算法（`parameter_optimizer.py`）

### 网格搜索（GridSearchOptimizer）

```
对所有参数的笛卡尔积全量枚举
时间复杂度：O(N₁ × N₂ × ... × Nₖ)（参数维度乘积）
适用：≤ 4 个参数，或需精确穷举
```

### 遗传算法（GeneticOptimizer）

```
种群初始化 → 适应度评估 → 选择（轮盘赌）→ 交叉（单点交叉）→ 变异（随机扰动）
精英保留：每代保留前 elite_size 个最优个体
收敛判断：generations 代后取历史最优

参数：
    population_size = 50（种群大小）
    generations     = 100（迭代代数）
    mutation_rate   = 0.1（变异概率）
    crossover_rate  = 0.8（交叉概率）
    elite_size      = 5（精英保留数）
```

### 贝叶斯优化（BayesianOptimizer）

```
1. 随机初始化 n_random_starts 个点
2. 用高斯过程拟合已知点 → 建立代理模型
3. 计算 EI（Expected Improvement）：EI = (μ - f*) × Φ(z) + σ × φ(z)
   μ = 预测均值，σ = 预测标准差，f* = 当前最优值
   z = (μ - f*) / σ
4. 选择 EI 最大的候选点进行真实评估
5. 重复 2~4 直到 n_calls 次评估完毕

核心优势：在评估代价高的场景下，用极少次数收敛到接近全局最优
```

### 滚动验证（WalkForwardValidator）

```
将全量数据均分为 n_windows 份：
    训练窗口 i：[i*size, (i+1)*size]
    验证窗口 i：[(i+1)*size, (i+2)*size]

对每个训练窗口：
    1. 在训练期内做参数优化
    2. 用最优参数在验证期内运行
    3. 记录验证期收益率/回撤/胜率

一致性评分 = 1 - CV（变异系数）
CV = std(returns) / mean(returns)
```

### 稳健性测试（RobustnessTester）

```
对每个参数 p，做 ±perturbation（默认10%）扰动：
    稳健性(p) = 1 - (|score(p+) - score(base)| + |score(p-) - score(base)|) / (2 × |score(base)|)

稳健性 < 0.7 的参数为"敏感参数"，需谨慎使用
整体稳健性 = 所有参数稳健性的均值
```

---

## 十三、走势预测算法（`advanced_features.py`）

### 多因子叠加评分

```
基础置信度 = 0.5

因子1：最新线段方向
    UP   → +0.2，direction="up"
    DOWN → +0.2，direction="down"

因子2：价格与中枢的位置关系
    在中枢上方 → +0.15，看多
    在中枢下方 → +0.15，看空
    在中枢内部 → -0.10，可能盘整

因子3：买卖点数量对比
    买点多于卖点 → +0.1
    卖点多于买点 → -0.1

因子4：MACD 排列
    DIF > DEA 且 MACD > 0 → +0.1（多头排列）
    DIF < DEA 且 MACD < 0 → -0.1（空头排列）

最终置信度 = clip(base_confidence, 0.1, 0.9)
```

### 目标价位计算

```
看多情景：
    price_target = 最近中枢上沿 × 1.05
    stop_loss    = 最近中枢下沿 × 0.98

看空情景：
    price_target = 最近中枢下沿 × 0.95
    stop_loss    = 最近中枢上沿 × 1.02
```

---

## 十四、五大常见误区与解决方案

（源自 `PITFALLS_SUMMARY.md`）

### 误区一：跨级别混淆
❌ 历史走势用大级别，近期走势用小级别递归，然后拼接  
✅ 整个分析过程使用同一 A0 级别，用 `MultiLevelAnalyzer` 管理多级别

### 误区二：结构识别错误
❌ 不做 K 线包含关系处理，直接用原始 K 线识别分型  
✅ 使用 `ChanLunAnalyzerEnhanced` + `StructureValidator` 双重保障

❌ 只看顶底三根K线，忽略分型间距和成交量  
✅ `FenXingValidator(min_kline_gap=5, volume_required=True)`

❌ 任何重叠就画中枢，不判断扩张是否结束  
✅ `ZhongShuValidator(min_kline_count=7, min_cohesion=0.6)`

### 误区三：信号应用误区
❌ 分型刚出现就立刻入场  
✅ 等待 `SignalValidator.validate_buy_1()` 三要素全部通过（最少等 3 根K线）

❌ 逆大势操作，忽视宏观方向  
✅ `macro_direction` 参数传入大周期判断方向

❌ 过度依赖工具，忽视量能  
✅ `volume_ratio` 参数控制量能验证门槛

### 误区四：参数优化陷阱
❌ 追求"最优参数"，过度拟合历史  
✅ 使用 `WalkForwardValidator` 滚动验证 + `RobustnessTester` 稳健性检验

❌ 忽视市场波动率变化  
✅ 使用 `MarketDetector` 自动识别市场状态，配套不同参数集

### 误区五：工具依赖症
❌ 工具分析结果占决策比重超过 60%  
✅ 工具信号为辅，最多 60% 权重；设置失效预案（连续 3 次错误后暂停该指标）

---

## 十五、黄金分割理论：斐波那契与缠论买卖点算法（v2.1 新增）

### 15.1 核心比例体系

```
黄金比例 φ = 0.618034...（相邻斐波那契数之比的极限）

回调位系列（常用）：0.236 | 0.382 | 0.500 | 0.618 | 0.786
延伸位系列（常用）：1.000 | 1.272 | 1.414 | 1.618 | 2.618
时间序列：3 | 5 | 8 | 13 | 21 | 34 | 55 | 89 根K线
```

### 15.2 回调位计算算法

```
给定摆动高点 H、摆动低点 L（下跌回调场景，以低点为基准向上回调）：

fib_level(ratio) = L + (H - L) × ratio

示例（H=75.0, L=42.0）：
  0.382 → 42.0 + 33.0 × 0.382 = 54.61
  0.618 → 42.0 + 33.0 × 0.618 = 62.39
```

### 15.3 延伸位计算算法

```
给定摆动高点 H、摆动低点 L（上涨延伸场景，以高点为基准向上延伸）：

fib_extension(ratio) = L + (H - L) × ratio

其中 ratio > 1.0（如 1.618、2.618）

示例（H=75.0, L=42.0）：
  1.618 → 42.0 + 33.0 × 1.618 = 95.39
  2.618 → 42.0 + 33.0 × 2.618 = 128.39
```

### 15.4 缠论买卖点与斐波那契精确关联

**一类买点（底背驰）对应位置**

```
方法：从本段下跌起始高点到背驰底部低点，计算比例

条件：
  current_low ≈ L（本段下跌低点）
  MACD 背驰确认
  如果 L 距前一段下跌的 H 的比例 ∈ [0.618, 1.000] → 强一类买点
```

**二类买点（第一次回调不破前低）对应位置**

```
参考区间：
  H1 = 一类买点后第一段上涨的高点
  L0 = 前一类买点的低点

  golden_zone_high = H1 - (H1 - L0) × 0.382
  golden_zone_low  = H1 - (H1 - L0) × 0.786

  if golden_zone_low ≤ current_price ≤ golden_zone_high:
      斐波那契共振 = True（最常见区间：0.500~0.618）
```

**三类买点（中枢突破后回踩）对应位置**

```
ZG = 中枢上轨
ZD = 中枢下轨
H  = 中枢高度 = ZG - ZD

  best_entry_zone = [ZG, ZG + H × 0.236]   # 不离中枢太远

  if ZG ≤ current_price ≤ ZG + H × 0.236:
      三类买点黄金区 = True
  止损位 = ZG - H × 0.382                   # 破此止损离场
```

**一类卖点（顶背驰）延伸目标**

```
从最近一段完整上升笔的低点 L_ref、高点 H_ref 计算延伸：
  target_1 = L_ref + (H_ref - L_ref) × 1.618
  target_2 = L_ref + (H_ref - L_ref) × 2.618

  顶背驰发生在 target_1 附近 → 强卖出信号
```

### 15.5 时间共振算法

```python
FIB_TIME_WINDOWS = [3, 5, 8, 13, 21, 34, 55, 89]

def check_time_resonance(start_bar: int, current_bar: int, tolerance: int = 1) -> tuple:
    """
    检查当前K线是否处于斐波那契时间窗口内
    返回 (is_resonance: bool, matched_window: int)
    """
    elapsed = current_bar - start_bar
    for win in FIB_TIME_WINDOWS:
        if abs(elapsed - win) <= tolerance:
            return True, win
    return False, 0
```

### 15.6 价格共振判定

```python
def check_price_resonance(current_price: float, fib_levels: dict,
                           tolerance: float = 0.02) -> tuple:
    """
    检查价格是否与某个斐波那契位共振（距离 ≤ tolerance × 价格）
    返回 (is_resonance: bool, nearest_level: str, distance_pct: float)
    """
    best_level = None
    best_dist = float('inf')
    for level_name, level_price in fib_levels.items():
        dist = abs(current_price - level_price) / level_price
        if dist < best_dist:
            best_dist = dist
            best_level = level_name
    if best_dist <= tolerance:
        return True, best_level, best_dist
    return False, best_level, best_dist
```

### 15.7 综合信号强度判定

```
信号强度 = f(价格共振, 时间共振, 背驰确认)

EXTREME = 价格共振 AND 时间共振 AND 背驰确认（三者全中）
HIGH    = 价格共振 AND（时间共振 OR 背驰确认）（两项中一）
MEDIUM  = 仅价格共振（距斐波那契位 ≤ 2%）
LOW     = 价格未共振但接近（2%~5% 范围内）
```

### 15.8 中枢目标位算法

```python
def calc_zhongshu_targets(zd: float, zg: float, direction: str) -> dict:
    """计算中枢突破后的斐波那契目标位"""
    h = zg - zd   # 中枢高度
    if direction == 'up':
        return {
            'conservative': zg + h * 1.000,   # 等幅延伸
            'primary':      zg + h * 1.272,   # 黄金延伸1
            'golden':       zg + h * 1.618,   # 黄金延伸2（主要目标）
            'extreme':      zg + h * 2.618,   # 极限延伸
            'stop_loss':    zg - h * 0.382,   # 止损（回踩中枢后此位撤退）
        }
    else:  # down
        return {
            'conservative': zd - h * 1.000,
            'primary':      zd - h * 1.272,
            'golden':       zd - h * 1.618,
            'extreme':      zd - h * 2.618,
            'stop_loss':    zd + h * 0.382,
        }
```

---

## 十六、自适应多周期评分算法（v2.1 新增）

### 16.1 周期结构规范度评分（总分100）

```python
def score_period_structure(analyzer, df: pd.DataFrame, period: str) -> float:
    """
    5维度评分，判断某周期的缠论结构是否规范
    """
    score = 0.0

    # 维度1：笔质量（30分）
    # 标准：笔平均长度/ATR 倍数在 [2, 8] 区间为满分
    bi_list = analyzer.get_bi_list()
    if len(bi_list) >= 5:
        atr = df['high'].rolling(14).max() - df['low'].rolling(14).min()
        atr_val = atr.iloc[-1] if not atr.empty else 0
        avg_bi_len = np.mean([b.get('length', 0) for b in bi_list])
        ratio = avg_bi_len / atr_val if atr_val > 0 else 0
        if 2 <= ratio <= 8:      score += 30
        elif 1 <= ratio < 2 or 8 < ratio <= 12: score += 18
        else:                    score += 5

    # 维度2：数据充足性（20分）
    MIN_BARS = {
        '1min': 240, '5min': 120, '15min': 100,
        '30min': 80, '60min': 60, 'day': 60, 'week': 40
    }
    required = MIN_BARS.get(period, 60)
    score += 20 * min(len(df) / required, 1.0)

    # 维度3：中枢完整性（20分）
    # 标准：每个中枢平均含6笔为满分
    zhongshu = analyzer.get_zhongshu_list()
    if zhongshu:
        avg_bi_per_zs = np.mean([
            len(zs.get('bi_list', [])) for zs in zhongshu
        ])
        score += 20 * min(avg_bi_per_zs / 6.0, 1.0)

    # 维度4：结构验证通过率（20分）
    try:
        from chanlun.structure_validator import StructureValidator
        v = StructureValidator(analyzer)
        report = v.validate_all()
        pass_rate = report.get('pass_rate', 0.5)
        score += 20 * pass_rate
    except Exception:
        score += 10  # 无法验证，给中间分

    # 维度5：分型有效率（10分）
    fx_list = analyzer.get_fen_xing_list()
    total_fx = len(fx_list)
    valid_fx = sum(1 for fx in fx_list if fx.get('valid', True))
    if total_fx > 0:
        score += 10 * (valid_fx / total_fx)

    return round(score, 2)
```

### 16.2 最优周期链选择算法

```
输入：period_scores = {'1min': 18.5, '5min': 42.3, '15min': 63.1,
                       '60min': 76.2, 'day': 88.5, 'week': 71.0}

步骤1：过滤分数 < 50 的周期
        过滤后：{'15min': 63.1, '60min': 76.2, 'day': 88.5, 'week': 71.0}

步骤2：按周期时间长度从大到小排序
        有序：['week', 'day', '60min', '15min']

步骤3：取3个（首/中/尾 = 战略/战术/执行）
        len(有序) = 4 → mid = 2
        chain = ['week', '60min', '15min']  ← 战略/战术/执行

步骤4：验证链的可行性（各层周期比例合理）
        week : 60min ≈ 24:1（合理）
        60min : 15min = 4:1（合理）
        → 输出 ['week', '60min', '15min']

注：若过滤后 < 2 个周期，降低阈值到 40 重试；
    若仍不足，输出评分最高的 2 个周期（最小可用）
```

### 16.3 链的适用性判断

```python
PERIOD_ORDER = ['week', 'day', '60min', '30min', '15min', '5min', '1min']

def is_valid_chain(chain: list) -> bool:
    """
    验证周期链是否合理（相邻层级比例不超过 60:1）
    """
    time_minutes = {
        'week': 7200, 'day': 1440, '60min': 60,
        '30min': 30, '15min': 15, '5min': 5, '1min': 1
    }
    for i in range(len(chain) - 1):
        upper = time_minutes.get(chain[i], 0)
        lower = time_minutes.get(chain[i+1], 0)
        if lower > 0 and upper / lower > 60:
            return False   # 比例悬殊，跨级别风险大
    return True
```

### 16.4 链A与链B的选用决策

```
链A（1/5/30min/日/周）适用条件：
  - 标的支持日内/超短线操作（期货、港股、科创板T+0等）
  - 用户交易风格为 intraday 或 quick_swing
  - 1min/5min 周期评分 ≥ 35（结构尚可）

链B（1/5/15/60min/日/周）适用条件：
  - A股T+1品种，需要确认信号
  - 用户交易风格为 swing（3~15天波段）
  - 15min/60min 周期评分 ≥ 55（默认优先）

auto模式决策树：
  IF market_type in ['A股', 'stock']:
      优先链B → 若15min评分 < 40 → 降级到链C
  ELIF market_type in ['futures', 'crypto', 'HK']:
      优先链A
  ELSE:
      链B（默认）
```
