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
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-01`: the decided values are the canonical column set (event_id, event_type, resolution_state, repository, branch, session_id, turn_id, tool_call_id, content, summary, entities, recurrence, importance, event_time, created_at, updated_at), index names `idx_episodic_events_<column>`, enum spellings unresolved/resolved/verified and duplicate_of/resolution_of/evidence_of, and the FTS5 default `unicode61` tokenizer.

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
- Step 3b note (2026-12-02): the enum columns are read through parse helpers in the mapper (`_parse_event_type`
  (new), `_parse_resolution_state` (new)) mirroring `_parse_memory_type`, because a raw mapping value cannot be
  passed to a field typed as the enum without a cast. The DTO still owns the importance-range rule.
- Step 3b note (2026-12-02): `_parse_recurrence` (new) is added beside the resolution-state read. `_opt_int` returns
  `None` for an absent column, which cannot reach the DTO's `recurrence = 1` default, so the DDL default is applied
  in the mapper the same way `_parse_importance` applies its 0.5 default.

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
- Step 3b deviation (maintainer decision 2026-12-02): `scripts/agent/memory/` is a generated-reference domain, so the
  new function must appear in `registry/manifests/memory_api.yaml` and in the generated docs block for
  `tools/generate_reference_table.py --check` to pass. The Plan assigns the block refresh to the amem009 pass and
  names neither file as a target row, so the generator is run for this row and the regenerated files are committed
  with it.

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
| 1 | Add `row_to_event` (new) over the canonical event row | Completed | — | 20261202-092857 | Files: scripts/agent/memory/mapper.py; row_to_event plus the canonical parse helpers (_parse_event_type, _parse_resolution_state, _parse_recurrence) mirroring the existing helpers |
| 2 | Add the canonical-row fixtures to the companion mapper test | Completed | — | 20261202-092857 | Files: tests/agent/memory/test_mapper.py; TestRowToEvent added (7 tests: full row, DDL defaults, entities as JSON and list, unknown event type, unknown resolution state, no pinned field, sqlite3.Row) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy/lint-imports/bandit/module-size/test-taxonomy/docstrings/reference-table pass; targeted tests 49 passed (mapper 18, docs examples 21, fence 10); impact-selected run 156 passed; tests/tools/test_inprocess_checks.py fails at master too (plans/ has no top-level .md), pre-existing; full-suite run deferred to the end-of-unit run. End-of-unit run (release unit B): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90%; test_inprocess_checks passes after the fix recorded in this cycle. |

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
