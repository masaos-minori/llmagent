# Canonical Event DTO with Validation and Normalization

## Goal

Add the canonical event DTO and its hit shape to `scripts/agent/memory/models.py`, with enum validation,
normalization, and importance-range validation (`REQ-005`, canonical event model as frozen DTOs; `REQ-007`,
save validates DTOs and enums).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/models.py` changes: the canonical DTO and hit shape are added as new symbols.
- `scripts/agent/memory/types.py` is read only to confirm the boundary and is not modified; the row-mapping
  function is the `scripts/agent/memory/mapper.py` row.

## Assumptions

- Placement decision recorded in this cycle: the canonical DTO is defined in `models.py` as new symbols, so the
  legacy `MemoryEntry`, `MemoryHit`, and `MemoryQuery` in `scripts/agent/memory/types.py` stay unchanged until
  the amem008 cutover, and the canonical read path uses the new DTO through `mapper.py`.
- The current importance-range check and the pinned field set live in `scripts/agent/memory/types.py`
  (`MemoryEntry.__post_init__`), asserted by `tests/agent/memory/test_memory_docs_examples.py`; this row adds an
  equivalent check on the canonical DTO and does not move the legacy check.
- The exact column set is delegated to the Agent spec (`UNK-01`); the DTO carries only the fields `REQ-005` names
  — event type, resolution state, importance, provenance, and content plus summary.
- `models.py` is not a legacy-token owner in the fence inventory, so the canonical DTO must not carry a
  JSONL-shaped field or name `memory_links`.

## Design decisions

- The DTO is frozen, matching the module's existing dataclasses, so the validated value cannot be mutated after
  construction.
- Validation runs in `__post_init__` rather than in a factory function, so both the extraction path and the save
  path see the same contract.
- Normalization is applied inside the DTO: summary is shortened to the module's existing length rule, and content
  keeps no raw tool result, full log, or full code.

## Alternatives considered

- Define the canonical DTO in `scripts/agent/memory/types.py`: rejected for this cycle — that path is not a
  modification target, and editing it would change the legacy shape the fence test pins.
- Keep `MemoryEntry` as the canonical DTO and add only validation: rejected, `MemoryEntry` carries the
  `pinned` and JSONL-shaped fields the canonical model retires.

## Implementation
### Target file
`scripts/agent/memory/models.py`

### Procedure

- Add `EpisodicEvent` (new), the frozen canonical event DTO, and `EpisodicHit` (new), the canonical ranked-result
  shape the retrieval and injection rows read.
- Add `from agent.memory.enums import EventType, ResolutionState, RelationType (new)` for the enum fields.
- Keep `HistoryMessage`, `JsonlRecord`, `ConsistencyReport`, `MemorySnippet`, `MemoryImportResult`, and
  `MemoryMaintenanceResult` unchanged.

### Method

- Follow the `types.py` pattern for coercion: accept a string or an enum and coerce to the enum, so the
  persisted row values and the extracted values resolve to the same contract.
- Import nothing from `scripts/agent/memory/types.py`, so the legacy DTOs are not pulled into the canonical path.

### Details

- Importance is validated in the 0.0-1.0 range, with the same rejection message style the existing
  `MemoryQuery` validation uses.
- Provenance fields are session id, turn id, and tool-call id, matching the columns `REQ-006` requires.
- `models.py` has no row-mapping code: the row-to-DTO conversion stays in `mapper.py`, which is a separate row.

### Companion test files
- `tests/agent/memory/test_memory_docs_examples.py`
  - Procedure: assert the canonical DTO field set and the importance-range rejection on `EpisodicEvent` (new),
    keeping the existing `MemoryEntry` field-set assertions that pin the legacy shape.
  - Validation: `uv run pytest tests/agent/memory/test_memory_docs_examples.py`, which asserts both the legacy
    field set and the canonical field set, and that an out-of-range importance is rejected.

## Compatibility considerations

- The docs-examples test is the record that pins the field set, so any field added here must appear in the
  companion assertion in the same commit.
- `tools/generate_reference_table.py --check` covers `scripts/agent/memory/` as a generated-reference domain; the
  generated block is refreshed by the amem009 pass, so this row adds no reference-table row.

## Security considerations

- The DTO is the point where an importance value outside the approved range is refused, and where the length
  rule that keeps full logs and full code out of persisted content is enforced.

## Rollback considerations

- Revert the commit; the legacy DTOs are unchanged, so no restore is needed.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_docs_examples.py`
- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- Expected: the canonical DTO field set and the importance-range rejection are asserted; the fence
  enumerations still pass.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The canonical DTO and hit shape exist in `models.py` with enum coercion, normalization, and importance-range
  validation, and the docs-examples test asserts them.

## Out of Scope

- Row-to-DTO mapping (`scripts/agent/memory/mapper.py`), the event taxonomy values (`enums.py`), and the
  documentation of the canonical shape (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `EpisodicEvent` (new) and `EpisodicHit` (new) with validation and normalization | Pending | — | — | Field set follows `UNK-01` |
| 2 | Add the canonical DTO assertions to the companion docs-examples test | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (canonical event model as enums and frozen DTOs), `REQ-007` (save validates DTOs and enums)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/models.py`, `tests/agent/memory/test_memory_docs_examples.py`
