## Goal

- Delete the `"scripts/rag/maintenance.py"` entry from the DESIGN-2 `chunks_fts` write allowlist in `tests/rag/test_fts_sync.py`, leaving the two live entries, so the gate no longer sanctions a writer that no longer exists (REQ-001).

## Scope

**Release unit**: both no-code modules removed with their gate entries

## Assumptions

- Verified at HEAD 146f02001: the allowlist literal is at `:346-350` (`scripts/db/schema_sql.py`, `scripts/agent/services/rag_maintenance_service.py`, `scripts/rag/maintenance.py`), the scan bases `scripts/rag`, `scripts/agent`, `scripts/db` are the two `for` lines at `:358-359`, and `assert offenders == []` is at `:364` inside `test_no_unsanctioned_direct_chunks_fts_write`.
- Verified at HEAD 146f02001: the two live writers are `scripts/db/schema_sql.py:59-71` and `scripts/agent/services/rag_maintenance_service.py:71,73,179`, so the literal keeps exactly two entries after the edit.
- No closed Plan edits this file: `piprev005` cites `tests/rag/test_fts_sync.py:345-351` only as the invariant its own change must not trip (`plans/done/20261215-085053_piprev005_unconsumed-repository-api.md:66`), and no other closed Plan holds a row for it, so no gate applies and the recorded line numbers hold until commit 1 lands.
- The entry is deleted because the module it names is deleted in the same commit (seq 01): the allowlist only permits, so leaving it would be invisible to every gate (Plan `## Adversarial Verification`).

## Design decisions

- Edit one line of the literal and nothing else in the file - the scan bases, the offender collection, and the assertion stay byte-identical - so the diff is the proof that the gate's power is unchanged (Plan REQ-001, AC-1).
- Land the edit in commit 1 with the module deletion, the package deletion, the baseline-row deletion, and the guards, because a stale allowlist entry is only reviewable against the deletion that makes it stale (Plan Release unit 1 reason, REQ-003).

## Alternatives considered

- Leave the entry as a harmless allowance: rejected - the gate cannot report an unused permission, and the Issue's central finding is that the entry is decorative (Plan Design decision 1).
- Make the gate assert that every allowlist entry names an existing module: rejected for this Plan - it rewrites the test's logic, which `## Out-of-Scope` reserves, and the guard form this Plan uses is `importlib.import_module` plus `pytest.raises(ModuleNotFoundError)` in `tests/rag/test_removed_rag_names.py` (seq 05).
- Extend `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py` instead: rejected already by `piprev004`, `piprev005`, `piprev006`, and `piprev010` for the same reason recorded at `plans/done/20261215-085053_piprev005_unconsumed-repository-api.md:148` (Plan row evidence).

## Implementation

### Target file
`tests/rag/test_fts_sync.py`

### Procedure

1. Re-locate the allowlist literal by content - the three-entry set inside `test_no_unsanctioned_direct_chunks_fts_write`, the two `for base in (...)` scan lines, and the `assert offenders == []` line (Plan Phase 1).
2. Delete the single line `"scripts/rag/maintenance.py",` from the literal (Plan Phase 2, REQ-001).
3. Commit it with seq 01, seq 03, seq 04, and seq 05 as commit 1 (Plan REQ-003).
4. Run `uv run pytest tests/rag/test_fts_sync.py -q` and confirm `git diff -- tests/rag/test_fts_sync.py` removes exactly one line (Plan Phase 2).

### Method

- One line removed from a three-entry set literal; the test body and the other rag regression cases in the file are untouched.

### Details

- The scan still walks `scripts/rag`, `scripts/agent`, and `scripts/db`, so a future rag-layer `chunks_fts` writer is still reported as an offender even though the allowance is gone (Plan AC-1).
- `scripts/rag/mcp/__init__.py` (seq 03) never appears in the literal, so this file has no edit for that deletion (Plan row evidence).

## Compatibility considerations

- The test's collected count is unchanged, and the file's fts-sync regression cases keep passing unchanged, which is how commit 1 proves the gate is still guarding the live writers (Plan Tests, AC-1).

## Security considerations

- This is the security-adjacent half of commit 1: after it lands, only `scripts/db/schema_sql.py` and `scripts/agent/services/rag_maintenance_service.py` may write `chunks_fts` directly, and the test enforces exactly that set (Plan REQ-001, AC-1).

## Rollback considerations

- Reverting commit 1 restores the entry with the module, so the allowlist and the tree stay consistent in both directions (Plan Release unit 1 reason).

## Validation plan

- `git diff -- tests/rag/test_fts_sync.py` shows exactly one removed line and no other hunk, and `rg -n "scripts/rag/maintenance.py" tests/rag/test_fts_sync.py` returns no match (AC-1).
- `uv run pytest tests/rag/test_fts_sync.py -q` is green, with the collected count equal to the value captured in Plan Phase 1 (Plan Phase 1 baselines).
- `git diff -- tests/rag/test_fts_sync.py` for the commit contains no change to the two `for base in ...` lines or to `assert offenders == []` (Plan row evidence `:358-359,364`).

## Completion criteria

- The allowlist literal holds only `scripts/db/schema_sql.py` and `scripts/agent/services/rag_maintenance_service.py`, the DESIGN-2 test is green, the diff is one line, and the edit landed in the commit that deleted the module (REQ-001; AC-1).

## Out of Scope

- the scan logic and the assertion in `tests/rag/test_fts_sync.py`; the fts-sync regression cases in the same file; adding an existence check for every allowlist entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the allowlist literal, the scan bases, and the assertion by content (Plan Phase 1) | Completed | 2026-12-16 | 2026-12-16 | REQ-001 evidence executed in piprev013 commits 7ffc363ea |
| 2 | Delete the `"scripts/rag/maintenance.py"` entry, leaving two entries | Completed | 2026-12-16 | 2026-12-16 | REQ-001, AC-1 executed in piprev013 commits 7ffc363ea |
| 3 | Run the DESIGN-2 test and confirm the one-line diff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-1 executed in piprev013 commits 7ffc363ea |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/test_fts_sync.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: the allowlist literal sits unchanged at `:346-350` with the three entries the plan cites, the scan bases at `:358-359` and `assert offenders == []` at `:364`.
- Executed in Commit 1 (7ffc363ea): the `"scripts/rag/maintenance.py"` entry deleted, the two live entries (scripts/db/schema_sql.py, scripts/agent/services/rag_maintenance_service.py) and the assertion untouched; the diff for this file is one deletion.
- Gate: `test_no_unsanctioned_direct_chunks_fts_write` passes with the two-entry allowlist (17 passed across the two files in the commit-1 run).
