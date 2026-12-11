## Goal
Register the Git condition codes in the closed `ERROR_CODES` set (REQ-005, code vocabulary) so the audit boundary validates them against the same registry every other server reads.

## Scope
**Release unit**: code-vocabulary pair

## Assumptions
- The closed set stays the single authority: `scripts/audit_store/events.py:33,242` validates a reported code against `shared.error_codes.ERROR_CODES`, and `tests/shared/test_error_codes.py` pins that servers derive the set rather than restate it.
- The Git subset itself lives in `scripts/mcp_servers/git/errors.py` (row 2 of the Plan), so this document creates no new module and no additional target file is discovered.
- Only codes Git actually emits are registered; the membership test reports any registered-but-never-emitted code.

## Design decisions
- Codes live in `shared`, not in a Git-local module, because `shared` cannot import `audit_store` (`skills/DESIGN.md` Import layer contract) while the audit boundary needs the set.
- The registry is additive: no existing code is renamed or removed.

## Alternatives considered
- A Git-only module duplicating the code set: rejected, it breaks the derivation pin in `tests/shared/test_error_codes.py` and creates a second authority.

## Implementation
### Target file
`scripts/shared/error_codes.py`
### Procedure
Add the Git block to the `ERROR_CODES` frozen set, in the same grouped-comment style the shell codes use (`:73-88`), naming the plan row that adds it.
### Method
Extend the set literal with the Git codes; no new import, no function, no state. The file is policy-only (no I/O, no validation), so keep it that way.
### Details
Codes to register (the enumeration the sibling Git MCP plans read): `path_not_allowed` (new), `remote_not_allowed` (new), `refspec_not_allowed` (new), `protected_branch_denied` (new), `dirty_worktree_denied` (new), `detached_head_denied` (new), `read_only_denied` (new), `postcondition_unverifiable` (new), `postcondition_mismatch` (new), `non_fast_forward` (new). Plan 001 adds the last name at this row's request: its `format_output.py` row emits it for a non-fast-forward pull, and the plan cannot register it because `scripts/shared/error_codes.py` is not one of its target rows. `validation_error`, `denied`, `tool_disabled`, and `timeout` are already members (`:18-72`) and are not re-added.

### Companion test files
- `tests/shared/test_error_codes.py`
  - Procedure: add a test asserting every Git code is a member of the closed set and of the Git subset declared in `scripts/mcp_servers/git/errors.py`, following `test_every_shell_code_is_a_closed_set_member` (`:45`).
  - Validation: `uv run pytest tests/shared/test_error_codes.py`.

## Compatibility considerations
Additive to a closed vocabulary: existing consumers (`audit_store/events.py`, the other server code modules) are unaffected; the audit `error_code` field accepts the new values without a schema change.

## Security considerations
Fail-closed behaviour is unchanged: an unknown code is still refused by `validate_event()`. Registering codes does not authorize any action.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/shared/error_codes.py` | Unit | `uv run pytest tests/shared/test_error_codes.py` | Git codes are members of the closed set and of the Git subset |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
Every Git code the sibling plans read is a member of `ERROR_CODES`, and the membership test fails if a Git code is removed from either the registry or the subset.

## Out of Scope
No change to another server's code set, to `scripts/audit_store/events.py`, or to the audit event contract itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-141037 | 20261211-141534 | Files: scripts/shared/error_codes.py, tests/shared/test_error_codes.py; 3a: freshness flag is the issue committed after plan revision; plan frozen enumeration governs code names |
| 2 | Add or update tests per Validation plan (companion) | Completed | — | 20261211-141534 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-174200 | 20261211-174200 | Gates pass (mypy attr-defined and targeted test failure were allowed red attributed to member 02, resolved when row 2 landed). Awaiting end-of-unit run for the code-vocabulary pair. code-vocabulary pair end run: full suite 124 failed / 19157 passed / 1 skipped: every failure is a sibling-plan row or the pre-existing memory-surface inventory failures; no failure in this unit files. diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | Documentation rows are owned by other Plan rows. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Allowed red, batch mode (release unit): targeted test `test_every_git_code_is_a_member_of_the_git_subset` failed with `AttributeError: module 'mcp_servers.git.errors' has no attribute 'GIT_DOMAIN_ERROR_CODES'`, and mypy reported the same `attr-defined` on the test. Both are attributed to the `GIT_DOMAIN_ERROR_CODES` subset created by member 02 (`scripts/mcp_servers/git/errors.py`) of the same release unit (code-vocabulary pair). Resolved by the end-of-unit run after member 02. | Yes | 20261211-141534 |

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
- **Related target files**: `scripts/shared/error_codes.py`, `tests/shared/test_error_codes.py`
