"""Builds the model input. The tool list comes from the registry, never written by hand."""

import json
from pathlib import Path
from typing import Any

from app.services.sarvam.client import NAME_DOT
from app.services.tools.registry import TOOLS

PROMPT_VERSION = "companion-2"
_SYSTEM = (Path(__file__).parents[2] / "prompts" / "companion_system.md").read_text("utf-8")


def _function(name: str, description: str, parameters: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": parameters},
    }


def _text(name: str, limit: int) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {name: {"type": "string", "maxLength": limit}},
        "required": [name],
    }


_REPLIES = [
    _function(
        "clarify", "Ask one short question when anything is unclear.", _text("question", 200)
    ),
    _function("answer", "Answer a question, only from the snapshot.", _text("answer", 400)),
    _function("unsupported", "No function fits the request.", {"type": "object", "properties": {}}),
]


def tool_definitions(allowed: frozenset[str]) -> list[dict[str, Any]]:
    """The allowed registry tools as functions, plus the ways to reply without acting."""
    return [
        _function(
            spec.name.replace(".", NAME_DOT), spec.description, spec.args_model.model_json_schema()
        )
        for name, spec in TOOLS.items()
        if name in allowed
    ] + _REPLIES


def system_prompt() -> str:
    return _SYSTEM


def user_prompt(
    snapshot: dict[str, Any], utterance: str, previous: dict[str, str] | None = None
) -> str:
    data: dict[str, Any] = {"snapshot": snapshot, "utterance": utterance}
    if previous:
        data["previous_turn"] = previous
    return json.dumps(data, ensure_ascii=False, default=str)
