## Goal

- Satisfy REQ-001 and REQ-002: delete the two unreachable test targets from this
  module — test_symlink_in_db_path_is_detected (measured span `(19, 33)`) and the
  TestBackupDirectoryExistence class (measured span `(70, 101)`) — so the module
  collects only defs that assert behavior production can have (8 collected after the
  deletions, per `AC-4`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- The deletion spans are measured line ranges, not name searches, and each includes the
  blank separator line after the removed def(s); a plan-time copy of this module with
  both spans deleted ran `8 passed` and passed `uv run ruff check` and
  `uv run ruff format --check`.
- The defs assert a shape production cannot have:
  `rg -n "makedirs|mkdir" scripts/agent/wal_checkpoint_manager.py` reports no match.
- The production branches the deleted defs name remain pinned by
  `tests/agent/test_repl.py::TestWalBackupPathSecurity` (7 defs) and
  `tests/agent/test_wal_checkpoint_manager.py` (21 defs); Phase 1 re-runs those pins at
  the implementation HEAD before anything is deleted (`AC-4`).

## Design decisions

- Delete rather than rewrite (the Plan's deletion-vs-rewrite decision): rewriting
  against `WalCheckpointManager.backup_sync()` would duplicate the existing pins in
  `test_repl.py` and `test_wal_checkpoint_manager.py` and would keep four defs alive
  asserting a shape production cannot produce.
- Spans are applied bottom-up (70-101 first, then 19-33) so line numbers stay valid
  while the earlier span is still open.
- No marker, fixture, or retained def is touched: `tools/test_taxonomy_baseline.txt:164`
  records this module's path for cliplc012 markers, and the deletions add no marker, so
  `tools/check_test_taxonomy.py` is unaffected.

## Alternatives considered

- Rewrite each def against `WalCheckpointManager.backup_sync()` — rejected: duplicates
  the existing counterpart pins.
- Keep TestBackupDirectoryExistence with explanatory docstrings — rejected: the
  Plan's probe evidence and the no-match scan show the directory-creation behavior the
  class names does not exist in production.

## Implementation

### Target file
`tests/agent/test_wal_backup_security.py` (Modify)

### Procedure

1. Delete lines 70-101 (the TestBackupDirectoryExistence class: test_backup_directory_exists,
   test_backup_directory_creation_attempt, test_non_writable_directory_fails_gracefully
   plus the trailing blank separator).
2. Delete lines 19-33 (test_symlink_in_db_path_is_detected plus its trailing blank
   separator).
3. Run the module and confirm the collected count (see Validation plan).

### Method

Line-range deletion applied bottom-up; no other edit, no rewrite of any retained def.

### Details

After both deletions the module collects 8 defs (was 12): `test_real_path_used_for_backup`,
the three `TestPathNormalization` defs, and the four `TestBackupNameShape` async defs.
The `TestSymlinkTargetValidation` class survives with its remaining def.

## Compatibility considerations

- The def names appear in no other file: the Plan's consumer scan reports the
  definitions only, so no import, baseline, or allowlist entry goes stale.
- `tools/test_taxonomy_baseline.txt:164` records a module path, not a count, and the
  deletions add no marker: the taxonomy gate is unaffected.

## Security considerations

N/A: the deletions remove test-only defs; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/agent/test_wal_backup_security.py` restores the module. The
deletions land alone in their own commit (`AC-13`), so attribution stays clean and the
revert is a single-file restore.

## Validation plan

- `uv run pytest tests/agent/test_wal_backup_security.py -q` → 8 collected, 8 passed
  (baseline: 12 collected/`12 passed` at the plan-time HEAD; the plan-time copy with
  both spans deleted ran `8 passed`).
- Counterpart pins re-run in Phase 1 and after the deletion:
  `uv run pytest tests/agent/test_repl.py::TestWalBackupPathSecurity tests/agent/test_wal_checkpoint_manager.py -q`
  → every pin passes before and after.
- `uv run ruff check tests/agent/test_wal_backup_security.py` and
  `uv run ruff format --check tests/agent/test_wal_backup_security.py` → clean.

## Completion criteria

- `AC-1`/`AC-2`: the two deleted targets are absent from `--collect-only` output.
- `AC-4`: the module collects exactly 8 and all 8 pass.
- ruff check and format clean on the module.

## Out of Scope

- No retained def is strengthened in this row (the strengthening batch is a separate
  commit, `AC-13`).
- No marker is added or removed; no baseline file is edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-145140 | 20261225-145206 | Files: tests/agent/test_wal_backup_security.py Spans (70,101) and (19,33) deleted bottom-up; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-145206 | 20261225-145206 | Module: 8 collected/8 passed; deleted defs absent from collect; pins 10 passed after deletion |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/agent/test_wal_backup_security.py`
