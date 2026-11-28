#!/usr/bin/env python3
"""按信号给 A 类思维框架打分排序（确定性，仅标准库）。

输入：一个 JSON 信号文件，字段见 --help。
输出：stdout 打印 JSON，含 primary / secondary / b_class / reason。
退出码：0 成功；1 命令行参数错误；2 输入数据或执行错误。
"""

import argparse
import json
import sys

# Windows 控制台默认 GBK，显式锁 UTF-8。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

TASK_KINDS = ("design", "review", "debug", "decide", "rewrite", "extract")
BOOL_KEYS = (
    "goal_clear",
    "needs_format",
    "needs_questions",
    "has_answer",
    "long_list",
    "terms_dense",
    "small_edit",
    "early_draft",
    "minor_decision",
    "clear_path",
    "already_good",
    "audience_expert",
    "exhaustive_task",
    "single_answer",
    "format_only",
    "pure_execution",
)

FRAMEWORKS = {
    "01": "第一性原理",
    "02": "对抗式审查",
    "03": "反向提问",
    "04": "费曼式降维",
    "05": "预先验尸",
    "06": "钢人化",
    "07": "逆向倒推",
    "08": "自我复盘",
    "09": "多角色辩论",
    "10": "二八筛选",
    "11": "边界穷举",
    "12": "假设立场标注",
}

# (框架编号, 权重, 命中条件)
RULES = (
    ("01", 300, lambda s: s["task_kind"] == "design"),
    ("01", 120, lambda s: not s["goal_clear"]),
    ("02", 300, lambda s: s["task_kind"] == "review"),
    ("02", 200, lambda s: s["risk"] == "high"),
    ("03", 300, lambda s: s["needs_questions"]),
    ("03", 150, lambda s: not s["goal_clear"]),
    ("04", 300, lambda s: s["terms_dense"]),
    ("05", 240, lambda s: s["risk"] == "high"),
    ("05", 180, lambda s: s["task_kind"] == "design"),
    ("06", 300, lambda s: s["task_kind"] == "decide"),
    ("07", 200, lambda s: s["goal_clear"] and s["task_kind"] in ("design", "decide")),
    ("08", 300, lambda s: s["has_answer"]),
    ("08", 260, lambda s: s["small_edit"]),
    ("09", 180, lambda s: s["task_kind"] == "decide"),
    ("10", 300, lambda s: s["long_list"]),
    ("11", 300, lambda s: s["task_kind"] == "debug"),
    ("11", 120, lambda s: s["risk"] == "high"),
    ("12", 250, lambda s: s["risk"] == "high"),
    ("12", 160, lambda s: not s["goal_clear"]),
)

# 手册第二部分「禁用场景」的确定性投影：命中即排除，不论分数。
DISABLED = {
    "01": lambda s: s["small_edit"],
    "02": lambda s: s["early_draft"],
    "03": lambda s: s["goal_clear"] and not s["needs_questions"],
    "04": lambda s: s["audience_expert"] or s["task_kind"] == "extract",
    "05": lambda s: s["pure_execution"],
    "06": lambda s: s["minor_decision"],
    "07": lambda s: s["clear_path"],
    "08": lambda s: s["already_good"],
    "09": lambda s: s["single_answer"],
    "10": lambda s: s["exhaustive_task"],
    "11": lambda s: s["early_draft"],
    "12": lambda s: s["format_only"] or s["task_kind"] == "extract",
}

RULE_LABELS = {
    "01": "task_kind=design 或 goal_clear=false",
    "02": "task_kind=review 或 risk=high",
    "03": "needs_questions 或 goal_clear=false",
    "04": "terms_dense",
    "05": "risk=high 或 task_kind=design",
    "06": "task_kind=decide",
    "07": "goal_clear 且 task_kind in (design, decide)",
    "08": "has_answer 或 small_edit",
    "09": "task_kind=decide",
    "10": "long_list",
    "11": "task_kind=debug 或 risk=high",
    "12": "risk=high 或 goal_clear=false",
}


class Parser(argparse.ArgumentParser):
    """Usage errors exit 1, not argparse's default 2."""

    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("参数错误: %s\n" % message)
        raise SystemExit(1)


def read_signals(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        sys.stderr.write("读取信号文件失败: %s\n" % exc)
        raise SystemExit(1)
    except json.JSONDecodeError as exc:
        sys.stderr.write("信号文件不是合法 JSON: %s\n" % exc)
        raise SystemExit(2)


def validate(data):
    if not isinstance(data, dict):
        sys.stderr.write("信号必须是 JSON 对象\n")
        raise SystemExit(2)
    kind = data.get("task_kind")
    if kind not in TASK_KINDS:
        sys.stderr.write("task_kind 必须是 %s 之一，实际为 %r\n" % ("/".join(TASK_KINDS), kind))
        raise SystemExit(2)
    if data.get("risk") not in ("high", "normal"):
        sys.stderr.write("risk 必须是 high 或 normal\n")
        raise SystemExit(2)
    for key in BOOL_KEYS:
        if not isinstance(data.get(key), bool):
            sys.stderr.write("%s 必须是布尔值\n" % key)
            raise SystemExit(2)
    return data


def score(signals):
    scores = dict((key, 0) for key in FRAMEWORKS)
    for key, weight, predicate in RULES:
        if predicate(signals):
            scores[key] += weight

    disabled = [key for key, predicate in DISABLED.items() if predicate(signals)]
    if signals["task_kind"] == "extract":
        disabled = sorted(set(disabled) | set(FRAMEWORKS))

    ranked = [
        (key, scores[key])
        for key in sorted(scores)
        if scores[key] > 0 and key not in disabled
    ]
    ranked.sort(key=lambda item: (-item[1], item[0]))

    primary = None
    secondary = None
    reason = []
    if ranked:
        primary = "%s %s" % (ranked[0][0], FRAMEWORKS[ranked[0][0]])
        reason.append("primary %s 得分 %d：%s" % (ranked[0][0], ranked[0][1], RULE_LABELS[ranked[0][0]]))
        if len(ranked) > 1:
            secondary = "%s %s" % (ranked[1][0], FRAMEWORKS[ranked[1][0]])
            reason.append("secondary %s 得分 %d：%s" % (ranked[1][0], ranked[1][1], RULE_LABELS[ranked[1][0]]))
    for key in disabled:
        reason.append("禁用 %s：命中禁用场景" % key)

    b_class = bool(
        signals["needs_format"]
        or signals["task_kind"] in ("extract", "rewrite")
        or signals["small_edit"]
        or signals["format_only"]
    )
    return {
        "primary": primary,
        "secondary": secondary,
        "b_class": b_class,
        "reason": reason,
    }


def main(argv):
    parser = Parser(description="按信号给 A 类思维框架打分排序。")
    parser.add_argument("--input", required=True, help="信号 JSON 文件路径")
    parser.add_argument("--task-kind", choices=TASK_KINDS, help="仅用于快速检查：与文件中的 task_kind 不一致时报错退出 1")
    args = parser.parse_args(argv)

    signals = validate(read_signals(args.input))
    if args.task_kind and args.task_kind != signals["task_kind"]:
        sys.stderr.write("--task-kind=%s 与文件中的 %s 不一致\n" % (args.task_kind, signals["task_kind"]))
        return 1

    sys.stdout.write(json.dumps(score(signals), ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
