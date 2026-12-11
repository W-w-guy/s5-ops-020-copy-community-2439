# 写作规则说明 · 社群与朋友圈短文案（ops.copy.community v1）

本文件是工单【交付物】里的第三项。每条规则都对应一处可被机器检查的判据，
括号里给出复核命令；规则本身写在 `prompts/ops/copy_community/v1.md`，
数值上限写在 `templates.yaml`（唯一定义处，改一个数即改判据）。

## 一、三档长度

| 档位 | 上限（字） | 用途 | 判据 |
| --- | --- | --- | --- |
| short | 60 | 群内简短提醒 | `tests/test_copy.py::test_tier_lengths_within_limits` |
| medium | 150 | 朋友圈 | 同上 |
| long | 300 | 社群首发介绍 | 同上 |

字数口径：按 Unicode 码点计，中英混排都算 1 个字；**报名链接不计入字数**——
它是结构化字段 `signup_link`，在输出顶层出现一次，三档正文统一写「报名入口见报名链接」。
两个口径的读数都打印在 `tools/verify.py` 的 V04 / V05 里，买家可按自己口径复核。

边界两侧都测了：恰好 60 / 150 / 300 必须通过，61 / 151 / 301 必须超限
（`test_length_boundary_exact_and_plus_one`）。只测上限不测上限+1 的断言是假断言。

## 二、提醒序列

T-3 预热、T-1 提醒、T-0 开始前 2 小时提醒、T+1 回顾预告，四条，每条不超过 80 字。
每条带一个 `suggested_at` 建议发布时点，**仅为建议，系统不据此自动发送**。

## 三、三档信息一致

时间、地点两项必须逐字出现在三档正文里；报名入口以顶层 `signup_link` 字段为准，
三档正文都必须出现「报名链接」四个字。判据 `test_consistency_across_tiers`。

## 四、不得出现群发指令

不得出现 @所有人。判据用字面匹配而不是正则：正则写错会恒为 0 命中，看起来全绿。
两条配套断言证明这个判据有判别力——构造含 @所有人 的文本必须命中
（`test_at_all_probe_is_detected`），全角 ＠所有人 必须不命中
（`test_fullwidth_at_not_matched`，说明是精确匹配不是模糊近似）。

## 五、名额表述口径

只有输入 `seats_left` 是正整数时才允许提到名额。为空或为 0 时，不得出现
「仅剩」「最后」「名额紧张」「名额有限」四类表述。判据 `test_quota_phrases_absent_when_no_seats`。

反证：名额为空却写出「仅剩 8 席」时，同一检查器必须判违规（`test_quota_violation_is_caught`）——
否则「一律不输出名额表述」也能让上面那条通过，那样的实现是错的。

## 六、费用原样引用

`fee_text` 在 medium 与 long 档必须逐字出现。short 档装不下时允许不写，
但**一旦出现带单位的金额（元 / 折 / %），必须能在 fee_text 里逐字找到**——
判据是「不许算出新数字」，不是「三档都必须写费用」。判据 `test_fee_verbatim`。

## 七、输出级别

输出为 L2 草稿，进复核队列，不得直接对外发送。判据 `test_output_level_is_l2`
断言每组的 `output_level == "L2"` 且 `feature_code == "ops.copy.community"`。
