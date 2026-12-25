# Remove the never-instantiated GitSecurityGuards class

## Priority
Medium

## Summary
Delete `GitSecurityGuards`, which no production code instantiates, and make the git posture check text and the MCP document state what actually runs.

## Background
git-mcp builds its startup Security Posture with `validate_git_security()` (`git_server._build_security_posture`). `rg -n GitSecurityGuards scripts tests` finds the class definition and docstring mentions under `scripts/`, and instantiations only in `tests/mcp_servers/git/test_git_security_validation.py`.

## Problem
`GitSecurityGuards` (`__init__`, `validate_security`, `_check_repo_path`, `_check_write`, `_check_protected_branch`) is dead in production. The `server.protected_branch_config` check message says the rule is "installed in the git security guards", and `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` says the check is `failed` with `dependency_unreachable` when no repository state source is wired. That path lives only in the unused class, so the running server can only report `ok`. Protected-branch enforcement is actually done by `require_branch_refs()` (checkout, pull, push) and by `RepositoryState.verify_authorization()` at Stage 3 (every write tool; the only layer for add and commit). The existing `TestLiveCallToolAuthorization` tests mock the snapshot and `WriteProtectionPipeline.run`, so they do not prove this wiring; `test_git_live_enforcement.py` is added first, and it fails when the real checks are disabled.

## Reason for Change
A security document and a posture message describe a guard that does not run, which misleads an operator or reviewer about where the control is.

## Implementation Intent
Remove the class. Keep the four posture check ids and their statuses; reword the protected-branch message and docstrings to name the real enforcement point. Do not wire the class into startup.

## Target Files or Areas
- `scripts/mcp_servers/git/git_security.py`
- `scripts/mcp_servers/git/git_service.py`
- `tests/mcp_servers/git/test_git_security_validation.py`
- `tests/mcp_servers/git/test_git_live_enforcement.py`
- `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`

## Required Changes
- Delete `GitSecurityGuards` and the then-unused `REASON_DEPENDENCY_UNREACHABLE` import.
- Reword the `server.protected_branch_config` message and the `validate_git_security()` and module docstrings.
- Correct the `git_service.py` module docstring line that calls it a mixin.
- Remove the tests that construct the class; keep coverage of the four check ids and of the empty-allowlist failure through `validate_git_security()`.
- Correct the git-mcp sentence in `mcp_05_03`.

## Constraints
Check ids, order, statuses and reason codes produced by `validate_git_security()` must not change. No runtime git authorization or protected-branch check may change.

## Acceptance Criteria
- `rg -n GitSecurityGuards scripts tests docs/22_mcp` finds nothing.
- `validate_git_security()` returns the same ids, statuses and reason codes as before.
- `uv run pytest tests/mcp_servers/git` passes.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/git/` (posture and protected-branch suites).

## Documentation Impact
Required: the failure behavior stated for `server.protected_branch_config` in `mcp_05_03`.

## Out of Scope
The write-protection pipeline, `git_ref_validation`, and the posture contract.

## Dependencies
N/A: none. No open issue or unimplemented plan changes `git_security.py`.

## Unresolved Questions
Assumption: `server.protected_branch_config` stays as a fixed `ok` entry because the posture contract expects the check id. Whether it should instead inspect configuration is a new behavior and is not part of this issue.

## AI Implementation Instruction
Delete only the unused class and its tests. Do not add a new startup check and do not edit ADR-012.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165153
- **Related target files**: `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`
