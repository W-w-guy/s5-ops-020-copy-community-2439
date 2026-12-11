# -*- coding: utf-8 -*-
"""逐条 AC 断言器：12 条，带实测值，任何一条失败即非零退出。

买家复核：python tools/verify.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cfg                                  # noqa: E402
import check                                # noqa: E402

OUT = []


def chk(ac, vid, name, cond, detail=""):
    OUT.append(bool(cond))
    print("[%s] [%s] %s %s" % ("PASS" if cond else "FAIL", ac, "%s %s" % (vid, name), detail))


def load():
    samples = json.load(open(os.path.join(ROOT, "data", "samples.json"), encoding="utf-8"))
    outs = json.load(open(os.path.join(ROOT, "data", "outputs.json"), encoding="utf-8"))
    return samples, outs


def main():
    samples, outs = load()

    # ---- 环境：模板与配置本身 ----
    ok, declared, err = check.load_template()
    chk("环境", "V00", "模板通过加载器校验（变量声明齐全、正文无未声明变量）", ok,
        "变量=%s 错误=%s" % (declared, err or "无"))
    chk("环境", "V00b", "templates.yaml 的三档上限与提醒上限被读到", cfg.tiers == {"short": 60, "medium": 150, "long": 300} and cfg.reminders == 80,
        "tiers=%s reminders=%s" % (cfg.tiers, cfg.reminders))

    # ---- AC1：模板通过加载器校验 ----
    vlist = declared
    chk("AC1", "V01", "加载器输出变量清单且必需的六个变量都在",
        all(v in vlist for v in cfg.required_vars) and len(vlist) == len(cfg.required_vars),
        "vlist=%s（须 6 个）" % vlist)
    # 反向对照：删掉一个变量声明必须报错
    tmp = os.path.join(ROOT, "_tpl_broken.md")
    body = open(check.TPL, encoding="utf-8").read().replace("  - seats_left\n", "", 1)
    open(tmp, "w", encoding="utf-8", newline="\n").write(body)
    ok2, _d2, err2 = check.load_template(tmp)
    os.remove(tmp)
    chk("AC1", "V02", "反向对照：删掉一个变量声明后同一加载器必须报错", (not ok2) and ("缺必需变量" in err2),
        "ok=%s 错误=%s" % (ok2, err2[:60]))
    # 第二条路径：正文用了未声明变量也要报错
    body3 = open(check.TPL, encoding="utf-8").read().replace("{{fee_text}}", "{{fee_txt}}", 1)
    open(tmp, "w", encoding="utf-8", newline="\n").write(body3)
    ok3, _d3, err3 = check.load_template(tmp)
    os.remove(tmp)
    chk("AC1", "V03", "第二条路径：正文引用未声明变量（fee_txt）时加载器必须报错", (not ok3) and ("未声明" in err3),
        "ok=%s 错误=%s" % (ok3, err3[:60]))

    # ---- AC2：三档字数 ----
    rows = check.check_lengths(outs)
    over = [r for r in rows if r[5]]
    chk("AC2", "V04", "3 组样例三档文案字数均不超过各自上限（60/150/300）", len(rows) == 9 and not over,
        "实测=%s" % [(r[0], r[1], r[2], r[4]) for r in rows])
    chk("AC2", "V05", "含链接口径一并给出（不作为判据，只为可核对）",
        all(r[3] >= r[2] for r in rows),
        "含链接=%s" % [(r[0], r[1], r[3]) for r in rows])
    # 边界：恰好上限 / 上限+1
    edge = []
    for tier, limit in cfg.tiers.items():
        edge.append((tier, limit, check.char_len("字" * limit) <= limit,
                     check.char_len("字" * (limit + 1)) > limit))
    chk("AC2", "V06", "边界两侧对照：恰好 60/150/300 通过、61/151/301 超限", all(a and b for _t, _l, a, b in edge),
        "边界=%s" % [(t, l, "60通过" if a else "错", "61超限" if b else "错") for t, l, a, b in edge])

    # ---- AC3：不得出现 @所有人 ----
    # 逐条扫描：每段单独判一次，并逐个报出该段的命中数 ——
    # 汇总只写「命中=0」看不出到底扫了几个对象，也分不清「全扫了」与「只扫了一段」。
    segs = []
    for o in outs:
        for tier, s in o["tiers"].items():
            segs.append(("%s:%s" % (o["sample_id"], tier), s))
        for k, v in o["reminders"].items():
            segs.append(("%s:%s" % (o["sample_id"], k), v["text"]))
    per = [(name, len(check.find_banned(s))) for name, s in segs]
    hits = [n for n, c in per if c]
    chk("AC3", "V07", "样例输出全文不含 @所有人（21 段逐条扫描）", hits == [],
        "逐条=%s 命中段=%s" % (" ".join("%s=%d" % (n, c) for n, c in per), hits or "无"))
    # 禁止类必须有反证：构造含该词的文本，同一检查器必须命中
    probe = "欢迎参加本次活动，@所有人 请准时到场。"
    chk("AC3", "V08", "反证：构造含 @所有人 的文本必须被同一检查器命中",
        check.find_banned(probe) == ["@所有人"], "构造文本命中=%s" % check.find_banned(probe))
    probe2 = "本条为近似写法：＠所有人 请留意。"   # 全角，刻意不命中，证明是字面精确判
    chk("AC3", "V09", "边界：全角 ＠所有人 不误判（判据是字面精确匹配，不是模糊近似）",
        check.find_banned(probe2) == [], "全角文本命中=%s" % check.find_banned(probe2))

    # ---- AC4：名额表述 ----
    bad, table = check.check_quota(outs, samples)
    chk("AC4", "V10", "剩余名额为空或 0 的样例不含仅剩/最后类名额表述", bad == [],
        "违规=%s" % (bad or "无（逐句核对 %d 行）" % len(table)))
    seat = {s["id"]: s.get("seats_left") for s in samples}
    empty_ids = [k for k, v in seat.items() if not (isinstance(v, int) and v > 0)]
    chk("AC4", "V11", "边界：S2（空）与 S3（0）两组都覆盖到，S1（8）组允许提名额",
        set(empty_ids) == {"S2", "S3"} and "名额 8 位" in outs[0]["tiers"]["short"],
        "禁名额组=%s S1含名额=%s" % (sorted(empty_ids), "名额 8 位" in outs[0]["tiers"]["short"]))
    # 反证：把 S1 的名额改成空，同一检查器必须报违规
    probe_out = json.loads(json.dumps(outs))
    probe_out[0]["tiers"]["short"] = probe_out[0]["tiers"]["short"].replace("，名额 8 位", "，仅剩 8 席")
    probe_s = [dict(s) for s in samples]
    probe_s[0]["seats_left"] = None
    bad2, _t2 = check.check_quota(probe_out, probe_s)
    chk("AC4", "V12", "反证：名额为空却出现「仅剩」时必须被判违规",
        len(bad2) >= 1, "构造样例违规=%s" % bad2[:2])

    # ---- 附加：三档信息一致 + 费用原样引用 ----
    inc = check.check_consistency(outs, samples)
    chk("AC1", "V13", "三档之间时间、地点、报名入口三项逐字一致", inc == [], "不一致=%s" % (inc or "无（%d 项 × 9 段全一致）" % 3))
    fee = check.check_fee_verbatim(outs, samples)
    chk("AC2", "V14", "fee_text 在三档里逐字原样引用（AI 不做金额计算）", fee == [], "未原样引用=%s" % (fee or "无"))


    # ---- 交付纪律：被校验和覆盖的文本文件必须纯 LF ----
    # Ubuntu clone 与 Windows 工作区若换行不一致，sha256sum -c 会报 FAILED，
    # 而 Windows 侧自己是绿的、看不见。这条把差异变成断言。
    cr = []
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache", ".git", "dist", "report")]
        for f in files:
            if f.endswith((".png", ".zip", ".xlsx")):
                continue
            fp = os.path.join(root, f)
            if b"\r\n" in open(fp, "rb").read():
                cr.append(os.path.relpath(fp, ROOT).replace(os.sep, "/"))
    chk("环境", "V15", "被校验和覆盖的文本文件全部纯 LF（无 CRLF）", cr == [],
        "含 CR 的文件=%s" % (cr or "无"))

    n = len(OUT); okn = OUT.count(True)
    print("\nSUMMARY %d/%d PASS" % (okn, n))
    return 1 if okn != n else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        print("[FAIL] 断言器异常 %s: %s" % (type(e).__name__, e))
        sys.exit(2)
