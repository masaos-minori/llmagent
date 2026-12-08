## Goal

Extend the removed-name scan to `docs/` so retired memory identifiers cannot reappear in a live documentation line (`REQ-006`, ADR-008 INV-22).

## Scope
**Release unit**: N/A: not part of a release unit

This test module only. The tool `tools/_docs_consistency_lib.py` is read-only here.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Owner approval 2026-12-08: the Plan's premise (the `removedfiles` check enforces retired identifiers in `docs/`) was false; `check_removed_file_references` only flags removed doc file names, so decision A8's docs-side enforcement does not exist and the scan is extended instead.
- A read-only run on 2026-12-08 found 4 retired-name lines in `docs/`, all accepted by `is_historical_line`, so the extended scan passes on the current tree.
- The docstring text recording decision A8 is updated to state the new rule; the ADR is not edited by this procedure.

## Design decisions

- Add `docs` handling separate from `SCAN_ROOTS`: `find_retired_name_hits_in_docs(repo_root)` (new) walks `docs/**/*.md` and reports lines that contain a retired name and are not `is_historical_line`.
- Import `is_historical_line` from `tools._docs_consistency_lib` (the same exemption the docs checkers use), so the two enforcement paths agree.

## Alternatives considered

Adding `docs` to `SCAN_ROOTS` unchanged was rejected: docs legitimately name retired identifiers as historical record, so a bare scan would fail.

## Implementation
### Target file
`tests/tools/test_removed_memory_surface_scan.py`

### Procedure
- Add `find_retired_name_hits_in_docs` (new) and the test `test_retired_names_are_absent_from_live_docs_lines` (new) marked `repo_scan` like the existing one.
- Add fixture cases with `tmp_path`: a live docs line with a retired name is reported; a line with a historical marker is not.
- Update the module docstring paragraph that says `docs/` is outside the scan by decision A8 to describe the new docs rule and why the old premise was wrong.

### Method
- Reuse `RETIRED_NAMES` and `_read`; keep the existing scan unchanged.

### Details
- `tests/tools/test_removed_memory_surface_scan.py` currently imports nothing from `tools`; confirm `tests/conftest.py` puts `tools/` on `sys.path` (it does for `scripts/` and `tools/`) before importing.

## Compatibility considerations

Test-only. The documentation-gate Plan may narrow `is_historical_line`; this test then follows that helper automatically.

## Security considerations

N/A: reads repository text.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/tools/test_removed_memory_surface_scan.py`.

## Completion criteria

- The docs scan passes on the current tree and fails on a live line carrying a retired name.

## Out of Scope

- Changing `is_historical_line` or the docs checkers.
- ADR edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-006` (INV-22 docs-side coverage)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `tests/tools/test_removed_memory_surface_scan.py`
