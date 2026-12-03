## Goal

Add the default, unit, and equality-with-owner tests for the capacity keys across the three RAG configuration files (REQ-002, REQ-003, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/rag/test_config_resolution.py`.
- This row is a test target in its own right, not a companion, because four Plan rows name it (the owner file and the two copies plus the resolver).

## Assumptions
- The numeric values are not asserted as constants: the test asserts the resolved values equal the owner file's values, so a value change by the maintainer does not break the test.
- A metric with no default is asserted to resolve to `None`.

## Design decisions
- Three cases: defaults for the metrics that ship a default, the unit named in each key, and equality between each RAG configuration file and the owner file.
- The equality case reads the shipped configuration files directly, mirroring the style of the existing tests in this file, because the Plan enforces owner equality by validation and test rather than by a runtime cross-file read.
- No test asserts the numeric thresholds themselves, so AC-2's rule that no threshold value appears in prose is not contradicted.

## Alternatives considered
- Asserting the concrete default numbers — rejected: the values are `Needs confirmation` (UNK-01), so a pinned number would encode an unconfirmed decision in a test.

## Implementation
### Target file
`tests/rag/test_config_resolution.py`
### Procedure
- Add a class for the capacity keys: default resolution, unit-suffixed key names, and equality with the owner values.
- Add a case for a metric whose default is `None`.
### Method
- Reuse the existing helper style in this file: load each shipped configuration file, resolve it, and compare the resolved values with the owner file's values.
### Details
- Cases are named after the three RAG configuration files so a failure names the file that drifted.

## Compatibility considerations
- Existing cases in this file are unchanged; the new class only adds cases.
- The file currently has 19 test definitions; the additions do not change how the existing ones resolve configuration.

## Security considerations
- Tests only; no runtime behavior.

## Rollback considerations
- Revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_config_resolution.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A copy that differs from the owner file, a key without its unit, or an unconfigured metric resolving to a value fails the test (AC-2).

## Out of Scope
- The configuration files, the resolver, and the validator rule.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 12, 13, 14, 26 |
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
- **Related target files**: `tests/rag/test_config_resolution.py`
