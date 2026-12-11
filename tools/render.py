# -*- coding: utf-8 -*-
"""规则桩生成器：把模板变量填进固定句式，产出三档文案与四段提醒。

真实环境里这一步由模型完成（S5-GW 模型网关），本单不调用任何真实模型服务，
用接口桩等价实现，目的是让「检查器」有真实输入可跑。README 写明对接点。

字数口径（重要）：文案正文统计可见文字，**报名链接不计入字数**。
链接是结构化字段 signup_link，在输出顶层出现一次；三档文案里统一写「报名入口见报名链接」。
这样 60 字档才装得下活动名、时间、地点，而不是被一条 38 字符的 URL 吃掉。
检查器会同时打印「不含链接字数」与「含链接字数」两个值，口径可当场核对。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cfg                                  # noqa: E402


def _quota_tail(seats):
    """名额表述：只有输入剩余名额是正整数时才允许提；为空或 0 一律不提。"""
    if isinstance(seats, int) and seats > 0:
        return "，名额 %d 位" % seats
    return ""


def _short(s):
    return "%s · %s · %s%s。报名入口见报名链接。" % (
        s["activity_name"], s["start_time"], s["location"], _quota_tail(s.get("seats_left")))


def _medium(s):
    return "%s 将在 %s 于 %s 举行%s。费用：%s。报名入口见报名链接，欢迎提前登记。" % (
        s["activity_name"], s["start_time"], s["location"],
        _quota_tail(s.get("seats_left")), s["fee_text"])


def _long(s):
    return ("%s 报名开启。时间 %s，地点 %s%s。费用说明：%s。"
            "本次活动面向会员企业的负责人与业务骨干，现场安排主题分享与合作洽谈两节，"
            "报名入口见报名链接，我们会按登记顺序安排席位并发送参会提示。") % (
        s["activity_name"], s["start_time"], s["location"],
        _quota_tail(s.get("seats_left")), s["fee_text"])


def _reminders(s):
    name, when, where = s["activity_name"], s["start_time"], s["location"]
    return {
        "T-3": {"text": "%s 三天后开始，%s，%s。现在可以报名。" % (name, when, where),
                "suggested_at": "活动前 3 天 10:00"},
        "T-1": {"text": "明天 %s 举行 %s，地点 %s，记得安排时间。" % (when, name, where),
                "suggested_at": "活动前 1 天 10:00"},
        "T-0": {"text": "今天 %s 在 %s 开始，请在开始前 2 小时完成报名确认。" % (name, where),
                "suggested_at": "活动开始前 2 小时"},
        "T+1": {"text": "%s 已结束，感谢参与，回顾内容稍后整理发出。" % name,
                "suggested_at": "活动后 1 天 10:00"},
    }


def render(sample):
    return {
        "sample_id": sample["id"],
        "feature_code": "ops.copy.community",
        "output_level": "L2",
        "signup_link": sample["signup_link"],
        "tiers": {"short": _short(sample), "medium": _medium(sample), "long": _long(sample)},
        "reminders": _reminders(sample),
    }


def main():
    samples = json.load(open(os.path.join(ROOT, "data", "samples.json"), encoding="utf-8"))
    outs = [render(s) for s in samples]
    with open(os.path.join(ROOT, "data", "outputs.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(outs, f, ensure_ascii=False, indent=1)
        f.write("\n")
    for o in outs:
        print("RENDER %s tiers=%s reminders=%s link_len=%d"
              % (o["sample_id"], {k: len(v) for k, v in o["tiers"].items()},
                 {k: len(v["text"]) for k, v in o["reminders"].items()},
                 len(o["signup_link"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
