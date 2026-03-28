# QYCC 常见错误排查手册

> 覆盖：安装依赖、数据获取、结构识别、可视化、参数优化等各模块常见问题

---

## 一、安装与环境问题

### Q1：`pip install akshare` 后仍提示 `ModuleNotFoundError: No module named 'akshare'`

**原因**：多 Python 环境，pip 安装到了错误的环境  
**解决**：
```bash
# 明确使用当前 Python 解释器安装
python -m pip install akshare pandas numpy matplotlib scipy

# 验证
python -c "import akshare; print(akshare.__version__)"
```

### Q2：`ImportError: cannot import name 'XXX' from 'chanlun'`

**原因**：直接运行脚本时 Python 找不到 `chanlun` 包  
**解决**：在脚本开头添加路径：
```python
import sys
sys.path.insert(0, r'C:\Users\52234\CodeBuddy\20260315183048\chanlun_python')
from chanlun import ...
```

### Q3：`scipy` 相关报错（贝叶斯优化时）

**原因**：`BayesianOptimizer` 使用了 `scipy.stats.norm`  
**解决**：
```bash
pip install scipy>=1.10.0
```

---

## 二、数据获取问题

### Q4：AKShare 接口超时 / 返回空数据

**原因**：网络问题或 AKShare 接口变动  
**解决**：
```python
# 方法1：重试机制
import time
for i in range(3):
    try:
        data = get_stock_data('600519', '2024-01-01', '2024-12-31')
        if len(data) > 0:
            break
    except Exception as e:
        print(f"第{i+1}次获取失败: {e}")
        time.sleep(2)

# 方法2：指定 count 代替日期范围（有时更稳定）
data = AKShareProvider().get_stock_data('600519', period='daily', count=250)
```

### Q5：获取数据为 0 行或 NaN 过多

**原因**：股票代码格式错误，或指定日期范围无数据  
**解决**：
```python
# ✅ 正确：6位纯数字代码
data = get_stock_data('600519', ...)   # 贵州茅台
data = get_stock_data('000858', ...)   # 五粮液
data = get_stock_data('300750', ...)   # 宁德时代（创业板也是6位）

# ❌ 错误
data = get_stock_data('SH600519', ...) # 不要带市场前缀，data_provider 会自动处理
data = get_stock_data('6005',     ...) # 不能少于6位

# 检查数据质量
print(data.isnull().sum())        # 检查空值
print(data.describe())            # 检查基本统计量
print(f"数据范围: {data.index[0]} ~ {data.index[-1]}")
```

### Q6：获取分钟数据时报错

**原因**：AKShare 分钟数据接口有频率限制，且格式与日线不同  
**解决**：分钟数据建议使用券商 API 或 Tushare，或自行从日线数据降频近似处理（仅用于测试）。

---

## 三、结构识别问题

### Q7：分型太多/太少

**分型太多**（噪声过多）：
```python
# 提高 ATR 过滤门槛
analyzer = ChanLunAnalyzerEnhanced(
    min_atr_ratio=0.008,   # 从默认 0.005 提高到 0.008
    strict_mode=True
)
```

**分型太少**（识别过严）：
```python
# 降低 ATR 门槛或使用宽松模式
analyzer = ChanLunAnalyzerEnhanced(
    min_atr_ratio=0.002,
    strict_mode=False,
    bi_fx_check='loss'    # 宽松分型检查
)
```

### Q8：识别出来的笔很少，甚至为 0

**原因**：笔的硬性规则要求两分型之间至少 5 根独立 K 线  
**排查**：
```python
result = analyzer.analyze(data)
print(f"分型数: {len(result['fenxings'])}")  # 先看分型数
print(f"笔数: {len(result['bis'])}")

# 如果分型数 < 6，说明数据太少或 ATR 门槛太高
# 建议：K线至少 120 根
if len(data) < 120:
    print("⚠️ 警告：K线不足 120 根，结构识别可能不准确")
```

### Q9：中枢识别为 0

**原因**：线段数量不足（至少需要 3 笔构成线段，3 段构成中枢）  
**排查**：
```python
print(f"线段数: {len(result['duans'])}")
if len(result['duans']) < 3:
    print("线段不足，无法形成中枢。考虑增加数据量或放宽识别参数")
```

### Q10：`validate_complete_structure` 报 KeyError

**原因**：`fenxing.atr_ratio` 字段在基础版 `ChanLunAnalyzer` 中不存在  
**解决**：使用增强版：
```python
# ✅ 必须用增强版才能配合结构验证器
from chanlun.chanlun_core_enhanced import ChanLunAnalyzerEnhanced
analyzer = ChanLunAnalyzerEnhanced()
result = analyzer.analyze(data)

# 然后才能调用结构验证
from chanlun.structure_validator import validate_complete_structure
report = validate_complete_structure(data, result['fenxings'], result['bis'], result['zhongshus_bi'])
```

---

## 四、指标计算问题

### Q11：MACD 计算结果与通达信/同花顺不一致

**原因**：中国股市常用 MACD 参数为 (6,13,5)，而国际通用为 (12,26,9)  
**解决**：
```python
# 中国股市常用参数（推荐）
ema_fast  = data['close'].ewm(span=6,  adjust=False).mean()
ema_slow  = data['close'].ewm(span=13, adjust=False).mean()
dif       = ema_fast - ema_slow
dea       = dif.ewm(span=5, adjust=False).mean()
macd_hist = dif - dea

# 国际通用参数（学术研究用）
# span=12, span=26, span=9
```

### Q12：BIAS 计算结果异常（极大值或 NaN）

**原因**：均线窗口期前的数据不足（Rolling 前期为 NaN）  
**解决**：
```python
bias_calc = BIASCalculator()
bias_data = bias_calc.calculate_all_bias(data)

# 检查空值
nan_count = bias_data['bias_6'].isna().sum()
if nan_count > 0:
    print(f"前 {nan_count} 行 BIAS_6 为 NaN（均线预热期），使用时从第 {nan_count+1} 行起")
    # 分析时忽略前期 NaN
    valid_idx = bias_data['bias_6'].first_valid_index()
```

---

## 五、可视化问题

### Q13：图表中文乱码（显示方块或问号）

**原因**：matplotlib 默认不支持中文字体  
**解决**：
```python
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# Windows 用户（推荐）
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'SimSun']
plt.rcParams['axes.unicode_minus'] = False

# macOS 用户
plt.rcParams['font.sans-serif'] = ['PingFang SC', 'Heiti TC']
plt.rcParams['axes.unicode_minus'] = False

# Linux 用户（需安装文泉驿或思源黑体）
# apt-get install fonts-wqy-microhei
plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei']
```

### Q14：运行 `analyze_pro.py` 时终端中文乱码（Windows）

**解决**：脚本第一行加编码处理：
```python
import sys, io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```

### Q15：图表保存为空白

**原因**：在某些环境下 `plt.show()` 会清空图形缓冲区  
**解决**：先保存再显示：
```python
plt.savefig('output.png', dpi=150, bbox_inches='tight')
plt.show()  # 保存之后再 show
```

---

## 六、信号验证问题

### Q16：`validate_buy_1` 总是返回 `validated=False`

**排查顺序**：
```python
signal = validator.validate_buy_1(idx, data, 'sideways')
print(signal.description)  # 查看具体原因

# 常见原因：
# 1. "确认K线不足" → fenxing_index 太靠近数据末尾
#    解决：只对倒数第 confirmation_bars+1 根以前的分型做验证
if idx > len(data) - validator.confirmation_bars - 1:
    print("太新的分型，等待更多K线确认")

# 2. "价格突破未确认" → 后续K线出现大跌
#    说明该底分型是假底，信号本就应该过滤

# 3. "分型收盘价未确认" → 底分型当天收盘偏离低点太远
#    可适当放宽：validator = SignalValidator(confirmation_bars=2)
```

### Q17：置信度全部很低（< 0.5）

**原因**：量能验证未通过（成交量不足 1.2 倍均量）  
**解决**：
```python
# 放宽量能门槛
validator = SignalValidator(volume_ratio=1.0)  # 从 1.2 降到 1.0
# 或者完全关注置信度而不是 validated 字段
# confidence > 0.4 且 validated=True 即可考虑
```

---

## 七、参数优化问题

### Q18：贝叶斯优化报 `ImportError: cannot import name 'norm' from 'scipy.stats'`

**解决**：
```bash
pip install --upgrade scipy
```

### Q19：遗传算法优化速度极慢

**原因**：目标函数（回测）耗时过长 + 种群×代数太大  
**解决**：
```python
# 减小搜索规模
optimizer = GeneticOptimizer(
    param_ranges,
    population_size=20,   # 从50降到20
    generations=50,        # 从100降到50
    elite_size=3
)
```

### Q20：优化结果无法保存（JSON 序列化错误）

**原因**：`OptimizationResult` 中某些字段含 numpy 类型无法直接 JSON 序列化  
**解决**：
```python
# 使用内置保存函数，已处理类型转换
from chanlun import save_optimization_result
save_optimization_result(result, 'params.json', metadata={'symbol':'600519'})
```

---

## 八、性能问题

### Q21：分析单只股票耗时超过 30 秒

**排查**：
```python
import time

t0 = time.time()
data = get_stock_data(...)
print(f"数据获取: {time.time()-t0:.1f}s")

t0 = time.time()
result = analyzer.analyze(data)
print(f"缠论分析: {time.time()-t0:.1f}s")
```

**常见瓶颈与解决**：

| 瓶颈 | 解决方案 |
|------|---------|
| AKShare 网络请求慢 | 使用 CSV 缓存本地数据 |
| `ChanLunAnalyzerEnhanced` 太慢 | 减少 K 线数量（用 count=120 代替全量） |
| 六层共振计算慢 | 先用六维共振快速筛选，评分≥65才做六层分析 |
| 批量分析慢 | 用 `concurrent.futures.ThreadPoolExecutor` 并发 |

---

## 九、数值异常问题

### Q22：六维共振评分始终为 0 或 100

**原因**：某些维度的输入数据为空或全为 NaN  
**排查**：
```python
# 检查各指标数据
print(f"bias_6 非空: {bias_data['bias_6'].notna().sum()}")
print(f"macd_hist 非空: {macd_hist.notna().sum()}")

# 至少确保有 30 根有效指标值
assert bias_data['bias_6'].notna().sum() >= 30, "BIAS 数据不足"
```

### Q23：`ZhongShu.high` 和 `ZhongShu.low` 相等或 high < low

**原因**：中枢识别结果异常，通常是K线数量不足或噪声过多  
**解决**：
```python
# 过滤无效中枢
valid_zhongshus = [zs for zs in result['zhongshus_bi']
                   if zs.high > zs.low and (zs.high - zs.low) / zs.low > 0.005]
```

---

## 十、快速排查流程图

```
问题现象
    │
    ├─ 导入报错 ────────────────→ 检查 sys.path + 依赖安装
    │
    ├─ 数据为空/NaN ─────────────→ 检查股票代码格式 + 网络 + 日期范围
    │
    ├─ 分型/笔/中枢为0 ──────────→ 检查K线数量（≥120） + 放宽 ATR 阈值
    │
    ├─ 信号全部 validated=False──→ 查看 signal.description + 检查数据末尾距离
    │
    ├─ 图表乱码 ─────────────────→ 设置 matplotlib 中文字体
    │
    ├─ 优化速度慢 ───────────────→ 减少数据量 + 减小搜索空间
    │
    └─ 评分异常 ─────────────────→ 检查各指标 NaN + 确保数据量充足
```
