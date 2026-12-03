## Goal

Add capacity key tests for `MdqConfig`: optional fields, unit-suffixed names, and the `None` default for an unconfigured metric (REQ-002, REQ-003, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/mdq/test_mdq_config.py`.
- This row is a test target in its own right, not a companion, because two Plan rows name it (the configuration file and the model).

## Assumptions
- Numeric values are not asserted as constants (UNK-01); the test asserts the parsed value equals what the configuration supplies and that an omitted key stays `None`.

## Design decisions
- Cases follow the existing class style of this file: explicit values, numeric validation, and the service-config validation class, so the capacity cases sit beside them.
- A case pins the required-key rule for the existing keys while asserting the capacity fields are optional, which is the behavior the model row documents.

## Alternatives considered
- Asserting concrete default numbers — rejected: the values are `Needs confirmation`, so a pinned number would encode an unconfirmed decision.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_config.py`
### Procedure
- Add cases for the capacity fields: unit-suffixed key names, `None` when omitted, and rejection of a severity-direction violation.
### Method
- Reuse the existing payload-building helper style in this file; no new fixture.
### Details
- The direction-violation case uses a high-water pair with warning above critical, and the free-disk case uses the inverted direction, so both directions are covered.

## Compatibility considerations
- Existing cases are unchanged; the additions only extend the assertions.

## Security considerations
- Tests only; no runtime behavior.

## Rollback considerations
- Revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_config.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity key that is not unit-suffixed, that is required when it should be optional, or that violates the severity direction fails the test (AC-2).

## Out of Scope
- `MdqConfig`, the configuration file, and the admission decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 15 and 28 |
| 2 | Add or update tests per Validation plan | Pending | — | — | This row is the test itself |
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
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_config.py`
