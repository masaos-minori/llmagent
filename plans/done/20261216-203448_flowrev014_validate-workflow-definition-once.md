## Goal
- Make `scripts/agent/workflow/workflow_loader.py` read the workflow definition directly after validation and run retry-kind validation once: remove the six dead `.get(key, default)` fallbacks and the redundant `bool()`, make `_validate()` return the validated `retry_on` tuple that `load()` consumes, and align the `_WorkflowJson` and `_RetryPolicyJson` `total=` flags with the enforced contract, with every error message unchanged.

## Priority
Low

## Scope
- **In-Scope**: replacing `.get("stages", [])`, `.get("retry_policy", {})`, `.get("name", "")` and `.get("version", "")` with direct indexing in both `_validate()` and `WorkflowLoader.load()`; dropping `bool(...)` around `s["retryable"]`; changing `_validate()` to return the `tuple[str, ...]` that its single `_validate_retry_on()` call produces and removing the second call in `load()`; changing `_WorkflowJson` and `_RetryPolicyJson` to `total=True` with docstrings that state the contract; a module-level statement of which pass owns retry-kind validation.
- **Out-of-Scope**: the strict-int validator duplication with `idempotency_ops` (flowrev004); the strict-int, strict-bool, `_REQUIRED_STAGE_KEYS` and `_REQUIRED_POLICY_KEYS` checks and the `_RETRY_KINDS` vocabulary; JSON-schema validation; the files under `config/workflows/`; the `require_approval` rejection branch; `WorkflowDef`, `StageDefinition` and `RetryPolicy` in `scripts/agent/workflow/models.py`; any edit to existing tests; the `s.get("id")` reads inside `_validate()` (stage ids may legitimately be absent when they run).
- **Dependencies**: No Plan or Issue must land first; the source Issue states that it is independent of flowrev001-flowrev003 and flowrev007-flowrev013. Sequencing note only: the flowrev004 Issue (single strict-int validator, no Plan yet) MUST land after this Plan so that `_require_int()` is placed against the cleaned-up file. The flowrev015 and flowrev016 Plans only cite `workflow_loader.py` as evidence and do not edit it, so they impose no order.

## Background
- Verified at HEAD `db23b905`: `_validate()` (`scripts/agent/workflow/workflow_loader.py:115-161`) first rejects a missing `name`, `version`, `stages` or `retry_policy` key (lines 116-119), so every later read of those four keys sees a present value.
- Six `.get()` fallbacks on those four keys are unreachable: `data.get("stages", [])` (line 120) and `data.get("retry_policy", {})` (line 148) inside `_validate()`, and `data.get("stages", [])` (line 190), `data.get("retry_policy", {})` (line 192), `data.get("name", "")` (line 199) and `data.get("version", "")` (line 200) in `WorkflowLoader.load()`. The Issue counts four in `load()`; its Acceptance Criteria regex `\.get\("(stages|retry_policy|name|version)"` also matches the two inside `_validate()`, so all six must go.
- `_validate_retry_on(policy)` runs at line 156 inside `_validate()` and again at line 196 in `load()`. Both receive the same dict and the second result is the only one used; the first one validates and discards.
- `retryable=bool(s["retryable"])` (line 188) follows the strict check `type(stage["retryable"]) is not bool` (lines 143-147).
- `_RetryPolicyJson` and `_WorkflowJson` are `total=False` (lines 23, 35) while the loader enforces all keys; `_StageJson` (line 44) is already `total=True` (the default). A `total=False` class paired with a mandatory-key loop, and a `total=True` class paired with a runtime key-set check, state the contract inconsistently.
- Error text that tests match and operators see: `missing required key: 'x'`, `'stages' must be a non-empty list`, `stage[{i}] missing keys: {...}`, `stages[{i}].timeout_sec must be ...`, `stages[{i}].retryable must be a bool, got ...`, `retry_policy missing keys: {...}`, `retry_policy.retry_on must be a list of strings`, `retry_policy.retry_on contains unknown kind ... (allowed: exception, timeout, llm_failure)` and the `require_approval is no longer supported` text. The Issue's Required Changes quotes `stage[{i}].timeout_sec` and `retry_policy.missing keys`; the real strings are `stages[{i}].timeout_sec` and `retry_policy missing keys`, and the plan keeps the real strings.
- Validation order matters: `_validate_retry_on(policy)` runs before the `require_approval` check (lines 156-157), so a definition with both faults reports the retry-kind error today.
- Callers: `WorkflowLoader.load()` is called from `scripts/agent/orchestrator.py`, `scripts/agent/workflow/validate.py` and `scripts/agent/services/workflow_schema.py` (`check_workflow_definition()`), which catch `WorkflowLoadError` and surface its message. `_validate`, `_WorkflowJson`, `_RetryPolicyJson` and `_StageJson` are not imported by any other module or test (`rg` over `scripts`, `tests`, `tools`); `tests/agent/workflow/test_workflow_loader.py` imports only `WorkflowLoader` and `WorkflowLoadError`.

## Problem
- `load()` reads like a defensive parser although it runs only after full validation. Each unreachable fallback promises that a missing key is tolerated, which is false, and invites a future maintainer to add a fallback instead of a validation. The duplicated `_validate_retry_on()` call hides which pass owns the retry-kind rule and doubles the surface to keep consistent when `_RETRY_KINDS` grows. The TypedDict `total=` flags disagree with the enforcement mechanism.

## Reason for Change
- The flowrev004 Issue consolidates the strict-int rule held in this validator and in `idempotency_ops`. Cleaning the post-validation reads first keeps that change small and makes the validator's guarantees visible where they are consumed.

## Implementation Intent
- Keep `_validate(data)` before any read. Make `_validate()` return the tuple produced by its one `_validate_retry_on(policy)` call, and have `load()` pass that tuple to `RetryPolicy(retry_on=...)`; this keeps the call at its current position in the validation order, so error precedence is unchanged. Read `data["stages"]`, `data["retry_policy"]`, `data["name"]` and `data["version"]` directly in both functions and `s["retryable"]` without `bool()`. Declare `_WorkflowJson` and `_RetryPolicyJson` as `total=True` and state in their docstrings that the JSON object is cast to them before validation and that `_validate()` is what makes the claim true. The retry-kind owner is `_validate()` (through `_validate_retry_on()`); `load()` only consumes its return value.

## Requirements
- `REQ-001`: In `scripts/agent/workflow/workflow_loader.py`, the six `.get("stages" | "retry_policy" | "name" | "version", default)` reads (two in `_validate()`, four in `WorkflowLoader.load()`) become direct indexing, and `retryable=s["retryable"]` is passed without `bool()`; the strict-bool check at lines 143-147 is unchanged.
- `REQ-002`: `_validate_retry_on()` is called exactly once per load: `_validate()` returns its `tuple[str, ...]` result, `load()` uses that value for `RetryPolicy.retry_on` and no longer calls `_validate_retry_on()`; the module states that `_validate()` owns retry-kind validation.
- `REQ-003`: `_WorkflowJson` and `_RetryPolicyJson` are `total=True` and their docstrings state the contract (all keys required, enforced by `_validate()`), replacing the "required at runtime" comment; `_StageJson` is unchanged; the `cast(_WorkflowJson, raw)` stays before `_validate(data)`.
- `REQ-004`: Observable behavior is unchanged: every error message string, the validation order (retry-kind check before the `require_approval` check), the numeric rules and `_RETRY_KINDS` stay as they are, and `tests/agent/workflow/test_workflow_loader.py` passes unmodified.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/workflow_loader.py` | Index the validated keys directly in `_validate()` and `load()`, drop `bool()`, return the retry_on tuple from `_validate()` and consume it in `load()`, set `total=True` on `_WorkflowJson` and `_RetryPolicyJson` with contract docstrings | The unreachable fallbacks, the second `_validate_retry_on()` call, the redundant coercion and the mixed `total=` flags live only in this file | REQ-001, REQ-002, REQ-003, REQ-004 / AC-1, AC-2, AC-3, AC-4 | Lines 120, 148, 190, 192, 199 and 200 hold the six `.get()` fallbacks; lines 156 and 196 hold the two `_validate_retry_on()` calls; line 188 holds `bool(s["retryable"])`; lines 23 and 35 are `total=False` and line 44 is `total=True`; `_validate()` is `-> None` and is referenced only at line 183; no other module or test imports `_validate` or the three TypedDicts (checked in Step 3) | `tests/agent/workflow/test_workflow_loader.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/workflow/test_workflow_loader.py` | Behavior lock: `match=` assertions on every message, the `retry_on` tests at lines 273-373 and the missing-key tests at lines 80-117; it must pass unmodified | REQ-004 |
| `scripts/agent/services/workflow_schema.py` | `check_workflow_definition()` catches `WorkflowLoadError` and re-raises its text to startup; verification only | REQ-004 |
| `scripts/agent/startup_component_init.py` | Startup caller that surfaces the preflight error; verification only | REQ-004 |
| `scripts/agent/workflow/models.py` | `WorkflowDef`, `StageDefinition` and `RetryPolicy` field types and defaults must stay as they are | REQ-004 |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Lines 153-154 describe the validation rules and say `retryable` is a boolean; the wording must still match after the change | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg '\.get\("(stages|retry_policy|name|version)"' scripts/agent/workflow/workflow_loader.py` and `rg "bool\(s\[" scripts/agent/workflow/workflow_loader.py` return no match.
- `AC-2` (REQ-002): `_validate_retry_on` appears exactly once in a call position in the module (its definition aside), that call is inside `_validate()`, `_validate()` is typed `-> tuple[str, ...]`, and the module docstring or `_validate()` docstring states that `_validate()` owns retry-kind validation.
- `AC-3` (REQ-003): `_WorkflowJson` and `_RetryPolicyJson` are declared `total=True`; `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow` pass with no new suppression.
- `AC-4` (REQ-004): `uv run pytest tests/agent/workflow/test_workflow_loader.py` passes with the file unmodified (`git diff --stat` shows no change under `tests/`), including every `match=` wording assertion; a definition that is missing `stages`, missing `retry_policy` or carries an unknown retry kind still raises `WorkflowLoadError` with the same message.

## Tests
- `REQ-004`: run `uv run pytest tests/agent/workflow/test_workflow_loader.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`; no test is added or edited because the existing tests already pin the wording and the new code adds no branch.
- `REQ-002`: mutation check, performed on a scratch copy of the working tree change and reverted: make `_validate_retry_on()` skip its unknown-kind loop and confirm `test_unknown_kind_rejected` fails; this proves the single surviving call owns the rule. The Issue words this check as "make `_validate()` skip the retry-kind check"; with the surviving call inside `_validate()` that is the same mutation.
- `REQ-001`, `REQ-003`: `rg` checks from AC-1 and AC-2 plus mypy and ruff.

## Documentation Impact
- N/A: no `docs/*.md` change is required (REQ-004). The loader's private helpers are not documented; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` lines 153-154 describe validation semantics and already state that `retryable` is a boolean, which the `bool()` removal does not change. `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` and `docs/01_overview/overview_01_02-arch-pipelines.md` cite the loader for load and `require_approval` rejection only. The public surface (`WorkflowLoader`, `WorkflowLoadError`) is unchanged, so there is no manifest change.

## Assumptions
- Chosen direction (falsifiable): `_validate()` returns the validated `retry_on` tuple and `load()` consumes it, rather than dropping the call in `_validate()` and calling once in `load()`. It is the behavior-preserving choice because the retry-kind error then still precedes the `require_approval` error; falsified if a test shows a definition with both faults expecting the `require_approval` message first.
- Chosen type direction (falsifiable): `_WorkflowJson` and `_RetryPolicyJson` become `total=True` (the Issue's first option), not a separate validated-view type. It is minimal and mypy accepts it because `_validate()` only uses `in`, `[]` and `.keys()` on these types; falsified if `uv run mypy scripts/agent/workflow` reports a new error.
- The Issue's open question on whether `_validate()` may return a value is answered by evidence: `_validate` is referenced only at `workflow_loader.py:183` in `scripts`, `tests` and `tools`; falsified by a later import of it.
- The Issue's question on whether the mixed `total=` flags were deliberate is treated as drift, because `_RetryPolicyJson`'s own docstring says all three keys are required at runtime; falsified if the owner states `total=False` marks the raw pre-validation shape.
- `_StageJson` is already `total=True` and needs no edit; the `_REQUIRED_STAGE_KEYS` runtime check stays because the stage dicts come from untrusted JSON.
- The post-freeze overlap report named no other Frozen Plan for `scripts/agent/workflow/workflow_loader.py`, so no overlap judgment is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the `_WorkflowJson`/`_RetryPolicyJson` `total=` flags to describe the raw shape instead of the validated shape | An owner statement; the code and docstring evidence favors `total=True` | Implementation follows the Assumptions default; the owner may redirect at review | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/workflow_loader.py` | Modify | Low: used through `WorkflowLoader.load()` by the orchestrator, `workflow/validate.py` and `check_workflow_definition()`; no signature change on the public surface | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (one target file, no public interface or schema change). The edit is local to `workflow_loader.py`: `_validate(data: _WorkflowJson) -> tuple[str, ...]` ends with `retry_on = _validate_retry_on(policy)`, then the `require_approval` check, then `return retry_on`. `load()` binds `retry_on = _validate(data)`, builds stages with `s["retryable"]` and `for s in data["stages"]`, reads `policy_data = data["retry_policy"]`, and passes `name=data["name"]`, `version=data["version"]`.
- Consumer scan: not affected: `_validate`, `_WorkflowJson`, `_RetryPolicyJson` and `_StageJson` have no importer outside this module (checked in Step 3); `WorkflowLoader.load()` keeps its signature and return type.
- Predictable fallout check: module size not affected (the file shrinks); no skill, inventory, pinned-count, tool or generated-block row is touched; the `workflow_loader.py:49` citation in a comment of `scripts/agent/workflow_engine_adapter.py` is owned by the flowrev015 Plan and names a line that this change does not move (the `_StageJson` class stays in place).
- Validation baseline (Step 5, HEAD `db23b905`): `radon cc` ranks `_validate` C (18) and `load` A (5); the change removes no branch from `_validate`, so its complexity stays near 18 and `load` does not rise. `vulture --min-confidence 80` and `bandit` report no finding for the file. The diff-cover threshold in `rules/toolchain.md` section 7 applies: the changed lines are exercised by the existing loader tests.
- The cast stays: `orjson.loads` returns `Any`, and `cast(_WorkflowJson, raw)` before `_validate()` is the one place the code claims the shape; the TypedDict docstring says so rather than adding a suppression.

## Implementation steps
1. **Phase 1: Types and validator return (REQ-002, REQ-003)**
   - [ ] In `scripts/agent/workflow/workflow_loader.py`, set `total=True` on `_RetryPolicyJson` and `_WorkflowJson`, rewrite their docstrings to state the contract and the cast-then-validate order, change `_validate()` to `-> tuple[str, ...]` returning the `_validate_retry_on(policy)` result after the `require_approval` check, and note in the `_validate()` docstring that it owns retry-kind validation. The `load()` call at line 196 stays until Phase 2, so this phase passes the tests alone.
2. **Phase 2: Direct reads in `_validate()` and `load()` (REQ-001, REQ-002, REQ-004)**
   - [ ] In `scripts/agent/workflow/workflow_loader.py`, replace lines 120 and 148 with `data["stages"]` and `data["retry_policy"]`; in `load()` bind `retry_on = _validate(data)`, use `for s in data["stages"]`, `retryable=s["retryable"]`, `policy_data = data["retry_policy"]`, `retry_on=retry_on`, `name=data["name"]` and `version=data["version"]`. Keep every error string and the check order.
3. **Phase 3: Validation and deployment hand-off (REQ-001 to REQ-004)**
   - [ ] Run the AC-1 and AC-2 `rg` checks, `uv run pytest tests/agent/workflow/test_workflow_loader.py`, `uv run pytest tests/agent/workflow`, `uv run pytest tests/agent`, `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow` and the mutation check for `scripts/agent/workflow/workflow_loader.py`.
   - [ ] Deploy: a `scripts/` file changes, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate). The file is rsynced, so `deploy.sh` needs no edit.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/workflow_loader.py` | Unit: the existing loader tests, unmodified | `uv run pytest tests/agent/workflow/test_workflow_loader.py` | All pass, every `match=` assertion included (REQ-004) |
| `scripts/agent/workflow/workflow_loader.py` | Unit and integration: workflow package and agent package tests | `uv run pytest tests/agent/workflow` then `uv run pytest tests/agent` | All pass |
| `scripts/agent/workflow/workflow_loader.py` | Static checks for AC-1 and AC-2 | the three `rg` commands of AC-1 and AC-2 against `scripts/agent/workflow/workflow_loader.py` | The first two return no match; the third shows one definition and one call |
| `scripts/agent/workflow/workflow_loader.py` | Type and lint | `uv run mypy scripts/agent/workflow`; `uv run ruff check scripts/agent/workflow`; `uv run ruff format --check scripts/agent/workflow/workflow_loader.py` | No error, no new suppression |
| `scripts/agent/workflow/workflow_loader.py` | Mutation check (REQ-002) | Temporarily make `_validate_retry_on()` skip its unknown-kind loop, run the loader tests, then revert | `test_unknown_kind_rejected` fails; after the revert it passes |
| `scripts/agent/workflow/workflow_loader.py` | Coverage | `uv run python tools/run_validation_gates.py` | Gates pass; diff-cover meets the `rules/toolchain.md` section 7 threshold |

## Risks
- **Risk**: Moving the call out of `_validate()` instead of returning its value would reorder errors for a definition with both a bad retry kind and `require_approval` → **Mitigation**: the plan keeps the call at its current position and returns the value; REQ-004 and the loader tests pin the wording.
- **Risk**: `total=True` on `_WorkflowJson` makes mypy treat the `key not in data` loop as always false, or flag the `isinstance(..., list)` check → **Mitigation**: mypy has no `warn_unreachable` in `pyproject.toml`; AC-3 runs mypy, and the fallback is the Issue's second option (keep `total=False` and document the raw shape), with no behavior change.
- **Risk**: Direct indexing raises `KeyError` if a future edit moves validation after construction → **Mitigation**: the docstrings and Design state that `_validate(data)` MUST run before any read; the loader tests for missing keys fail with `KeyError` instead of `WorkflowLoadError` if the order breaks.
- **Risk**: Operators see changed startup messages → **Mitigation**: no message string is edited; `tests/agent/workflow/test_workflow_loader.py` is run unmodified, and `services/workflow_schema.py` and `startup_component_init.py` only forward `str(exc)`.
- **Risk**: The change shifts line numbers cited by the flowrev015 and flowrev016 Plans → **Mitigation**: both cite symbols or are evidence-only; edits above line 49 only change docstrings, and the Plans do not depend on the numbers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Set `total=True` on the two TypedDicts and make `_validate()` return the retry_on tuple in `scripts/agent/workflow/workflow_loader.py` | Completed | — | 20261218-143422 |  |
| 2 | Replace the six `.get()` fallbacks and the `bool()` with direct reads and consume the returned tuple in `scripts/agent/workflow/workflow_loader.py` | Completed | — | 20261218-143422 |  |
| 3 | Run the tests, static checks and mutation check, and hand off the deploy to `skills/deploy/SKILL.md` for `scripts/agent/workflow/workflow_loader.py` | In Progress | 20261218-143451 | — | Tests, static checks and the mutation check are done; deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192218_01_scripts_agent_workflow_workflow_loader.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135114_flowrev014_validate-workflow-definition-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-203448
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/workflow_loader.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullets 1-2; Background lines 120, 148, 188, 190, 192, 199, 200 (checked in Step 3) | `scripts/agent/workflow/workflow_loader.py` | 1, 2 | AC-1 | Validation plan: rg checks; loader tests | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes bullet 3; Implementation Intent; lines 156 and 196 (checked in Step 3) | `scripts/agent/workflow/workflow_loader.py` | 1, 2 | AC-2 | Validation plan: rg call-count check and mutation check; loader tests | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes bullet 4; lines 23, 35, 44 (checked in Step 3) | `scripts/agent/workflow/workflow_loader.py` | 1 | AC-3 | Validation plan: mypy and ruff | Derived from confirmed evidence |
| REQ-004 | Issue Constraints and Acceptance Criteria 3-4; test `match=` assertions (checked in Step 3) | `scripts/agent/workflow/workflow_loader.py` | 2, 3 | AC-4 | Validation plan: pytest runs of the loader tests, `tests/agent/workflow` and `tests/agent` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192218 -->
