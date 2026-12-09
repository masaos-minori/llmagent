## Goal
Remove the GitHub `server.audit_log_writable` check and its helper, and the docstring wording that names the removed key (`REQ-003`, `REQ-005`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4; after row 18. The check has no subject once `GitHubConfig` loses the field (Plan D4). The module is 25504 B and shrinks.
- Adversarial finding (Step 3): after the helper and the check are deleted, `import os` (line 23) and `REASON_DEPENDENCY_UNREACHABLE` (line 39) have no other use in the module, so both imports must go too or `ruff` reports F401. `REASON_NOT_APPLICABLE` and `REASON_OK` stay (other checks use them).
- Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- Delete the check, not turn it into a constant `ok` check: a check without a subject misleads operators (Plan D4). The File servers already removed the same check.

## Alternatives considered
Keep the check reporting a constant `ok`: rejected in Plan D4.

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_security.py`

### Procedure
1. Delete the helper `_audit_log_reason` (lines 426 to 441 at plan time).
2. In `validate_github_security`, delete the `audit_reason`, `audit_status`, and `audit_check` block (lines 583 to 602) and the `audit_check,` entry of the returned list (line 626).
3. Remove `import os` and the `REASON_DEPENDENCY_UNREACHABLE` import if `ruff check` then reports them unused (expected); keep every other import.
4. In the `_write_github_audit_log` docstring (line 186 at plan time) delete the clause 'so an empty audit_log_path no longer skips one: ' and keep the sentence that there is no second destination (ADR-018 INV-06, Fallback Policy).

### Method
- Locate edits by symbol (`_audit_log_reason`, `validate_github_security`, `_write_github_audit_log`); run `uv run ruff check --select F401 scripts/mcp_servers/github/github_service_security.py` to find the imports to drop.

### Details
- The returned check list loses exactly one entry; the order of the others is unchanged.
- The posture contract (row 21) and the manifest (row 22) must lose the id in the same phase, or `tests/shared/test_security_posture_contract.py` fails.

### Companion test files
- `tests/mcp_servers/github/test_github_security_validation.py`
  - Procedure: Delete `"server.audit_log_writable",` from the expected check-id list (line 35); drop the `audit_log_path=""` argument at line 101; reword the `TestInapplicableChecks` docstring (line 113) so it no longer names `audit_log_path`; delete the six audit-writable cases (`test_empty_audit_log_path` at line 141 through `test_failure_message_does_not_name_the_path`, lines 141 to 187); change the configuration tuple near line 249 to `_safe_cfg(max_per_page=0)`.
  - Validation: `uv run pytest tests/mcp_servers/github/test_github_security_validation.py -v`; `rg -n "audit_log" tests/mcp_servers/github/test_github_security_validation.py` prints nothing.

## Compatibility considerations
The published GitHub posture check list loses `server.audit_log_writable`; the Plan scan found only rows 21, 22, and the tests as consumers.

## Security considerations
N/A: removes a filesystem probe for a path no code opens; the probe exposed no secret.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/github/github_service_security.py` and `uv run ruff check scripts/mcp_servers/github/github_service_security.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/github/github_service_security.py` for a Python file
- `uv run pytest tests/mcp_servers/github/test_github_security_validation.py -v` after row 21 lands
- Phase run: `uv run pytest tests/mcp_servers/github tests/shared/test_security_posture_contract.py tests/tools/test_generate_reference_table.py -v`

## Completion criteria
- `_audit_log_reason` and the `server.audit_log_writable` check are gone; the module has no unused import; the companion cases pass.

## Out of Scope
`github_models_config.py` (row 18); the contract (row 21); other posture tests (row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the helper, the check, the unused imports, and the docstring clause | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Update the companion test as described | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Requirement ID**: `REQ-003`, `REQ-005`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `tests/mcp_servers/github/test_github_security_validation.py`
