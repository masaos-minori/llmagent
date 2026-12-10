## Goal
Keep `tools/check_docstrings_baseline.txt` consistent with the rewritten shell docstrings, so no stale entry remains after the pass (REQ-008).

## Scope
**Release unit**: docstring baseline

The baseline moves only for the entries whose docstring conformity changed, in the same phase as the rewrite (plan rows 1 and 2), so the rewrite and the baseline cannot be validated alone.

## Assumptions
- Entries verified at the recorded revision (`f2606be795e4`): line 193 records `mcp_servers/shell/shell_server.py` (`missing separator`), line 194 records `mcp_servers/shell/shell_service.py` (`empty description`). Both remain today, and the checker reports no stale entry at the recorded revision.
- `tools/check_docstrings.py` scans `scripts/` only (`tools/check_docstrings.py`), so no shell test module appears in the baseline. The test rows in this plan are checked by `tools/check_test_taxonomy.py`, not by the docstring checker, so no test-file entry can become stale here.
- The sanctioned update path is `uv run python tools/check_docstrings.py --update-baseline`; a hand edit of the baseline is not the sanctioned path (REQ-008), and the pre-commit hook runs the checker for both `scripts/` and this file.
- The standard format the checker enforces is `scripts/<relative-path>`, the em-dash separator, and a description of at least 4 characters (`tools/check_docstrings.py:4`), so a conforming rewrite removes its entry and a non-conforming rewrite keeps it.
- Gate results at the recorded revision: `uv run python tools/check_docstrings.py` reports no new violations with 260 grandfathered entries and no stale entry.
- Executed at execution HEAD through the sanctioned update path: the baseline is 258 entries. The two entries this row recorded, `mcp_servers/shell/shell_server.py` and `mcp_servers/shell/shell_service.py`, were removed, because both headers became conforming with rows 1 and 2; the entry `mcp_servers/shell/subprocess_runner.py` stays, because row 3's conservative reading leaves its header unchanged. `tests/tools/test_check_docstrings.py` passes.

## Design decisions
- The baseline changes only as a consequence of the rewrite, never in anticipation of it. An entry is removed when the docstring conforms; it is not removed to make a rewrite easier.
- The shell test docstrings are out of the checker's scope, so the plan's wording goals for test modules are enforced by the taxonomy gate and by review, not by this file.

## Alternatives considered
- Hand-edit the two lines: rejected, because REQ-008 names the update path as the tool's, and a hand edit can leave the entry kind inconsistent with the violation the checker would find.
- Keep both entries even after a conforming rewrite: rejected, because a stale entry fails the checker for every shell module (plan Risk), and AC-6 requires no stale entry.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`
### Procedure
1. Run the rewrite for plan rows 1 and 2 first, then run `uv run python tools/check_docstrings.py`.
2. If a rewritten docstring becomes conforming, update the baseline through `uv run python tools/check_docstrings.py --update-baseline`; the entry for that file is removed and no other entry changes.
3. If a rewritten docstring does not conform, its entry stays; the rewrite must then be brought to the standard format rather than the entry removed.
4. Confirm the checker reports no stale entry and no new violation, and that `tests/tools/test_check_docstrings.py` still passes.
### Method
Baseline sync through the tool's update path; no hand edit, no new entry.
### Details
- The two entries are the only baseline entries this plan can affect, because the other shell paths are test modules the checker does not scan.
- The entry kind recorded for a file must match the violation the checker finds, so the update runs after the rewrite, not before it.
### Companion test files
N/A: this row is not a test row; `tests/tools/test_check_docstrings.py` reads the baseline and is not a companion of this row, because this plan changes no assertion there.

## Compatibility considerations
- `tests/tools/test_check_docstrings.py` reads the baseline file and must keep passing with the reduced entry set.
- The pre-commit hook and the CI lint job run the checker, so the baseline change must be committed with the rewrite it belongs to.
- The baseline is not rsynced by `deploy.sh`, so no deployed copy needs updating.

## Security considerations
N/A: no security behavior; the file is a grandfathered-violation record.

## Rollback considerations
- Restore the removed entry only by re-running the update path, and revert the rewrite in the same commit, so the baseline and the docstrings stay consistent.

## Validation plan
- `uv run python tools/check_docstrings.py` — no stale entry and no new violation.
- `uv run pytest tests/tools/test_check_docstrings.py -q`.
- Full `rules/toolchain.md` sequence over the touched scope.

## Completion criteria
- The baseline reflects the docstrings as they are after the rewrite: no stale entry, no entry removed for a file that still violates the format, and the checker passes (REQ-008, AC-6, AC-7).

## Out of Scope
- The docstring content itself, which plan rows 1 and 2 write.
- The test-module wording, which the taxonomy gate enforces and which the docstring checker does not scan.
- `docs/*.md`: this plan has no documentation target row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261210-140000 | Runs after the rewrite for plan rows 1 and 2, through the tool's update path. Executed through the tool's update path: 258 entries, the two shell entries removed, the entry for `mcp_servers/shell/subprocess_runner.py` unchanged. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261210-140000 | No test change; `tests/tools/test_check_docstrings.py` must keep passing. No test change; `tests/tools/test_check_docstrings.py` passes. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261210-140000 | Baseline at the recorded revision: no stale entry, 260 grandfathered entries. End-of-unit gates clean: `check_docstrings.py` reports no new violation with 258 entries and no stale entry, `check_test_taxonomy.py` no findings, ruff and mypy clean for `tools/`; `tests/tools/test_check_docstrings.py` 7 passed. `diff-cover --fail-under=90` against master exits 0; the change is comment-only, so the diff has no measurable lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261210-140000 | No `docs/*.md` row in this plan. No `docs/*.md` row. |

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
- **Requirement ID**: REQ-008
- **Source issue**: `issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-122723_shellmcp006_shell-test-docs-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-203741
- **Related target files**: `tools/check_docstrings_baseline.txt`
