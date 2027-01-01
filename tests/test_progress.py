"""Metadata-only pipeline events and Rich CLI progress with zero-key providers."""

from __future__ import annotations

import asyncio
import io
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel
from rich.console import Console
from rich.status import Status
from rich.text import Text

from thinkshift import Effort, Pipeline, PipelineEvent, StageSpec, cli
from thinkshift.demos import DEFAULT_STORYBOARD_TASK, build_storyboard_pipeline
from thinkshift.providers import MockProvider, ProviderRequest


@pytest.mark.parametrize("async_mode", [False, True])
def test_review_progress_precedes_each_provider_call(async_mode: bool) -> None:
    provider = MockProvider()
    pipeline = build_storyboard_pipeline()
    events: list[tuple[int, PipelineEvent]] = []

    def observe(event: PipelineEvent) -> None:
        events.append((len(provider.requests), event))

    if async_mode:
        result = asyncio.run(
            pipeline.arun(DEFAULT_STORYBOARD_TASK, provider=provider, on_event=observe)
        )
    else:
        result = pipeline.run(DEFAULT_STORYBOARD_TASK, provider=provider, on_event=observe)
    assert result.status == "approved"
    assert result.rework_rounds == 1
    assert [event.phase for _, event in events] == [
        "stage",
        "stage",
        "stage",
        "review",
        "rework",
        "review",
    ]
    assert [count for count, _ in events] == [0, 1, 2, 3, 4, 6 if async_mode else 5]
    assert [event.wave_index for _, event in events] == [1, 2, 3, None, None, None]
    assert [event.round_index for _, event in events] == [0, 0, 0, 0, 1, 1]
    assert events[4][1].active == (("storyboard", Effort.HIGH),)
    assert events[5][1].active == (("director_gate", Effort.HIGH),)
    assert all(event.wave_count == 3 for _, event in events)
    # No task, artifact or review text is part of the event.
    assert DEFAULT_STORYBOARD_TASK not in repr(events)


def test_parallel_wave_has_all_active_stages_and_respects_effort_override() -> None:
    class Output(BaseModel):
        value: str

    def handler(request: ProviderRequest, _schema: type[BaseModel]) -> dict[str, Any]:
        return {"value": request.stage_id}

    provider = MockProvider(handler=handler)
    dag = Pipeline(
        name="progress",
        stages=[
            StageSpec(id="a", role="A", prompt="A", effort=Effort.LOW, output_schema=Output),
            StageSpec(id="b", role="B", prompt="B", effort=Effort.MEDIUM, output_schema=Output),
            StageSpec(
                id="join",
                role="Join",
                prompt="Join",
                effort=Effort.LOW,
                depends_on=["a", "b"],
                output_schema=Output,
            ),
        ],
    )
    events: list[PipelineEvent] = []
    result = asyncio.run(
        dag.arun(
            "private fixture", provider=provider, on_event=events.append, effort_override=Effort.MAX
        )
    )
    assert result.status == "completed"
    assert events == [
        PipelineEvent("stage", (("a", Effort.MAX), ("b", Effort.MAX)), 1, 2, 0),
        PipelineEvent("stage", (("join", Effort.MAX),), 2, 2, 0),
    ]
    events.clear()
    dag.run("private fixture", provider=MockProvider(handler=handler), on_event=events.append)
    assert [event.wave_index for event in events] == [1, 1, 2]
    assert [event.active[0][1] for event in events] == [Effort.LOW, Effort.MEDIUM, Effort.LOW]


@pytest.mark.parametrize("command", ["demo", "run"])
def test_cli_terminal_progress_and_clean_json(
    command: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    terminal = io.StringIO()
    console = Console(file=terminal, force_terminal=True, width=100)
    monkeypatch.setattr(cli, "Console", lambda: console)
    updates: list[str] = []
    original_update = Status.update
    original_stop = Status.stop
    stopped: list[bool] = []

    def record_stop(status: Status) -> None:
        stopped.append(True)
        original_stop(status)

    monkeypatch.setattr(Status, "stop", record_stop)

    def record(status: Status, value: Any = None, **kwargs: Any) -> None:
        if isinstance(value, Text):
            updates.append(value.plain)
        original_update(status, value, **kwargs)

    monkeypatch.setattr(Status, "update", record)
    if command == "demo":
        args = ["demo", "storyboard"]
    else:
        yaml = (
            Path(__file__).resolve().parent.parent
            / "examples/short_film_storyboard/standalone.yaml"
        )
        args = ["run", str(yaml), "--task", DEFAULT_STORYBOARD_TASK, "--async"]
    assert cli.main(args) == 0
    assert updates[0] == "Wave 1/3: beat_sheet (LOW)"
    assert any(update == "Rework · round 1: storyboard (HIGH)" for update in updates)
    assert updates[-1] == "Review · round 1: director_gate (HIGH)"
    assert stopped  # Rich status context exits before the final waterfall

    updates.clear()
    trace = tmp_path / "trace.json"
    assert cli.main([*args, "--json-out", str(trace)]) == 0
    assert updates == []
    assert json.loads(trace.read_text(encoding="utf-8"))["status"] == "approved"

    plain = Console(file=io.StringIO(), force_terminal=False)
    monkeypatch.setattr(cli, "Console", lambda: plain)
    assert cli.main(args) == 0
    assert updates == []
