# S5-OPS-020 社群与朋友圈短文案提示词：三档长度与提醒节奏

全部样例数据虚构，不含真实企业与个人信息。

feature_code：`ops.copy.community`　模板路径：`prompts/ops/copy_community/v1.md`

## 目录

```
prompts/ops/copy_community/v1.md   提示词模板（front-matter 声明变量，正文是写作规则）
templates.yaml                     三档上限、提醒上限、禁用词、名额词表、必需变量（唯一定义处）
tools/cfg.py                       读 templates.yaml（零依赖，不用 PyYAML）
tools/render.py                    规则桩生成器：把变量填进句式，产出三档 + 四段提醒
tools/check.py                     检查器：加载器校验 / 字数 / 禁用词 / 名额表述 / 一致性 / 费用引用
tools/verify.py                    16 条断言，带实测值
tools/mutate.py                    8 处变异，改坏后测试必须变红
tools/build_quota_table.py         生成 docs/quota_check.md（逐句核对表）
tools/pii_scan.py                  虚构性扫描
tools/make_zip.py                  生成 SHA256SUMS 与 dist/ 交付 zip
tools/packcfg.py                   排除清单唯一定义处
data/samples.json                  3 组虚构输入
data/outputs.json                  3 组调用结果（由 render.py 生成，与现算结果比对见测试）
docs/writing_rules.md              写作规则说明（工单交付物之一）
docs/quota_check.md                名额表述逐句核对表
report/                            Windows 与 Ubuntu 两侧运行日志
```

## 一键复核

零依赖，Python 3.11+ 标准库即可，不需要 PostgreSQL / Redis / 任何模型服务。

```bash
python tools/render.py              # 重新生成 data/outputs.json
python -m pytest -v                 # 18 passed
python tools/verify.py              # 16 条断言，应输出 SUMMARY 16/16 PASS
python tools/mutate.py              # 8 处变异全部被抓到才返回 0
python tools/build_quota_table.py   # 重新生成逐句核对表
python tools/pii_scan.py            # 应输出 hits=0
```

## 关于模型调用

真实环境里三档文案与四段提醒由模型生成（S5-GW 模型网关与 AI 复核队列）。
本单**不调用任何真实模型服务**，`tools/render.py` 是按模板规则写的等价接口桩：
它产出与模型同样结构的 JSON，让检查器有真实输入可跑，也让买家能在没有模型账号的情况下
自己复跑全部断言。README 在此写明对接点：渲染结果写 `pending_review` 并返回 `draft_id`，
队列接口为 `POST /api/ops/review-queue`；替换成真实网关时只要保持输出 JSON 结构不变，
`tools/check.py` 与全部测试无需改动。

## 字数口径

按 Unicode 码点计，中英混排都算 1 个字；**报名链接不计入字数**——它是结构化字段
`signup_link`，在输出顶层出现一次。`tools/verify.py` 的 V04 打印不含链接的字数、
V05 打印含链接的字数，两个口径都摆出来供买家按自己的口径复核。

## 关于校验和

`report/` 下的日志由上面这些命令覆写，所以它们**不进** `SHA256SUMS`
（列进去的话，买家跑一遍复核就会看到校验和不一致）。
`SHA256SUMS` 覆盖的是模板、配置、代码、测试与文档；
`tools/make_zip.py` 结束时自检「zip 条目数 == 校验和条数 + report 条目数 + 1」，不通过即非零退出。
