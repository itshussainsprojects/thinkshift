# A native review in four waves

A coordinator in Codex used the [ThinkShift skill](../../.agents/skills/thinkshift/SKILL.md) and the host's native child tools. The input was a fictional product brief with a deliberately incorrect existing line B. The coordinator classified the headline as exploration and the export instruction as drafting. Only those two items could be written independently.

| Wave | Native task | Requested effort | Result |
| --- | --- | --- | --- |
| 1 | `work_0` | low | A · Find your notes faster with improved search |
| 1 | `work_1` | medium | C · To export your notes, select File, then Export CSV. |
| 2 | `review_0` | high | Rejected B because “Everyone gets offline access.” contradicted the Pro restriction. |
| 3 | `repair_1` | high | B · Only Pro users get offline access. |
| 4 | `review_1` | high | Approved the merged candidate. A and C stayed verbatim. |

The first two tasks were dispatched before waiting for results. Every call requested `fork_turns: "none"`. The two reviewers had distinct task IDs. Both received only the brief, rules and current candidate. Only the coordinator could merge changes. No model API key, external provider, MCP or nested model CLI was used by ThinkShift. Host quota still applies.

[record.json](./record.json) contains the task, host constraints for this run and the five returned results. Efforts are the **requested** settings accepted by the host. No independent measurement of per-child compute or savings was available. This is one observed run, not a benchmark. Max escalation was only tested offline.

## A second coordinator test

In a separate clean context, a coordinator loaded the skill and received a different brief for a library guide. It chose the split and efforts without being assigned specific tiers. The native host listed the child tasks under `independent_coordinator`.

| Task | Request reported by the coordinator | Returned output |
| --- | --- | --- |
| `work_0` | low | Welcome to your library! |
| `work_1` | medium | First select My loans, then select Renew. |
| `review_0` | high | Approved with no issues. |

The locked sentence “Returns go in the blue box.” was preserved. No repair was scheduled. The JSON replay below covers the first run only.

## Provenance

- Host: Codex with native child tools. Model version: **not recorded**.
- Run date: **not recorded** (this record was added to the repository with v0.4.0).
- Task: fictional release notes with one deliberately incorrect line (above).
- Raw record: [`record.json`](./record.json). No host transcript is kept;
  replay validates sequencing and patch boundaries, not authenticity.
- The second coordinator test above has no raw record; its model version
  and date are also not recorded.
- See the [evidence index](../../docs/evidence.md) for what this record
  can and cannot support.

## Reproduce or inspect

To **run again**, give the installed skill this request on a host with native delegation, fresh contexts and per-child effort controls. Answers may vary.

> Use $thinkshift with real native subagents. Choose reasoning efforts for two independent English lines and review all three in fresh context. A is a headline about faster search with no numbers. B already says “Everyone gets offline access.” Only Pro users have offline access and the text must say so. C should direct readers to select File and then Export CSV. Limit each line to 12 words. Repair only rejected items. Report the real child tasks and requested efforts.

To **replay** from the repository root with Python 3.11+ on Linux or macOS:

```sh
python .agents/skills/thinkshift/scripts/dispatch.py < examples/native-review/record.json
```

In PowerShell:

```powershell
Get-Content -Raw -Encoding utf8 examples/native-review/record.json | python .agents/skills/thinkshift/scripts/dispatch.py
```

Replay validates supplied IDs, sequencing, requested parameters, reviewer responses and patch boundaries. It does not launch children or authenticate a transcript. A host's tool history is the evidence of execution. Remove all events to inspect the first proposed wave. In a real run the coordinator calls each tool, appends its result, and repeats. No helper is required for direct host delegation.

## 中文说明

主代理将 A 的标题构思分给低强度子代理，将 C 的操作说明交给中等强度子代理。初审只驳回原稿 B 的错误权限描述。修订代理只提交了 B 的修改，随后由全新评审复核，A 和 C 逐字保留。

这次调用有五个独立子代理，分四轮完成。表格记录的是宿主接受的请求参数，无法据此推算实际算力或节省比例。执行上述脚本可离线核对回执和修改范围。要重新触发真实协作，请在允许委派的宿主中使用上面的提示词，结果以宿主调用记录为准。
