## Goal

Add the five retention keys to this document's Memory key table and to the Memory key list in the prose, keeping `memory_retention_days` described as retired and removal-pending (REQ-001, REQ-013; AC-01, AC-08).

## Scope
**Release unit**: evidence and governance

## Assumptions

- Field names are those proposed by procedure 02; non-blocking `Needs confirmation`.
- The key table's `Reload class` column reflects the registry decision recorded in Plan row 5, so every new row shows the hot-reloadable category (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:104`, `[OK]` = `CONFIG_FIELD_REGISTRY` entry applied by `/reload`).
- The key list at `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:60` is a named list, not a count, so adding names keeps the statement correct (`skills/DESIGN.md` "Name the items instead").
- The AUTO-GENERATED block at `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:255-264` renders the removed-key mapping from `scripts/agent/production_config_validator.py`; this plan removes no key, so the block gets no entry and is not hand-edited.
- The file is 17445 B, below `MAX_SIZE` (`tools/check_docs_structure.py:41`), and has no entry in `tools/_docs_size_exceptions.py`.

## Design decisions

- Two places change: the prose key list (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:60`) and the table row block that ends at `:207`, because both currently name the Memory keys and both would otherwise stay incomplete.
- `memory_retention_days` keeps its retired, removal-pending wording: the row is asserted by the retired-key fence (`tests/tools/test_legacy_memory_surface_inventory.py:55-59`, asserted at `:187-193`), and the plan keeps the key in place, so the table row is not moved to the new-key group.
- The new rows follow the existing column shape (`Key name`, `Reading component`, `Value type`, `Unit`, `Code default`, `Reload class`); the `Code default` column is this document's canonical configuration-reference role and already carries values, so a new row carries its approved value there rather than in prose. The content-policy check flags a line that states both a code-level default and an operational value for the same parameter, which a single-value table row does not do; if the plan's "no numeric values in docs rows" reading is intended to cover this table as well, that is a `Needs confirmation` and the value must be dropped from the row.

## Alternatives considered

- Leaving the prose list unchanged: rejected, `check_docs_consistency.py` is the plan's check for this row, and a key table that lists keys the prose list does not name is the drift the document's own structure is meant to avoid.

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
- Add the five keys to the prose Memory key list at `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:60`.
- Add five rows to the key table at `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:207`, in the same column order as the neighbouring Memory rows, with the reading component naming the retention engine and the reload class `[OK]`.
- Leave `memory_retention_days` at `:207` worded as retired by ADR-008 with removal pending (SHARED-003).

### Method

- Named-list change plus five table rows; no change to the document structure, the AUTO-GENERATED block, or other domain tables.

### Details

- The `Reading component` cell must name the engine that reads the values (Plan row 7), not the dataclass, so the table keeps stating which component reads the key.
- The periods key is one row for the mapping; the table does not gain one row per event type, matching the single-field decision in procedure 02.
- The new rows are not marked retired, and no row is added to the removed-key block, so `tools/generate_reference_table.py --check` sees no difference between the committed manifest and the source.

## Compatibility considerations

- `tests/tools/test_legacy_memory_surface_inventory.py` reads the live governance file and the retired-key list; the retired wording for `memory_retention_days` must stay, otherwise the fence test fails.
- Existing table rows are unchanged, so the current assertions and checks stay green.

## Security considerations

N/A: documentation only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Agent docs consistency | `uv run python tools/check_docs_consistency.py --domain agent` | Pass |
| Retired-key fence | `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py` | Pass |
| Generated block drift | `uv run python tools/generate_reference_table.py --check` | Pass (no new entry expected) |
| Content policy and structure | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_structure.py` | No new finding |

## Completion criteria

The five retention keys appear in both the prose list and the key table with the hot-reloadable class, `memory_retention_days` still reads as retired and removal-pending, and the checks report no finding.

## Out of Scope

- The registry entries and the validators (Plan rows 4, 5).
- The values in `config/agent.toml` (Plan row 6).
- The removed-key mapping block, which needs no entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five keys to the prose list and the key table | Completed | 20261203-144755 | 20261203-144755 | Step 1 executed. The five keys are added to the Memory prose list and five rows are added to the Memory key table after memory_max_pinned, in the existing column order, with the reading component naming the episodic retention engine and reload class [OK]. memory_retention_days keeps its retired wording with removal pending. The periods row uses the mapping value type the registry declares, and the recurrence step row states the code default 0 as unapproved. |
| 2 | Run the consistency, inventory, drift, and docs gates | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed. check_docs_consistency --domain agent reports no finding, the retired-key fence test tests/tools/test_legacy_memory_surface_inventory.py passes 10 tests, generate_reference_table --check reports no drift, and content policy and structure pass. No new manifest entry is expected because the five fields were already registered by procedures 5 and 6, which confirms the procedure's expectation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-013` (the configuration reference for the new keys)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
