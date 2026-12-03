## Goal

Extend the pinned Memory section field set so the registry classification test includes the retention fields (REQ-002; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02; non-blocking `Needs confirmation`.
- The module is a baseline entry in `tools/test_taxonomy_baseline.txt` (line 51), so no `pytestmark` is added; a baseline module that gains a marker is a hard finding (`tools/check_test_taxonomy.py`, rule 4).
- The pinned set is the `expected` set inside `test_memory_section_fields_are_classified_correctly` (`tests/agent/services/test_config_reload.py:1075-1095`), which compares the names in `CONFIG_FIELD_REGISTRY` for `section_path == "memory"`.

## Design decisions

- Only the `expected` set changes: the assertion already derives the observed names from the registry, so the test becomes the check that the registry (Plan row 5) and the dataclass field names agree.
- No new test function, because the classification rule is already asserted; adding a second test would duplicate the same contract.

## Alternatives considered

- Asserting the count of Memory fields: rejected, a count cannot name which field is missing, and the plan's contract is the field set, not its size.

## Implementation
### Target file
`tests/agent/services/test_config_reload.py`

### Procedure
- Add the five retention names to the `expected` set in `test_memory_section_fields_are_classified_correctly` (`tests/agent/services/test_config_reload.py:1075-1095`).

### Method

- One set literal change; the existing comprehension and assertion stay as they are.

### Details

- The names must match the registry entries exactly (Plan row 5); a mismatch between this set and the registry is the failure this test is designed to report.
- Hot-reloadable flags are not asserted here, so the values recorded in Plan row 5 are checked by the parity module (Plan row 20), not by this test.

## Compatibility considerations

- The assertion is the only place the Memory field set is pinned; no other test in this module enumerates the Memory fields.

## Security considerations

N/A: assertions only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Pinned Memory field set | `uv run pytest tests/agent/services/test_config_reload.py` | Pass after Plan row 5 registers the fields |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass with the module still a baseline entry, no new marker |
| Toolchain gates | ruff, mypy, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

The pinned Memory field set contains the five retention names, and the test passes against the registry entries added by Plan row 5.

## Out of Scope

- The registry entries (Plan row 5) and the accept/reject parity behavior (Plan row 20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five names to the pinned `expected` set | Pending | — | — | Plan Phase 4; depends on Plan row 5 |
| 2 | Run the module test and the taxonomy checker | Pending | — | — | No new marker on a baseline module |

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
- **Requirement ID**: `REQ-002` (the pinned Memory field set includes the retention fields)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/agent/services/test_config_reload.py`
