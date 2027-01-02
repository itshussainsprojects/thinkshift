"""Supported host agent registry and auto-detection for `thinkshift install` & `setup`."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HostSpec:
    """Skill installation & detection metadata for a supported coding agent host."""

    key: str
    display_name: str
    skill_relpath: tuple[str, ...]
    detect_relpaths: tuple[tuple[str, ...], ...]
    kind: str = "skill"  # "skill" | "antigravity_plugin"
    includes_openai_yaml: bool = False
    invoke_hint: str = "$thinkshift"

    def destination(self, home: Path | None = None) -> Path:
        root = home or Path.home()
        return root.joinpath(*self.skill_relpath)

    def is_detected(self, home: Path | None = None) -> bool:
        root = home or Path.home()
        return any(root.joinpath(*parts).exists() for parts in self.detect_relpaths)


HOST_SPECS: tuple[HostSpec, ...] = (
    HostSpec(
        key="codex",
        display_name="OpenAI Codex",
        skill_relpath=(".agents", "skills", "thinkshift"),
        detect_relpaths=((".codex",), (".agents",)),
        includes_openai_yaml=True,
        invoke_hint="$thinkshift",
    ),
    HostSpec(
        key="claude",
        display_name="Claude Code",
        skill_relpath=(".claude", "skills", "thinkshift"),
        detect_relpaths=((".claude",),),
        invoke_hint="/thinkshift",
    ),
    HostSpec(
        key="cursor",
        display_name="Cursor",
        skill_relpath=(".cursor", "skills", "thinkshift"),
        detect_relpaths=((".cursor",),),
        invoke_hint="@thinkshift",
    ),
    HostSpec(
        key="antigravity",
        display_name="Google Antigravity",
        skill_relpath=(".gemini", "config", "plugins", "thinkshift"),
        detect_relpaths=((".gemini", "antigravity"), (".gemini", "config")),
        kind="antigravity_plugin",
        invoke_hint="Use ThinkShift",
    ),
    HostSpec(
        key="gemini-cli",
        display_name="Gemini CLI",
        skill_relpath=(".gemini", "skills", "thinkshift"),
        detect_relpaths=((".gemini",),),
        invoke_hint="Use ThinkShift",
    ),
    HostSpec(
        key="opencode",
        display_name="OpenCode",
        skill_relpath=(".config", "opencode", "skills", "thinkshift"),
        detect_relpaths=((".config", "opencode"),),
        invoke_hint="/thinkshift",
    ),
    HostSpec(
        key="copilot",
        display_name="GitHub Copilot CLI",
        skill_relpath=(".copilot", "skills", "thinkshift"),
        detect_relpaths=((".copilot",),),
        invoke_hint="/thinkshift",
    ),
    HostSpec(
        key="windsurf",
        display_name="Windsurf",
        skill_relpath=(".codeium", "windsurf", "skills", "thinkshift"),
        detect_relpaths=((".codeium", "windsurf"),),
        invoke_hint="Use ThinkShift",
    ),
    HostSpec(
        key="kiro",
        display_name="Kiro",
        skill_relpath=(".kiro", "skills", "thinkshift"),
        detect_relpaths=((".kiro",),),
        invoke_hint="Use ThinkShift",
    ),
    HostSpec(
        key="trae",
        display_name="Trae",
        skill_relpath=(".trae", "skills", "thinkshift"),
        detect_relpaths=((".trae",),),
        invoke_hint="Use ThinkShift",
    ),
    HostSpec(
        key="qwen-code",
        display_name="Qwen Code",
        skill_relpath=(".qwen", "skills", "thinkshift"),
        detect_relpaths=((".qwen",),),
        invoke_hint="/thinkshift",
    ),
    HostSpec(
        key="kimi-code",
        display_name="Kimi Code",
        skill_relpath=(".kimi", "skills", "thinkshift"),
        detect_relpaths=((".kimi",),),
        invoke_hint="/thinkshift",
    ),
)

HOST_BY_KEY: dict[str, HostSpec] = {spec.key: spec for spec in HOST_SPECS}
HOST_KEYS: tuple[str, ...] = tuple(spec.key for spec in HOST_SPECS)


def detect_installed_hosts(home: Path | None = None) -> list[HostSpec]:
    """Return all supported hosts whose config directory is present under `home`."""
    root = home or Path.home()
    return [spec for spec in HOST_SPECS if spec.is_detected(root)]
