## Goal
Make the early protected-branch check use the one branch normalization and return the condition code with its rejection (REQ-006, shared normalization; REQ-005, code-carrying rejection).

## Scope
**Release unit**: normalization set

## Assumptions
- This module owns the branch-normalization function for the package, because `repository_state.py` can call it without creating a cycle (`skills/DESIGN.md` Import layer contract); the only `mcp_servers.git` import it needs is the policy-only `errors.py`, which holds the rejection shape.
- The `(ok, reason)` reason is the `Rejection` dataclass `errors.py` (the row that owns the rejection contract) defines: `code` plus `detail`. `require_ok()` raises `GitPolicyError(reason.code, reason.detail)`, so the guard shape is unchanged while the reason carries data. One shape is used for the whole normalization set (procedures 05 and 06).
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; the compliance test row reads the codes this row defines.

## Design decisions
- `validate_protected()` keeps its `(ok, reason)` shape but the reason becomes the registered code plus redacted detail, so the caller no longer parses text.
- The empty-branch case keeps its own code (`validation_error`) rather than a protected-branch code, so the two rejection kinds stay distinguishable.

## Alternatives considered
- Moving the protected check into `repository_state.py` and deleting this module: rejected, the early check is the pre-approval stage and must stay independent of repository state.

## Implementation
### Target file
`scripts/mcp_servers/git/git_ref_validation.py`
### Procedure
Expose the branch normalization as the package's single form and call it in `validate_protected()` instead of exact membership.
### Method
Move the existing `refs/heads/<name>` lower form here as `normalize_branch_name()` (new); `repository_state.py` (another row of this Plan) calls it. Return the code `protected_branch_denied` (registered by the earlier row) for a protected match and `validation_error` for an empty branch.
### Details
Current shape (`:81-89`): `if branch in protected_branches` — exact membership, so `main` and `refs/heads/MAIN` disagree with the authoritative check. The six `[DENIED]` sites in this module become code-carrying rejections.

## Compatibility considerations
Callers that compared the returned text change to the code; the compliance test row converts them. Behaviour change is intended: a case-variant or `refs/heads/`-prefixed spelling now matches.

`require_ok()` now raises `GitPolicyError` (a `GitServiceError`), not `ValueError`, so the dispatch boundary reads `exc.code` instead of the fixed `validation_error` path. The transport handler already catches `GitPolicyError` separately from `GitServiceError` (`scripts/mcp_servers/git/git_server.py:423`). Recorded as an observation, not implemented here: the durable ledger row uses `code_for_reason_code()`, whose table (`scripts/shared/error_codes.py:152-166`) names only security reason codes, so a Git vocabulary code falls back to `unexpected_error`; `error_codes.py` is not a row of this Plan.

## Security considerations
Fail-closed: a normalized match now denies a spelling the exact check previously allowed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_ref_validation.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | Early and authoritative checks agree on a case-variant branch |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
Both protected-branch checks read the same normalization, and a protected rejection carries `protected_branch_denied`.

## Out of Scope
The authoritative check itself (`repository_state.py`, another row) and the test conversions (another row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-150140 | 20261211-150140 | normalize_branch_name() added as the package's single branch form; validate_protected() matches through it; the six [DENIED] sites return Rejection(code, detail); require_ok() raises GitPolicyError. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests are other Plan rows. Tests are other Plan rows (procedure 19). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-150140 | 20261211-174200 | Fast gates pass for this file (ruff/format, mypy, bandit, lint-imports 10 kept). Full sequence deferred to the normalization-set end-of-unit run; targeted test is red at collection on the allowed red recorded in procedure 03 (normalize_path is procedure 06). normalization set end run: full suite 150 failed / 19130 passed / 1 skipped, every failure a sibling-plan row or the pre-existing memory-surface inventory failures; diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Documentation rows are other Plan rows (procedures 10, 11, 12). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Collection is red at `tests/mcp_servers/git/test_git_security_compliance.py` through the `normalize_path` import in `git_models.py` (procedure 06, recorded in that procedure's Blocker Log). | No | — |
| 3 | The `[DENIED]` text pins and the `pytest.raises(ValueError)` pins in `tests/mcp_servers/git/test_git_service_dispatch.py` stay red: that file is not a row of this Plan and is a target row of sibling plan gitreview002 (`implementations/20261211-093707_11_tests_mcp_servers_git_test_git_service_dispatch.py.md`), which runs after this Plan. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (stable condition codes), `REQ-006` (one protected-branch normalization)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/git_ref_validation.py`
