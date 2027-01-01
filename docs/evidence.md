# Evidence index

ThinkShift's claims rest on three different kinds of material. They are kept
separate here so a scripted number can never be mistaken for a measured one.

**Current status in one line:** the mechanism has been observed working in
real host runs; there is **no controlled comparison yet** showing ThinkShift
beats all-low or all-high on cost or quality. Any percentage you see in this
repository today is either simulated (layer 3) or a formula estimate, not a
measured saving.

## Layer 1 — Real run records

Observed runs in a real host with native subagents. These prove the
coordination mechanism can execute end to end; with n=1 per scenario and no
baseline arm, they prove nothing about savings.

| Record | Host / model | Date | Task | Raw record |
| --- | --- | --- | --- | --- |
| [Native review, four waves](../examples/native-review/) | Codex; model version **not recorded** | Run date **not recorded** (record added with v0.4.0) | Three fictional release-note lines; reviewer rejected the incorrect offline-access line, only that line was repaired | [`record.json`](../examples/native-review/record.json) (task, rules, five returned results; replay validates sequencing, it does not authenticate a transcript) |
| [Second coordinator test](../examples/native-review/#a-second-coordinator-test) | Codex; model version **not recorded** | **Not recorded** | Library-guide brief; coordinator chose split and efforts itself; no repair needed | Summary table in the same README; no raw transcript kept |
| [Automatic routing](../examples/auto-routing/) | Codex on `gpt-6.3-astra` (as reported by host events) | Run date **not recorded** (v0.5.0 acceptance run) | Simple edit stayed solo; multi-deliverable task spawned low/high/xhigh children without being asked | Event table in the README; host could not open `SKILL.md`, so this verifies routing from user instructions only |

What layer 1 can support: "a coordinator split work by role/effort, a fresh
reviewer caught a planted error, and only the rejected item changed."
What it cannot support: any cost, latency, or quality advantage.

## Layer 2 — Scripted examples

The [demo site](https://zh683.github.io/thinkshift) example library
(release notes, API spec, storyboard) and the CLI demos
(`thinkshift demo …`) run on scripted data. The drafts contain planted
errors and the fixes are pre-written. They exist so you can see the shape of
the workflow and copy a brief into your own agent — they are illustrations,
not runs.

## Layer 3 — Mock benchmark (simulated self-check)

`thinkshift bench` defaults to the deterministic `MockProvider`: low/medium
tiers inject known continuity errors, the high tier is clean, and the
reviewer catches errors by construction. The resulting table (scores,
tokens, latency, cost, "vs all-high" percentages) only verifies that the
harness plumbing runs. **It must not be quoted as a result.** Exports carry
this disclosure in the exported text itself:

- `bench --md-out` Markdown includes a SIMULATED warning above and below
  the table when the provider is mock.
- HTML trace reports show a SIMULATED banner for mock runs, and the
  "vs All-High" KPI is labelled an estimate: the baseline is computed by
  re-pricing stages at the high-effort model and scaling thought
  tokens/latency by formula. That baseline run is never executed.
- JSON traces include `simulated` and `baseline_all_high_is_estimate`
  flags for the same reason.

Running `bench` against a real provider records that provider in the
report, but it is still one run per strategy on one task with the pipeline's
own reviewer as judge — anecdotal, not a controlled comparison.

## What would count as real evidence

A pre-registered comparison: a fixed task set, all-low / all-high /
ThinkShift arms (ideally plus all-high+review), repeated runs, an
independent judge or mechanical checks, and cost per passing artifact as
the headline metric — published whether the result is positive or not.
That experiment has not been run yet.

---

# 证据索引（中文）

仓库里的材料分三层，刻意分开，避免把模拟数字误读成实测结果。

**现状一句话：** 机制已在真实宿主运行中观察到能跑通；但**尚无对照验证**
能说明 ThinkShift 在成本或质量上优于全程低强度或全程高强度。目前仓库里
出现的百分比要么是模拟值（第三层），要么是公式推算，不是实测节省。

## 第一层 — 真实运行记录

- [原生评审四轮](../examples/native-review/)：Codex 宿主，模型版本与运行
  日期**未记录**（记录随 v0.4.0 入库）。虚构发布公告三行，评审驳回错误
  的离线权限行，只修了那一行。原始记录见
  [`record.json`](../examples/native-review/record.json)，回放只核对顺序与
  修改范围，不认证 transcript 真伪。
- 同页的第二次协调者测试：模型版本与日期未记录，无原始 transcript。
- [自动分工测试](../examples/auto-routing/)：Codex，宿主事件报告模型为
  `gpt-6.3-astra`，运行日期未记录（v0.5.0 验收运行）。简单任务未分工，
  复杂任务自动拆出 low/high/xhigh 子代理；但宿主当时无法读取
  `SKILL.md`，验证的只是用户级指令下的分工。

这一层能证明「机制能跑通」，不能证明任何节省或质量优势（每场景 n=1、
无对照臂）。

## 第二层 — 脚本演示

演示站案例库与 `thinkshift demo …` 使用预设数据，错误是预埋的、修复是
预写的，只用于展示流程形态，不是真实运行。

## 第三层 — Mock benchmark（模拟自检）

`thinkshift bench` 默认使用确定性 `MockProvider`：低/中档注入已知错误、
高档天然干净、评审按构造抓错。产出的分数、成本与百分比只验证 harness
本身跑得通，**不得作为结果引用**。导出通道已内嵌声明：Markdown 导出带
SIMULATED 警告；HTML 报告对 mock 运行显示横幅，「vs All-High」标为
公式推算的 estimate（基线从未真正执行）；JSON trace 带 `simulated` 与
`baseline_all_high_is_estimate` 标记。换真实 provider 跑 bench 会记录
provider，但仍是单任务单次运行、评审即裁判，只能算个例。

## 什么才算真实证据

预注册的对照实验：固定任务集、all-low / all-high / ThinkShift 三臂
（最好加 all-high+review 第四臂）、多次重复、独立裁判或机检、主指标为
cost per passing artifact，结果为负也发布。该实验尚未运行。
