# Map Canonical Event Rows to the Canonical DTO

## Goal

Add the row-to-DTO conversion for the canonical event table so the read path and the retriever return the
canonical shape (`REQ-009`, Episodic-only retrieval; `REQ-011`, consistency validation of the canonical rows).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/memory/mapper.py` changes: one new mapping function.
- The DTO it produces is the `scripts/agent/memory/models.py` row; the read path that calls it is the `store.py`
  and `retriever.py` rows.

## Assumptions

- `models.py` is an earlier row of this Plan, so the canonical DTO names this document cites resolve to that row's
  declared symbols.
- The canonical column set follows `UNK-01`; this row maps only the fields `REQ-005` names and does not invent
  columns.
- `mapper.py` is not a legacy-token owner in the fence inventory, so this document must not name `memory_links`;
  the relation rows are read through the canonical relation table.

## Design decisions

- The canonical mapping is added as a separate function rather than changing `row_to_entry`, so the legacy read
  path continues to work until the amem008 cutover.
- Parsing stays in the DTO: the mapper coerces raw column values only, so enum and range validation is asserted in
  one place.

## Alternatives considered

- Re-point `row_to_entry` at the canonical DTO: rejected, `row_to_entry` is used by the legacy store read path and
  by the docs-examples test, and re-pointing it would change the pinned field set without the cutover.
- Return `sqlite3.Row` directly and validate in the store: rejected, the Plan assigns DTO validation to the DTO
  boundary, and the consistency row needs the same parsed values.

## Implementation
### Target file
`scripts/agent/memory/mapper.py`

### Procedure

- Add `row_to_event` (new), which converts a canonical event row into `EpisodicEvent` (new).
- Keep `row_to_entry` and the existing helper functions (`_parse_tags`, `_parse_importance`,
  `_parse_memory_type`, `_parse_source_type`, `_opt_str`, `_require`, `_opt_int`, `_opt_str_or_none`) unchanged.

### Method

- Reuse the existing helpers so tags, importance, and enum coercion behave the same way on both shapes; add only
  the resolution-state read, which has no existing helper.

### Details

- The canonical row has no `pinned` column, so the new function does not read one.
- Embedding values are not mapped here: `scripts/db/store_protocols.py` `validate_embedding_blob` owns that check on
  the save and consistency paths.
- The existing `_stamp_entry` helper stays for the legacy path; the canonical DTO's timestamps come from the DDL
  default, not from a caller-supplied string.

### Companion test files
- `tests/agent/memory/test_mapper.py`
  - Procedure: add the canonical-row fixtures for `row_to_event` (new) covering tags, importance, enum coercion, and
    provenance columns.
  - Validation: `uv run pytest tests/agent/memory/test_mapper.py`, which asserts the canonical row maps to the
    canonical DTO and the legacy mapping assertions still pass.

## Compatibility considerations

- `store.py` and `retriever.py` are separate rows that switch to the new function, so no caller changes in this
  document.
- `scripts/db/__init__.py` re-exports the maintenance entry points, so the consistency row keeps resolving through
  the same module path.

## Security considerations

- N/A: no trust-boundary change; the mapper reads persisted values and validates nothing beyond type coercion,
  which stays in the DTO.

## Rollback considerations

- Revert the commit; the legacy mapping is untouched.

## Validation plan

- `uv run pytest tests/agent/memory/test_mapper.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The canonical row-to-DTO conversion exists and is covered by the companion test, and the legacy conversion is
  unchanged.

## Out of Scope

- The DTO field set (`models.py`), the read path that calls the mapper (`store.py`), and the relation-table name
  decision recorded by the amem009 pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `row_to_event` (new) over the canonical event row | Pending | — | — | Column set follows `UNK-01` |
| 2 | Add the canonical-row fixtures to the companion mapper test | Pending | — | — | |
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
- **Requirement ID**: `REQ-009` (Episodic-only retrieval over the canonical shape), `REQ-011` (consistency validation of canonical rows)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`
