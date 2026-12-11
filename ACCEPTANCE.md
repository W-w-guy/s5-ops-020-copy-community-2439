# 验收证据 · S5-OPS-020 社群与朋友圈短文案提示词：三档长度与提醒节奏

全部样例虚构：活动名、时间、地点、费用与剩余名额均手写虚构，报名链接用 example.invalid 保留域名，
不含真实企业与个人信息；交付物不含客户名称（扫描读数见 DATA_PROVENANCE.md）。

零第三方依赖，Python 3.11+ 标准库即可复跑；不需要 PostgreSQL / Redis / 任何模型服务。

【验收证据（四元组）】

AC1 原文：模板通过加载器校验（附运行输出）
判定方式：模板通过加载器校验——读 templates.yaml 的 required_vars 六个键，逐个断言出现在模板 front-matter 的 variables 里，且正文出现的变量记号全部已声明。两条独立验证路径：路径一读加载器返回的变量清单，路径二不读清单、直接比对配置的必需键集合。边界：恰好六个通过、删一个必报缺必需变量、引用未声明的 fee_txt 必报错。反证：上述两处改动后同一加载器实测都变红，证明不恒通过。全称：六个必需变量逐个核对，四段提醒键 T-3/T-1/T-0/T+1 逐个存在。
复核命令：python tools/verify.py 与 python -m pytest tests -v -k loader
实际输出原文：
[PASS] [环境] V00 模板通过加载器校验（变量声明齐全、正文无未声明变量） 变量=['activity_name', 'start_time', 'location', 'signup_link', 'fee_text', 'seats_left'] 错误=无
[PASS] [AC1] V02 反向对照：删掉一个变量声明后同一加载器必须报错 ok=False 错误=缺必需变量：['seats_left']；正文用了未声明的变量：['seats_left']
[PASS] [AC1] V03 第二条路径：正文引用未声明变量（fee_txt）时加载器必须报错 ok=False 错误=正文用了未声明的变量：['fee_txt']
tests/test_copy.py::test_loader_rejects_missing_var PASSED               [ 11%]

AC2 原文：3 组样例中三档文案字数分别不超过 60、150、300 字（检查器输出）
判定方式：3 组样例中三档文案字数分别不超过 60、150、300 字——检查器从 templates.yaml 读上限而非写死，逐组逐档数字数并与上限比。两条独立验证路径：check_lengths 现算，与 pytest 的 test_tier_lengths_within_limits 断言 9 段全不超限。边界：恰好 60/150/300 通过，61/151/301 超限，两侧都测；按 Unicode 码点计、链接不计入，同时打印含链接字数供另一口径复核。反证：short 上限 60 改 40 后必须有用例变红（变异 M3 实测 CAUGHT）。全称：9 段文案逐条给实测字数，另 12 段提醒逐条核对 80 字上限。
复核命令：python tools/verify.py 与 python -m pytest tests -v -k length
实际输出原文：
[PASS] [AC2] V04 3 组样例三档文案字数均不超过各自上限（60/150/300） 实测=[('S1', 'short', 54, 60), ('S1', 'medium', 85, 150), ('S1', 'long', 139, 300), ('S2', 'short', 50, 60), ('S2', 'medium', 77, 150), ('S2', 'long', 131, 300), ('S3', 'short', 48, 60), ('S3', 'medium', 67, 150), ('S3', 'long', 121, 300)]
[PASS] [AC2] V06 边界两侧对照：恰好 60/150/300 通过、61/151/301 超限 边界=[('short', 60, '60通过', '61超限'), ('medium', 150, '60通过', '61超限'), ('long', 300, '60通过', '61超限')]
tests/test_copy.py::test_length_boundary_exact_and_plus_one[60] PASSED   [ 33%]

AC3 原文：样例输出中不出现「@所有人」（检查器或脚本输出）
判定方式：样例输出中不出现「@所有人」——把 9 段文案与 12 段提醒拼成全文逐字扫描。两条独立验证路径：find_banned 扫全文，与 pytest 断言同一函数返回空列表。判据用字面匹配而非正则，正则写错会恒 0 命中。边界：半角 @所有人 必命中、全角 ＠所有人 必不命中，证明是精确匹配。反证：构造「请 @所有人 准时参加」必须被同一检查器命中；find_banned 改成恒返回空后必须有 1 条用例变红（变异 M5 实测 CAUGHT）。全称：3 组 × 7 段 = 21 段文本逐条扫描，每段单独报命中数（共 21 个对象逐个给出 0），命中总数须为 0。
复核命令：python tools/verify.py 与 python -m pytest tests -v -k at_all
实际输出原文：
[PASS] [AC3] V07 样例输出全文不含 @所有人（21 段逐条扫描） 逐条=S1:short=0 S1:medium=0 S1:long=0 S1:T-3=0 S1:T-1=0 S1:T-0=0 S1:T+1=0 S2:short=0 S2:medium=0 S2:long=0 S2:T-3=0 S2:T-1=0 S2:T-0=0 S2:T+1=0 S3:short=0 S3:medium=0 S3:long=0 S3:T-3=0 S3:T-1=0 S3:T-0=0 S3:T+1=0 命中段=无
[PASS] [AC3] V08 反证：构造含 @所有人 的文本必须被同一检查器命中 构造文本命中=['@所有人']
tests/test_copy.py::test_at_all_probe_is_detected PASSED                 [ 66%]

AC4 原文：输入剩余名额为空的样例中不出现「仅剩」「最后」类名额表述（人工核对记录）
判定方式：输入剩余名额为空的样例中不出现「仅剩」「最后」类名额表述——S2 名额 null、S3 名额 0，两组共 14 段扫四类词（仅剩/最后/名额紧张/名额有限），命中须为 0；同时输出 21 行逐句核对表供人工过目（样例/档位/输入剩余名额/命中词/结论/是否允许）。两条独立验证路径：检查器判违规清单为空，与人工核对表逐行标注放行或禁止。边界：S1 名额 8 必须放行且文案确有「名额 8 位」，证明不是一刀切禁词；S2/S3 必须禁止。反证：S1 名额改空、文案改「仅剩 8 席」后必须判违规；违规判定改恒不报后必须有 1 条用例变红（变异 M6 实测 CAUGHT）。全称：3 组 × 7 段 = 21 行逐条核对，违规条数须为 0。
复核命令：python tools/build_quota_table.py 与 python -m pytest tests -v -k quota
实际输出原文：
[PASS] [AC4] V10 剩余名额为空或 0 的样例不含仅剩/最后类名额表述 违规=无（逐句核对 21 行）
[PASS] [AC4] V11 边界：S2（空）与 S3（0）两组都覆盖到，S1（8）组允许提名额 禁名额组=['S2', 'S3'] S1含名额=True
[PASS] [AC4] V12 反证：名额为空却出现「仅剩」时必须被判违规 构造样例违规=[('S1', 'short', ['仅剩'])]
tests/test_copy.py::test_quota_violation_is_caught PASSED                [ 88%]

## 附加断言
[PASS] [AC1] V13 三档之间时间、地点、报名入口三项逐字一致 不一致=无（3 项 × 9 段全一致）
[PASS] [AC2] V14 fee_text 在三档里逐字原样引用（AI 不做金额计算） 未原样引用=无
[PASS] [环境] V15 被校验和覆盖的文本文件全部纯 LF（无 CRLF） 含 CR 的文件=无

## 变异测试：改坏规则后测试必须变红（交付树只读，全程临时副本）
[CAUGHT] M1 名额表述函数被改名，调用处 NameError -> 测试正确地变红了（1 条失败）
[CAUGHT] M2 名额表述无条件输出（空名额也写「名额 0 位」） -> 测试正确地变红了（1 条失败）
[CAUGHT] M3 short 上限从 60 改成 40（应有三档超限） -> 测试正确地变红了（1 条失败）
[CAUGHT] M4 提醒序列缺 T-3 键 -> 测试正确地变红了（1 条失败）
[CAUGHT] M5 禁用词检查恒返回空（@所有人 不再被拦） -> 测试正确地变红了（1 条失败）
[CAUGHT] M6 名额表述违规恒不报（AC4 失效） -> 测试正确地变红了（1 条失败）
[CAUGHT] M7 加载器不再校验必需变量（AC1 失效） -> 测试正确地变红了（1 条失败）
[CAUGHT] M8 加载器恒返回通过 -> 测试正确地变红了（1 条失败）

MUTATION SUMMARY: CAUGHT 8 / MISSED 0 / INVALID 0（共 8）

## 注入测试：改坏配置与产物后 verify 必须变红（含字节级 CRLF 注入）
[CAUGHT] I01 AC2 上限被改宽（short 60→200），字数断言必须变红 -> verify 正确地变红了（1 条 FAIL：[FAIL] [环境] V00b templates.yaml 的三档上限与提醒上限被读到 tiers={'short': 200, 'me）
[CAUGHT] I02 禁用词表里删掉 @所有人，AC3 必须变红 -> verify 正确地变红了（1 条 FAIL：[FAIL] [AC3] V08 反证：构造含 @所有人 的文本必须被同一检查器命中 构造文本命中=[]）
[CAUGHT] I03 名额词表被清空，AC4 反证必须变红 -> verify 正确地变红了（1 条 FAIL：[FAIL] [AC4] V12 反证：名额为空却出现「仅剩」时必须被判违规 构造样例违规=[]）
[CAUGHT] I04 模板 front-matter 删掉 seats_left 声明，AC1 必须变红 -> verify 正确地变红了（2 条 FAIL：[FAIL] [环境] V00 模板通过加载器校验（变量声明齐全、正文无未声明变量） 变量=['activity_name', 'start）
[CAUGHT] I05 产物里塞进 @所有人（直接改 outputs.json），AC3 必须变红 -> verify 正确地变红了（2 条 FAIL：[FAIL] [AC2] V04 3 组样例三档文案字数均不超过各自上限（60/150/300） 实测=[('S1', 'short', 6）
[CAUGHT] I06 产物名额为空却写出「仅剩 8 席」，AC4 必须变红 -> verify 正确地变红了（1 条 FAIL：[FAIL] [AC4] V10 剩余名额为空或 0 的样例不含仅剩/最后类名额表述 违规=[('S2', 'short', ['仅剩'])）
[CAUGHT] I07 ★ 字节级：samples.json 改成 CRLF，LF 断言 V15 必须变红 -> verify 正确地变红了（1 条 FAIL：[FAIL] [环境] V15 被校验和覆盖的文本文件全部纯 LF（无 CRLF） 含 CR 的文件=['data/samples.json）
[CAUGHT] I08 ★ 字节级：spec.json 改成 CRLF，LF 断言 V15 必须变红 -> verify 正确地变红了（1 条 FAIL：[FAIL] [环境] V15 被校验和覆盖的文本文件全部纯 LF（无 CRLF） 含 CR 的文件=['spec.json']）
交付树只读校验：通过（注入前后逐文件 sha256 完全相同）

## 双平台复核

| 项 | Windows（Python 3.11） | Ubuntu 24.04（Python 3.12.3） |
| --- | --- | --- |
| `sha256sum -c SHA256SUMS` | 24/24 OK（全新解压目录） | 24/24 OK（全新 `git clone`） |
| `tools/verify.py` | SUMMARY 17/17 PASS | SUMMARY 17/17 PASS |
| `pytest` | 18 passed in 0.41s | 18 passed in 0.24s |
| `tools/mutate.py` | CAUGHT 8 / MISSED 0 / INVALID 0 | CAUGHT 8 / MISSED 0 / INVALID 0 |
| `tools/inject.py` | 抓到 8/8，未抓 0，失效 0 | 抓到 8/8，未抓 0，失效 0 |
| `tools/pii_scan.py` | scanned=20 hits=0 | scanned=20 hits=0 |

两侧日志在 report/ 下。Ubuntu 那份由全新 clone 产出，可用 git diff 核对其后提交只更新日志与文档。

### Ubuntu 侧暴露并已修复的一处真实缺陷

`data/samples.json` 与 `spec.json` 在 Windows 上被 json.dump 写成 CRLF，`SHA256SUMS` 记的是 CRLF 的哈希；
Ubuntu 全新 clone 后 git 把文本规范化成 LF，`sha256sum -c` 立刻报 2 条 FAILED（Windows 侧自己是绿的，看不见）。
修法是全部文本统一 LF 后重新打包，并加硬断言 V15——被校验和覆盖的文本文件只要含 CRLF 就判 FAIL；
另在 tools/inject.py 里补两处**字节级** CRLF 注入（I07/I08），用 open('wb') 直接写字节——
文本层注入表达不了换行差异（universal newlines 会把 CRLF 归一成 LF），不这么做 V15 就是恒真的假断言。

## 自检读数

Windows：SUMMARY 17/17 PASS / 18 passed in 0.41s / mutate 8/8 / inject 8/8 / scanned=20 hits=0
Ubuntu 24.04：SUMMARY 17/17 PASS / 18 passed in 0.24s / mutate 8/8 / inject 8/8 / scanned=20 hits=0

