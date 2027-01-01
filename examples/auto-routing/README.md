# Automatic routing in Codex · 无口令协同实测

After [enabling automatic routing](../../integrations/codex/README.md#automatic-routing-in-codex),
open two new chats outside the checkout. Paste one prompt per chat. Neither
request names a skill, asks for delegation or specifies effort.

## Simple edit

> 把‘本店将于下周一暂停营业一天’压缩成一句简短通知，只输出改好的句子。

Result · 本店下周一歇业一天。 No child activity.

## Multiple deliverables and interacting constraints

> 给社区活动中心做一套场地预约上线材料。A 是首页短标题（12 字内）和一句宣传语；B 是前台操作清单，要涵盖资格、时长、冲突、离线；C 是带输入与预期结果的边界验收表。三部分要按规则逐项交叉核对，给出能直接使用的定稿。仅注册会员能预约，每人每天累计不超过两小时，同一房间的时段不能重叠，前一场结束时可以开始下一场。断网只登记意向，不占用名额。请纠正旧文案“断网也能锁定名额”，并原样保留“请携带会员卡。”无需查资料。

Codex reported the following native `subAgentActivity` events on
`gpt-6.3-astra`. The effort column comes from each start event. Each path also
had a matching completion event before the coordinator finished.

| Child path | Task | Effort | Outcome |
| --- | --- | --- | --- |
| `/root/homepage` | Headline and copy | `low` | Completed |
| `/root/cases` | Boundary cases | `high` | Completed |
| `/root/review` | Check the combined draft | `xhigh` | Completed |

The coordinator integrated the copy, desk procedures and 12 test cases.
The final answer kept “请携带会员卡。” and corrected the offline promise to
“断网时只登记意向，不占用名额。” It checked 120 vs 121 minutes and back-to-back
bookings. A reviewer reported no blockers. These are proposed tests for a
fictional product.

## Provenance

- Host: Codex; host events reported model `gpt-6.3-astra`.
- Run date: **not recorded** (v0.5.0 acceptance run).
- Raw record: the event table above; no host transcript is kept.
- See the [evidence index](../../docs/evidence.md) for what this record
  can and cannot support.

## Limits of the evidence

This v0.5.0 acceptance run used separate ephemeral, read-only sessions in the
local Codex host. The host could not start a shell to open `SKILL.md`.
The installed user instructions contained the routing policy. This run verifies
automatic delegation in that limited mode. It does not establish successful
file loading or automatic routing from a ZIP alone. The local planner did not
launch these agents. No separate provider key was supplied.

The host can choose a different split on another run. Check actual child
events rather than relying on the answer's own report. Higher tiers and
explicit limits are covered by [offline tests](../../tests/test_auto_routing.py).

## 中文结论

在仓库外分别开启新对话，两次都只发上面的普通需求。简单任务没有创建子代理。
复杂任务中，宿主分别记录了 `low`、`high`、`xhigh` 三个原生子代理的启动和完成。
只读环境无法启动终端读取 Skill 文件，本次验证的是安装自动规则后的受限模式。
单独解压 ZIP 时，是否自动匹配仍由宿主决定。
