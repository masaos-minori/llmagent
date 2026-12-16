# Own the strict-integer rule in one validator

## Priority
Low

## Summary
Two private validators in the workflow package implement the same rule - "this must be a real int, not a bool" - with different exception types, different messages, and duplicated prose explaining the `bool`-subclass trap: `workflow_loader._require_int()` and `idempotency_ops._validate_lease_duration()`. The value one of them validates is the value the other already validated. Give the strict-integer rule one implementation and let the two call sites keep their own error types only if a difference is genuinely required.

## Background
- `scripts/agent/workflow/workflow_loader.py:86-99` `_require_int(value, label, minimum)`: `if type(value) is not int: raise WorkflowLoadError(f"{label} must be an integer, got {type(value).__name__}: {value!r}")`, then a `< minimum` branch. Its docstring states "``type(value) is not int`` rejects ``bool`` even though it is a subclass of ``int``". `_require_dict()` (lines 102-113) mirrors the shape for dicts and says so.
- `scripts/agent/workflow/idempotency_ops.py:13-27` `_validate_lease_duration(lease_duration_sec)`: `if not isinstance(lease_duration_sec, int) or isinstance(lease_duration_sec, bool): raise TypeError(f"lease_duration_sec must be an int, got {type(lease_duration_sec).__name__}")`, then `if lease_duration_sec <= 0: raise ValueError(f"lease_duration_sec must be positive, got {lease_duration_sec!r}")`. Its docstring restates the same reason: "bool is excluded explicitly because bool is a subclass of int; a bare isinstance(x, int) check would accept True/False".
- They validate the same number twice along one path: `WorkflowLoader._validate()` runs `_require_int(stage["timeout_sec"], "stages[i].timeout_sec", 1)`; `WorkflowEngine.run_stage` then computes `lease_duration_sec = stage_def.timeout_sec + _LEASE_MARGIN_SEC` and passes it to `StateStore.begin_stage_if_new()`, which calls `_validate_lease_duration()` before any DB mutation. `models.RetryPolicy` fields take the same loader route.
- Different exception types for the same defect: a bool `timeout_sec` in a workflow JSON raises `WorkflowLoadError`; a bool `lease_duration_sec` at runtime raises `TypeError`. Callers catch these differently - `startup_component_init.py` and `services/workflow_schema.py` catch `WorkflowLoadError`, the engine's retry loop does not catch `TypeError`.
- A third implementation of the same rule already lives in `shared/` (verified 2026-12-16; the first draft did not mention it): `shared.config_field_types.strict_int(value, field_path)` (`scripts/shared/config_field_types.py:103-110`, `isinstance(value, bool) or not isinstance(value, int)` -> `ConfigFieldTypeError`). It is already imported from `agent` (`agent/services/typed_validators.py:24`, `agent/services/config_validators.py:34`), so `agent -> shared` placement is established, and a new `is_strict_int` in `shared/json_utils.py` would add a fourth spelling rather than remove one. Other bool-excluding int checks exist in `shared/mcp_health_contract.py:592,630,670` and `agent/services/config_validators.py:434`; they are outside this issue.
- Precedent for where this rule came from: `issues/done/20261103-134147_wfreview003_workflow-loader-bare-int-coercion.md` and `issues/done/20261107-203217_wfaudit004_loader-validation-gaps.md` (both resolved) built the loader-side validator; the lease-side validator was written later for the lease work and re-derived the rule.
(Explicit in code, Confidence: High.)

## Problem
The bool-subclass rule is a known trap that this repository has already paid for twice. Encoding it in two functions with two messages means a third call site (a new numeric setting, a new lease-like parameter) will be written a third way, and the two existing spellings disagree about what kind of failure this is: config-shape error, type error, or value error. Today a bool reaching a lease parameter surfaces as `TypeError` inside a turn, which the retry loop treats as a stage failure rather than as what it is - a bad value.

## Reason for Change
`wfaudit004` and `wfreview003` fixed coercion in the loader. The same rule now lives twice, and the second copy is on the hot path. Deduplicating it is a small change that prevents the coercion bug from reappearing in the next numeric parameter.

## Implementation Intent
Add one strict-integer predicate used by both validators, for example `def is_strict_int(value: object) -> bool` (bool excluded) placed in `scripts/shared/json_utils.py` or a small `agent/workflow` validation module, and have `_require_int()` and `_validate_lease_duration()` keep their own error types and messages while calling it. Keep the two error types unless the owner decides a bool lease duration should raise the same class as a bool stage timeout; record that decision.
The second, weaker form of this issue is also acceptable to the maintainer: keep both validators but delete the duplicated prose and cross-reference each other, so the trap is documented once.

## Target Files or Areas
- `scripts/agent/workflow/workflow_loader.py`
- `scripts/agent/workflow/idempotency_ops.py`
- `scripts/shared/config_field_types.py` (only if the shared-predicate option is chosen; this is where `strict_int` already lives, replacing the first draft's `scripts/shared/json_utils.py`)
- `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/workflow/test_workflow_state_store.py`

## Required Changes
- Extract the "strict int, bool rejected" test into one function used by both validators.
- Keep the existing exception types and messages unchanged unless the owner decides otherwise.
- Remove the duplicated bool-subclass explanation from the second docstring and reference the shared helper instead.
- Add one test that passes `True` as `stages[i].timeout_sec` and one that passes `True` as `lease_duration_sec`, asserting both are rejected.

## Constraints
- `WorkflowLoadError` stays the loader's only raised type: `services/workflow_schema.py` and `startup_component_init.py` catch it and turn it into a startup failure message.
- `_validate_lease_duration()` must keep raising before any DB mutation (its docstring's "before any DB mutation" contract).
- `is_strict_int` in `shared/` must not import anything from `agent` (`shared-is-leaf` contract in `.importlinter`).
- Minimum-value rules stay per call site (`timeout_sec >= 1`, `retry_wait_sec >= 0`, `lease_duration_sec > 0`); do not collapse the ranges into one default.

## Acceptance Criteria
- The bool-exclusion test exists in exactly one function, and `rg "subclass of int|isinstance(.*bool)" scripts/agent/workflow` shows at most one occurrence.
- Passing `True` as a stage timeout still raises `WorkflowLoadError`; passing `True` as `lease_duration_sec` still raises `TypeError` (or the owner's chosen type, recorded in the plan).
- Both new bool tests fail when the shared helper is bypassed.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_loader.py tests/agent/workflow/test_workflow_state_store.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/shared` if the helper lands in `shared/`.
- `uv run mypy scripts/agent/workflow scripts/shared` and `uv run ruff check scripts/agent/workflow scripts/shared`.
- `PYTHONPATH=scripts uv run lint-imports` must still report 10 contracts kept.

## Documentation Impact
No narrative doc quotes either validator's message today. If the shared helper lands in `shared/`, add one line to the `docs/40_shared/` helper reference describing `is_strict_int()` only if that document already lists helper functions; otherwise no doc change. No `docs/23_agent/agent_03_03_...` change.

## Out of Scope
- The status-vocabulary guard dedup (`flowrev003`).
- Unifying the loader's dead `.get()` fallbacks and its double `retry_on` validation (`issues/20261214-135114_flowrev014_validate-workflow-definition-once.md`).
- Changing the lease duration formula or `_LEASE_MARGIN_SEC`.

## Dependencies
- Sequence with `issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md`, which may move `_validate_lease_duration()` into `attempt_ops.py`; land that move first so this change edits the surviving file.

## Unresolved Questions
- Needs confirmation: whether a bool `lease_duration_sec` at runtime should raise `TypeError` or the same `WorkflowLoadError` family, i.e. whether the repository wants config-shape errors and runtime argument errors kept as distinct classes. `不明`: no doc states this policy.
- Resolved (2026-12-16): shared numeric-validation helpers are allowed in `scripts/shared/`: `shared.config_field_types.strict_int` already exists there and is consumed by `agent`. The open question becomes which existing owner to use: the new predicate must live next to `strict_int` in `shared/config_field_types.py` (or `strict_int` itself must be reused with the loader/lease error types translated at the call site), not in `shared/json_utils.py`.

## AI Implementation Instruction
Extract only the boolean predicate; keep both error types and messages unless the owner has decided otherwise. Add the two bool tests before refactoring, and if the shared-vs-package placement question is unresolved, keep the helper inside `agent.workflow` rather than guessing at the `shared/` boundary.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135104
- **Related target files**: `scripts/agent/workflow/workflow_loader.py`, `scripts/agent/workflow/idempotency_ops.py`, `scripts/shared/json_utils.py`, `tests/agent/workflow/test_workflow_loader.py`
