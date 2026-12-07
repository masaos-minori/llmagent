## Goal
- Move the identity test's version pins to the new stamped value so the refused-drift case still tests drift after the shape change (REQ-005, the version pins agree with the DDL).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/audit_store/test_identity.py`: two version pins and the drift case. `scripts/audit_store/identity.py` is not modified; it reads `AUDIT_USER_VERSION` and compares, so no production change is needed.

## Assumptions
- The DDL row (earlier `seq`) lands first and raises `AUDIT_USER_VERSION` to 2; this row follows it.
- `rules/persisted-schema-change.md` keeps the behavior refuse-not-upgrade, so a store stamped with 1 remains a refused state.

## Design decisions
- The fresh-store test asserts `mod.AUDIT_USER_VERSION` rather than a literal where it can, so the pin follows the constant; the two literal `1` values stay as literals only where the test is proving the stamped value itself.
- The drift case needs a value that is not the current version; it uses `3`, so the test still proves "any other value is refused" after the bump.

## Alternatives considered
- Delete the drift test because version 2 is now the valid value: rejected, the refusal of a stale generation is the behavior AC-5 depends on.

## Implementation
### Target file
`tests/audit_store/test_identity.py`
### Procedure
- `test_fresh_store_is_stamped_with_version_one` (line 28): change the two literal `1` pins (lines 32 and 36) to `2`, and rename the test to `test_fresh_store_is_stamped_with_version_two` (new) so the name matches the assertion.
- `test_user_version_drift_is_refused` (line 70): change the drifted value at line 75 from `2` to `3`; the expected state stays `schema_mismatch`.
- Leave `test_shape_drift_is_refused` (line 90) as it is: it drifts the shape, not the version.
### Method
- Test-only change; the production comparison in `scripts/audit_store/identity.py` line 124 is untouched.
### Details
- The marker name assertion (`.audit_store_installed`) and the generation assertion stay, so the test still covers identity, not only the version.

## Compatibility considerations
- `tests/audit_store/test_ddl.py` pins the same version through its own row; both must move together or one fails.

## Security considerations
- `N/A: no production behavior change.`

## Rollback considerations
- Revert the commit; the test and the DDL revert together.

## Validation plan
- `uv run pytest tests/audit_store/test_identity.py -q` — the stamp test passes at 2 and the drift case still raises `schema_mismatch`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the test file.

## Completion criteria
- Every version pin in this file agrees with `AUDIT_USER_VERSION`, a store stamped with the previous value is still refused, and the file has no literal pin left that contradicts the constant.

## Out of Scope
- The canonical DDL, the manifest, and the maintenance authorizer tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the two version pins and the drift value | Completed | 2026-12-07 | 2026-12-07 | Pins moved to 2, drift value to 3, test renamed to test_fresh_store_is_stamped_with_version_two. Line references verified as written (28, 32, 36, 70, 75). Correction recorded by Step 3b: the module docstring said 'stamped ... with version 1' and would have stayed stale after the bump, so it now says version 2; the procedure did not list the docstring, and Completion criteria required no literal contradicting the constant. |
| 2 | Run the targeted test and the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | pytest tests/audit_store/test_identity.py: 10 passed; ruff format/check pass; mypy clean on the test file. |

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
- **Requirement ID**: `REQ-005` (the pinned version and the refused drift agree with the new shape)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `tests/audit_store/test_identity.py`
