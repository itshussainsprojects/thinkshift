"""Run the Billing Ledger API Spec Review pipeline loaded from YAML."""

from __future__ import annotations

from pathlib import Path

from thinkshift import load_pipeline_yaml
from thinkshift.demos import API_SPEC_SCHEMAS, DEFAULT_API_SPEC_TASK
from thinkshift.providers import MockProvider
from thinkshift.telemetry import render_patch_diff, render_run_waterfall


def main() -> None:
    yaml_path = Path(__file__).with_name("pipeline.yaml")
    pipeline = load_pipeline_yaml(yaml_path, schemas=API_SPEC_SCHEMAS)

    result = pipeline.run(DEFAULT_API_SPEC_TASK, provider=MockProvider())
    render_run_waterfall(result)
    render_patch_diff(result, stage_id="api_spec", item_field="endpoints")


if __name__ == "__main__":
    main()
