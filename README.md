# prompt-engineering

一个可复用的提示词工程技能（Skill）。核心原则：框架决定推理方向，模板保证结构稳定，判据排除伪优化，指标量化效果差异。

## 概述

本技能把提示词工程拆解为可执行流程：解析需求 → 选择推理框架 → 按六段式装配 → 增强关键技巧 → 通过有效性判据 → 量化评分与版本对比。适用于提示词的编写、润色、评审与对比，不绑定特定模型或客户端。

## 能力范围

- **推理框架库**：12 条框架，每条包含原理、适用场景、禁用场景与可直接引用的原文；禁用场景作为硬约束，命中即排除。
- **结构模板**：六段式（角色、任务、约束、输入、输出格式、示例），并给出旧四段式映射与 DO / DON'T 清单。
- **评测方法**：有效性三判据（跨模型有效、可 A/B 对照、有成本）、四指标加权（4:3:2:1）、ELO 对比，以及内容级失败信号的一票否决规则。
- **诊断库**：结构级 6 类故障（阈值化判定）与内容级 3 类质量衰减（信息密度衰减、框架误用、无差别润色）。
- **可执行脚本**：框架选型打分器与多版本评估器，仅依赖 Python 标准库，退出码 0 / 1 / 2 便于脚本化。

## 目录结构

```text
prompt-engineering/
├── SKILL.md                        调度层：适用范围、执行流程、输出格式、验证判据、失败分支
├── references/
│   ├── cognitive-frames.md         12 条框架（原理 / 适用 / 禁用 / 原文）+ 选型表 + 组合规则
│   ├── prompt-patterns.md          六段式模板 + 五项技巧 + 四个核心模式 + DO / DON'T
│   ├── evaluation-metrics.md       有效性判据 + 四指标 + ELO + 失败信号
│   └── error-patterns.md           结构级与内容级错误诊断
├── scripts/
│   ├── score_frameworks.py         按 18 个信号输出框架排序
│   └── ab_test.py                  四指标加权 + ELO + 一票否决
└── assets/
    ├── config.default.json         权重、ELO 参数、禁用短语
    ├── output-template.md          改写模式 / 评测模式输出骨架
    └── templates/six-section.md    六段式可复制骨架
```

## 安装

将本目录放入客户端约定的 skills 根目录，目录名保持 `prompt-engineering`，与 `SKILL.md` 中的 `name` 一致：

```bash
git clone https://github.com/rose-1-4/dsh-skill-prompt-engineering.git <skills-root>/prompt-engineering
```

支持 SKILL.md 约定的客户端会从 skills 根目录自动发现该技能；常见位置包括 `~/.dsh/skills/`、项目内的 `.dsh/skills/` 或 `.agents/skills/`，其他目录以客户端文档为准。

## 用法

在对话中说明任务并要求优化、评审或对比提示词，或按客户端方式显式调用 `prompt-engineering`。

需要确定性选型时运行打分器（信号字段见 `SKILL.md` 第 1 步）：

```bash
python scripts/score_frameworks.py --input signals.json
```

```json
{ "primary": "01 第一性原理", "secondary": "05 预先验尸", "b_class": true, "reason": ["primary 01 得分 420"] }
```

需要比较多个版本时运行评估器：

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

输出按 ELO 排序的排名与 winner；带 `failedSignals` 的版本标记为 `disqualified`，不参与 winner 评选。

## 输出约定

- 改写模式：一行选型说明 + 一个六段式提示词代码块。
- 评测模式：提示词 + 有效性判据表 + 指标与 ELO 结果。
- 无法确认的信息标注「未确认」，不得编造；仅单一模型可用时，「跨模型有效」只能标为未确认。

## 运行环境

- Python 3.8 及以上，无第三方依赖。
- 若客户端不提供脚本执行能力，可依据 `references/` 中的规则人工完成选型与评估。

## 许可

MIT License，见 [LICENSE](LICENSE)。

---

A reusable prompt-engineering skill: 12 reasoning frameworks with misuse guards, a six-section prompt template, validity checks, weighted/ELO evaluation, and a threshold-based diagnostic library.
