## Goal
Extend the `mypy` `Gate` command tuple of the local validation gates to the new scope (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Rows 01 to 03 are implemented first.
- `tests/tools/test_run_validation_gates.py:170` asserts only that a gate named `mypy` exists; it does not pin the argument list, so no test change is needed.
- Order: rows 01 to 03 (the fixes) are implemented before rows 04 to 10 (the gate), so CI is never red between them.
- Overlap judgment: no other open Plan targets this file.
- This is a `tools/` file: not deployed.

## Design decisions
- Add the five paths as separate tuple items after `"tools"`, in the order of the CI command.

## Alternatives considered
N/A: the gate must equal CI (Plan Design item 3).

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
In the `Gate(name="mypy", ...)` command tuple (`:55-66`), add `"tests/deploy"`, `"tests/docs"`, `"tests/conftest.py"`, `"tests/rag/ingestion/test_chunk_splitter.py"` and `"tests/rag/test_rag_stages.py"` after `"tools"`.
### Method
Edit in place; `uv run ruff format <file>` keeps the one-item-per-line layout.
### Details
- Before: `... "scripts/", "tests/eventbus", "tools",` then `),`
- After: the same plus the five new items, one per line.

## Compatibility considerations
The local gate runs the same mypy command as CI; with rows 01 to 03 done it passes.

## Security considerations
N/A: a gate definition.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_run_validation_gates.py -q -n logical`: all tests pass.
- `uv run mypy --no-namespace-packages tools/_validation_gate_toolchain.py` and `uv run ruff check`/`ruff format --check` on the file are clean.
- `uv run python tools/run_validation_gates.py --full --only mypy` passes (runs the extended command).

## Completion criteria
- The tuple equals the CI command item for item.
- The validation plan passes.

## Out of Scope
Other gates.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-202821 | 20261225-202821 | Files: tools/_validation_gate_toolchain.py; docs: N/A (no docs/00_index.md task-scope row) |
| 2 | Add or update tests per Validation plan | Completed | 20261225-202823 | 20261225-202823 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-202823 | 20261225-202823 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-164932_testmypy001_test-files-outside-mypy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174506_testmypy001_test-files-outside-mypy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-201311
- **Related target files**: `tools/_validation_gate_toolchain.py`
