"""Evidence-disclosure regression tests.

Simulated (mock) numbers and formula-estimated baselines must carry their
provenance in every export channel, so they cannot be quoted as measured
results once they leave the terminal.
"""

from __future__ import annotations

from pathlib import Path

from thinkshift.contracts import BenchmarkReport, BenchmarkRow, RunResult, StepRecord, UsageStats
from thinkshift.demos import DEFAULT_STORYBOARD_TASK, build_storyboard_pipeline
from thinkshift.effort import Effort
from thinkshift.providers.mock import MockProvider
from thinkshift.telemetry import benchmark_disclosure, export_benchmark_markdown, export_run_html


def _row(strategy: str) -> BenchmarkRow:
    return BenchmarkRow(
        strategy=strategy,  # type: ignore[arg-type]
        status="PASS",
        eval_score=9.0,
        blockers_remaining=0,
        rework_rounds=0,
        input_tokens=100,
        output_tokens=50,
        thought_tokens=10,
        latency_ms=1000.0,
        cost_usd=0.01,
    )


def _report(provider: str) -> BenchmarkReport:
    return BenchmarkReport(
        pipeline_name="demo",
        task_preview="task",
        rows=[_row("all-low"), _row("all-high"), _row("thinkshift")],
        provider=provider,
    )


def test_mock_benchmark_export_carries_simulated_disclosure() -> None:
    md = export_benchmark_markdown(_report("mock"))
    assert "SIMULATED" in md
    assert "must not be quoted" in md
    assert "Benchmark (simulated)" in md
    # Disclosure appears both above and below the table.
    assert md.count("SIMULATED") >= 2
    assert "Show HN" not in md


def test_unknown_provider_export_warns_provenance_not_recorded() -> None:
    md = export_benchmark_markdown(_report("unknown"))
    assert "PROVENANCE NOT RECORDED" in md
    assert "SIMULATED" not in md


def test_real_provider_export_names_provider_and_single_run_caveat() -> None:
    md = export_benchmark_markdown(_report("gemini"))
    assert "Provider: gemini" in md
    assert "Single run" in md
    assert "SIMULATED" not in md


def test_benchmark_records_provider_name() -> None:
    pipeline = build_storyboard_pipeline()
    report = pipeline.benchmark(DEFAULT_STORYBOARD_TASK, provider=MockProvider())
    assert report.provider == "mock"
    assert "SIMULATED" in benchmark_disclosure(report)


def _run_result(model: str) -> RunResult:
    step = StepRecord(
        step_index=1,
        stage_id="draft",
        kind="stage",
        role="Writer",
        model=model,
        effort=Effort.MEDIUM,
        status="approved",
        detail="ok",
        usage=UsageStats(input_tokens=100, output_tokens=50, cost_usd=0.01, latency_ms=1000.0),
    )
    return RunResult(
        pipeline_name="demo",
        run_id="abc123",
        status="completed",
        artifacts={},
        initial_artifacts={},
        steps=[step],
        total_usage=UsageStats(cost_usd=0.01, latency_ms=1000.0),
        baseline_all_high_cost_usd=0.02,
        baseline_all_high_latency_ms=2000.0,
    )


def test_html_report_labels_estimated_baseline(tmp_path: Path) -> None:
    out = export_run_html(_run_result("gemini-4-neon"), tmp_path / "r.html")
    html = out.read_text(encoding="utf-8")
    assert "vs All-High Cost (estimate)" in html
    assert "formula-estimated baseline, not measured" in html
    assert "that run was not executed" in html
    assert "SIMULATED" not in html


def test_html_report_banners_mock_runs(tmp_path: Path) -> None:
    out = export_run_html(_run_result("mock/balanced-tier"), tmp_path / "r.html")
    html = out.read_text(encoding="utf-8")
    assert "SIMULATED (mock provider)" in html
    assert "Do not quote as results" in html


def test_trace_dict_flags_simulated_and_estimated_baseline() -> None:
    trace = _run_result("mock/balanced-tier").to_trace_dict()
    assert trace["simulated"] is True
    assert trace["baseline_all_high_is_estimate"] is True

    trace = _run_result("gemini-4-neon").to_trace_dict()
    assert trace["simulated"] is False
    assert trace["baseline_all_high_is_estimate"] is True
