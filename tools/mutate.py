# -*- coding: utf-8 -*-
"""变异测试：改坏交付件，断言测试必须变红。全程在临时副本里做，交付树只读。

每条变异都抄整行（含行尾注释），否则按行块比对时锚点对不上，会伪装成「变异无效」。
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)      # tools/ 的上一级才是交付根

MUT = [
    ("M1", "tools/render.py", "def _quota_tail(seats):", "def _quota_tail_disabled(seats):",
     "名额表述函数被改名，调用处 NameError"),
    ("M2", "tools/render.py",
     '    if isinstance(seats, int) and seats > 0:', '    if True:',
     "名额表述无条件输出（空名额也写「名额 0 位」）"),
    ("M3", "templates.yaml", "  short: 60", "  short: 40",
     "short 上限从 60 改成 40（应有三档超限）"),
    ("M4", "tools/render.py", '        "T-3": {"text"', '        "T-3x": {"text"',
     "提醒序列缺 T-3 键"),
    ("M5", "tools/check.py", '    return [p for p in phrases if p in text]',
     '    return []',
     "禁用词检查恒返回空（@所有人 不再被拦）"),
    ("M6", "tools/check.py",
     '            if hits and not allowed:', '            if False:',
     "名额表述违规恒不报（AC4 失效）"),
    ("M7", "tools/check.py",
     '    missing = [v for v in cfg.required_vars if v not in declared]',
     '    missing = []',
     "加载器不再校验必需变量（AC1 失效）"),
    ("M8", "tools/check.py",
     '    return (not errs), declared, "；".join(errs)',
     '    return True, declared, ""',
     "加载器恒返回通过"),
]


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300,
                          creationflags=0x08000000 if os.name == "nt" else 0)


def main():
    caught = missed = invalid = 0
    for mid, rel, old, new, desc in MUT:
        tmp = tempfile.mkdtemp(prefix="mut2439_")
        ig = shutil.ignore_patterns("__pycache__", ".pytest_cache", "dist", "_*", ".git")
        for d in ("tools", "tests", "data", "prompts"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ig)
        for f in ("templates.yaml", "pytest.ini"):
            shutil.copy(os.path.join(ROOT, f), os.path.join(tmp, f))
        p = os.path.join(tmp, rel)
        src = open(p, encoding="utf-8").read()
        if old not in src:
            print("[INVALID] %s %s 锚点未命中：%r" % (mid, desc, old[:50]))
            invalid += 1
            continue
        open(p, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
        r = run([sys.executable, "-m", "pytest", "-x", "-q", "--no-header",
                 "-p", "no:cacheprovider", "-o", "addopts="], tmp)
        fails = [x for x in (r.stdout or "").splitlines() if "FAILED" in x or "ERROR" in x]
        if r.returncode != 0 and fails:
            print("[CAUGHT] %s %s -> 测试正确地变红了（%d 条失败）" % (mid, desc, len(fails)))
            caught += 1
        elif r.returncode != 0:
            print("[WEAK] %s %s -> 非零退出但无用例级失败" % (mid, desc))
            missed += 1
        else:
            print("[MISSED] %s %s -> 测试仍全绿" % (mid, desc))
            missed += 1
    print("\nMUTATION SUMMARY: CAUGHT %d / MISSED %d / INVALID %d（共 %d）"
          % (caught, missed, invalid, len(MUT)))
    return 0 if (missed == 0 and invalid == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
