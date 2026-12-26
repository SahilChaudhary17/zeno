"""Builds the model input. The tool list comes from the registry, never written by hand."""

import json
from pathlib import Path
from typing import Any

from app.services.tools.registry import TOOLS

PROMPT_VERSION = "companion-1"
_SYSTEM = (Path(__file__).parents[2] / "prompts" / "companion_system.md").read_text("utf-8")


def _args(schema: dict[str, Any]) -> dict[str, Any]:
    """The schema without pydantic's titles, to save tokens."""
    return {
        "properties": {
            name: {k: v for k, v in spec.items() if k != "title"}
            for name, spec in schema.get("properties", {}).items()
        },
        "required": schema.get("required", []),
    }


def system_prompt(allowed: frozenset[str]) -> str:
    lines = [
        f"- {spec.name}: {spec.description} args="
        + json.dumps(_args(spec.args_model.model_json_schema()), separators=(",", ":"))
        for name, spec in TOOLS.items()
        if name in allowed
    ]
    return _SYSTEM + ("\n".join(lines) or "(none: answer or clarify only)")


def user_prompt(
    snapshot: dict[str, Any], utterance: str, previous: dict[str, str] | None = None
) -> str:
    data: dict[str, Any] = {"snapshot": snapshot, "utterance": utterance}
    if previous:
        data["previous_turn"] = previous
    return json.dumps(data, ensure_ascii=False, default=str)
