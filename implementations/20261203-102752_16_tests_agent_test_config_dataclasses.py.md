## Goal

Assert the new retention fields and their defaults on `MemoryConfig` construction (REQ-001; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- The field names are those proposed by procedure 02; non-blocking `Needs confirmation`.
- Default values are read from the shared defaults table `tests/agent/_config_test_defaults.py` (Plan row 18, the companion of Plan row 2), so this module does not restate numeric values that the table already owns.
- The module is a baseline entry in `tools/test_taxonomy_baseline.txt` (line 75), so no `pytestmark` is added here; a `contract` marker on a baseline module is a hard finding (`tools/check_test_taxonomy.py`, rule 4).

## Design decisions

- The assertions follow the existing Memory construction style in this module (`tests/agent/test_config_dataclasses.py:287-292`), which constructs `MemoryConfig(...)` inside the test body rather than through a shared fixture.
- Two assertions per concern: field presence with the default, and the value read from the defaults table, so a change in either the dataclass or the table is caught.

## Alternatives considered

- Asserting only field presence: rejected, the approved defaults are part of the contract (AC-01), and presence alone cannot detect a default change.

## Implementation
### Target file
`tests/agent/test_config_dataclasses.py`

### Procedure
- Add one test in the Memory section of the module that constructs `MemoryConfig()` with no arguments and asserts each of the five retention fields equals the value in `tests/agent/_config_test_defaults.py`.
- Add the five keys to the module's Memory expectations wherever the defaults table is used by an existing assertion.

### Method

- One test class stays as the module's existing structure; no new fixture and no change to existing assertions.
- The mapping field is compared as a dict, so the test asserts the mapping contents, not the object identity.

### Details

- The test name states the contract it asserts, in the module's existing naming style (`test_memory_layer_without_jsonl_dir_raises`), for example one test per field group rather than five separate tests, to keep the module readable.
- The rejection cases (non-positive, wrong type) belong to the validators (Plan row 4) and are asserted in `tests/agent/services/test_typed_validators.py`, not here.

## Compatibility considerations

- Existing assertions are unchanged, so the current module result stays green once the dataclass fields and the defaults table land (Plan rows 2 and 18).

## Security considerations

N/A: assertions only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Dataclass defaults | `uv run pytest tests/agent/test_config_dataclasses.py` | Pass |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass with the module still a baseline entry, no new marker |
| Toolchain gates | ruff, mypy, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Every retention field is asserted with its approved default, and the asserted values come from the shared defaults table rather than from literals in this module.

## Out of Scope

- The validator rejection cases (Plan row 4) and the builder value table (Plan row 17).
- The defaults table itself, which is Plan row 18.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the defaults assertions for the five fields | Pending | — | — | Plan Phase 4; depends on Plan rows 2 and 18 |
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
- **Requirement ID**: `REQ-001` (the retention fields and their approved defaults are asserted)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/agent/test_config_dataclasses.py`
