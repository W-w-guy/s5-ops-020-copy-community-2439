# -*- coding: utf-8 -*-
"""pytest 用例：按四条验收标准分组，与 tools/verify.py 的断言互为独立路径。

verify.py 直接用 check.py 的函数；这里用 pytest 的用例名与断言，两条路径分开写，
任一侧被改坏都能各自报红。
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cfg        # noqa: E402
import check      # noqa: E402


@pytest.fixture(scope="module")
def data():
    samples = json.load(open(os.path.join(ROOT, "data", "samples.json"), encoding="utf-8"))
    outs = json.load(open(os.path.join(ROOT, "data", "outputs.json"), encoding="utf-8"))
    return samples, outs


# ---------------- AC1 模板通过加载器校验 ----------------

def test_loader_ok():
    ok, declared, err = check.load_template()
    assert ok, err
    assert sorted(declared) == sorted(cfg.required_vars), declared


def test_loader_rejects_missing_var(tmp_path):
    body = open(check.TPL, encoding="utf-8").read().replace("  - seats_left\n", "", 1)
    p = tmp_path / "t.md"
    p.write_text(body, encoding="utf-8")
    ok, _d, err = check.load_template(str(p))
    assert not ok and "缺必需变量" in err, err


def test_loader_rejects_undeclared_var(tmp_path):
    body = open(check.TPL, encoding="utf-8").read().replace("{{fee_text}}", "{{fee_txt}}", 1)
    p = tmp_path / "t.md"
    p.write_text(body, encoding="utf-8")
    ok, _d, err = check.load_template(str(p))
    assert not ok and "未声明" in err, err


def test_consistency_across_tiers(data):
    samples, outs = data
    assert check.check_consistency(outs, samples) == []


# ---------------- AC2 三档字数 ----------------

def test_tier_lengths_within_limits(data):
    _s, outs = data
    rows = check.check_lengths(outs)
    assert len(rows) == 9
    over = [r for r in rows if r[5]]
    assert over == [], over


@pytest.mark.parametrize("limit", [60, 150, 300])
def test_length_boundary_exact_and_plus_one(limit):
    assert check.char_len("字" * limit) <= limit
    assert check.char_len("字" * (limit + 1)) > limit


def test_reminder_lengths_within_limit(data):
    _s, outs = data
    rows = check.check_reminders(outs)
    assert len(rows) == 12
    assert [r for r in rows if r[4]] == []


def test_fee_verbatim(data):
    samples, outs = data
    assert check.check_fee_verbatim(outs, samples) == []


# ---------------- AC3 不得出现 @所有人 ----------------

def test_no_at_all_in_outputs(data):
    _s, outs = data
    assert check.find_banned(check.all_text(outs)) == []


def test_at_all_probe_is_detected():
    """禁止类断言的反证：构造含该词的文本必须命中，否则正则写错也全绿。"""
    assert check.find_banned("请 @所有人 准时参加。") == ["@所有人"]


def test_fullwidth_at_not_matched():
    assert check.find_banned("＠所有人 请留意。") == []


# ---------------- AC4 名额表述 ----------------

def test_quota_phrases_absent_when_no_seats(data):
    samples, outs = data
    bad, table = check.check_quota(outs, samples)
    assert bad == [], bad
    assert len(table) == 21


def test_quota_allowed_when_seats_positive(data):
    _s, outs = data
    assert "名额 8 位" in outs[0]["tiers"]["short"]


def test_quota_violation_is_caught(data):
    """反证：名额为空却写出「仅剩」必须被判违规。"""
    samples, outs = data
    probe_out = json.loads(json.dumps(outs))
    probe_out[0]["tiers"]["short"] = probe_out[0]["tiers"]["short"].replace("，名额 8 位", "，仅剩 8 席")
    probe_s = [dict(s) for s in samples]
    probe_s[0]["seats_left"] = None
    bad, _t = check.check_quota(probe_out, probe_s)
    assert len(bad) >= 1


def test_output_level_is_l2(data):
    """工单要求输出为 L2 草稿、进复核队列，不得直接对外发送。"""
    _s, outs = data
    assert all(o["output_level"] == "L2" for o in outs)
    assert all(o["feature_code"] == "ops.copy.community" for o in outs)

# ---------------- 产物可复现：data/outputs.json 必须等于 render.py 现算的结果 ----------------
# 这条是结构性必需：没有它，改坏 render.py 不会让任何用例变红，
# 因为测试读的是已提交的 outputs.json，而不是现算。
def test_outputs_reproducible_from_render(data):
    samples, outs = data
    import render
    again = [render.render(s) for s in samples]
    assert len(again) == len(outs)
    for a, b in zip(again, outs):
        assert a == b, "outputs.json 与 render.py 现算结果不一致：%s" % a["sample_id"]
