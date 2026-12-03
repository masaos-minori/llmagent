## Goal

Add one capacity-block rule to the RAG configuration validator so each RAG mapping is checked for unit-suffixed keys, severity direction, and equality with the owner values (REQ-002, REQ-003, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/config_validator.py`.

## Assumptions
- The validator already runs as the schema stage for RAG configuration, so the rule is added as another check method and needs no new call site.
- Values are compared as parsed quantities, so equality with the owner means the same number, not the same textual formatting.

## Design decisions
- The rule is one method that returns an error string, matching the existing check methods, so the result stays a single `ConfigValidationResult` and the error names the offending key path only.
- Equality with the owner is enforced by validation, not by a runtime cross-file read: a process cannot read another process's configuration file.
- A direction violation is a validation failure, not a silent swap, because the direction rule is part of the unit contract.

## Alternatives considered
- Comparing the files at read time in each process — rejected: it would introduce a cross-file dependency between processes.
- Adding the rule to `scripts/agent/production_config_validator.py` — rejected: that validator only derives the accepted-key set; this module is the schema stage for RAG mappings.

## Implementation
### Target file
`scripts/shared/config_validator.py`
### Procedure
- Add a check method for the capacity block: unit-suffixed keys, high-water ordering (warning below critical), the free-disk direction (warning above critical), and equality with the owner values.
- Call it from `validate()` alongside the existing checks.
### Method
- Reuse the existing method shape: extract the section, then return an error string per violation; `validate()` aggregates them into `ConfigValidationResult`.
- The owner values are supplied by the caller that owns the file, so the rule compares the mapping it is given with the owner mapping passed in.
### Details
- Only the metrics that appear in a mapping are compared, so a mapping without the block reports nothing.
- An unknown key inside the block is reported as an unknown capacity key, not coerced.

### Companion test files
- `tests/shared/test_config_validator.py`
  - Procedure: add cases for the capacity rule: unit-suffixed keys accepted, high-water ordering violated, free-disk direction inverted, and a value differing from the owner.
  - Validation: `uv run pytest tests/shared/test_config_validator.py` reports the new cases passing.

## Compatibility considerations
- Existing checks are unchanged; the new check only adds possible failures for a block that was not valid before.
- The rule runs for every RAG configuration mapping, so the owner file and the two copies must agree before the tests pass.

## Security considerations
- No new trust boundary: validation still reads only the mapping the owning process passes.

## Rollback considerations
- Revert the commit; the rule has no other consumer.

## Validation plan
- `uv run pytest tests/shared/test_config_validator.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity block with a direction violation, a non-unit-suffixed key, or a value that differs from the owner fails validation (AC-2).

## Out of Scope
- The configuration files themselves and the typed dataclass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | — |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_config_validator.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `AC-2`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/shared/config_validator.py`, `tests/shared/test_config_validator.py`
