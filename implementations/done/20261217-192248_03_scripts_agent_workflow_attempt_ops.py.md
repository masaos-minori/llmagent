## Goal
- Use the shared predicate in the lease-duration validator that the flowrev002 procedures moved into this module, keeping its `TypeError` and `ValueError` messages (`REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the type test and the docstring of the lease-duration validator and one import. The positive-value rule and every other function stay.

## Assumptions
- Execution preconditions: the flowrev002 procedures are executed first (the lease-duration validator lives in `attempt_ops.py`) and the flowrev014 procedure is executed first (the loader cleanup); locate the validators by symbol and stop and report if the lease validator is still in `idempotency_ops.py`. Execution order across this Plan's procedures: 01 with its companion tests first (the message-pinning tests are written and run green against the current code before any change), then 02 with its companion, then 03 with its companion; one commit.
- Step 3a re-run at HEAD: `_require_int` still tests `type(value) is not int`, the lease validator still uses the `isinstance` pair (still in `idempotency_ops.py` until flowrev002 lands), `strict_int` is unchanged, and the existing bool tests match only a field name or accept either exception type, as the Plan recorded. Overlap judgments (Step 2): flowrev003 edits `finish_attempt()` in the attempt module (other function), flowrev014 edits other statements of the loader, flowrev002 edits imports of the state-store test; compatible, sequenced by the structured dependencies.
- The validator is located by its name after the move; this document does not cite it as a symbol of the file because it does not exist there until the flowrev002 procedures are executed.


## Design decisions
- Keep `TypeError("lease_duration_sec must be an int, got <type>")` and `ValueError("lease_duration_sec must be positive, got <value>")` byte-identical; the type check still runs before any database mutation.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/attempt_ops.py`

### Procedure
1. Write the companion test first. 2. Import the predicate. 3. Replace the isinstance pair. 4. Shorten the docstring.

### Method
- Import `is_strict_int` from `shared.config_field_types`; the test becomes `not is_strict_int(lease_duration_sec)`; the docstring drops the bool-subclass prose and points to the predicate.

### Details
- `rg "subclass of int|isinstance\(.*bool" scripts/agent/workflow` returns nothing afterwards.
- Executed at HEAD after the flowrev002 move and after flowrev014, located by symbol: the import of `is_strict_int` is at line 11, the type test is `not is_strict_int(lease_duration_sec)` at line 70, and the docstring names the predicate instead of the bool-subclass prose.
- `TypeError` and `ValueError` are byte-identical and the type check still runs before any DB mutation; the `<= 0` branch is untouched.
- The companion test was written first and passed against the unrefactored code (`test_bool_lease_duration_keeps_its_type_and_message`, now line 224), then again after the change; the existing `True` case is at line 213 (the Plan cited 211 at the evidence revision).
- The AC-4 rg check returns nothing at execution, and `lint-imports` still reports 10 kept contracts: `agent.workflow -> shared.config_field_types` is an existing layer edge.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: add one test that `True` as `lease_duration_sec` raises `TypeError` with the text `lease_duration_sec must be an int, got bool` and writes no `attempts` row.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q` green before and after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/shared/test_config_field_types.py tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The lease validator uses the predicate and its bool type and message are pinned (`REQ-003`, `REQ-005`).

## Out of Scope
- The lease formula and margin.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the type-pinning test first | Completed | 20261218-143347 | 20261218-143347 | Type-pin test written first and green against the unrefactored code (line 224). |
| 2 | Replace the type test and the docstring | Completed | 20261218-143347 | 20261218-143347 | Type test replaced by is_strict_int() at line 70; import at line 11; docstring names the predicate. |
| 3 | Run the state-store tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | State-store tests green; AC-4 rg returns nothing; lint-imports reports 10 contracts kept. |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135104_flowrev004_single-strict-int-validator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203738_flowrev004_single-strict-int-validator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192248
- **Related target files**: `scripts/agent/workflow/attempt_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`