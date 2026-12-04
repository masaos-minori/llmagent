## Goal
- Add the aggregate Memory rows the requirement names (extraction, prune, search mode, retention, consistency) to the existing display model and its table (`REQ-009` aggregate Memory rows / `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/commands/memory_status.py` only.

## Assumptions
- Search mode is already covered by `last_retrieval_mode` (`scripts/agent/commands/memory_status.py:27`) and by the degraded label in `build_status_table()` (`scripts/agent/commands/memory_status.py:42`); the row adds retention and consistency, which are absent (plan Evidence).
- Retention reads `MemoryConfig.memory_retention_days` (`scripts/agent/config_dataclasses.py:232`); consistency reads `MemoryStore.check_consistency()` (`scripts/agent/memory/store.py:195`) through the store accessor, so no direct DB query is added.
- Prune reads the maintenance outcome shape `MemoryMaintenanceResult` (`scripts/agent/memory/models.py:131`).
- Extraction has no session counter at HEAD: `MemoryInjectionService` tracks `stat_embed_skip` only (`scripts/agent/memory/ingestion.py:99`). Needs confirmation, non-blocking: if the extraction row needs a new counter, that file is an additional target file outside this plan's rows and must be reported before implementing, not added here. Until then the row renders the counters that exist.

## Design decisions
- Add defaulted fields to `MemoryStatus` (`scripts/agent/commands/memory_status.py:14`) so the existing `build_memory_status()` construction sites are unchanged: `retention_days` (new), `consistency_mismatches` (new), `extraction_count` (new), `prune_count` (new).
- Every new field is a count or a configured number; no field may hold entry content, an entry ID, or a path (REQ-010).

## Alternatives considered
- Rendering the rows by querying the database from the command module: rejected, the display model reads through the store accessor, and `scripts/agent/memory/count_ops.py` is the existing aggregate path.

## Implementation
### Target file
`scripts/agent/commands/memory_status.py`

### Procedure
1. Add the four fields to `MemoryStatus` with defaults.
2. Populate them in `build_memory_status()` (`scripts/agent/commands/memory_status.py:77`) from the store accessor and the configuration, for both the embedding-disabled and embedding-enabled branches.
3. Add the rows to `build_status_table()` (`scripts/agent/commands/memory_status.py:35`), keeping one row per label and the existing indentation style for sub-rows.

### Method
- Add fields, reads and table rows; do not change the mode or circuit logic.

### Details
- FTS-only degraded mode must stay visible, since `REQ-009` names it and `/memory` no longer provides the operator view.

## Compatibility considerations
- `tests/agent/commands/test_memory_status.py` is this row's validation file per the plan row; `scripts/agent/services/context_view.py` (row 17) renders the aggregate string from this model, so field names must match what that row reads.

## Security considerations
- Counts and configured numbers only (REQ-010); no Episodic content, ID, secret or path reaches the table.

## Rollback considerations
- N/A: revert the commit; the row is four fields, two reads and four table rows.

## Validation plan
- `uv run pytest tests/agent/commands/test_memory_status.py` — the new rows render and no content or ID appears in the output (plan Tests, `REQ-009`, `REQ-010` / `AC-3`, `AC-4`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The display model and the table carry the extraction, prune, search mode, retention and consistency rows as aggregate values.
- No content, ID, path or secret appears in the rendered rows.

## Out of Scope
- Any counter added in `scripts/agent/memory/ingestion.py` (additional target file, must be reported first), the display in `/stats` (row 20), the view that renders the aggregate string (row 17), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four defaulted fields to `MemoryStatus` | Pending | — | — | |
| 2 | Populate them in `build_memory_status()` for both branches | Pending | — | — | Extraction counter does not exist at HEAD (see Assumptions) |
| 3 | Add the table rows in `build_status_table()` | Pending | — | — | |
| 4 | Extend `tests/agent/commands/test_memory_status.py` with the new rows and the no-content assertion | Pending | — | — | |
| 5 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-009` (aggregate Memory rows), `REQ-010` (aggregate-only display) / `AC-3`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/commands/memory_status.py`
