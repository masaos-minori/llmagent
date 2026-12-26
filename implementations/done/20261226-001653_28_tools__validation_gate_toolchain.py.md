## Goal
- Replace the two named rag file paths of the mypy gate definition in `tools/_validation_gate_toolchain.py` with `tests/rag` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: all earlier backlog slices freeze before this Plan in the batch and their gate edits land first; later slices re-measure their own counts when they run.

## Design decisions
- Collapse-only edit: the two named rag file entries become the directory entry; the gate name and command shape stay.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
- Replace the two named rag file paths in the `mypy` gate definition with `tests/rag`.
### Method
- Single-entry edit; sibling documents cover `pyproject.toml`, `.github/workflows/ci.yml`, and `tox.ini`.
### Details
- The `mypy` gate definition holds the explicit-path command at cycle time (measured 2026-12-26).

## Compatibility considerations
The `gates-hook-parity` drift check compares this definition with the CI and tox commands and the `pyproject.toml` files list.

## Security considerations
N/A: gate-scope configuration change; no credential handling or production behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py drift` and `uv run python tools/run_validation_gates.py` pass.
- `uv run pytest tests/tools/test_run_validation_gates.py -q` stays green.

## Completion criteria
- The gate definition names `tests/rag` (no named rag file paths left) and all gate runs pass.

## Out of Scope
- Gate logic changes; other gate definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-120953 | 20261226-120953 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-120953 | 20261226-120953 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1129.51s (0:18:49) (no new tests in this batch); tests/rag pytest 1235 passed, equal to the HEAD baseline 1235 passed (type-only edits); tests/rag mypy 309 -> 0 errors across the 24 error-reporting test files; primary mypy Success (1202 files, tests/rag now a single gate entry); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-120953 | 20261226-120953 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1129.51s (0:18:49) (no new tests in this batch); tests/rag pytest 1235 passed, equal to the HEAD baseline 1235 passed (type-only edits); tests/rag mypy 309 -> 0 errors across the 24 error-reporting test files; primary mypy Success (1202 files, tests/rag now a single gate entry); drift, skill-size, suppression and docs gates Pass; gate-entry proof: the tests/rag/ingestion/test_chunk_splitter.py and tests/rag/test_rag_stages.py entries are replaced by the single tests/rag entry, and an injected int return mismatch in tests/rag/test_fts_fallback.py is reported by the bare CI mypy command (Found 1 error, 1202 source files); removed, Success |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-003` (source Plan)
- **Source issue**: issues/20261225-203646_tmrag001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-222029_tmrag001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001653
- **Related target files**: `tools/_validation_gate_toolchain.py`
