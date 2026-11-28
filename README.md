# prompt-engineering（DSH Skill）

把「提示词工程融合手册」做成可加载的 DeepSeek Harness skill：**框架定方向，模板保交付，判据防自嗨，指标定胜负。**

给它一段草稿或一个任务，它按六步流水线改写：需求解析 → 框架选型（含禁用场景）→ 六段式装配 → 五技巧增强 → 三判据筛伪优化 → 四指标 / ELO 评分。

## 内容

- **12 条思维框架**：每条含「原理 / 适用 / 禁用 / 可复制原文」四元组；禁用场景是硬约束，命中即排除。
- **六段式模板**：角色 / 任务 / 约束 / 输入 / 输出格式 / 示例，附旧四段式映射与 DO / DON'T。
- **评测体系**：有效性三判据（跨模型有效 / 可 A/B 对照 / 有成本）、伪优化判定流程、四指标加权（4:3:2:1）、ELO 对战、内容级失败信号一票否决。
- **错误诊断库**：结构级 6 种（阈值规则化）+ 内容级 3 种（信息密度衰减 / 框架误用 / 无差别润色）+ 检测信号表与诊断流程。
- **两个可执行脚本**：选型打分器、评估器；只用 Python 标准库，退出码 0/1/2 可脚本化。

## 目录结构

```text
prompt-engineering/
├── SKILL.md                        调度层：何时用、六步流水线、输出格式、验证判据、失败分支
├── references/
│   ├── cognitive-frames.md         12 条框架四元组 + 快速选型表 + 组合拳 + 失效信号
│   ├── prompt-patterns.md          六段式 + 五技巧 + 四个核心模式 + DO/DON'T
│   ├── evaluation-metrics.md       三判据 + 四指标 + ELO + 失败信号
│   └── error-patterns.md           结构级 + 内容级错误诊断
├── scripts/
│   ├── score_frameworks.py         按 18 个信号给框架打分排序
│   └── ab_test.py                  四指标加权 + ELO + 一票否决
└── assets/
    ├── config.default.json         权重、ELO 参数、禁用短语
    ├── output-template.md          改写模式 / 评测模式输出骨架
    └── templates/six-section.md    六段式可复制骨架
```

## 安装

克隆到任意一个 skill 根目录即可，目录名必须与 `SKILL.md` 的 `name` 一致（`prompt-engineering`）：

```bash
git clone https://github.com/rose-1-4/dsh-skill-prompt-engineering.git ~/.dsh/skills/prompt-engineering
```

也可放到项目内的 `.dsh/skills/` 或 `.agents/skills/`；DSH 启动后会出现在 skill 目录里，无需重启。

验证加载：在会话里让它「优化这段提示词」，或直接调用 skill 工具，加载成功会返回 `resourceBase` 指向该目录。

## 用法

对话里说「优化我的提示词」「该用哪个思维框架」「对比这两个版本」，或直接点名 `/prompt-engineering`。

要确定性选型时跑打分器（信号 JSON 的字段见 `SKILL.md` 第 1 步）：

```bash
python scripts/score_frameworks.py --input signals.json
```

```json
{ "primary": "01 第一性原理", "secondary": "05 预先验尸", "b_class": true, "reason": ["primary 01 得分 420：task_kind=design 或 goal_clear=false"] }
```

要对比多个版本时跑评估器：

```bash
python scripts/ab_test.py --input ab.json
```

```json
{
  "versions": [
    { "name": "原版", "accuracy": 3, "consistency": 3, "tokenEfficiency": 5, "responseTime": 5, "failedSignals": [] },
    { "name": "框架版", "accuracy": 5, "consistency": 4, "tokenEfficiency": 3, "responseTime": 3, "failedSignals": [] }
  ]
}
```

输出按 ELO 排序的排名与 winner；带 `failedSignals` 的版本被标 `disqualified`，不参与 winner 评选。

## 输出约定

- 改写模式：一行选型说明 + 一个代码块（六段式提示词）。
- 评测模式：提示词 + 三判据表 + 四指标 / ELO 表。
- 缺值写「未确认」，不编造；只有单一模型可用时，「跨模型有效」只能标未确认。

## 来源与许可

内容整理自作者自己的《提示词工程》积累与「提示词工程融合手册」（v1.0），只保留可复核的规则与阈值。

MIT License，见 [LICENSE](LICENSE)。

---

A reusable DeepSeek Harness skill for prompt engineering: 12 reasoning frameworks with explicit misuse guards, a six-section prompt template, validity checks plus a weighted/ELO evaluation harness, and a threshold-based error diagnostic library.
