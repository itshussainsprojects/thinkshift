# Contributing to ThinkShift

## Start on GitHub

You can contribute in English or Chinese without installing anything. Replace private names and data with fictional details. Remove credentials and local paths before posting.

- **Share a small example.** [Open the example form](https://github.com/zh683/thinkshift/issues/new?template=share_example.yml) with a prompt someone can paste, one rule to check, and the result you saw. A tricky case from your work is enough.
- **Show how a host routed a task.** Use the same form. Include the host, how you enabled ThinkShift, and what the host's activity log showed. A simple task with zero child calls is useful too. See the [automatic routing example](examples/auto-routing/README.md).
- **Improve a page.** Open the file on GitHub, choose the pencil icon, edit the confusing sentence, and propose a pull request. Mention what you were trying to do when you got stuck.

### Sample report

> Prompt — Fix the pickup notice. Pickup ends at 5 pm. A says “Pick up by 6 pm.” Keep B exactly as written, “Bring your receipt.”
>
> Check — A should say 5 pm and B should stay unchanged.
>
> Result — A became “Pick up by 5 pm.” B stayed unchanged.

For native runs, distinguish requested effort from measured usage. The [native review walkthrough](examples/native-review/README.md) shows how to read a run. Replaying its [record](examples/native-review/record.json) checks the sequence offline. Only host activity can confirm that children ran.

For a bug, feature request, or proposed benchmark, [choose the matching issue form](https://github.com/zh683/thinkshift/issues/new/choose).

## Python development

From the repository root with Python 3.11+ and `uv` installed, run the same checks as CI.

```bash
uv sync --extra dev
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

### Code guidelines

1. Keep the core runtime dependency-light (`pydantic`, `pyyaml`, `rich` only; model SDKs belong in optional extras).
2. Preserve strict `mypy` typing (`strict = true`) and Ruff formatting.
3. Add deterministic `MockProvider` unit tests for any new orchestration, escalation, or isolation behavior.
