# -*- coding: utf-8 -*-
"""生成 docs/quota_check.md —— AC4 要求的逐句核对表（人工过目用）。

列：样例 | 档位 | 输入的剩余名额 | 文案里的名额表述命中 | 结论 | 是否允许
买家复核：python tools/build_quota_table.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import check, cfg   # noqa: E402


def main():
    samples = json.load(open(os.path.join(ROOT, "data", "samples.json"), encoding="utf-8"))
    outs = json.load(open(os.path.join(ROOT, "data", "outputs.json"), encoding="utf-8"))
    bad, table = check.check_quota(outs, samples)
    lines = ["# 名额表述逐句核对表", "",
             "生成命令：`python tools/build_quota_table.py`　规则：`templates.yaml` 的 quota_phrases=%s"
             % (cfg.quota_phrases,), "",
             "| 样例 | 档位 | 输入剩余名额 | 命中词 | 结论 | 允许 |", "| --- | --- | --- | --- | --- | --- |"]
    for sid, tier, left, hits, verdict, allow in table:
        lines.append("| %s | %s | %s | %s | %s | %s |"
                     % (sid, tier, "（空）" if left is None else left, hits, verdict, allow))
    lines += ["", "违规条数：%d（必须为 0）" % len(bad), ""]
    open(os.path.join(ROOT, "docs", "quota_check.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print("WROTE docs/quota_check.md rows=%d violations=%d" % (len(table), len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
