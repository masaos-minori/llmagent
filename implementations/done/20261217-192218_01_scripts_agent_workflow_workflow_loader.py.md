## Goal
- Read the validated keys directly, make `_validate()` own retry-kind validation by returning its result, and align the TypedDict `total=` flags with the enforced contract (`REQ-001` to `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the six `.get()` fallbacks, `bool(...)` around `s["retryable"]`, the second `_validate_retry_on()` call, the return type of `_validate()` and the `total=` flags and docstrings of `_WorkflowJson` and `_RetryPolicyJson`. `_StageJson`, the checks, the messages, `_RETRY_KINDS` and the models stay.

## Assumptions
- Execution order inside this one procedure: Phase A types and the validator return, then Phase B the direct reads; one commit. The flowrev004 Plan (single strict-int validator) edits another statement group of this module and follows this one.
- Step 3a re-run at HEAD: the six `.get(...)` fallbacks, the two `_validate_retry_on()` calls, `bool(s["retryable"])` and the `total=` flags are unchanged. Overlap judgment (Step 2): only the flowrev004 Plan shares the file; compatible by sequencing.
- Error precedence is kept: the retry-kind check stays before the `require_approval` check, and every message string is unchanged (the real strings are `stages[{i}].timeout_sec` and `retry_policy missing keys`, not the Issue's variants).


## Design decisions
- `_validate()` returns the `tuple[str, ...]` of its single `_validate_retry_on(policy)` call, at its current position in the validation order; `load()` binds it and passes it to `RetryPolicy(retry_on=...)`.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/workflow_loader.py`

### Procedure
1. Write the characterization run: `uv run pytest tests/agent/workflow/test_workflow_loader.py -q` green on the current code. 2. Set `total=True` and rewrite the two docstrings. 3. Change `_validate()` to return the tuple. 4. Replace the fallbacks by direct indexing and drop `bool()`. 5. Re-run.

### Method
- `_RetryPolicyJson` and `_WorkflowJson` become `total=True`; docstrings say: all keys are required, the JSON object is cast before validation and `_validate()` is what makes the claim true.
- `_validate()`: `-> tuple[str, ...]`; `return _validate_retry_on(policy)` replaces the discarded call at the end of the retry-policy section while the `require_approval` check keeps its place before the return (compute the tuple first, check approval, then return it).
- `load()`: `retry_on = _validate(data)`; use `data["stages"]`, `data["retry_policy"]`, `data["name"]`, `data["version"]` and `retryable=s["retryable"]`.

### Details
- `rg '\.get\("(stages|retry_policy|name|version)"' scripts/agent/workflow/workflow_loader.py` returns nothing; `rg -c "_validate_retry_on\(" scripts/agent/workflow/workflow_loader.py` shows the definition and one call.
- Executed at HEAD in the prescribed order: the characterization run green first (62 loader tests), then the two `total=True` flags and docstrings and the `_validate()` return, then the direct reads.
- Both rg claims hold at execution. The surviving call is the one inside `_validate()`; the `load()` call is gone because `load()` now binds `retry_on = _validate(data)` and passes it to `RetryPolicy`.
- `bool(s["retryable"])` is dropped without a behavior change, because `_validate()` still refuses a non-bool `retryable` before `load()` builds the stage.
- Error precedence is kept: the retry-kind tuple is computed before the `require_approval` check, so a definition with both faults still reports the retry-kind error first.
- Mutation check: making `_validate_retry_on()` skip its unknown-kind loop fails `test_unknown_kind_rejected` (1 failed, 61 passed); restored.
- Finding on the Plan's overlap note: the `workflow_loader.py:49` citation in `scripts/agent/workflow_engine_adapter.py` no longer exists in the tree (`rg "workflow_loader.py:[0-9]"` finds no citation), and `_StageJson` is still at line 49, so nothing needed updating.
- `tests/agent/workflow` and `tests/agent` pass; mypy, ruff and `check_docstrings.py` report nothing new. No docs change is required: no narrative doc quotes the loader messages (`rg` for the two message shapes finds nothing).

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow/test_workflow_loader.py -q`; `uv run pytest tests/agent/workflow -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent`; `uv run ruff check scripts/agent`; `uv run python tools/check_docstrings.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The fallbacks and the duplicate call are gone, the flags state the contract and the loader tests pass unmodified (`REQ-001` to `REQ-004`).

## Out of Scope
- The strict-int validator (flowrev004); the `s.get("id")` reads; JSON-schema validation; config files; the models.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin the behavior with the unmodified loader tests | Completed | 20261218-143347 | 20261218-143347 | Characterization run green before any edit: 62 loader tests pass on the unmodified code. |
| 2 | Set the `total=` flags and docstrings and change the `_validate()` return | Completed | 20261218-143347 | 20261218-143347 | Both TypedDicts are total=True with the new docstrings; _validate() returns tuple[str, ...] after the require_approval check. |
| 3 | Use direct reads in `_validate()` and `load()` and drop `bool()` | Completed | 20261218-143347 | 20261218-143347 | Six .get() fallbacks replaced by direct reads; bool(s["retryable"]) dropped; load() binds retry_on = _validate(data). |
| 4 | Run the suites and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | 62 loader tests green; mutation check fails test_unknown_kind_rejected; no docs or manifest change required. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |


## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-135114_flowrev014_validate-workflow-definition-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203448_flowrev014_validate-workflow-definition-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192218
- **Related target files**: `scripts/agent/workflow/workflow_loader.py`
