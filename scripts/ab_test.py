#!/usr/bin/env python3
"""多版本提示词评估：四指标加权评分 + ELO 对战 + 失败信号一票否决。

输入 JSON：
{
  "versions": [
    {"name": "v1", "accuracy": 4, "consistency": 3,
     "tokenEfficiency": 5, "responseTime": 4,
     "failedSignals": []}
  ],
  "weights": {"accuracy": 0.4, "consistency": 0.3,
              "tokenEfficiency": 0.2, "responseTime": 0.1}
}

输出：stdout 打印 JSON，含 ranking（按 ELO 降序）与 winner。
退出码：0 成功；1 命令行参数错误；2 输入数据错误。
"""

import argparse
import json
import sys

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

METRICS = ("accuracy", "consistency", "tokenEfficiency", "responseTime")
DEFAULT_WEIGHTS = {"accuracy": 0.4, "consistency": 0.3, "tokenEfficiency": 0.2, "responseTime": 0.1}
ELO_INITIAL = 1200
ELO_WIN = 25
ELO_LOSS = 25
ELO_DRAW = 10


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("参数错误: %s\n" % message)
        raise SystemExit(1)


def read_input(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        sys.stderr.write("读取输入文件失败: %s\n" % exc)
        raise SystemExit(1)
    except json.JSONDecodeError as exc:
        sys.stderr.write("输入不是合法 JSON: %s\n" % exc)
        raise SystemExit(2)


def validate(data):
    if not isinstance(data, dict):
        sys.stderr.write("输入必须是 JSON 对象\n")
        raise SystemExit(2)
    versions = data.get("versions")
    if not isinstance(versions, list) or len(versions) == 0:
        sys.stderr.write("versions 必须是非空数组\n")
        raise SystemExit(2)

    weights = data.get("weights", DEFAULT_WEIGHTS)
    if not isinstance(weights, dict):
        sys.stderr.write("weights 必须是对象\n")
        raise SystemExit(2)
    for key in METRICS:
        value = weights.get(key, DEFAULT_WEIGHTS[key])
        if not isinstance(value, (int, float)) or value < 0:
            sys.stderr.write("weights.%s 必须是非负数\n" % key)
            raise SystemExit(2)
    total = sum(weights.get(key, DEFAULT_WEIGHTS[key]) for key in METRICS)
    if abs(total - 1.0) > 1e-6:
        sys.stderr.write("weights 之和必须为 1，实际为 %s\n" % total)
        raise SystemExit(2)

    names = set()
    for index, version in enumerate(versions):
        if not isinstance(version, dict):
            sys.stderr.write("versions[%d] 必须是对象\n" % index)
            raise SystemExit(2)
        name = version.get("name")
        if not isinstance(name, str) or name.strip() == "":
            sys.stderr.write("versions[%d].name 必须是非空字符串\n" % index)
            raise SystemExit(2)
        if name in names:
            sys.stderr.write("versions 中存在重名: %s\n" % name)
            raise SystemExit(2)
        names.add(name)
        for key in METRICS:
            value = version.get(key)
            if not isinstance(value, (int, float)) or not 1 <= value <= 5:
                sys.stderr.write("%s.%s 必须是 1-5 的数字\n" % (name, key))
                raise SystemExit(2)
        signals = version.get("failedSignals", [])
        if not isinstance(signals, list) or any(not isinstance(item, str) for item in signals):
            sys.stderr.write("%s.failedSignals 必须是字符串数组\n" % name)
            raise SystemExit(2)
    return versions, weights


def weighted(version, weights):
    return round(sum(version[key] * weights.get(key, DEFAULT_WEIGHTS[key]) for key in METRICS), 4)


def expected(ra, rb):
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


def run(versions, weights):
    rows = []
    for version in versions:
        rows.append({
            "name": version["name"],
            "total": weighted(version, weights),
            "elo": ELO_INITIAL,
            "disqualified": len(version.get("failedSignals", [])) > 0,
            "failedSignals": list(version.get("failedSignals", [])),
        })

    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = rows[i], rows[j]
            ea = expected(a["elo"], b["elo"])
            eb = 1.0 - ea
            if a["total"] > b["total"]:
                delta_a, delta_b = ELO_WIN, -ELO_LOSS
            elif a["total"] < b["total"]:
                delta_a, delta_b = -ELO_LOSS, ELO_WIN
            else:
                delta_a, delta_b = ELO_DRAW, -ELO_DRAW
            a["elo"] = int(round(a["elo"] + delta_a + (ea - 0.5) * 0))
            b["elo"] = int(round(b["elo"] + delta_b + (eb - 0.5) * 0))
            a["lastExpected"] = round(ea, 4)
            b["lastExpected"] = round(eb, 4)

    ranking = sorted(rows, key=lambda row: (-row["elo"], -row["total"], row["name"]))
    qualified = [row for row in ranking if not row["disqualified"]]
    return {
        "ranking": ranking,
        "winner": qualified[0]["name"] if qualified else None,
        "weights": {key: weights.get(key, DEFAULT_WEIGHTS[key]) for key in METRICS},
    }


def main(argv):
    parser = Parser(description="四指标加权评分 + ELO 对战 + 失败信号一票否决。")
    parser.add_argument("--input", required=True, help="评估输入 JSON 文件路径")
    args = parser.parse_args(argv)

    versions, weights = validate(read_input(args.input))
    sys.stdout.write(json.dumps(run(versions, weights), ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
