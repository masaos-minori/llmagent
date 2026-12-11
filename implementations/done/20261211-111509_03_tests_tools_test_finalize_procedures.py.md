## Goal
Pin the printed `mark` command for ambiguous symbols (`REQ-004`).

## Scope
**Release unit**: marker-hint

## Assumptions
- The module builds Plans and procedures in `tmp_path` and calls `run`; the new fixture uses a procedure whose missing symbol is classified ambiguous.
- Sequencing: the toolwf001 procedures 05 and 06 edit `tests/tools/test_finalize_procedures.py` and `tools/finalize_procedures.py` (a different function); implement them first (the Plan's `Depends on`). The dependency tool reports no gate because that Plan is archived; the order is the executor's to keep.
- Fails before seq 04, passes after.

## Design decisions
- Capture stdout with `capsys` and assert the exact command line, with the document path relative to `--root` (e.g. `implementations/01_doc.md`); use the existing `repo` fixture, `Recorder`, and `_stale_failure`, and a procedure body like `- the helper `mystery_name` appears` (classified ambiguous).

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_finalize_procedures.py`

### Procedure
1. Add the test after the existing classification tests.
2. Run it against the unchanged tool and confirm it fails.

### Method
- The output contains `uv run python tools/mark_procedure_new_symbols.py mark <doc> --symbols <names>` with the ambiguous names comma-separated; a document with no ambiguous name prints no such line; the `--apply` result for created names is unchanged.

### Details
- New test names: `test_ambiguous_symbols_print_the_mark_command` (new), `test_no_mark_command_without_ambiguous_symbols` (new).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_finalize_procedures.py -q`; fails before seq 04; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Two new tests exist; the first fails on the unchanged tool and passes after seq 04 (`REQ-004`).

## Out of Scope
- Changing existing tests or the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two tests | Completed | 20261211-125521 | 20261211-125521 | Implemented and validated in batch; full suite 19137 passed, 1 unrelated failure (tests/audit_store test_maintenance_cli, outside scope) |
| 2 | Run against the unchanged tool and confirm the first fails | Completed | 20261211-125521 | 20261211-125521 |  |
| 3 | Run ruff format and ruff check | Completed | 20261211-125521 | 20261211-125521 |  |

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
- **Related target files**: `tests/tools/test_finalize_procedures.py`
