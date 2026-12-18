## Goal
- Use the shared predicate in `_require_int()` and keep its exception type and messages (`REQ-002`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the type test and the docstring of `_require_int()` and one import. The `>= minimum` error and the callers stay.

## Assumptions
- Execution preconditions: the flowrev002 procedures are executed first (the lease-duration validator lives in `attempt_ops.py`) and the flowrev014 procedure is executed first (the loader cleanup); locate the validators by symbol and stop and report if the lease validator is still in `idempotency_ops.py`. Execution order across this Plan's procedures: 01 with its companion tests first (the message-pinning tests are written and run green against the current code before any change), then 02 with its companion, then 03 with its companion; one commit.
- Step 3a re-run at HEAD: `_require_int` still tests `type(value) is not int`, the lease validator still uses the `isinstance` pair (still in `idempotency_ops.py` until flowrev002 lands), `strict_int` is unchanged, and the existing bool tests match only a field name or accept either exception type, as the Plan recorded. Overlap judgments (Step 2): flowrev003 edits `finish_attempt()` in the attempt module (other function), flowrev014 edits other statements of the loader, flowrev002 edits imports of the state-store test; compatible, sequenced by the structured dependencies.


## Design decisions
- `_require_int` keeps raising `WorkflowLoadError` with `{label} must be an integer, got {type}: {value!r}`.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/workflow_loader.py`

### Procedure
1. Write the companion message-pinning test first. 2. Import the predicate. 3. Replace the type test. 4. Shorten the docstring.

### Method
- Import `is_strict_int` from `shared.config_field_types`; `if not is_strict_int(value):`; the docstring points to the predicate instead of restating the bool-subclass reason.

### Details
- Mutation: replacing the predicate call by `isinstance(value, int)` must make the bool tests fail.
- Executed at HEAD after flowrev014 and after the predicate existed: the import of `is_strict_int` is at line 18, the type test is `not is_strict_int(value)` at line 97, and the docstring names the predicate instead of restating the bool-subclass reason.
- The companion message-pinning test was written first and passed against the unrefactored code (`test_bool_timeout_sec_keeps_its_type_and_message`, now line 259), then again after the change; the existing `True` case at line 241 matches the Plan citation.
- Accepted behavior difference recorded by the Plan: `_require_int()` now accepts a non-bool `int` subclass such as `IntEnum`, which `type(value) is not int` rejected. No test or caller feeds an `int` subclass and the loader input is `orjson` output, so no accepted input changes in practice.
- The Plan's mutation was run through the predicate itself (`is_strict_int()` made to accept a bool), which fails the loader bool cases including the new pin and the state-store pin (11 failed, 248 passed); restored. The call-site substitution variant in this document is equivalent now that the predicate is the only owner of the rule in `scripts/agent/workflow`.

### Companion test files
- `tests/agent/workflow/test_workflow_loader.py`
  - Procedure: in `TestWorkflowLoaderNumericValidation` add one test that `True` as `stages[1].timeout_sec` raises `WorkflowLoadError` with the text `stages[1].timeout_sec must be an integer, got bool: True`.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_loader.py -q` green before and after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_config_field_types.py tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The loader uses the predicate and its bool message is pinned (`REQ-002`, `REQ-005`).

## Out of Scope
- The cleanup of other loader statements (flowrev014).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the message-pinning test first | Completed | 20261218-143347 | 20261218-143347 | Message-pin test written first and green against the unrefactored code (line 259). |
| 2 | Replace the type test and the docstring | Completed | 20261218-143347 | 20261218-143347 | Type test replaced by is_strict_int() at line 97; import at line 18; docstring names the predicate. |
| 3 | Run the loader tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | Loader tests green before and after; accepted int-subclass difference recorded; no docs change. |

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
- **Requirement ID**: `REQ-002`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135104_flowrev004_single-strict-int-validator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203738_flowrev004_single-strict-int-validator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192248
- **Related target files**: `scripts/agent/workflow/workflow_loader.py`, `tests/agent/workflow/test_workflow_loader.py`