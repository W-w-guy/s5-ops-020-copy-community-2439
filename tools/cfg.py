# -*- coding: utf-8 -*-
"""读取 templates.yaml —— 字数与口径上限的唯一定义处。

刻意不用 PyYAML：买家环境不一定装，且本文件格式固定、只有两层键值，
自己解析 30 行就够，零依赖更稳。若环境里有 PyYAML 也可用（测试里交叉验证两条路径一致）。
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


class _Cfg(object):
    def __init__(self):
        self.path = os.path.join(ROOT, "templates.yaml")
        self.tiers = {}
        self.reminders = 0
        self.banned_phrases = []
        self.quota_phrases = []
        self.required_vars = []
        self._load()

    def _load(self):
        section = None
        for raw in open(self.path, encoding="utf-8"):
            line = raw.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line.startswith((" ", "-")):
                key, _, val = line.strip().partition(":")
                key, val = key.strip(), val.strip()
                if val:                      # 顶层标量，如 reminders: 80
                    if key == "reminders":
                        self.reminders = int(val)
                    section = None
                    continue
                section = key                # 顶层小节头
                continue
            if section == "tiers" and line.startswith("  "):
                k, _, v = line.strip().partition(":")
                self.tiers[k.strip()] = int(v.strip())
            elif section in ("banned_phrases", "quota_phrases", "required_vars"):
                m = re.match(r'\s*-\s*"?(.*?)"?\s*$', line)
                if m:
                    getattr(self, section).append(m.group(1))


CFG = _Cfg()
tiers = CFG.tiers
reminders = CFG.reminders
banned_phrases = CFG.banned_phrases
quota_phrases = CFG.quota_phrases
required_vars = CFG.required_vars
