# Unify Git policy configuration, remote identity, tool schemas and stable error codes

## Priority
Medium

## Summary
Git MCP policy surfaces drift: allowed roots are not validated at load, remote authorization compares raw strings, tool schemas are written by hand, callers parse free-form `[DENIED]` text, and the protected-branch check normalizes differently early and late. Sixth of seven Issues from the Git MCP review note.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6`.

- `Explicit in code`: `GitConfig` in `scripts/mcp_servers/git/git_models.py` loads `allowed_repo_paths` with `os.path.expanduser` only; it does not require absolute or canonical paths, reject duplicates or check existence.
- `Explicit in code`: `_authorize_remote` in `scripts/mcp_servers/git/format_output.py` authorizes with `url not in cfg.allowed_remote_urls`, a raw string equality; `config/git_mcp_server.toml` describes the list as "normalized remote URLs", which the code does not normalize.
- `Explicit in code`: the tool `inputSchema` entries in `scripts/mcp_servers/git/git_tools.py` are hand-written dictionaries, while the Pydantic request models in `scripts/mcp_servers/git/git_models.py` hold the enforced constraints; no `extra` policy is set on the models.
- `Explicit in code`: rejection reasons are free-form strings beginning `[DENIED]` (at least twenty sites across `repository_state.py`, `git_ref_validation.py`, `git_security.py`, `git_server.py`, `format_output.py`, `git_service.py` and the pipeline), and `scripts/mcp_servers/git/errors.py` defines only `GitServiceError` and `GitPolicyError` with no stable code; the docs say so (`docs/22_mcp/mcp_04_05_git.md`: "free-form `[DENIED] ...` strings, not stable rejection codes").
- `Explicit in code`: `validate_protected` in `scripts/mcp_servers/git/git_ref_validation.py` tests `branch in protected_branches` (exact), while `RepositoryState.verify_preconditions` uses `_matches_protected(_normalize_branch_name(...))` (normalized, case-insensitive), so the early and authoritative checks can disagree.

## Problem
Operator mistakes and equivalent spellings pass one stage and fail another, the published schema can differ from what is enforced, and clients depend on message text.

## Reason for Change
One fail-closed input and policy contract removes drift between config load, posture, availability and request time. It is Medium: a consistency and correctness problem without evidence of an exploited gap.

## Implementation Intent
- Validate allowed roots at config load with one documented rule and use the same normalization for config, posture, availability and request authorization.
- Define a canonical remote identity (allowed schemes and forms, no user information, host case and default ports, `.git` suffix, SCP-like and local-path handling), compare identities not raw strings, redact remote URLs in Git output, and re-evaluate the remote's current URL on every pull and push.
- Generate `inputSchema` from the request models (`model_json_schema()`), then add static MCP metadata; decide `extra="forbid"`; publish the repository-root requirement and non-empty branch constraint; add model and schema equivalence tests.
- Introduce stable error codes (including `repo_path_invalid`, `repo_not_allowed`, `read_only`, `protected_branch`, `invalid_ref`, `invalid_remote`, `remote_not_allowed`, `dirty_worktree`, `detached_head`, `nothing_staged`, `non_fast_forward`, `postcondition_failed`, `postcondition_unverifiable`, `outcome_unknown`) used in the MCP result, audit and tests, with redacted human-readable detail kept separate.
- Use one protected-branch normalization in the early and authoritative checks.

## Target Files or Areas
- `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/git/git_ref_validation.py`, `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/errors.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/git/repository_state.py`
- `config/git_mcp_server.toml`, `registry/manifests/tool_ownership.yaml`, `registry/manifests/mcp_endpoints.yaml`, `registry/component_mandatoriness.yaml` for the published contract; `conf.d/git-mcp` if it carries policy
- Configuration, remote-authorization, schema and response tests under `tests/mcp_servers/git/`

## Required Changes
- Config-load validation of allowed roots (absolute, canonical or rejected, duplicates, symlink behavior, existence), distinguishing a parent root from a repository root.
- A canonical remote identity function and its use in authorization.
- Schema generation from the models and equivalence tests; the `extra` decision.
- The error-code set and its use; removal of exact-message dependencies from callers and tests.
- One shared protected-branch and path normalization.

## Constraints
- Fail closed; preserve allowlists, read-only mode, protected-branch enforcement and redaction; credentials never appear in output, logs or audit; the audit event contract and `ERROR_CODES` vocabulary change only through their own decision (this Issue's codes are Git tool result codes).

## Acceptance Criteria
- Relative and non-canonical roots fail at one documented stage and the caller path and policy root use the same normalization.
- Equivalent approved remote URLs compare consistently and unsupported forms fail closed.
- Every runtime model constraint appears in the published schema.
- Clients need not parse `[DENIED]` text; early and authoritative protected-branch checks agree.

## Testing Expectations
- Config, remote-identity, schema-equivalence, error-code and normalization tests; full validation per `rules/toolchain.md`; generated-reference drift checks.

## Documentation Impact
Yes: `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`. Describe the stages and codes.

## Out of Scope
- Outcome attribution (issues/20261207-121306_gitreview002_git-write-outcome-evidence.md), pull and push behavior (issues/20261207-121305_gitreview001_git-pull-preview-ff.md, issues/20261207-121307_gitreview003_git-push-timeout-reconcile.md).

## Dependencies
- Final behavior depends on issues/20261207-121305_gitreview001_git-pull-preview-ff.md to issues/20261207-121309_gitreview005_git-audit-exactly-once.md; it defines the code names those Issues use, so its error-code part can land first.

## Unresolved Questions
- 不明: the allowed remote forms (for example whether `file://` and local paths are accepted) and whether roots must exist at load time.
- 不明: whether the Git result codes join a shared registry or stay Git-local.
- `Needs confirmation`: whether `conf.d/git-mcp` carries policy values.

## AI Implementation Instruction
- Stop and ask before accepting a new remote form; never relax a check to make a test pass.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121310
- **Related target files**: `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/git/git_ref_validation.py`, `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/errors.py`, `config/git_mcp_server.toml`
