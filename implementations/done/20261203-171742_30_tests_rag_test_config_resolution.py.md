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
- Correction on vacuity: the three shipped RAG files carry the capacity keys as commented key names with no value, because the numbers are unapproved (UNK-01), so the shipped files resolve to `None` for every key. A comparison of the shipped files against the owner file therefore compares `None` with `None` and proves only that the key sets are equal. A drift case is added that uses synthetic mappings with values, so the equality rule is actually exercised; the shipped-file case asserts the key sets and the comment-only state, not a numeric agreement.
- Correction on the default half of the case: no metric ships a numeric default, so "defaults for the metrics that ship a default" resolves to the `None` default of every capacity key; there is no metric that ships a number. The case asserts that an unconfigured metric resolves to `None` and that no default is invented.
- Correction on the unit-suffix case: the key-name rule is enforced by `RagConfigValidator` (Plan row 16), not by the resolver, so this file asserts that the resolver keeps the unit-suffixed key names it is given and that the shipped files use the canonical names; the rejection of a key without its unit is asserted where the rule lives (Plan row 17). What is asserted here is the resolver's contract: the accessor returns the capacity subset with the same key names and applies the `None` default.

## Alternatives considered
- Asserting the concrete default numbers — rejected: the values are `Needs confirmation` (UNK-01), so a pinned number would encode an unconfirmed decision in a test.

## Implementation
### Target file
`tests/rag/test_config_resolution.py`
### Procedure
- Add a class for the capacity keys: default resolution to `None`, the unit-suffixed key names of the shipped files, and equality between each RAG configuration file and the owner file.
- Add a case for a metric whose default is `None` — every capacity key, since none ships a number.
- Add a drift case that supplies values through synthetic mappings, so the equality rule is exercised rather than compared as `None` with `None` (see the vacuity correction in Design decisions).
### Method
- Reuse the existing helper style in this file: load each shipped configuration file, resolve it, and compare the resolved values with the owner file's values.
- Resolve the capacity block through `resolve_capacity_values()`, the accessor Plan row 26 added, because the DTO cannot carry it.
### Details
- Cases are named after the three RAG configuration files so a failure names the file that drifted.
- The shipped-file case asserts the key sets and that the files hold no capacity value while UNK-01 is open.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | TestCapacityKeysAcrossTheRagConfigurationFiles added (7 cases): unconfigured metrics resolve to None, the three shipped files declare the canonical unit-suffixed key block and hold no capacity value while UNK-01 is open, each copy's key set equals the owner, and drift is exercised through synthetic mappings with values because the shipped files compare None with None. Cases named after the files that could drift. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-04 | 2026-12-04 | This row is the test itself; the unit-suffix assertion runs through RagConfigValidator, where the rule lives, and the resolver case asserts the accessor keeps the key names it is given. Resolves Plan row 26 Step 2, which deferred the capacity cases here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | test_config_resolution.py reports 28 passed (19 existing unchanged, 7 new); tests/rag/ reports 870 passed; ruff, mypy on the file and the validation gates pass, check_test_taxonomy reports no findings (the file is outside the classified areas and carries no marker). Importer counts corrected for rows 27 and 29 in their own documents. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-04 | 2026-12-04 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to tests/rag/test_config_resolution.py. |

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
