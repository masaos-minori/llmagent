## Goal
- Add the single predicate `is_strict_int()` next to `strict_int()` and make `strict_int()` use it (`REQ-001`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new function, `strict_int()`'s test expression and the `typing` import of the guard type. The `ConfigFieldTypeError` behavior and message stay.

## Assumptions
- Execution preconditions: the flowrev002 procedures are executed first (the lease-duration validator lives in `attempt_ops.py`) and the flowrev014 procedure is executed first (the loader cleanup); locate the validators by symbol and stop and report if the lease validator is still in `idempotency_ops.py`. Execution order across this Plan's procedures: 01 with its companion tests first (the message-pinning tests are written and run green against the current code before any change), then 02 with its companion, then 03 with its companion; one commit.
- Step 3a re-run at HEAD: `_require_int` still tests `type(value) is not int`, the lease validator still uses the `isinstance` pair (still in `idempotency_ops.py` until flowrev002 lands), `strict_int` is unchanged, and the existing bool tests match only a field name or accept either exception type, as the Plan recorded. Overlap judgments (Step 2): flowrev003 edits `finish_attempt()` in the attempt module (other function), flowrev014 edits other statements of the loader, flowrev002 edits imports of the state-store test; compatible, sequenced by the structured dependencies.


## Design decisions
- `is_strict_int(value: object) -> TypeGuard[int]` (new) returns True only for an `int` that is not a `bool`; the module is the repository's leaf-layer owner of strict config types, and `agent -> shared` is already established.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/shared/config_field_types.py`

### Procedure
1. Write the companion predicate tests first. 2. Add the predicate. 3. Rewrite `strict_int()` to call it. 4. Run the file.

### Method
- Add `TypeGuard` (new) to the `typing` import and `is_strict_int` (new) immediately before `strict_int()`; `strict_int()` raises the same error when `not is_strict_int(value)`.

### Details
- A function added to `scripts/shared` imports nothing from the other layers.
- Executed at HEAD after the flowrev002 move (the lease validator lives in `attempt_ops.py`) and after flowrev014, as the Assumptions require. `TypeGuard` is added to the `typing` import and `is_strict_int()` is at line 103, immediately before `strict_int()`, which now tests `not is_strict_int(value)`.
- `strict_int()` keeps `ConfigFieldTypeError` and the same message, so the existing `TestStrictInt` cases pass unmodified.
- Companion tests written first were red at collection (`is_strict_int` did not exist yet), then green after the predicate was added; `TestIsStrictInt` is at line 120.
- Mutation check: `is_strict_int()` made to accept a bool fails the new pins and the existing `True` cases across the three test files (11 failed, 248 passed); restored.
- No `shared` reference domain exists, so no manifest entry or generated row was added for the predicate, as the Plan predicted (`rg strict_int registry` returns nothing).

### Companion test files
- `tests/shared/test_config_field_types.py`
  - Procedure: import the predicate and add `TestIsStrictInt` (new): True for `0`, `1`, `-1`; False for `True`, `False`, `1.5`, `"1"`, `None`, `[1]`.
  - Validation: `uv run pytest tests/shared/test_config_field_types.py -q` green.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_config_field_types.py tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- One function owns the bool exclusion and `strict_int()` behaves as before (`REQ-001`, `REQ-005`).

## Out of Scope
- Other bool-excluding checks in `mcp_health_contract.py` and `config_validators.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the predicate tests first | Completed | 20261218-143347 | 20261218-143347 | TestIsStrictInt written first (line 120), red at collection before the predicate existed. |
| 2 | Add the predicate and rewrite `strict_int()` | Completed | 20261218-143347 | 20261218-143347 | is_strict_int() added as TypeGuard[int] at line 103 before strict_int(); strict_int() now tests not is_strict_int(value), same message. |
| 3 | Run the shared tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | 259 tests green across the three files; mutation check fails 11 bool cases; no shared reference domain so no manifest entry. |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135104_flowrev004_single-strict-int-validator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203738_flowrev004_single-strict-int-validator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192248
- **Related target files**: `scripts/shared/config_field_types.py`, `tests/shared/test_config_field_types.py`