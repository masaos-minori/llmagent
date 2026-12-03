## Goal

Add the retention fields to the shared value table so the startup build and the `/reload` path produce the same accept, reject, and apply results, and give the periods mapping the dedicated case that structured entries require (REQ-002; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02; non-blocking `Needs confirmation`.
- The module is a baseline entry in `tools/test_taxonomy_baseline.txt` (line 53), so no `pytestmark` is added (rule 4).
- The generic table cannot carry the periods mapping: a structured entry has only the container rule (`RULE_MAPPING`), no item rule, and the startup build converts its mapping into a typed entry, which is not equal to the table value, while the reload candidate keeps the raw mapping. That is the case the module docstring already describes for the Repository Context source list (`tests/agent/services/test_config_reload_parity.py:13-17`; the paragraph names `RULE_LIST` for that list, while `RULE_MAPPING` is named at `tests/agent/services/test_config_reload_parity.py:38`).
  - Adversarial verification finding (2026-12-03): the claim does not hold for this mapping. `strict_mapping` returns the dict unchanged (`scripts/shared/config_field_types.py:167-178`) and the validator applies `strict_int` per key, so an int-valued mapping produces the same value on both paths and the generic table's equality assertion holds; the mapping therefore runs through the generic rows. What the generic table cannot express is the `allow_empty` decision, because the module's empty-value test enumerates only the `str_list` and `int_list` rules (`tests/agent/services/test_config_reload_parity.py:392-398`), so the dedicated case is kept for that decision and for the cross-field bound. Citation folded 2026-12-03: the originally cited `366-381` is the row-group constant; the empty-value test is at 392. `tools/check_procedure_line_citations.py` reports `strict_int`, `str_list` and `int_list` on this line as drift because it checks every identifier on a doc line against every citation on it; the citation for `strict_mapping` is correct.
- Coverage requires more than the live-value table: `test_every_registry_entry_is_covered_by_the_table` compares the registry names against the row groups, not against `_MEMORY_LIVE` (`tests/agent/services/test_config_reload_parity.py:542`, originally cited `477-494` before the additions), so the five fields must appear as rows. The procedure's `_MEMORY_LIVE` change alone leaves that assertion failing; accept rows for the five fields are part of this row's change set (finding folded from adversarial verification).

## Design decisions

- The numeric fields run through the generic table as `int` and `float` entries; only the mapping needs the dedicated comparison, so the module keeps one table for the comparable entries and one dedicated case for the structured entry.
- The cross-field bound (`batch_size <= max_rows_per_cycle`, Plan row 4) gets its own case, because the generic table asserts one entry at a time and cannot express a rule that reads two fields.
- The docstring paragraph at `tests/agent/services/test_config_reload_parity.py:13-17` names which entries cannot run through the generic table, so it must name the retention periods mapping as well; leaving it naming only the source list would make the module's own statement false. Citation folded 2026-12-03: the originally cited `13-18` covers only the source-list paragraph; the paragraph added for the mapping is `19-23`.

## Alternatives considered

- Skipping the mapping from the table: rejected, `test_every_registry_entry_is_covered_by_the_table` (`tests/agent/services/test_config_reload_parity.py:542`) requires every registry entry to be covered, so the mapping must be covered by the accept rows plus the dedicated `allow_empty` case rather than omitted.

## Implementation
### Target file
`tests/agent/services/test_config_reload_parity.py`

### Procedure
- Add the five keys to `_MEMORY_LIVE` (`tests/agent/services/test_config_reload_parity.py:268-282`, folded 2026-12-03: the originally cited `254-261` predates the addition), which the live-config fixtures read through `**_MEMORY_LIVE` (`tests/agent/services/test_config_reload_parity.py:318`), with the approved defaults, so each accepted row value stays different from the live value.
- Add one accept row per retention field to `_ACCEPT_ROWS`, the memory section, which is what makes the coverage assertion pass for the five entries; the mapping is an accept row because its equality assertion holds on both paths (finding above).
- Add one dedicated case that compares the two paths' results for the periods mapping directly, in the style of the existing structured-entry case (`test_the_structured_entry_carries_the_allow_empty_decision` at `tests/agent/services/test_config_reload_parity.py:468`, folded 2026-12-03: the originally cited `447` predates the docstring paragraph), for the value the generic table cannot express: the empty mapping, plus the registry flag that carries the decision. The new class `TestRetentionFieldParity` is at `tests/agent/services/test_config_reload_parity.py:477-520`.
- Add one case for the cross-field bound that shows both paths reject the same value with the same field-level text.
- Record in the docstring paragraph at `tests/agent/services/test_config_reload_parity.py:13-17` that the retention periods mapping is not an exception to the generic table, and that the dedicated cases pin only the `allow_empty` decision and the two-field bound. The original instruction to name the mapping as an entry excluded from the generic table is not executed, because that statement would be false; the statement is recorded as a separate paragraph at `tests/agent/services/test_config_reload_parity.py:19-23`.

### Method

- Existing test functions are unchanged; the new cases follow the module's existing naming and assertion style.
- The dedicated case compares results directly instead of comparing table values, which is the reason the structured entry is separated from the generic table.

### Details

- The reject messages must be the same text on both paths, since the module asserts message equality (`test_both_paths_reject_with_the_same_message` at `tests/agent/services/test_config_reload_parity.py:415`, folded 2026-12-03: the originally cited `394` predates the additions).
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
| 1 | Extend `_MEMORY_LIVE` with the five keys | Completed | 20261203-140742 | 20261203-140742 | Five generic rows added (tests/agent/services/test_config_reload_parity.py:89-93) and _MEMORY_LIVE extended (277-281) so each accepted row value stays distinct from the live value. Dedicated cases: test_periods_mapping_accepts_empty_on_both_paths (485), test_periods_mapping_carries_the_allow_empty_decision (495), cross-field bound (503), inside TestRetentionFieldParity (477). Adversarial finding folded: the mapping does run through the generic table, so the docstring paragraph at 19-23 states that the dedicated cases pin only the allow_empty decision and the two-field bound. |
| 2 | Add the dedicated structured-entry case and the cross-field bound case | Completed | 20261203-140742 | 20261203-140742 | Gate run: ruff format and check pass, check_test_taxonomy no findings, both modules pass together (284 tests); test_every_registry_entry_is_covered_by_the_table now covers the five names through the accept rows. Citations folded to 392-398, 542, 415, 468. |
| 3 | Extend the docstring paragraph to name the retention mapping | Completed | 20261203-140823 | 20261203-140823 | Docstring paragraph added at tests/agent/services/test_config_reload_parity.py:19-23. The original instruction to name the retention mapping as an entry excluded from the generic table was not executed because adversarial verification disproved it; the paragraph records that the mapping runs through the generic rows and that the dedicated cases pin only the allow_empty decision and the two-field bound. |
| 4 | Run the module test and the taxonomy checker | Completed | 20261203-140823 | 20261203-140823 | Run with the Plan row 19 module (cross-row dependency): 284 tests pass across both modules; ruff format and check pass, check_test_taxonomy reports no findings. |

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
