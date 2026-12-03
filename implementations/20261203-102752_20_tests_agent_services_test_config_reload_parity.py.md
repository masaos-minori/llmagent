## Goal

Add the retention fields to the shared value table so the startup build and the `/reload` path produce the same accept, reject, and apply results, and give the periods mapping the dedicated case that structured entries require (REQ-002; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02; non-blocking `Needs confirmation`.
- The module is a baseline entry in `tools/test_taxonomy_baseline.txt` (line 53), so no `pytestmark` is added (rule 4).
- The generic table cannot carry the periods mapping: a structured entry has only the container rule (`RULE_MAPPING`), no item rule, and the startup build converts its mapping into a typed entry, which is not equal to the table value, while the reload candidate keeps the raw mapping. That is the case the module docstring already describes for the Repository Context source list (`tests/agent/services/test_config_reload_parity.py:13-18`).

## Design decisions

- The numeric fields run through the generic table as `int` and `float` entries; only the mapping needs the dedicated comparison, so the module keeps one table for the comparable entries and one dedicated case for the structured entry.
- The cross-field bound (`batch_size <= max_rows_per_cycle`, Plan row 4) gets its own case, because the generic table asserts one entry at a time and cannot express a rule that reads two fields.
- The docstring paragraph at `tests/agent/services/test_config_reload_parity.py:13-18` names which entries cannot run through the generic table, so it must name the retention periods mapping as well; leaving it naming only the source list would make the module's own statement false.

## Alternatives considered

- Skipping the mapping from the table: rejected, `test_every_registry_entry_is_covered_by_the_table` (`tests/agent/services/test_config_reload_parity.py:477`) requires every registry entry to be covered, so the mapping must be covered by the dedicated case rather than omitted.

## Implementation
### Target file
`tests/agent/services/test_config_reload_parity.py`

### Procedure
- Add the five keys to `_MEMORY_LIVE` (`tests/agent/services/test_config_reload_parity.py:254-261`), which the live-config fixtures read through `**_MEMORY_LIVE` (`tests/agent/services/test_config_reload_parity.py:297`).
- Add one dedicated case that compares the two paths' results for the periods mapping directly, in the style of the existing structured-entry case (`tests/agent/services/test_config_reload_parity.py:447`).
- Add one case for the cross-field bound that shows both paths reject the same value with the same field-level text.
- Extend the docstring paragraph at `tests/agent/services/test_config_reload_parity.py:13-18` to name the retention periods mapping alongside the source list.

### Method

- Existing test functions are unchanged; the new cases follow the module's existing naming and assertion style.
- The dedicated case compares results directly instead of comparing table values, which is the reason the structured entry is separated from the generic table.

### Details

- The reject messages must be the same text on both paths, since the module asserts message equality (`test_both_paths_reject_with_the_same_message` at `tests/agent/services/test_config_reload_parity.py:394`).
- `allow_empty` for the mapping is the fail-closed decision recorded in Plan row 5, and the existing structured-entry test is the one that carries that decision, so the new mapping entry must be asserted through the same shape.

## Compatibility considerations

- Adding entries to `_MEMORY_LIVE` affects every fixture that expands it, so the existing parity tests must stay green with the new keys present.

## Security considerations

N/A: assertions only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Parity between the two paths | `uv run pytest tests/agent/services/test_config_reload_parity.py` | Pass for accept, reject, message, and coverage cases |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass with the module still a baseline entry, no new marker |
| Toolchain gates | ruff, mypy, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Every registry entry for the retention fields is covered by the table or by the dedicated case, the two paths agree on accept, reject, and message text, and the docstring paragraph names the structured entry the dedicated case pins.

## Out of Scope

- The validators (Plan row 4) and the registry entries (Plan row 5).
- The pinned field set in `tests/agent/services/test_config_reload.py` (Plan row 19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend `_MEMORY_LIVE` with the five keys | Pending | — | — | Plan Phase 4; depends on Plan rows 2, 5 |
| 2 | Add the dedicated structured-entry case and the cross-field bound case | Pending | — | — | The generic table cannot express either |
| 3 | Extend the docstring paragraph to name the retention mapping | Pending | — | — | Keep the module's own statement true |
| 4 | Run the module test and the taxonomy checker | Pending | — | — | — |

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
- **Requirement ID**: `REQ-002` (startup build and `/reload` parity for the retention fields)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/agent/services/test_config_reload_parity.py`
