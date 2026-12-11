# -*- coding: utf-8 -*-
"""注入测试：往交付件里刻意注入缺陷，断言校验链必须变红。

与 mutate.py 的分工：
  mutate 改「引擎/规则」，注入后必须让 pytest 变红；
  inject 改「产物与交付物」——包括**字节级**的换行符注入，这类缺陷
  文本层注入表达不出来（Python 的 universal newlines 会把 \r\n 归一成 \n，
  读进来再写回去就变 LF，断言永远看不到 CR），必须用 open('wb') 直接写字节。

全程在临时副本里做，交付树只读；每条注入前先断言文件内容真的变了，
锚点没命中报 INVALID（既不算抓到也不算没抓到）。
买家复核：python tools/inject.py
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git", "dist", "_*")


def digest(root):
    """整棵树的 sha256 清单，用于证明注入没碰交付树。"""
    out = {}
    for r, dirs, files in os.walk(root):
        # report/ 排除：本脚本自己的日志正写在里面，算进去会把自己判成「交付树被改动」
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache", ".git", "dist", "report")]
        for f in files:
            fp = os.path.join(r, f)
            out[os.path.relpath(fp, root)] = hashlib.sha256(open(fp, "rb").read()).hexdigest()
    return out


def run_verify(root, regen=True):
    """★ 两种注入的处置相反，必须分开：

    - 改**配置**（templates.yaml）的注入：必须先跑 render 重新生成产物，
      否则读到的是旧 outputs.json，配置改了却看不出差别，会安静通过。
    - 改**产物**（outputs.json）的注入：绝不能重跑 render ——
      一跑就用正确内容把注入覆盖掉，注入等于没做（本单第一版就是这样
      I05/I06 双双 MISSED 的）。"""
    if regen:
        for cmd in (["tools/render.py"], ["tools/build_quota_table.py"]):
            subprocess.run([sys.executable] + cmd, cwd=root, capture_output=True, timeout=120,
                           creationflags=0x08000000 if os.name == "nt" else 0)
    return subprocess.run([sys.executable, "-u", "tools/verify.py"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=300,
                          creationflags=0x08000000 if os.name == "nt" else 0)


def text_patch(rel, old, new):
    def apply(root):
        p = os.path.join(root, rel)
        src = open(p, encoding="utf-8").read()
        if old not in src:
            return False, "锚点未命中：%r" % old[:40]
        open(p, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
        return True, ""
    return apply


def bytes_patch(rel, maker):
    def apply(root):
        p = os.path.join(root, rel)
        data = maker(open(p, "rb").read())
        if data is None:
            return False, "字节级改写未生效"
        open(p, "wb").write(data)
        return True, ""
    return apply


def to_crlf(b):
    """把 LF 换成 CRLF —— 文本层做不到，必须直接写字节。"""
    return b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


# (编号, 描述, 注入函数, 注入前是否重跑生成器)
INJ = [
    ("I01", "AC2 上限被改宽（short 60→200），字数断言必须变红",
     text_patch("templates.yaml", "  short: 60", "  short: 200"), True),
    ("I02", "禁用词表里删掉 @所有人，AC3 必须变红",
     text_patch("templates.yaml", '  - "@所有人"\n', ""), True),
    ("I03", "名额词表被清空，AC4 反证必须变红",
     text_patch("templates.yaml", '  - "仅剩"\n  - "最后"\n', ""), True),
    ("I04", "模板 front-matter 删掉 seats_left 声明，AC1 必须变红",
     text_patch("prompts/ops/copy_community/v1.md", "  - seats_left\n", ""), True),
    ("I05", "产物里塞进 @所有人（直接改 outputs.json），AC3 必须变红",
     lambda root: _inject_atall(root), False),
    ("I06", "产物名额为空却写出「仅剩 8 席」，AC4 必须变红",
     lambda root: _inject_quota(root), False),
    ("I07", "★ 字节级：samples.json 改成 CRLF，LF 断言 V15 必须变红",
     bytes_patch("data/samples.json", lambda b: to_crlf(b)), False),
    ("I08", "★ 字节级：spec.json 改成 CRLF，LF 断言 V15 必须变红",
     bytes_patch("spec.json", lambda b: to_crlf(b)), False),
]


def _load_out(root):
    p = os.path.join(root, "data", "outputs.json")
    return p, json.load(open(p, encoding="utf-8"))


def _inject_atall(root):
    p, d = _load_out(root)
    d[0]["tiers"]["short"] = d[0]["tiers"]["short"] + " @所有人 请准时"
    open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    return True, ""


def _inject_quota(root):
    p, d = _load_out(root)
    d[1]["tiers"]["short"] = d[1]["tiers"]["short"] + " 仅剩 8 席"
    open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    return True, ""


def main():
    before = digest(ROOT)
    caught = missed = invalid = 0
    for iid, desc, apply, regen in INJ:
        tmp = tempfile.mkdtemp(prefix="inj2439_")
        for d in ("tools", "tests", "data", "prompts", "docs"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=IGNORE)
        for f in ("templates.yaml", "pytest.ini", "spec.json"):
            shutil.copy(os.path.join(ROOT, f), os.path.join(tmp, f))
        ok, msg = apply(tmp)
        if not ok:
            print("[INVALID] %s %s -> %s" % (iid, desc, msg))
            invalid += 1
            continue
        r = run_verify(tmp, regen)
        fails = [L for L in (r.stdout or "").splitlines() if L.startswith("[FAIL]")]
        if r.returncode != 0 and fails:
            print("[CAUGHT] %s %s -> verify 正确地变红了（%d 条 FAIL：%s）"
                  % (iid, desc, len(fails), fails[0][:70]))
            caught += 1
        else:
            print("[MISSED] %s %s -> verify 仍全绿" % (iid, desc))
            missed += 1
    after = digest(ROOT)
    same = before == after
    print("\n交付树只读校验：%s" % ("通过（注入前后逐文件 sha256 完全相同）" if same
                                  else "失败：被改动 %s" % [k for k in after if before.get(k) != after.get(k)]))
    print("INJECT SUMMARY: 抓到 %d/%d，未抓 %d，失效 %d"
          % (caught, len(INJ), missed, invalid))
    return 0 if (missed == 0 and invalid == 0 and same) else 1


if __name__ == "__main__":
    sys.exit(main())
