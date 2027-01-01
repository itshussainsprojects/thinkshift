"""Built-in demos for writing, software design and storytelling."""


from __future__ import annotations

from dataclasses import dataclass
from importlib import resources

from pydantic import BaseModel, Field

from thinkshift.contracts import ChecklistRule, ReviewSpec, StageSpec
from thinkshift.effort import Effort
from thinkshift.engine import Pipeline
from thinkshift.yaml_loader import load_pipeline_yaml


# ---------------------------------------------------------------------------
# Showcase #1: Short-Film Script -> Storyboard -> Lead Director Review
# ---------------------------------------------------------------------------
class Beat(BaseModel):
    beat_number: int = Field(ge=1)
    name: str
    summary: str


class BeatSheet(BaseModel):
    title: str
    logline: str
    beats: list[Beat]


class Scene(BaseModel):
    scene_number: int = Field(ge=1)
    heading: str
    action: str
    dialogue: str


class Script(BaseModel):
    title: str
    scenes: list[Scene]


class Shot(BaseModel):
    shot_number: int = Field(ge=1)
    framing: str
    camera_move: str
    visual: str
    wardrobe_props: str
    audio_cue: str
    duration_sec: float = Field(gt=0.0)


class Storyboard(BaseModel):
    title: str
    total_duration_sec: float = Field(gt=0.0)
    shots: list[Shot]


STORYBOARD_SCHEMAS: dict[str, type[BaseModel]] = {
    "BeatSheet": BeatSheet,
    "Script": Script,
    "Storyboard": Storyboard,
}

DEFAULT_STORYBOARD_TASK = (
    "Create a 30-second neo-noir short film script and 6-shot storyboard: during a stormy "
    "harbor blackout, retiring lighthouse keeper Mina (in a drenched yellow raincoat) must "
    "relay one final Morse signal with her brass lantern to guide a stranded ferry home."
)


def build_storyboard_pipeline() -> Pipeline:
    """Flagship multi-agent pipeline distilled from short-film script & storyboard production."""
    return Pipeline(
        name="short-film-storyboard",
        global_invariants=[
            "Setting stays strictly in a stormy blackout night harbor — never switch to daylight or calm weather.",
            "Protagonist Mina wears a drenched yellow raincoat and carries a dented brass lantern throughout.",
            "Emotional arc must resolve via the ferry answering Mina's manual Morse flashes across the breakwater.",
        ],
        stages=[
            StageSpec(
                id="beat_sheet",
                role="Story Architect",
                effort=Effort.LOW,
                mode="divergent",
                prompt=(
                    "Break the film premise into 4 tight dramatic beats establishing setting, "
                    "wardrobe/props continuity anchors, rising crisis, and emotional payoff."
                ),
                output_schema=BeatSheet,
            ),
            StageSpec(
                id="script",
                role="Screenwriter",
                effort=Effort.MEDIUM,
                depends_on=["beat_sheet"],
                prompt=(
                    "Expand the beat sheet into a crisp 3-scene shooting script with vivid "
                    "action lines and sparse, high-tension dialogue."
                ),
                output_schema=Script,
            ),
            StageSpec(
                id="storyboard",
                role="Cinematographer",
                effort=Effort.MEDIUM,
                depends_on=["beat_sheet", "script"],
                prompt=(
                    "Translate the script into a 6-shot shootable storyboard with framing, "
                    "camera movement, visual description, wardrobe/props anchors, and audio cues."
                ),
                output_schema=Storyboard,
                item_field="shots",
                escalate_to=[Effort.HIGH, Effort.MAX],
                context_window=1,
            ),
        ],
        review=ReviewSpec(
            id="director_gate",
            role="Lead Film Director",
            target_stage="storyboard",
            effort=Effort.HIGH,
            isolate_context=True,
            max_reworks=2,
            min_score=8.5,
            extra_context_stages=["beat_sheet", "script"],
            checklist=[
                ChecklistRule(
                    id="continuity",
                    description=(
                        "Wardrobe, key props (yellow raincoat, brass lantern), lighting, and "
                        "storm/time-of-day must stay strictly consistent across consecutive shots."
                    ),
                ),
                ChecklistRule(
                    id="emotional_arc",
                    description=(
                        "Shots must preserve every script beat and climax payoff without skipping "
                        "conflict or jumping prematurely to resolution."
                    ),
                ),
                ChecklistRule(
                    id="camera_grammar",
                    description=(
                        "Framing and camera movements must be motivated, shootable, and match "
                        "the scene tone."
                    ),
                ),
            ],
        ),
    )


# ---------------------------------------------------------------------------
# Showcase #2: Requirements -> API Spec -> Isolated Architect Gate
# ---------------------------------------------------------------------------
class RequirementsSpec(BaseModel):
    service_name: str
    core_entities: list[str]
    non_functional_rules: list[str]


class EndpointSpec(BaseModel):
    method: str
    path: str
    summary: str
    idempotency_required: bool
    pagination: str
    auth_scope: str


class ApiSpec(BaseModel):
    service_name: str
    version: str
    endpoints: list[EndpointSpec]


API_SPEC_SCHEMAS: dict[str, type[BaseModel]] = {
    "RequirementsSpec": RequirementsSpec,
    "ApiSpec": ApiSpec,
}

DEFAULT_API_SPEC_TASK = (
    "Design a v1 REST API specification for a production billing-ledger service supporting "
    "account lookup, charges, refunds, and immutable ledger listing."
)


def build_api_spec_pipeline() -> Pipeline:
    """Secondary engineering showcase proving cross-domain generality."""
    return Pipeline(
        name="api-spec-review",
        global_invariants=[
            "All money-moving write endpoints must require an Idempotency-Key header.",
            "All list/collection GET endpoints must enforce bounded cursor pagination (max 100).",
        ],
        stages=[
            StageSpec(
                id="requirements",
                role="Product Analyst",
                effort=Effort.LOW,
                prompt="Extract core entities and non-functional reliability rules for the service.",
                output_schema=RequirementsSpec,
            ),
            StageSpec(
                id="api_spec",
                role="Backend Engineer",
                effort=Effort.MEDIUM,
                depends_on=["requirements"],
                prompt="Draft the v1 REST endpoints satisfying all functional and reliability rules.",
                output_schema=ApiSpec,
                item_field="endpoints",
                escalate_to=[Effort.HIGH, Effort.MAX],
                context_window=1,
            ),
        ],
        review=ReviewSpec(
            id="architect_gate",
            role="Principal API Architect",
            target_stage="api_spec",
            effort=Effort.HIGH,
            isolate_context=True,
            max_reworks=2,
            min_score=8.5,
            extra_context_stages=["requirements"],
            checklist=[
                ChecklistRule(
                    id="idempotency",
                    description="Every POST endpoint that moves money must enforce idempotency_required=True.",
                ),
                ChecklistRule(
                    id="pagination",
                    description="Every collection GET endpoint must specify bounded cursor pagination.",
                ),
            ],
        ),
    )


@dataclass(frozen=True)
class DemoPreset:
    key: str
    title: str
    description: str
    default_task: str
    stage_id: str
    item_field: str

    def build_pipeline(self) -> Pipeline:
        if self.key == "release-notes":
            source = resources.files("thinkshift").joinpath("examples", "release-notes.yaml")
            return load_pipeline_yaml(source.read_text(encoding="utf-8"))
        if self.key == "storyboard":
            return build_storyboard_pipeline()
        if self.key == "api-spec":
            return build_api_spec_pipeline()
        raise ValueError(f"Unknown demo preset '{self.key}'")


DEMO_PRESETS: dict[str, DemoPreset] = {
    "release-notes": DemoPreset(
        key="release-notes",
        title="Product Release Notes",
        description="LOW angles -> MED draft -> HIGH fact check -> fix one inaccurate claim.",
        default_task="Write three release notes for customers using the confirmed product facts.",
        stage_id="notes",
        item_field="lines",
    ),
    "storyboard": DemoPreset(
        key="storyboard",
        title="Short-Film Script & Storyboard",
        description="LOW beats -> MED script -> MED storyboard -> HIGH isolated director review -> targeted MED->HIGH shot patch.",
        default_task=DEFAULT_STORYBOARD_TASK,
        stage_id="storyboard",
        item_field="shots",
    ),
    "api-spec": DemoPreset(
        key="api-spec",
        title="Billing Ledger API Spec Review",
        description="LOW requirements -> MED API spec -> HIGH isolated architect review -> targeted MED->HIGH endpoint patch.",
        default_task=DEFAULT_API_SPEC_TASK,
        stage_id="api_spec",
        item_field="endpoints",
    ),
}
