## Goal
Carry a stable condition code on `GitPolicyError` (REQ-005, code-carrying rejection) so the response, the audit record, and the tests read a code rather than `[DENIED]` message text.

## Scope
**Release unit**: code-vocabulary pair

## Assumptions
- The module keeps its domain-exception role and also declares the Git subset of the closed set, which is what `tests/shared/test_error_codes.py` reads; no new file is created.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency. This Plan defines the code-carrying shape first; the write-outcome-evidence plan runs after it and re-reads the file before editing.

## Design decisions
- The exception carries the code as a field and keeps the human-readable detail separately, so message text stops being a contract while remaining useful in logs.
- A policy rejection keeps raising `GitPolicyError` (not `GitServiceError`), preserving the existing classification in `scripts/mcp_servers/write_protection_pipeline.py`.

## Alternatives considered
- Returning codes only through the call boundary without a typed field: rejected, the pipeline and the audit writer need the code at the point the rejection is created.

## Implementation
### Target file
`scripts/mcp_servers/git/errors.py`
### Procedure
Add a `code` field to `GitPolicyError`, and declare the Git subset constant as a frozenset derived from `shared.error_codes.ERROR_CODES`.
### Method
Keep the module policy-only: no I/O, no state. The subset is a module-level `GIT_DOMAIN_ERROR_CODES` (new) following the shape of `scripts/mcp_servers/mdq/mdq_error_codes.py:34`. `GitPolicyError.__init__` (new signature) takes the code and the detail text.
### Details
Existing shape at HEAD: `GitServiceError(RuntimeError)` and `GitPolicyError(GitServiceError)` with no code field (346 bytes). The code values come from the set registered by the earlier row of this Plan.

## Compatibility considerations
Callers that construct `GitPolicyError("[DENIED] ...")` must pass a code; the sibling rows of this Plan convert those call sites. Tests in `tests/mcp_servers/git/test_git_security_compliance.py` and `tests/mcp_servers/git/test_git_service_dispatch.py` read the code instead of the text.

## Security considerations
Message text remains redacted (the resolved remote URL is never raw); the code field carries no user data.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/errors.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py tests/mcp_servers/git/test_git_service_dispatch.py` | Rejections expose the code; the subset equals the registered codes |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
Every Git policy rejection carries a registered code, and the code is the same value the response and the audit record report.

## Out of Scope
No change to the outcome vocabulary (`scripts/shared/write_outcome.py`) and no change to another server's code module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-141714 | 20261211-141918 | Files: scripts/mcp_servers/git/errors.py; 3a: freshness flag is the issue committed after plan revision; plan frozen enumeration governs code names |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: tests are other Plan rows. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-174200 | 20261211-174200 | Gates pass. Allowed red in Blocker Log: 3 compliance-test failures from single-arg GitPolicyError call sites, attributed to later members (rows 04-09, 19). Awaiting end-of-unit run. code-vocabulary pair end run: full suite 124 failed / 19157 passed / 1 skipped: every failure is a sibling-plan row or the pre-existing memory-surface inventory failures; no failure in this unit files. diff-cover 90% (exit 0). The allowed red (single-arg GitPolicyError call sites) is resolved. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: documentation row is another Plan row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Allowed red, batch mode (release unit): `test_git_security_compliance.py` 3 failures (`test_pull_rejects_unauthorized_remote`, `test_pull_rejection_never_leaks_raw_credential`, `test_push_rejects_remote_changed_since_authorization`) from `GitPolicyError("[DENIED] ...")` single-arg call sites raising TypeError under the new signature. Attributed to later members that convert the call sites (rows 04-09) and the message-text pins (row 19). | No (awaits end-of-unit run) | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (stable condition codes for Git rejections)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/errors.py`
