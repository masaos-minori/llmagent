## Goal
Print the exact `mark` command for ambiguous new symbols (`REQ-004`).

## Scope
**Release unit**: marker-hint

## Assumptions
- `_classify_document` prints `name -> kind; suggested: action` per missing symbol and returns the classes (lines 216-223); `AMBIGUOUS` names are not applied by `--apply`.
- Sequencing: the toolwf001 procedures 05 and 06 edit `tests/tools/test_finalize_procedures.py` and `tools/finalize_procedures.py` (a different function); implement them first (the Plan's `Depends on`). The dependency tool reports no gate because that Plan is archived; the order is the executor's to keep.

## Design decisions
- After the per-name loop, collect the names whose class is ambiguous and print one command line for the document.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/finalize_procedures.py`

### Procedure
1. Add `root: Path` to `_classify_document` (caller: `run`). After the loop, collect `ambiguous = [n for n, k in classes.items() if k == AMBIGUOUS]`.
2. When non-empty, print `uv run python tools/mark_procedure_new_symbols.py mark <doc path> --symbols <comma-separated names>`; the document path is `doc.relative_to(root).as_posix()` (the form `_checks_for` passes to the checkers; `_classify_document` prints only `doc.name` today and has no `root`, so add a `root: Path` parameter and update its one caller in `run`).
3. Leave classification and `--apply` unchanged.

### Method
- Print through the same `print` calls so captured output order stays predictable.

### Details
- No new symbols; existing: `_classify_document`, `AMBIGUOUS`, `classify_symbol`. Size 10682 bytes before (plus toolwf001's addition); measure after.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_finalize_procedures.py -q`; mutation check: remove the print and confirm the seq 03 test fails; ruff, mypy, bandit on the file; size gate.

## Completion criteria
- The command line is printed for ambiguous names only; existing tests pass (`REQ-004`).

## Out of Scope
- Changing the classifier or applying markers automatically for ambiguous names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Print the `mark` command after the classification loop | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
| 2 | Run the tests and the mutation check | Completed | 20261211-125521 | 20261211-125521 |  |
| 3 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-125521 | 20261211-125521 |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261211-104224_procspec001_spec-driven-procedures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105649_procspec001_spec-driven-procedures.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111509
- **Related target files**: `tools/finalize_procedures.py`
