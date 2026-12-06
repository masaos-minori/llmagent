## Goal

Remove the undefined symbol reference from the persistence document and state the memory layer as it is at HEAD.

## Scope
**Release unit**: documentation symbol references

Plan step 6 (Phase 6) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 10): Modify — remove the `prune_old_memories()` reference and the present-tense memory-layer
description.

## Assumptions

- `prune_old_memories()` is not defined anywhere under `scripts/`, so the reference cannot be kept with a
  historical marker: the compat-shims check resolves backticked symbol names against `scripts/`.
- `scripts/agent/memory/store.py` is the surviving `MemoryStore`; its behavior is the read path, not the retired
  persist-and-dedup layer.

## Design decisions

- The sentence that assigns `prune_old_memories()` to neither service is replaced by the implemented retention path
  (`scripts/db/episodic_retention.py`), which is what the document should describe.

## Alternatives considered

- Keeping the reference inside a historical sentence: rejected, because `check_compat_shims.py --check-doc-symbols`
  flags the backticked symbol regardless of the wording, and the Plan does not add an allowance entry.

## Implementation
### Target file
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`

### Procedure

Remove the `prune_old_memories()` reference at `:60` and reword `:64` so `MemoryStore` is described by the contract
it has at HEAD.

### Method

Name only symbols that resolve under `scripts/`; state the retention behavior as implemented by the DB layer rather
than by the memory service.

### Details

Lines to correct: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:60`
("`prune_old_memories()` belongs to neither service; it is retired with the `/memory` commands and
removal-pending (SHARED-003)") and `:64` ("The memory layer (`MemoryStore` in `agent/memory/store.py`) uses
`SQLiteHelper("session")` and persists Episodic Memory ...").

Step 3a findings recorded before execution:
- Both lines are confirmed at HEAD. `prune_old_memories()` does not resolve, so the bullet is replaced by the
  implemented path: `DbMaintenanceService.run_retention()` (`scripts/agent/services/db_maintenance_service.py:172`)
  delegating to `run_retention()` in `scripts/db/episodic_retention.py` (`:158`), called from
  `scripts/agent/commands/db_session_ops.py:101`.
- `:64` claimed `MemoryStore` persists Episodic Memory. At HEAD the class is read-only, so the write is attributed
  to `save_event()` in `scripts/agent/memory/write_ops.py:73`, and `MemoryStore` is stated as read-only with its two
  read accessors.
- `JsonlMemoryStore` is a class name written without parentheses, so `check_compat_shims.py --check-doc-symbols`
  does not evaluate it; it is still reworded to historical record because `scripts/agent/memory/jsonl_store.py` is
  not present.
- The `/memory` mention in `:60` is dropped: the command is not in `_COMMANDS`, and the command registry (row 13)
  and `agent_09_01:48` keep the historical statement. Row 10's scope is the symbol reference.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain agent` and `tools/check_compat_shims.py --check-doc-symbols`;
cited by 6 files in `docs/`. It is part of the release unit, so
`tests/tools/test_check_compat_shims.py::TestProductionCategoryZero::test_real_repo_manifest_passes` stays red
until every symbol reference in rows 2, 6, 7, 10, 11, 12, 14-18 is removed.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_compat_shims.py --check-doc-symbols`: 0 issues for this file (AC-006).
- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run pytest tests/tools/test_check_compat_shims.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

No backticked symbol in the file refers to an undefined function, the memory-layer description matches
`scripts/agent/memory/store.py`, and the compat-shims tests change from failing to passing (AC-002, AC-003, AC-006).

## Out of Scope

`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, which already carries a `retired` marker and is a
reference row; `tools/check_compat_shims.py` allowlists, which this Plan does not change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the `prune_old_memories()` reference at `:60` and reword `:64` per Procedure/Method/Details | Completed | 20261205-233618 | 20261205-233618 | Plan step 6, frozen row 10; release unit "documentation symbol references" removed the prune_old_memories reference at :60 and replaced the bullet with the implemented retention path, DbMaintenanceService.run_retention() delegating to db/episodic_retention.py run_retention(). :64 states MemoryStore as read-only with get_event and search_events and attributes the write to save_event in agent/memory/write_ops.py. JsonlMemoryStore reworded to historical record |
| 2 | Run the documentation checkers (`check_compat_shims.py --check-doc-symbols`, `check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-233618 | 20261205-233618 | `rules/tool-gates.md` docs and compat rows documentation-only case with the compat checker. check_compat_shims --check-doc-symbols reports no issue for this file and 2 warnings from rows 11 and 12. check_docs_consistency --domain agent still reports 1 error and warnings from rows 11 to 18, so the 0-findings state is confirmed at the end-of-unit run. Gates pass, structure passes, check_docs_quality and check_docs_content_policy pass. tests/tools/test_check_compat_shims.py still fails 2 tests for the remaining rows |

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
- **Requirement ID**: `REQ-002` (retired-name statements are historical phrasing and current-state claims match `scripts/`); `AC-002`, `AC-003`, `AC-006`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
