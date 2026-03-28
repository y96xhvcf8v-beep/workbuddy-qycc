# QYCC × GStack 最佳实践整合指南

> 本文档记录从 GStack 开发框架中学习并应用到 QYCC 缠论量化分析技能的核心设计原则和实践模式。

---

## 1. 完整性原则（Boil the Lake）

**来源**：GStack ARCHITECTURE.md / SKILL.md

AI 辅助开发使完整性的边际成本接近于零。QYCC 遵循"煮湖"原则：

| 任务 | 人工团队 | QYCC+AI | 压缩比 |
|-----|---------|---------|-------|
| 单股票缠论分析 | 30分钟 | 30秒 | ~60x |
| 多周期报告生成 | 2小时 | 2分钟 | ~60x |
| 参数优化（贝叶斯） | 1天 | 5分钟 | ~300x |
| 测试框架搭建 | 2天 | 15分钟 | ~200x |

**规则**：
- 分析一只股票时，**默认运行完整10步流程**，不走捷径
- 有多周期数据时，**默认运行区间套**，而非只看单一周期
- 买卖点出现时，**必须经过三要素验证**，不跳过量能确认
- 参数不确定时，**优先用贝叶斯优化**，而非拍脑袋

**例外**：用户明确说"快速看一下"时，允许单周期 + 六维评分（简化路径）。

---

## 2. 环形缓冲日志系统

**来源**：GStack ARCHITECTURE.md → Logging architecture

```
分析事件 → CircularBuffer (内存) → 异步flush → .jsonl 文件
              ↓
三个独立通道（各 50,000 条，O(1) push）：
  analysis  : 缠论分析流程日志
  data      : 数据获取/网络请求
  exception : 异常/警告（自动镜像 ERROR 及以上）
```

**关键设计**：
- HTTP/主流程处理永远不被磁盘 I/O 阻塞
- 日志保留（内存有界：50K × 3）
- 磁盘文件 append-only，支持 `tail -f` 实时监控
- 满时自动覆盖最旧条目，防止内存溢出

**使用**：
```python
from scripts.logger import Logger, Level

with Logger(log_dir="logs") as log:
    log.info("analysis", "缠论结构识别完成",
             data={"bi": 24, "duan": 8, "zhongshu": 3})
    log.error("data", "AKShare 获取失败", exc="ConnectionError: ...")
```

**查看日志**：
```bash
# 实时监控分析日志
tail -f logs/analysis_20260320.jsonl | python -c "import sys,json; [print(json.loads(l)['msg']) for l in sys.stdin]"

# 查看所有异常
cat logs/exception_20260320.jsonl | python -m json.tool
```

---

## 3. 完成状态协议

**来源**：GStack SKILL.md → Completion Status Protocol

每次工作流执行完毕必须上报：

| 状态 | 含义 |
|-----|------|
| `DONE` | 全部步骤成功，已提供每项声明的证据 |
| `DONE_WITH_CONCERNS` | 完成，但有需要关注的问题（逐条列出） |
| `BLOCKED` | 无法继续（说明原因、尝试方案、建议） |
| `NEEDS_CONTEXT` | 缺少必要信息（说明需要什么） |

**原则**：若同一任务已失败 3 次，立即停止并升级，不继续盲目重试。

```
STATUS: BLOCKED
REASON: chanlun 模块导入失败
ATTEMPTED: 已尝试3次
RECOMMENDATION: 检查 C:\Users\52234\CodeBuddy\20260315183048\chanlun_python 路径是否存在
```

---

## 4. 三层测试体系

**来源**：GStack ARCHITECTURE.md → Template test tiers

| 层级 | 内容 | 命令 | 成本 | 速度 |
|-----|------|------|------|------|
| **Tier 1** 静态验证 | 依赖检查、参数范围、数据格式、Logger 单元测试 | `pytest tests/unit/ -m tier1` | 免费 | <3s |
| **Tier 2** 集成测试 | CSV 样本跑完整10步流程、Logger 集成 | `pytest tests/integration/` | 低 | ~30s |
| **Tier 3** 回测验证 | 历史数据验证信号准确率（>50%胜率） | `EVALS=1 pytest tests/e2e/` | 中 | ~5min |

**本地快速自检**：
```bash
# 安装开发依赖
pip install -r requirements-dev.txt

# 仅运行 Tier 1（最快）
pytest tests/unit/ -q

# 运行 Tier 1 + Tier 2
pytest tests/unit/ tests/integration/ -q

# 完整测试（含 Tier 3，需要 chanlun 和网络）
EVALS=1 pytest -q
```

---

## 5. 可操作错误消息规范

**来源**：GStack ARCHITECTURE.md → Error philosophy

每条错误消息必须告诉 AI（或用户）下一步该做什么：

| ❌ 不好的错误 | ✅ 好的错误（QYCC 标准） |
|-------------|----------------------|
| `数据获取失败` | `AKShare 获取失败（000001/day）：ConnectionError。修复：检查网络，或改用 --file data.csv` |
| `模块导入失败` | `chanlun 导入失败。修复：pip install -r requirements.txt；确认路径 C:\...\chanlun_python` |
| `K线不足` | `day 数据量不足（80/120根）。建议：延长时间范围（--start 2023-01-01）` |
| `中枢为空` | `中枢识别为空。可能原因：K线<120/min_atr_ratio过高/参数过严。建议：降低 min_atr_ratio 到 0.003` |

---

## 6. 工作流命令设计

**来源**：GStack SKILL.md 的 `/qa`、`/ship`、`/review` 命令模式

QYCC 定义4个标准工作流命令：

### `/qycc-analyze` — 快速分析
- 输入：股票代码 + 周期（默认日线）
- 输出：结构摘要 + 六维评分 + 买卖点
- 时间：~30秒
- 脚本：`python scripts/quick_analyze.py --symbol {code} --market A`

### `/qycc-report` — 完整报告
- 输入：股票代码
- 输出：多周期分析 + 黄金分割增强 + HTML 报告
- 时间：~2分钟
- 脚本：`python scripts/quick_analyze.py --symbol {code} --adaptive --output html`

### `/qycc-backtest` — 参数优化
- 输入：目标函数 + 参数范围
- 输出：最优参数 + 稳健性报告
- 时间：~5分钟
- 方法：贝叶斯优化 + WalkForwardValidator(5折)

### `/qycc-debug` — 异常诊断
- 输入：问题描述
- 输出：诊断清单结果 + 修复建议
- 参考：`references/error_troubleshooting.md` 中的23个常见问题

---

## 7. SKILL.md 模板系统

**来源**：GStack ARCHITECTURE.md → SKILL.md template system

GStack 的 SKILL.md 通过代码生成来保持文档与实现同步。QYCC 借鉴这一理念：

**QYCC SKILL.md 结构**：
```
frontmatter (name/version/description/触发词)
  ↓
模块总览表（与 chanlun/ 目录实际文件保持同步）
  ↓
各模块使用文档（API 参考）
  ↓
完整工作流程（标准8步 / 自适应多周期）
  ↓
执行规范（GStack 风格：状态协议/错误处理/输出格式）
  ↓
工作流命令（/qycc-analyze 等4个命令）
  ↓
踩坑经验（自动积累）
```

**版本更新时**：手动同步模块总览表，确保与 `chanlun/` 目录的实际文件一一对应。

---

## 8. 持续改进机制

**来源**：GStack Contributor Mode

QYCC 实现类似机制：

**踩坑经验自动积累**（在 SKILL.md 末尾 `## 踩坑经验` 区域）：
- 只记录经过 ≥2 次尝试才成功的情况
- 格式：`- api_or_module / 场景：经验要点`
- 使用 Edit 工具追加，不手动维护

**参数优化经验**（存入 `.qycc_config.json`）：
- 每次成功分析后，将最优参数写入配置
- 下次分析时优先加载历史最优参数

---

## 9. 开发工作流快速参考

```bash
# 安装
python scripts/install.py

# 快速分析（Tier 1+2 友好）
python scripts/quick_analyze.py --symbol 000001 --market A --no-plot

# 完整报告
python scripts/quick_analyze.py --symbol 000001 --market A --adaptive --output html

# 只运行静态测试
pytest tests/unit/ -q

# 查看分析日志
tail -f logs/analysis_$(date +%Y%m%d).jsonl

# 查看异常日志
cat logs/exception_$(date +%Y%m%d).jsonl
```

---

*本文档基于 GStack v1.1.0 (C:\Users\52234\CodeBuddy\Claw\skills\gstack) 的设计原则整合。*
*最后更新：2026-03-20*
