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
- Execution note on the method shape: the rule returns a list of error strings rather than the
  `str | None` of the existing check methods, because one key block can hold several violations
  (`validate()` extends `errors` with them). The method is `_check_capacity_keys()`.
- Execution note on equality: `validate()` takes an optional `owner_values` mapping. The existing call
  site `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:112` is a Reference file and is not
  modified, so no production caller passes the owner mapping; the equality rule is effective only when a
  caller supplies it, which makes enforcement test-only (`tests/rag/test_config_resolution.py`, Plan row 30).
- Execution note on key parsing: capacity keys are flat top-level keys, so "the block" means the keys whose
  name has the shape `<metric>_warning_<unit>` or `<metric>_critical_<unit>`. A key with that shape and an
  unrecognised metric is still treated as a capacity key so it can be reported; a value that is not a number
  is reported as a type violation, which is the schema-stage part of the unit contract.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | _check_capacity_keys() added and called from validate(); returns a list of error strings and validate() gained the optional owner_values mapping. |
| 2 | Add or update tests per Validation plan (companion `tests/shared/test_config_validator.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityBlockRule added (11 cases): accepted pair, high-water violation, free-disk violation, wrong unit, unknown key, non-numeric value, owner mismatch, and the no-block case. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/shared/test_config_validator.py reports 36 passed; ruff and mypy clean; validation gates pass, including check_test_taxonomy.py. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; the shared documentation update is Plan row 46. |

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
