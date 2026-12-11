# -*- coding: utf-8 -*-
"""检查器：模板加载校验 + 字数 + 禁用词 + 名额表述 + 三档信息一致性。

所有上限与词表都从 templates.yaml 读（见 cfg.py），代码里不写死任何数字，
这样改配置就改判据 —— 测试里会把配置改成 62 再跑一遍来证明这一点。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cfg                                  # noqa: E402

TPL = os.path.join(ROOT, "prompts", "ops", "copy_community", "v1.md")


def load_template(path=TPL):
    """加载器：返回 (ok, 变量清单, 错误信息)。

    校验三件事：① front-matter 存在且能被解析；② variables 列表齐全且与
    templates.yaml 的 required_vars 完全一致；③ 正文里出现的 {{var}} 都在声明里。
    第三条专抓「模板正文用了未声明的变量」，这类错误在渲染时才会炸。
    """
    if not os.path.exists(path):
        return False, [], "模板文件不存在：%s" % path
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---"):
        return False, [], "缺 front-matter"
    end = text.find("\n---", 3)
    if end < 0:
        return False, [], "front-matter 未闭合"
    head = text[3:end]
    declared, in_vars = [], False
    for line in head.splitlines():
        s = line.strip()
        if s.startswith("variables:"):
            in_vars = True
            continue
        if in_vars:
            if s.startswith("- "):
                declared.append(s[2:].strip())
            elif s and not s.startswith("-"):
                in_vars = False
    body = text[end:]
    used = sorted(set(re.findall(r"\{\{(\w+)\}\}", body)))
    undeclared = [u for u in used if u not in declared]
    missing = [v for v in cfg.required_vars if v not in declared]
    extra = [v for v in declared if v not in cfg.required_vars]
    errs = []
    if missing:
        errs.append("缺必需变量：%s" % missing)
    if extra:
        errs.append("声明了未在配置里的变量：%s" % extra)
    if undeclared:
        errs.append("正文用了未声明的变量：%s" % undeclared)
    return (not errs), declared, "；".join(errs)


def char_len(s):
    """按 Unicode 码点计字（中英混排都按 1 个字算），文档里写明这个口径。"""
    return len(s)


def check_lengths(outputs):
    """逐组逐档数字数。

    返回 [(sample_id, tier, 不含链接字数, 含链接字数, 上限, 是否超限)]。
    两个字数都给出：口径是「文案正文不含链接」，但含链接的读数一并打印，
    买家可以自己判断要不要按另一个口径算 —— 不给第二个数就是藏。
    """
    rows = []
    for o in outputs:
        link = o.get("signup_link", "")
        for tier, limit in cfg.tiers.items():
            txt = o["tiers"][tier]
            n = char_len(txt)
            n_with = n + (char_len(link) if link and link not in txt else 0)
            rows.append((o["sample_id"], tier, n, n_with, limit, n > limit))
    return rows


def check_reminders(outputs):
    rows = []
    for o in outputs:
        for key, val in o["reminders"].items():
            n = char_len(val["text"])
            rows.append((o["sample_id"], key, n, cfg.reminders, n > cfg.reminders))
    return rows


def find_banned(text, phrases=None):
    """返回命中的禁用词列表。用字面 in 判，不用正则 —— 正则写错会恒 0 命中。"""
    phrases = cfg.banned_phrases if phrases is None else phrases
    return [p for p in phrases if p in text]


def all_text(outputs):
    """把三档与四段提醒拼起来，供禁用词与名额表述的全量扫描。"""
    parts = []
    for o in outputs:
        parts.extend(o["tiers"].values())
        parts.extend(v["text"] for v in o["reminders"].values())
    return "\n".join(parts)


def check_quota(outputs, samples):
    """名额表述：剩余名额为空或 0 的样例，不得出现名额类表述。

    返回 (违规清单, 逐句核对表)。逐句核对表就是 AC4 要求的「人工核对记录」数据源。
    """
    seat = {s["id"]: s.get("seats_left") for s in samples}
    bad, table = [], []
    for o in outputs:
        left = seat.get(o["sample_id"])
        allowed = isinstance(left, int) and left > 0
        for tier, text in list(o["tiers"].items()) + [
                (k, v["text"]) for k, v in o["reminders"].items()]:
            hits = [p for p in cfg.quota_phrases if p in text]
            verdict = "命中" if hits else "未命中"
            if hits and not allowed:
                bad.append((o["sample_id"], tier, hits))
            table.append((o["sample_id"], tier, left, hits or "-", verdict,
                          "放行" if allowed else "禁止"))
    return bad, table


def check_consistency(outputs, samples):
    """三档信息一致性。

    时间、地点：三项必须同时逐字出现在三档里（写死在文案里才对）。
    报名入口：按顶层的 signup_link 字段校验 —— 它只出现一次，值与输入逐字相同，
    三档文案统一写「报名入口见报名链接」。这样 60 字档才装得下必要信息，
    也不会让一份链接在九个地方各写一遍（那是重复，不是一致）。
    """
    bad = []
    for o, s in zip(outputs, samples):
        for field in ("start_time", "location"):
            val = s[field]
            for tier in cfg.tiers:
                if val not in o["tiers"][tier]:
                    bad.append((o["sample_id"], tier, field))
        if o.get("signup_link") != s["signup_link"]:
            bad.append((o["sample_id"], "signup_link", "顶层字段与输入不一致"))
        for tier in cfg.tiers:
            if "报名链接" not in o["tiers"][tier]:
                bad.append((o["sample_id"], tier, "缺报名方式表述"))
    return bad


def check_fee_verbatim(outputs, samples):
    """费用原样引用。

    工单要求「费用原样引用 fee_text，AI 不计算金额」。medium 与 long 必须逐字引用；
    short 是 60 字档，装不下费用描述时允许不写，但**一旦出现金额数字，必须能在
    fee_text 里原样找到** —— 判据是「不许算出新数字」，不是「三档都必须写费用」。
    """
    bad = []
    for o, s in zip(outputs, samples):
        for tier in ("medium", "long"):
            if s["fee_text"] not in o["tiers"][tier]:
                bad.append((o["sample_id"], tier, "fee_text 未原样引用"))
        for tier, txt in o["tiers"].items():
            # 只认带单位的金额形态（元 / 折 / %），不认裸数字 —— 裸数字会把日期
            # 2026-12-18 拆成 2026、12、18 当成金额，那样的判据是错的（本单踩过）。
            for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(元|折|%)", txt):
                if m.group(1) not in s["fee_text"]:
                    bad.append((o["sample_id"], tier, "出现 fee_text 之外的金额 %s" % m.group(0)))
    return bad
