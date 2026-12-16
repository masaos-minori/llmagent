# Validate the workflow definition once and read it directly

## Priority
Low

## Summary
`WorkflowLoader.load()` re-reads the JSON through `.get()` fallbacks and re-runs `_validate_retry_on()` after `_validate()` has already rejected every case those fallbacks defend against, and it converts `retryable` through `bool()` after the strict-bool check. Four dead fallbacks, a duplicated validator call, and a redundant coercion make the validator's guarantees invisible at the construction site. Read the validated values directly and run `retry_on` validation once.

## Background
- `scripts/agent/workflow/workflow_loader.py:115-161` `_validate()` first rejects missing top-level keys: `for key in ("name", "version", "stages", "retry_policy"): if key not in data: raise WorkflowLoadError(f"missing required key: {key!r}")` (lines 117-119). It then requires non-empty `stages` (121-122), per-stage dict type and `_REQUIRED_STAGE_KEYS` (123-124, 138-141), strict `timeout_sec` (142), strict `retryable` bool (143-147), `retry_policy` dict type and `_REQUIRED_POLICY_KEYS` (149-152), strict `max_attempts`/`retry_wait_sec` (154-155), and `_validate_retry_on(policy)` (156), and finally rejects the retired `require_approval` key (157-161).
- Inside `_validate()` itself, `stages_data = data.get("stages", [])` (line 120) and `retry_policy_data = data.get("retry_policy", {})` (line 148) both run after the key-presence loop at 117-119, so their default values can never be used.
- In `WorkflowLoader.load()` (lines 171-210), after `data = cast(_WorkflowJson, raw)` (182) and `_validate(data)` (183), construction still goes through defaults that the validator has already made unreachable:
  - `for s in data.get("stages", [])` (line 190)
  - `policy_data = data.get("retry_policy", {})` (line 192)
  - `name=data.get("name", "")` and `version=data.get("version", "")` (lines 199-200)
- `_validate_retry_on(policy)` runs twice for every load: once at line 156 inside `_validate()` and again at line 196 when building `RetryPolicy(retry_on=_validate_retry_on(policy_data))`. Both calls receive the same dict and produce the same tuple; the second call's failure is unreachable because the first already raised.
- `retryable=bool(s["retryable"])` (line 188) coerces a value whose type was already pinned: lines 143-147 raise unless `type(stage["retryable"]) is bool`.
- The declared JSON types do not describe the enforced contract: `_WorkflowJson` is `TypedDict, total=False` (line 35) while lines 117-119 make all four keys mandatory; `_RetryPolicyJson` is `total=False` with the comment "max_attempts, retry_wait_sec, and retry_on are required at runtime, enforced by _REQUIRED_POLICY_KEYS in _validate" (lines 23-28); `_StageJson` is `total=True` (line 44) while enforcement is a `_REQUIRED_STAGE_KEYS` set-difference against `stage.keys()` (139-141) on values the type system already claims are complete.
- Existing test coverage for this validator is substantial and behavior-locked: `tests/agent/workflow/test_workflow_loader.py` asserts the exact rejection wording, e.g. `test_absent_retry_on_key_is_rejected` ("REQ-001: an absent retry_on key is rejected, naming the field") at lines 290-297 and the `retry_on` tuple/validity tests at lines 273-290.
- Precedents: `issues/done/20261103-134147_wfreview003_workflow-loader-bare-int-coercion.md` and `issues/done/20261107-203217_wfaudit004_loader-validation-gaps.md` (both resolved) built the strict validators and stated "Do not change the strict-int rules already in place."
(Explicit in code, Confidence: High.)

## Problem
The construction half of the loader reads like a defensive parser even though it runs only after full validation. Each `.get(key, default)` is a promise that a missing key is tolerated, and each is false: a missing `stages` or `retry_policy` has already raised. That is the misleading kind of dead code - it survives review because it looks intentional, and it invites the next maintainer to add a fallback rather than a validation, which is the pattern `wfreview003` had to remove (`int()` coercions) and `wfaudit004` had to close.

The duplicated `_validate_retry_on()` call hides which pass owns the contract. `_validate_retry_on()`'s own docstring says "The key is required (enforced by _REQUIRED_POLICY_KEYS)", i.e. it assumes it runs after key validation - yet it is also the second validator to run on the same data, so a reader cannot tell whether the load-time call is the authoritative one. When the retry vocabulary is next extended (the kind list is enumerated in the error message at lines 80-82), the double call doubles the surface to keep consistent.

The type declarations and the enforcement mechanism disagree in both directions: a `total=False` TypedDict paired with a mandatory-key loop, and a `total=True` TypedDict paired with a runtime key-set check. Neither the checker nor a reader can tell which keys the JSON contract actually has.

## Reason for Change
`flowrev004` proposes consolidating the strict-int rule that lives in this validator and in `idempotency_ops`. Cleaning this file's post-validation reads first keeps that change small and makes the validator's guarantees visible where they are consumed.

## Implementation Intent
After `_validate(data)`, read the values the validator guaranteed: `for s in data["stages"]`, `policy_data = data["retry_policy"]`, `name=data["name"]`, `version=data["version"]`, and `retryable=s["retryable"]` without `bool()`. Run `_validate_retry_on()` once: have `_validate()` return the validated pieces (for example a `(stages, retry_on)` tuple or a small validated-view TypedDict) and have `load()` consume them, or have `load()` call `_validate_retry_on()` exactly once and drop the call inside `_validate()` - record which direction is chosen. Align the TypedDict declarations with the enforced contract: make `_WorkflowJson` and `_RetryPolicyJson` `total=True` (or keep `total=False` and document that they describe the raw pre-validation shape, with the validated shape expressed by a separate type).

## Target Files or Areas
- `scripts/agent/workflow/workflow_loader.py`
- `tests/agent/workflow/test_workflow_loader.py`
- `scripts/agent/services/workflow_schema.py`, `scripts/agent/startup_component_init.py` (callers that catch `WorkflowLoadError`; verification only)

## Required Changes
- Replace the four post-validation `.get(key, default)` reads with direct indexing.
- Drop `bool(...)` around `s["retryable"]`.
- Remove one of the two `_validate_retry_on()` calls and document which pass owns retry-kind validation.
- Make the TypedDict declarations state the real contract (raw vs validated), and if a validated-view type is introduced, type `_validate()`'s return with it.
- Keep every error message string identical, including `f"stage[{i}].timeout_sec"`, `f"retry_policy.missing keys"` shapes, and the `require_approval` rejection text.

## Constraints
- Error behavior must stay byte-identical: `tests/agent/workflow/test_workflow_loader.py` matches the current wording (`pytest.raises(WorkflowLoadError, match=...)`), and `services/workflow_schema.py` plus `startup_component_init.py` surface `WorkflowLoadError` messages to operators at startup.
- Direct indexing is only safe in the order the code already guarantees: keep `_validate(data)` before any read, and do not move validation after construction.
- Do not change the numeric rules (`_require_int` strictness, `timeout_sec >= 1`, `max_attempts >= 1`, `retry_wait_sec >= 0`) or the `_RETRY_KINDS` vocabulary - both are pinned by resolved issues `wfreview003` and `wfaudit004` ("Do not change the strict-int rules already in place").
- `WorkflowDef`, `StageDefinition`, and `RetryPolicy` in `agent/workflow/models.py` keep their field types and defaults.
- Keep the `cast(_WorkflowJson, raw)` at line 182 (or its documented replacement if a validated-view type is introduced); `orjson.loads` returns `Any`, so some narrowing is unavoidable - justify rather than add a suppression.
- Do not touch the strict-bool check itself (lines 143-147), only the redundant coercion after it.

## Acceptance Criteria
- `rg '\.get\("(stages|retry_policy|name|version)"' scripts/agent/workflow/workflow_loader.py` returns no match, and `rg "bool\(s\[" scripts/agent/workflow/workflow_loader.py` returns no match.
- `_validate_retry_on` appears exactly once in a call position in the module (its definition aside), and the module states which pass owns retry-kind validation.
- `tests/agent/workflow/test_workflow_loader.py` passes unmodified, including every `match=` wording assertion.
- A malformed definition (missing `stages`, missing `retry_policy`, unknown retry kind) still raises `WorkflowLoadError` with the same message, proven by the existing tests rather than new ones.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_loader.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: make `_validate()` skip the retry-kind check and confirm the retry-kind tests still fail (proving the surviving call owns the rule).
- `uv run mypy scripts/agent/workflow` (the validated-view return, if introduced, must be typed without new suppressions) and `uv run ruff check scripts/agent/workflow`.

## Documentation Impact
`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` and `docs/01_overview/overview_01_02-arch-pipelines.md` reference `workflow_loader` for definition loading; they describe validation semantics, not the read style, so no wording change is expected. `wfaudit004`'s Documentation Impact already required that `retryable` be documented as a JSON boolean where value types are enumerated - verify that sentence still matches the code after the `bool()` removal. No manifest change: the module's public surface (`WorkflowLoader`, `WorkflowLoadError`) is unchanged.

## Out of Scope
- The strict-int validator duplication with `idempotency_ops` (`issues/20261214-135104_flowrev004_single-strict-int-validator.md`).
- Adding JSON-schema-based validation or an external schema file.
- Changing the workflow JSON files under `config/workflows/`.
- Removing the `require_approval` rejection branch (it documents a retired feature and is exercised by tests).

## Dependencies
- Sequence before `issues/20261214-135104_flowrev004_single-strict-int-validator.md` so `_require_int()`'s placement is decided against a cleaned-up file.
- Independent of `flowrev001`-`flowrev003` and `flowrev007`-`flowrev013`.

## Unresolved Questions
- Needs confirmation: whether `_WorkflowJson(total=False)` is deliberately the "raw, unvalidated" shape and `_StageJson(total=True)` is an oversight, or both are intended as the validated shape. The mixed `total=` flags in one module suggest drift rather than design (`不明`).
- Needs confirmation: whether `_validate()` may return a value (currently `-> None`) as part of this change. Its signature is public-ish within the package; if a caller inspects it (none found: `rg "_validate\(" scripts tests` shows only `load()` and tests), returning the validated view is safe.

## AI Implementation Instruction
Delete the four dead `.get()` fallbacks and the redundant `bool()`, keep `_validate_retry_on()` on exactly one path, and align the TypedDict `total=` flags with what the validator enforces. Every error message must stay identical; if a test fails on wording, the change went too far.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135114
- **Related target files**: `scripts/agent/workflow/workflow_loader.py`, `tests/agent/workflow/test_workflow_loader.py`, `scripts/agent/services/workflow_schema.py`, `scripts/agent/startup_component_init.py`
