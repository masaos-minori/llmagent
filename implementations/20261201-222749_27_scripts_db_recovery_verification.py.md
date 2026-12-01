# Verify Backups at the Three Points for the Canonical Session Shape

## Goal

Validate a backup after creation, before activation, and after restore against the canonical session shape, and
summarize canonical inconsistencies in the same count-only form the report uses today (`REQ-012`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/db/recovery_verification.py` changes: the session logic check and the inconsistency summary.
- The backup coverage is the `scripts/db/recovery.py` row; the consistency checks that feed the report are the
  `scripts/db/session_consistency.py` row.

## Assumptions

- The session summary reads `report.orphaned_memory_link_count`, which is the legacy relation signal pinned by the
  fence inventory through `scripts/db/session_consistency.py`; this row adds the canonical relation signal and does not
  rename the legacy field.
- `recovery_verification.py` is not a legacy-token owner in the fence inventory, so the canonical summary must not
  name `memory_links`, `memory_jsonl_dir`, `JsonlMemoryStore`, or `import_from_jsonl`.
- The drill test row is standalone, so this document carries no companion.

## Design decisions

- The three points stay the same entry points: after creation through the usability check, before activation through
  the candidate verification, and after restore through the logical verification on the restored database.
- The summary stays count-and-identifier only, which is what keeps the report free of persisted content.
- The domain-identity requirement for `rag` and `session` stays the mandatory set; no new logical target is added.

## Alternatives considered

- Verify canonical shape only after restore: rejected, `AC-06` names the three points, and a backup that does not
  contain the canonical tables must be refused before it replaces the target.

## Implementation
### Target file
`scripts/db/recovery_verification.py`

### Procedure

- Extend `_session_inconsistency_detail` to include the canonical relation, FTS, and Vector counts
  (`_canonical_inconsistency_entries` (new)).
- Keep `_verify_session_logic`, `_verify_rag_logic`, `_run_logical_verification`, and
  `_MANDATORY_LOGICAL_TARGETS` unchanged.

### Method

- One added entry group in the existing summary; the logical target mapping and the report shape stay, so the drill
  output format does not move.

### Details

- Entries are included only when a count is above zero, matching the current behavior, so a consistent canonical
  database produces no extra output.
- The canonical counts come from the fields the consistency row adds to `SessionConsistencyReport` in
  `scripts/agent/memory/models.py`, so no parsing is duplicated here.

### Companion test files
N/A: no companion for this row; the drill test row (seq 32, tests/db/test_recovery_drill.py) has
its own document.
## Compatibility considerations

- `scripts/db/__init__.py` re-exports the verification entry points, so the report field additions must not change the
  import path.

## Security considerations

- N/A: no trust-boundary change; the summary reports counts and identifiers only.

## Rollback considerations

- N/A: revert the commit; the added entries are not referenced until the consistency row lands.

## Validation plan

- `uv run pytest tests/db/test_recovery_drill.py`
- `uv run pytest tests/integration/test_session_recovery.py`
- Expected: backups are validated at creation, activation, and restore for the canonical shape, and canonical
  inconsistencies appear in the summary.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Backups for the canonical session shape are verified after creation, before activation, and after restore, and the
  canonical inconsistencies are summarized in count-only form.

## Out of Scope

- Backup coverage (`recovery.py`), the consistency checks (`session_consistency.py`), and the canonical table names
  (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_canonical_inconsistency_entries` (new) to the session summary | Pending | — | — | Counts come from the consistency row |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-012` (backup validation after creation, before activation, and after restore)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/db/recovery_verification.py`
