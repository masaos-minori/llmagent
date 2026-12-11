## Goal
Add the canonical remote-identity function and compare identities instead of raw strings in `_authorize_remote()`, keeping remote URLs redacted (REQ-003, canonical remote identity).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Accepted forms stay `https://` and `ssh://`; `file://` and a local path are refused at authorization. This is the Plan's UNK-01 recommendation carried as a caveat — a new form needs an owner decision, recorded in the access-control document.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; this row defines the identity contract the outcome, pull, and push plans read.

## Design decisions
- The identity function is pure policy in this module and never returns the raw string, so authorization and redaction read the same canonical form.
- Normalization covers scheme, host case, default port, `.git` suffix, removal of user information, and the SCP-like `user@host:path` form.

## Alternatives considered
- Normalizing in `scripts/shared/security/*`: rejected, that layer validates token form, not remote identity, and the candidate-consumer scan confirmed it is unaffected.

## Implementation
### Target file
`scripts/mcp_servers/git/format_output.py`
### Procedure
Add `remote_identity()` (new) and use it in `_authorize_remote()` (`:181-192`) instead of raw membership in `cfg.allowed_remote_urls`.
### Method
Compare the config entry's identity with the resolved remote's identity; refuse when the resolved URL is `None` or its form is not an accepted scheme. Keep `_redact_remote_url()` as the human-readable form and the raise as `GitPolicyError` with `remote_not_allowed`.
### Details
Current shape: raw string equality, while `config/git_mcp_server.toml` documents the list as "normalized remote URLs" that the code never normalizes. The remote's current URL is re-evaluated on every pull and push, which this row keeps.

### Companion test files
- `tests/mcp_servers/git/test_format_output.py`
  - Procedure: add identity-equivalence cases (host case, default port, `.git` suffix, SCP-like form) and the unsupported-form cases (`file://`, local path).
  - Validation: `uv run pytest tests/mcp_servers/git/test_format_output.py`.

## Compatibility considerations
An operator list written with a different spelling now authorizes consistently; a `file://` entry that could point outside `allowed_repo_paths` is refused. Shipped values are unchanged.

## Security considerations
Fail-closed on an unrecognized form; no credential or raw URL appears in output or audit, and user information is dropped from the identity.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | Equivalent URLs authorize; unsupported forms fail closed |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
Authorization compares identities, not strings, and no credential or raw URL appears in the response or the audit record.

## Out of Scope
Pull strategy and push reconciliation (the pull-preview and push-verification plans) and audit emission (the audit-exactly-once plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-152157 | 20261211-152157 | remote_identity() added and used by _authorize_remote(); comparison is identity-based, fail-closed on an unaccepted form. The other GitPolicyError call site in this file (format_commit, 'nothing staged to commit') now carries the generic 'denied' code, because the code-carrying signature from procedure 02 requires two arguments. |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261211-152157 | 20261211-152157 | test_format_output.py: identity-equivalence cases (host case, default port, .git suffix, SCP-like), unsupported-form cases (file://, local path), and the five [DENIED] text pins replaced by reading exc.code. 59 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-152157 | 20261211-174200 | Fast gates pass for this file (ruff/format, bandit, lint-imports 10 kept, 12 static checkers). Full sequence deferred to the plan-batch end run. Pre-existing mypy finding at test_format_output.py:106 (helper passes str to a Literal field) is unchanged by this row. plan-batch end run: full suite 124 failed / 19157 passed / 1 skipped: every failure is a sibling-plan row or the pre-existing memory-surface inventory failures; no failure in this unit files. diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Documentation rows are other Plan rows (procedures 10, 11, 12). |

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
- **Requirement ID**: `REQ-003` (canonical remote identity, redacted output)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `tests/mcp_servers/git/test_format_output.py`
