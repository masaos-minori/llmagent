## Goal

Add capacity key tests for `MdqConfig`: optional fields, unit-suffixed names, and the `None` default for an unconfigured metric (REQ-002, REQ-003, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/mcp_servers/mdq/test_mdq_config.py`.
- This row is a test target in its own right, not a companion, because two Plan rows name it (the configuration file and the model).

## Assumptions
- Numeric values are not asserted as constants (UNK-01); the test asserts the parsed value equals what the configuration supplies and that an omitted key stays `None`.
- Correction on the key shape: the capacity keys are flat top-level keys in each owning file, not a `[capacity]` table, so the model fields are flat and the payload helper passes them as ordinary keys (the same shape the plan row's wording assumed but the approved flat-key decision changed).
- Correction on the case count: the procedure's single case is split into five, because the completion criteria assert three different owners of the rule — the model for optionality, the shared validator for the unit suffix, and the model for the direction.

- Correction on where the unit-suffix assertion can run: `MdqConfig` does not check a suffix, it only declares fields whose names already carry the canonical unit, so a non-unit-suffixed key cannot fail through the model. That case runs the shared capacity rule (`shared.config_validator.RagConfigValidator`), which is where the suffix check lives; the model cases assert the field names are the canonical unit-suffixed ones the rule accepts.
- Correction on optionality: `MdqConfig` has no numeric default for the capacity fields, so an omitted key resolves to `None`; "required when it should be optional" is asserted by constructing the model with the capacity keys absent while an existing key is still required.
- Correction on the direction error text: the direction rule has one definition, `shared.capacity_metrics.check_pair_direction` (`scripts/shared/capacity_metrics.py:162`), and this test calls the model, which calls that definition. The error names the metric and both values, which differs from AC-6's field-path-only rule for a field type violation; AC-6 applies to the per-field rule, not to a cross-field invariant, so the test asserts the shared wording is the one the model reports.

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
- Keep the existing cases unchanged; the new cases extend the file's assertions without changing the payload helper.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | TestMdqConfigCapacityFields added (5 cases): omitted capacity keys resolve to None and the required-key rule still applies to an existing key, unit-suffixed field names checked against the shared rule, high-water pair rejected, free-disk inverted direction rejected and the correct low-water pair accepted, and one configured side is not direction-checked. Cases follow the file's existing class style and reuse the _explicit payload helper, no new fixture. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-03 | 2026-12-03 | This row is the test itself; the unit-suffix case asserts through shared.config_validator.RagConfigValidator because MdqConfig does not check a suffix, so the completion criterion is satisfied by that case plus the model cases. Resolves Plan row 28 Step 2, which deferred the capacity cases here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | test_mdq_config.py reports 41 passed (36 existing unchanged, 5 new); tests/mcp_servers/ reports 4215 passed 2 skipped; ruff and check_test_taxonomy pass. mypy reports the file's pre-existing dict[str, object] helper pattern, which CI does not check (mypy files are scripts/, tests/eventbus, tools), and no suppression was added because the existing pattern in this file has none. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to tests/mcp_servers/mdq/test_mdq_config.py. |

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
