# Define the Canonical Memory Enumerations

## Goal

Add the canonical event-type, resolution-state, and relation-type enumerations for the Memory layer while keeping the
legacy values that the fence inventory test pins (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/enums.py` changes: the enumerated members and the enum objects it declares.
- The persisted constraint that references the event-type values is the `scripts/db/schema_sql.py` row; the canonical
  event DTO that carries these values is the `scripts/agent/memory/models.py` row.

## Assumptions

- The canonical event types are the six values `REQ-006` lists: failure, resolution, review_finding,
  investigation_result, work_result, and decision_history. This document declares them as the canonical set; it does
  not rename them.
- Resolution-state and relation-type value spellings are the Agent spec's decision (`UNK-01`), so this document names
  the enum objects only and does not fix their members.
- The fence inventory test pins the DDL string `memory_type IN ('semantic','episodic')`, so `MemoryType`'s two values
  stay declared until the amem008 cutover, and the canonical event types are validated in code rather than by that
  pinned CHECK string.
- The consumers that read `MemoryType` are `scripts/agent/memory/types.py`, `extract.py`, `ingestion.py`,
  `injection.py`, `scoring.py`, `mapper.py`, `exceptions.py`, `jsonl_store.py`, and `__init__.py`; each keeps importing
  the same enum object, so this row does not rename it.
- Whether `ExtractionDecision.REJECT_NO_KEYWORDS` survives the retired keyword classification is decided by the
  `scripts/agent/memory/extract.py` row, not here.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes.

## Design decisions

- New enum objects are added beside `MemoryType` instead of renaming it, so the pinned DDL string and the consumers
  above continue to read the same object, and the rename would require the amem008 cutover.
- The canonical event types are added as the canonical set while `semantic` remains a legacy value, which is what keeps
  the fence inventory assertion passing without a cutover.

## Alternatives considered

- Extend `MemoryType` with the canonical members: rejected, the fence inventory test pins the exact CHECK string with
  the two legacy values, and adding members to the same enum would make the persisted constraint and the enum mean
  different things.

## Implementation
### Target file
`scripts/agent/memory/enums.py`

### Procedure

- Add `EventType` (new), `ResolutionState` (new), and `RelationType` (new) as `StrEnum` objects, and declare under
  EventType the six members named above.
- Keep `MemoryType`, `RetrievalMode`, `ExtractionDecision`, `DedupAction`, `DedupPolicy`, and `DEDUP_THRESHOLDS`
  unchanged.

### Method

- Additions only; the module keeps its current shape, so every consumer listed above imports the same objects and no
  import path moves.

### Details

- Module size stays under the repository gate (`tools/check_module_size.py`), so no split is needed.
- The canonical event types are validated where the DTO is validated, in the `scripts/agent/memory/models.py` row,
  because the pinned DDL CHECK string cannot be extended without breaking the fence test.

### Companion test files
N/A: no companion for this row; the extraction test row (seq 44) has its own document, and the fence inventory test is
not a Plan row.

## Compatibility considerations

- `scripts/agent/memory/__init__.py` re-exports the memory symbols, so the new enum objects must be importable without
  changing existing import paths.
- `tests/tools/test_legacy_memory_surface_inventory.py` asserts the enumerated DDL items and legacy modules; it must
  keep passing with the legacy values present.

## Security considerations

- N/A: enum declarations only, no trust-boundary change.

## Rollback considerations

- N/A: revert the commit; nothing is persisted, since the DDL constraint is a separate row.

## Validation plan

- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- `uv run pytest tests/agent/memory/test_memory_extract.py`
- Expected: the canonical event types are declared, the legacy values remain, and the fence inventory test passes.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The three canonical enumerations exist, `MemoryType` keeps its legacy values, and the fence inventory test still
  passes.

## Out of Scope

- The DDL CHECK values (`scripts/db/schema_sql.py`), the canonical DTO (`scripts/agent/memory/models.py`), the
  resolution-state and relation-type value spellings (`UNK-01`), and the ranking behavior that prefers an unresolved
  failure (`scripts/agent/memory/scoring.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three canonical enum objects with the six event-type members | Pending | — | — | Value spellings follow `UNK-01` |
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
- **Requirement ID**: `REQ-005` (the canonical event model as enums and frozen DTOs)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/enums.py`
