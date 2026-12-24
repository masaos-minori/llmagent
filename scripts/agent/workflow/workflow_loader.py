#!/usr/bin/env python3
"""scripts/agent/workflow/workflow_loader.py

Load and validate workflow definitions from config/workflows/*.json.

Validation refuses malformed shapes before any subscript: each stage and
``retry_policy`` must be a JSON object, and ``retryable`` must be a strict JSON
bool; every failure raises ``WorkflowLoadError`` naming the offending field.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TypedDict, cast

import orjson
from shared.config_field_types import is_strict_int
from shared.runtime_paths import resolve_config_dir

from agent.workflow.models import RETRY_KINDS, RetryPolicy, StageDefinition, WorkflowDef


class _RetryPolicyJson(TypedDict, total=True):
    """JSON representation of a workflow retry policy.

    All keys are required. The parsed JSON object is cast to this shape before
    validation, and _validate() is what makes the claim true.
    """

    max_attempts: int
    retry_wait_sec: int
    retry_on: list[str]


class _WorkflowJson(TypedDict, total=True):
    """JSON representation of a workflow definition.

    All keys are required. The parsed JSON object is cast to this shape before
    validation, and _validate() is what makes the claim true.
    """

    name: str
    version: str
    stages: list[_StageJson]
    retry_policy: _RetryPolicyJson


class _StageJson(TypedDict):
    """JSON representation of a single workflow stage."""

    id: str
    timeout_sec: int
    retryable: bool


logger = logging.getLogger(__name__)

# config/workflows/ is four parent levels up from this file:
WORKFLOWS_DIR = resolve_config_dir() / "workflows"
_REQUIRED_STAGE_KEYS = {"id", "timeout_sec", "retryable"}
_REQUIRED_POLICY_KEYS = {"max_attempts", "retry_wait_sec", "retry_on"}
_REQUIRED_STAGES = {"plan", "execute", "verify"}


class WorkflowLoadError(Exception):
    """Raised when a workflow JSON file cannot be loaded or fails validation."""


def _validate_retry_on(policy: _RetryPolicyJson) -> tuple[str, ...]:
    """Validate a present retry_policy.retry_on and return it as a tuple of kinds.

    The key is required (enforced by _REQUIRED_POLICY_KEYS); a present key must be
    a list of strings drawn from RETRY_KINDS. An empty list means "retry nothing".
    """
    raw = policy["retry_on"]
    if not isinstance(raw, list) or not all(isinstance(kind, str) for kind in raw):
        raise WorkflowLoadError("retry_policy.retry_on must be a list of strings")
    for kind in raw:
        if kind not in RETRY_KINDS:
            raise WorkflowLoadError(
                f"retry_policy.retry_on contains unknown kind {kind!r} "
                f"(allowed: {', '.join(RETRY_KINDS)})"
            )
    return tuple(raw)


def _require_int(value: object, label: str, minimum: int) -> int:
    """Validate that value is a strict int (rejecting bool/float/str/None) and >= minimum.

    Raises WorkflowLoadError naming the field for a wrong type or a value below
    the minimum. The type test is shared.config_field_types.is_strict_int.
    """
    if not is_strict_int(value):
        raise WorkflowLoadError(
            f"{label} must be an integer, got {type(value).__name__}: {value!r}"
        )
    if value < minimum:
        raise WorkflowLoadError(f"{label} must be >= {minimum}")
    return value


def _require_dict(value: object, label: str) -> dict[str, object]:
    """Validate that value is a strict dict.

    Raises WorkflowLoadError naming the field for any other type. Mirrors
    _require_int's strictness and message shape.
    """
    if type(value) is not dict:
        raise WorkflowLoadError(
            f"{label} must be a dict, got {type(value).__name__}: {value!r}"
        )
    return value


def _validate_stages(stages_data: list[_StageJson]) -> None:
    """Raise WorkflowLoadError for a malformed, duplicated, or missing stage."""
    if not isinstance(stages_data, list) or not stages_data:
        raise WorkflowLoadError("'stages' must be a non-empty list")
    for index, stage in enumerate(stages_data):
        _require_dict(stage, f"stage {index}")
    stage_ids = [s.get("id") for s in stages_data]
    for sid in stage_ids:
        if sid is None:
            continue
        count = sum(1 for s in stages_data if s.get("id") == sid)
        if count > 1:
            raise WorkflowLoadError(f"duplicate stage id: {sid!r}")
    found_stage_ids = set(stage_ids)
    missing_stages = _REQUIRED_STAGES - found_stage_ids
    if missing_stages:
        raise WorkflowLoadError(
            f"required stages missing: {', '.join(sorted(missing_stages))}"
        )
    for i, stage in enumerate(stages_data):
        missing = _REQUIRED_STAGE_KEYS - stage.keys()
        if missing:
            raise WorkflowLoadError(f"stage[{i}] missing keys: {missing}")
        _require_int(stage["timeout_sec"], f"stages[{i}].timeout_sec", 1)
        if type(stage["retryable"]) is not bool:
            raise WorkflowLoadError(
                f"stages[{i}].retryable must be a bool, "
                f"got {type(stage['retryable']).__name__}: {stage['retryable']!r}"
            )


def _validate_retry_policy(retry_policy_data: _RetryPolicyJson) -> tuple[str, ...]:
    """Raise WorkflowLoadError for a malformed retry policy; return retry_on."""
    _require_dict(retry_policy_data, "retry_policy")
    missing_p = _REQUIRED_POLICY_KEYS - retry_policy_data.keys()
    if missing_p:
        raise WorkflowLoadError(f"retry_policy missing keys: {missing_p}")
    policy = retry_policy_data
    _require_int(policy["max_attempts"], "retry_policy.max_attempts", 1)
    _require_int(policy["retry_wait_sec"], "retry_policy.retry_wait_sec", 0)
    return _validate_retry_on(policy)


def _validate(data: _WorkflowJson) -> tuple[str, ...]:
    """Raise WorkflowLoadError for missing keys, wrong shapes, wrong numeric types, or out-of-range values.

    This is what makes the total=True TypedDicts true, and it owns retry-kind
    validation: it returns the validated retry_on tuple.
    """
    for key in ("name", "version", "stages", "retry_policy"):
        if key not in data:
            raise WorkflowLoadError(f"missing required key: {key!r}")
    _validate_stages(data["stages"])
    retry_on = _validate_retry_policy(data["retry_policy"])
    if "require_approval" in data:
        raise WorkflowLoadError(
            "require_approval is no longer supported: the workflow has no approval "
            "stage (human approval is decided before a Tool executes)"
        )
    return retry_on


class WorkflowLoader:
    """Loads a WorkflowDef from a JSON file in config/workflows/."""

    def __init__(self, workflows_dir: Path | None = None) -> None:
        """Initialize the workflow loader with the directory containing workflow JSON definitions."""
        self._dir = workflows_dir or WORKFLOWS_DIR

    def load(self, name: str = "default") -> WorkflowDef:
        """Load and return the named workflow definition."""
        path = self._dir / f"{name}.json"
        if not path.exists():
            raise WorkflowLoadError(f"workflow file not found: {path}")
        try:
            raw = orjson.loads(path.read_bytes())
        except orjson.JSONDecodeError as e:
            raise WorkflowLoadError(f"JSON parse error in {path}: {e}") from e
        if not isinstance(raw, dict):
            raise WorkflowLoadError(f"expected JSON object in {path}")
        data = cast(_WorkflowJson, raw)
        retry_on = _validate(data)
        stages = [
            StageDefinition(
                id=s["id"],
                timeout_sec=s["timeout_sec"],
                retryable=s["retryable"],
            )
            for s in data["stages"]
        ]
        policy_data = data["retry_policy"]
        policy = RetryPolicy(
            max_attempts=policy_data["max_attempts"],
            retry_wait_sec=policy_data["retry_wait_sec"],
            retry_on=retry_on,
        )
        wdef = WorkflowDef(
            name=data["name"],
            version=data["version"],
            stages=stages,
            retry_policy=policy,
        )
        logger.debug(
            "Loaded workflow %r v%s (%d stages)",
            wdef.name,
            wdef.version,
            len(wdef.stages),
        )
        return wdef
