## Goal
Drop the removed key from the GitHub posture-view docstring (`REQ-005`, `REQ-003`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4. `github_server.py` is a high-churn file (7 commits in 30 days): re-read it before editing and change only the named line.

## Design decisions
- Remove `` `audit_log_path`, `` from the sentence that lists values the fingerprint never hashes; keep the rest of the sentence.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`scripts/mcp_servers/github/github_server.py`

### Procedure
1. In the `_github_security_view` docstring (line 104 at plan time), change ``Only scalars and counts are carried: `auth_token`, `audit_log_path`, `llm_url`, and`` to ``Only scalars and counts are carried: `auth_token`, `llm_url`, and``.

### Method
- Docstring-only edit; no code changes.

### Details
- `rg -n audit_log_path scripts/mcp_servers/github/github_server.py` prints nothing afterwards.

### Companion test files
- `tests/mcp_servers/github/test_github_health_posture.py`
  - Procedure: Delete `"server.audit_log_writable",` from the expected check-id list (line 38) and `cfg.audit_log_path,` from the secret-leak list (line 111).
  - Validation: `uv run pytest tests/mcp_servers/github/test_github_health_posture.py -v` after rows 18, 19, and 21 landed.

## Compatibility considerations
Docstring-only for the source; the companion edit follows the removed check and field.

## Security considerations
N/A: docstring and test-list edits.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/mcp_servers/github/github_server.py` and `uv run ruff check scripts/mcp_servers/github/github_server.py`; `uv run mypy --no-namespace-packages scripts/mcp_servers/github/github_server.py` for a Python file
- `uv run pytest tests/mcp_servers/github/test_github_health_posture.py -v`
- Phase run: `uv run pytest tests/mcp_servers/github tests/shared/test_security_posture_contract.py tests/tools/test_generate_reference_table.py -v`

## Completion criteria
- The docstring no longer names the key; the posture test lists match the final check set.

## Out of Scope
Any change to server behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the docstring and the companion test lists | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Requirement ID**: `REQ-005`, `REQ-003`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/mcp_servers/github/github_server.py`, `tests/mcp_servers/github/test_github_health_posture.py`
