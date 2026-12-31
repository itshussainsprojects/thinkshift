"""Declarative YAML pipeline loader backed by Pydantic v2 validation."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from thinkshift.contracts import ChecklistRule, ReviewSpec, StageSpec
from thinkshift.effort import Effort
from thinkshift.engine import Pipeline


def load_pipeline_yaml(
    source: str | Path,
    *,
    schemas: Mapping[str, type[BaseModel]],
) -> Pipeline:
    """Load a ThinkShift Pipeline from a YAML file path or raw YAML string."""
    raw_text = Path(source).read_text(encoding="utf-8") if Path(source).exists() else str(source)
    data = yaml.safe_load(raw_text)
    if not isinstance(data, dict):
        raise ValueError("Pipeline YAML root must be a mapping.")

    name = str(data.get("name") or "untitled-pipeline")
    raw_stages: list[dict[str, Any]] = data.get("stages") or []
    if not raw_stages:
        raise ValueError("Pipeline YAML must define at least one entry under 'stages'.")

    stages: list[StageSpec] = []
    for item in raw_stages:
        schema_name = str(item.get("output_schema") or "")
        if schema_name not in schemas:
            raise ValueError(
                f"Stage '{item.get('id')}' references unknown output_schema '{schema_name}'. "
                f"Available schemas: {sorted(schemas.keys())}"
            )
        escalate_raw = item.get("escalate_to")
        escalate_tiers = (
            [Effort(str(t).lower()) for t in escalate_raw]
            if escalate_raw is not None
            else [Effort.HIGH, Effort.MAX]
        )
        stages.append(
            StageSpec(
                id=str(item["id"]),
                role=str(item.get("role") or item["id"]),
                prompt=str(item["prompt"]),
                output_schema=schemas[schema_name],
                effort=Effort(str(item.get("effort", "medium")).lower()),
                model=item.get("model"),
                depends_on=[str(d) for d in (item.get("depends_on") or [])],
                item_field=item.get("item_field"),
                escalate_to=escalate_tiers,
                context_window=int(item.get("context_window", 1)),
            )
        )

    review_spec: ReviewSpec | None = None
    raw_review = data.get("review")
    if isinstance(raw_review, dict):
        checklist = [
            ChecklistRule(
                id=str(rule["id"]),
                description=str(rule["description"]),
                required=bool(rule.get("required", True)),
            )
            for rule in (raw_review.get("checklist") or [])
        ]
        extra_ctx = raw_review.get("extra_context_stages")
        review_spec = ReviewSpec(
            id=str(raw_review.get("id") or "lead_review"),
            role=str(raw_review.get("role") or "Lead Reviewer"),
            target_stage=raw_review.get("target_stage"),
            effort=Effort(str(raw_review.get("effort", "high")).lower()),
            model=raw_review.get("model"),
            isolate_context=bool(raw_review.get("isolate_context", True)),
            checklist=checklist,
            max_reworks=int(raw_review.get("max_reworks", 2)),
            min_score=float(raw_review.get("min_score", 8.0)),
            extra_context_stages=[str(s) for s in extra_ctx] if extra_ctx is not None else None,
        )

    return Pipeline(name=name, stages=stages, review=review_spec)
