# QYCC 多周期区间套：6级周期链与自动最优周期选择

> 对应源码：`chanlun/multi_period_resonance.py` → `MultiPeriodResonanceDetector`  
> 新增模块：`chanlun/adaptive_period_selector.py`  
> 版本：v2.1.0

---

## 一、多周期区间套理论回顾

缠论的**区间套**核心思路：用大周期定方向，用小周期精确入场。

```
大周期 → 确认趋势方向（多头/空头/震荡）
  ↓
中周期 → 寻找结构（中枢位置、笔段完整性）
  ↓
小周期 → 精确入场点（背驰完成、信号三要素满足）
```

---

## 二、两条6级周期链

### 链 A：超短线/短线链

```
1min → 5min → 30min → 日线 → 周线 → 月线
 执行    验证    战术    战略    大方向  超长期
```

适用场景：
- 日内交易、T+0（科创板/港股/期货）
- 短线波段（持仓 1~5 天）
- 高频扫描（需要精确 1min/5min 入场时机）

### 链 B：标准短中线链

```
1min → 5min → 15min → 60min → 日线 → 周线
 执行   验证    执行2   战术    战略   大方向
```

适用场景：
- A 股 T+1 日内确认信号
- 中短线波段（持仓 3~15 天）
- 缠论结构较规范的品种（主板蓝筹）

### 链 C：原始三级链（兼容旧版）

```
5min → 30min → 日线
```

---

## 三、自动最优周期选择算法

### 3.1 设计思路

**"哪个周期缠论结构最规范，就用哪个周期"**

结构规范度评分从以下 5 个维度综合评估：

| 维度 | 权重 | 计算方式 |
|------|------|---------|
| 笔的质量 | 30% | 笔均长度/ATR之比，标准区间 [2, 8] |
| K线数量充足性 | 20% | 实际K线数 vs 建议最低K线数 |
| 中枢完整性 | 20% | 中枢数量 × 中枢内笔数平均值 |
| 结构验证通过率 | 20% | StructureValidator 通过的比例 |
| 分型有效率 | 10% | 有效分型数/总分型数 |

### 3.2 评分公式

```python
def score_period_structure(analyzer, df) -> float:
    """
    评估某一周期的缠论结构规范度，返回 0~100 分
    """
    score = 0.0
    
    # 1. 笔质量（30分）
    bi_list = analyzer.get_bi_list()
    if len(bi_list) >= 5:
        bi_lengths = [b['length'] for b in bi_list]
        atr = calc_atr(df, period=14)
        avg_bi_atr_ratio = np.mean(bi_lengths) / atr if atr > 0 else 0
        # 理想区间 [2, 8]，超出则扣分
        if 2 <= avg_bi_atr_ratio <= 8:
            score += 30
        elif 1 <= avg_bi_atr_ratio < 2 or 8 < avg_bi_atr_ratio <= 12:
            score += 18
        else:
            score += 5
    
    # 2. 数据量充足性（20分）
    min_bars = {'1min': 240, '5min': 120, '15min': 100,
                '30min': 80, '60min': 60, 'day': 60, 'week': 40}
    required = min_bars.get(period, 60)
    ratio = min(len(df) / required, 2.0)
    score += 20 * min(ratio, 1.0)
    
    # 3. 中枢完整性（20分）
    zhongshu = analyzer.get_zhongshu_list()
    if zhongshu:
        avg_bi_per_zs = np.mean([len(zs.get('bi_list', [])) for zs in zhongshu])
        # 每个中枢至少包含 3 笔（含线段），6 笔最佳
        completeness = min(avg_bi_per_zs / 6.0, 1.0)
        score += 20 * completeness
    
    # 4. 结构验证通过率（20分）
    try:
        validator = StructureValidator(analyzer)
        report = validator.validate_all()
        pass_rate = report.get('pass_rate', 0.5)
        score += 20 * pass_rate
    except Exception:
        score += 10  # 无法验证给中间分
    
    # 5. 分型有效率（10分）
    fen_xing_list = analyzer.get_fen_xing_list()
    total_fx = len(fen_xing_list)
    valid_fx = sum(1 for fx in fen_xing_list if fx.get('valid', True))
    if total_fx > 0:
        score += 10 * (valid_fx / total_fx)
    
    return round(score, 2)
```

### 3.3 选择逻辑

```python
def select_optimal_periods(
    symbol: str,
    chain: str = 'auto',   # 'A' | 'B' | 'C' | 'auto'
    top_n: int = 3,        # 返回得分最高的 N 个周期
) -> List[Tuple[str, float]]:
    """
    从指定周期链中选出结构最规范的 top_n 个周期
    
    返回：[('day', 88.5), ('60min', 76.2), ('15min', 63.1)]
    """
    chain_periods = {
        'A': ['1min', '5min', '30min', 'day', 'week'],
        'B': ['1min', '5min', '15min', '60min', 'day', 'week'],
        'C': ['5min', '30min', 'day'],
    }
    
    if chain == 'auto':
        # 自动检测：先用 B 链，若 15min 数据不足则降级到 C
        periods_to_test = chain_periods['B']
    else:
        periods_to_test = chain_periods[chain]
    
    scores = {}
    for period in periods_to_test:
        try:
            df = fetch_period_data(symbol, period)
            if len(df) < 30:
                continue
            analyzer = ChanLunAnalyzerEnhanced(df)
            analyzer.process()
            scores[period] = score_period_structure(analyzer, df)
        except Exception as e:
            scores[period] = 0.0
    
    # 按分数排序
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return ranked[:top_n]
```

---

## 四、AdaptivePeriodSelector API

### 4.1 类定义

```python
from chanlun.adaptive_period_selector import AdaptivePeriodSelector

selector = AdaptivePeriodSelector(
    chain='auto',               # 'A'|'B'|'C'|'auto'（默认auto）
    min_score_threshold=50.0,   # 最低可用周期分数门槛
    top_n=3,                    # 保留结构最优的N个周期
    data_source='akshare',      # 'akshare'|'csv'
)
```

### 4.2 核心方法

#### `select(symbol) → PeriodSelectionResult`

```python
result = selector.select('000001')

# PeriodSelectionResult 结构：
# {
#   'recommended_chain': ['day', '60min', '15min'],  # 推荐的三级周期链
#   'all_scores': {                                   # 全部评分
#       '1min':  12.3,
#       '5min':  45.6,
#       '15min': 63.1,
#       '60min': 76.2,
#       'day':   88.5,
#       'week':  71.0,
#   },
#   'optimal_period': 'day',                          # 最规范周期
#   'chain_type': 'B',                                # 实际使用的链
#   'reason': 'day周期笔质量最佳(ATR倍数5.2)，中枢完整性高，验证通过率96%',
# }
```

#### `analyze_with_optimal(symbol) → MultiPeriodAnalysisResult`

```python
# 一键：自动选周期 + 执行多周期区间套分析
result = selector.analyze_with_optimal('000001')

# 返回完整分析结果，包含：
# - selected_periods: 选用的周期链
# - period_scores: 每个周期的结构评分
# - period_analyses: 每个周期的缠论分析详情
# - resonance_result: 多周期共振评分
# - final_signal: 综合信号
# - fib_enhanced_bsp: 黄金分割增强后的买卖点
```

---

## 五、6级周期完整分析流程

### 5.1 标准分析步骤（链 B）

```python
from chanlun.adaptive_period_selector import AdaptivePeriodSelector
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

# Step 1: 自动选周期
selector = AdaptivePeriodSelector(chain='B', top_n=3)
period_result = selector.select('000001')

print(f"最优周期：{period_result['optimal_period']}")
print(f"推荐链：{period_result['recommended_chain']}")
# 输出示例：最优周期：day，推荐链：['day', '60min', '15min']

# Step 2: 按推荐链执行多周期分析
chain = period_result['recommended_chain']
# chain[0] = 战略层（如 day）
# chain[1] = 战术层（如 60min）
# chain[2] = 执行层（如 15min）

# Step 3: 各层分析
for level, period in zip(['战略层', '战术层', '执行层'], chain):
    df = fetch_data(symbol='000001', period=period)
    chan = ChanLunAnalyzerEnhanced(df)
    chan.process()
    
    fib = FibonacciBSPAnalyzer(df)
    bsp_list = TradingPointsRecognizer(chan).get_all_bsp()
    
    # 黄金分割增强
    for bsp in bsp_list:
        ref_h, ref_l = fib.find_swing_points(bsp['bar_index'])
        fib_check = fib.verify_bsp_with_fib(
            bsp['price'], bsp['type'], ref_h, ref_l, bsp['bar_index']
        )
        bsp['fib_strength'] = fib_check['signal_strength']
    
    print(f"\n[{level} | {period}]")
    print(f"  笔: {len(chan.get_bi_list())}  线段: {len(chan.get_duan_list())}  中枢: {len(chan.get_zhongshu_list())}")
    strong = [b for b in bsp_list if b.get('fib_strength') in ('EXTREME','HIGH')]
    print(f"  高强度买卖点: {len(strong)} 个")
```

### 5.2 两条链的适用判断逻辑

```python
def auto_select_chain(symbol: str, trade_style: str = 'swing') -> str:
    """
    根据交易风格自动选链
    
    trade_style:
      'intraday'  → 链A（1/5/30min/日/周）
      'swing'     → 链B（1/5/15/60min/日/周）默认
      'position'  → 链C（5/30min/日）简化版
    """
    chain_map = {
        'intraday': 'A',
        'swing':    'B',
        'position': 'C',
    }
    return chain_map.get(trade_style, 'B')
```

---

## 六、各周期结构评分基准参考

| 周期 | 推荐最低K线数 | ATR倍数理想区间 | 典型评分范围 |
|------|-------------|----------------|-------------|
| 1min | 240（1天） | 0.5~3 | 20~55（结构碎片化）|
| 5min | 120（1周） | 1~5 | 35~70 |
| 15min | 100 | 2~7 | 50~80 |
| 30min | 80 | 2~8 | 55~85 |
| 60min | 60 | 3~10 | 60~90 |
| 日线 | 60（3个月）| 3~12 | **65~95（通常最高）** |
| 周线 | 40（10个月）| 5~20 | 60~90 |

> **规律**：日线通常结构最规范（评分最高），原因是日线包含关系处理后 K 线合并比例合适，分型质量最好。如果日线评分低于 60，通常意味着该股处于横盘整理阶段，应降级到 60min 或 30min 寻找结构。

---

## 七、周期链各层的操作职责

```
╔══════════════════════════════════════════════════════════════╗
║                    多周期区间套操作体系                         ║
╠══════╦══════════╦═══════════════════════════════════════════╣
║ 层级  ║ 链A      ║ 链B              ║ 核心职责              ║
╠══════╬══════════╬══════════════════╬═══════════════════════╣
║ 大方向║ 周线      ║ 周线             ║ 多空大方向确认         ║
║ 战略  ║ 日线      ║ 日线             ║ 主趋势判断/中枢位置    ║
║ 战术  ║ 30min    ║ 60min            ║ 次级别结构/背驰确认   ║
║ 执行1 ║ 5min     ║ 15min            ║ 入场形态/精确定位     ║
║ 执行2 ║ 1min     ║ 5min             ║ 精确入场时机          ║
║ 确认  ║ -        ║ 1min             ║ 极短期信号确认        ║
╚══════╩══════════╩══════════════════╩═══════════════════════╝
```

### 区间套入场条件

**完整三级确认（高胜率）**：
1. **大周期**（日/周）：方向明确，存在完整笔 + 中枢
2. **中周期**（60min/30min）：出现背驰信号，买卖点成立
3. **小周期**（15min/5min）：背驰确认，信号三要素满足

**简化二级确认（效率优先）**：
1. **大周期**：方向明确
2. **小周期**：背驰+三要素满足即可入场

---

## 八、结构评分自动降级机制

```python
# 若最优周期分数 < 60，自动降级到次优周期
# 若所有周期分数 < 40，发出警告并建议换标的

def get_usable_chain(scores: dict, min_threshold: float = 55.0) -> list:
    """
    从评分字典中筛选出可用周期并组成有序链
    
    规则：
    1. 过滤分数 < min_threshold 的周期
    2. 在剩余周期中选出3个：分数最高的作为"战略层"
                            时间居中的作为"战术层"
                            时间最短的作为"执行层"
    """
    usable = {p: s for p, s in scores.items() if s >= min_threshold}
    if len(usable) < 2:
        # 最少需要 2 个周期才能构成区间套
        # 降低门槛重试
        usable = dict(sorted(scores.items(), key=lambda x: x[1], reverse=True)[:2])
    
    # 按时间长度排序（从长到短 = 战略 → 执行）
    period_order = ['week', 'day', '60min', '30min', '15min', '5min', '1min']
    chain = sorted(usable.keys(), key=lambda p: period_order.index(p)
                   if p in period_order else 99)
    
    # 取首尾+中间，最多3个
    if len(chain) >= 3:
        mid = len(chain) // 2
        return [chain[0], chain[mid], chain[-1]]
    return chain
```

---

## 九、与黄金分割的联合使用

```python
from chanlun.adaptive_period_selector import AdaptivePeriodSelector
from chanlun.fibonacci_bsp import FibonacciBSPAnalyzer

def full_analysis_with_fib(symbol: str, chain: str = 'auto') -> dict:
    """
    多周期区间套 + 黄金分割 联合分析
    返回最终综合评分与操作建议
    """
    # 1. 自动选周期
    selector = AdaptivePeriodSelector(chain=chain)
    period_result = selector.select(symbol)
    chain_used = period_result['recommended_chain']  # e.g. ['day', '60min', '15min']
    
    # 2. 逐周期分析 + 黄金分割验证
    results = {}
    for period in chain_used:
        df = fetch_data(symbol, period)
        chan = ChanLunAnalyzerEnhanced(df)
        chan.process()
        
        fib = FibonacciBSPAnalyzer(df)
        bsp_list = TradingPointsRecognizer(chan).get_all_bsp()
        
        # 斐波那契增强
        for bsp in bsp_list:
            ref_h, ref_l = fib.find_swing_points(bsp['bar_index'])
            bsp.update(fib.verify_bsp_with_fib(
                bsp['price'], bsp['type'], ref_h, ref_l, bsp['bar_index']
            ))
        
        results[period] = {
            'structure_score': period_result['all_scores'].get(period, 0),
            'bsp_list': bsp_list,
            'strong_bsp': [b for b in bsp_list if b.get('signal_strength') in ('EXTREME','HIGH')],
        }
    
    # 3. 跨周期共振：三个周期都有强买卖点
    cross_resonance = all(
        len(results[p]['strong_bsp']) > 0
        for p in chain_used if p in results
    )
    
    # 4. 综合评分
    avg_structure = np.mean([results[p]['structure_score'] for p in chain_used if p in results])
    
    return {
        'symbol': symbol,
        'chain_used': chain_used,
        'chain_reason': period_result['reason'],
        'avg_structure_score': avg_structure,
        'cross_resonance': cross_resonance,
        'period_details': results,
        'recommendation': (
            '多周期共振+黄金分割验证，高胜率信号' if cross_resonance
            else '周期间存在分歧，建议等待更多确认'
        ),
    }
```
