## Goal

Add `MEMORY_MAX_SUMMARY_CHARS = 120` to `scripts/shared/memory_defaults.py` as the single definition of the summary length rule, next to the content limit, so the DTO enforcement and the extraction path can both read one value (Plan `REQ-002`, `REQ-003`, `REQ-006`).

## Scope
**Release unit**: single definition, readers, and tests

- In scope: one new entry plus its comment in `scripts/shared/memory_defaults.py` (after `:10`).
- Out of this document: the two readers (`scripts/agent/memory/models.py` seq 02, `scripts/agent/memory/extract.py` seq 03) and the contract test (`tests/agent/memory/test_memory_docs_examples.py` seq 04), all in the same release unit.

## Assumptions

- `UNK-01` (non-blocking): the recorded decision is the Plan's recommended option - shared defaults owns the summary rule, matching the existing single-definition pattern (verified 2026-12-20: `scripts/shared/memory_defaults.py:1-18` already carries `MEMORY_MAX_CONTENT_CHARS` and seven other memory defaults, and imports nothing). An owner override to an extraction-local rule reopens the target rows (a Plan revision, not this document).
- Cross-plan region overlap, compatible: `scripts/agent/memory/models.py` is also the target of `implementations/20261220-163556_02_scripts_agent_memory_models.py.md` (memrev012), which removes the `MemorySnippet.source` field at `:110-114`. This Plan's seq 02 changes `:11-19` only; the two procedures touch disjoint regions of the file.
- No cross-plan target overlap tool finding covers these four files beyond the memrev012 pairing above (`tools/check_plan_target_overlaps.py` reports none other).

## Design decisions

- The new entry sits directly after `MEMORY_MAX_CONTENT_CHARS = 500` (`:10`), the sibling length rule, so the two length entries read as one block; verified 2026-12-20 that the module is a flat list of module-level constants with two explanatory comments (`:9`, `:16`).
- The module keeps importing nothing (`REQ-006`): the entry is a plain int literal, so the import-layer contract in `skills/DESIGN.md` is unchanged and `shared.memory_defaults` stays a leaf module.

## Alternatives considered

- Define the constant in `scripts/agent/memory/extract.py` and have `models.py` import it; rejected per the Plan's `REQ-001` decision and `skills/DESIGN.md`: the memory package already reads `shared.memory_defaults` for the content limit (`scripts/agent/memory/models.py:11`), and an extraction-local rule would make the DTO read across a package sibling boundary for a default value. Available only by owner override.

## Implementation
### Target file
`scripts/shared/memory_defaults.py`

### Procedure
1. Insert two lines after `MEMORY_MAX_CONTENT_CHARS = 500` (`:10`): the comment line and `MEMORY_MAX_SUMMARY_CHARS = 120` (Details).
2. Leave every existing entry, comment, and the module docstring (`:1-6`) unchanged.

### Method
Constant addition. `tools/scan_import_graph.py` (Plan record, HEAD `7a1e0d968`): `shared.memory_defaults` fan-in 10, fan-out 0; this change adds no edge to the memory package's graph - the readers already import from this module (`scripts/agent/memory/models.py:11`, `scripts/agent/memory/extract.py:28`), so no new import edge appears anywhere beyond the two names seq 02 and seq 03 add to their existing import lines.

### Details
Insert exactly:

```python
# Summary length rule; the DTO enforcement and the extraction default both read it.
MEMORY_MAX_SUMMARY_CHARS = 120
```

- The value 120 equals the literals being replaced at `scripts/agent/memory/models.py:19` and `scripts/agent/memory/extract.py:165`, so no behavior moves.
- Keep the file's existing comment style: one `#` line above the entry, as at `:9` and `:16`.

## Compatibility considerations

- Existing importers are unaffected: the eight other importers listed in the Plan's consumer scan (`scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, and memory modules) read other entries and see no change.
- Generated artifacts: `scripts/shared/` is outside the config section builders' value pins except the entries those builders already name; `uv run python tools/generate_reference_table.py --check` reported no drift at HEAD and gains no config field (this is not a config key).

## Security considerations

- N/A: a length constant; no trust-boundary change. Truncation enforcement itself stays in `scripts/agent/memory/snippet_filter.py` and `scripts/agent/memory/models.py`, untouched here.

## Rollback considerations

- Revert the whole release unit together (seq 01-04): seq 02 and seq 03 reference the new name, so reverting only this document breaks their imports.

## Validation plan

1. `uv run pytest tests/agent/memory/test_memory_docs_examples.py -q` (after seq 02-04 land; seq 04's contract test is the gate for this entry)
2. `uv run lint-imports` stays 10 contracts KEPT, 0 broken (`REQ-006`)
3. `uv run ruff check scripts/shared/memory_defaults.py` and `uv run mypy scripts/shared/memory_defaults.py`
4. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `scripts/shared/memory_defaults.py` declares `MEMORY_MAX_SUMMARY_CHARS = 120` with a single-definition comment next to the content limit, imports nothing, and both readers resolve to it through seq 02 and seq 03 (`AC-1`, `AC-2`).

## Out of Scope

- The `SUMMARY_MAX_CHARS` binding and the `models.py` comment (seq 02); the `_make_summary` default (seq 03); the tests (seq 04); the content limit value and its configured bound (`REQ`-out-of-scope in the Plan); any `ADR-019` merge.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261220-180759 | 20261220-180808 | Same release unit as seq 02-04 MEMORY_MAX_SUMMARY_CHARS = 120 inserted with single-definition comment after the content limit |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-180808 | 20261220-181735 | ruff/mypy Pass; lint-imports 10 KEPT; docs_examples still green (contract test gate lands at seq 04); unit-end full run pending end-of-unit run passed: full filtered suite + diff-cover Pass |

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
- **Requirement ID**: `REQ-002` (one definition in `scripts/`), `REQ-003` (single-definition comment), `REQ-006` (module keeps importing nothing)
- **Source issue**: `issues/20261220-114223_memrev015_models-duplicate-length-constants.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-124453_memrev015_models-duplicate-length-constants.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-165520
- **Related target files**: `scripts/shared/memory_defaults.py`
