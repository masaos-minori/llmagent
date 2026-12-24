---
title: "High-Risk MCP Tool Common Policy"
area: governance
tags:
  - security
  - policy
  - high-risk-tools
  - path-traversal
  - approval
  - audit
  - symlink-traversal
related:
  - security_01_architecture-and-trust-boundaries.md
  - governance_01_documentation-policy.md
  - mcp_05_01_access-control-and-allowlists.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - agent_06_01_tool-execution-and-approval-execution.md
  - mcp_04_02_file-write-file-delete-shell.md
  - mcp_04_04_mdq.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
  - agent_06_02_tool-execution-and-approval-approval.md
  - mcp_06_13_pre-production-fail-open-checklist.md
  - mcp_02_03_audit-logging-and-errors.md
  - mcp_04_05_git.md
---

# High-Risk MCP Tool Common Policy

## Purpose / scope

This document defines a common security policy for high-risk MCP tools that perform write operations, execute commands, or modify external resources. The policy governs the following tool categories:

- **File-write** (`file-write-mcp`): Create, write, edit, move files/directories
- **File-delete** (`file-delete-mcp`): Delete files and directories
- **Shell** (`shell-mcp`): Execute shell commands
- **Git** (`git-mcp`): Git operations (checkout, commit, push, pull, branch)
- **GitHub** (`github-mcp`): GitHub API operations (repos, issues, PRs, files)
- **CI/CD** (`cicd-mcp`): CI/CD pipeline operations

The **mdq** server is included as the reference implementation of traversal prevention patterns, which this policy generalizes to all filesystem-touching high-risk tools.

## Purpose of layered protection

Agent-side approval confirms user intent and presents the expected operation and its risk; it does not by itself guarantee technical safety. Each high-risk MCP server MUST enforce its own technical constraints independently of whether an Agent-side approval step exists or was satisfied. Approval and server-side enforcement are separate concerns that MUST NOT be treated as substitutes for one another.

## Layered protection model

| Layer | Responsibility | Not responsible for |
|---|---|---|
| **Agent approval** | Confirm user intent; present the expected operation and risk before dispatch | Enforcing path/repo/branch/ref safety — it MUST NOT be treated as a bypass for server-side validation |
| **Common per-server guard** | Path/repo authorization, canonical path resolution, read-only enforcement, basic operation classification | Command- or operation-specific preconditions |
| **Command-specific guard** | Worktree-state validation, branch/remote/ref policy, dangerous-option rejection, operation-specific preconditions | General authorization (owned by the common guard) |
| **Postcondition verification** | Confirming the resulting state matches intent; detecting unresolved conflicts; preventing partial results from being reported as success | Preventing the operation from starting (that is the guard layers' job) |
| **Audit** | Recording repository/resource identity, operation type, before/after state, approval correlation, and result — without secrets or full sensitive output | Blocking or allowing the operation |

**Layer coverage is resolved per tool.** Every high-risk server implements the common-guard layer (allowlist + read-only/write gating); command-specific guards, postcondition verification, and rich audit correlation are implemented for some categories and recorded as not applicable (with the reason) in others. Each high-risk tool documents its current five-layer status in its own document — `mcp_04_02_file-write-file-delete-shell.md` (file-write, file-delete, shell), `mcp_04_05_git.md` (git), `mcp_04_01_web-search-file-read-github.md` (github), `mcp_04_03_rag-pipeline-and-cicd.md` (cicd), and `mcp_04_04_mdq.md` (mdq) — so no category is left without a resolved per-layer status. Do not assume a layer is implemented here merely because this policy defines it as a concept; consult the owning document for whether it is implemented or not applicable for that tool.

## Allowed paths/repos

All high-risk tools that access filesystem or remote resources use a fail-closed allowlist model:

| Allowlist Type | Configuration Key | Applicable Tools | Behavior on Empty |
|---|---|---|---|
| Filesystem directories | `allowed_dirs` | file-read, file-write, file-delete, mdq | Fail-closed: no access if empty |
| Shell working directories | `shell_cwd_allowed_dirs` | shell-mcp (cwd) | Fail-closed: every cwd rejected if empty |
| Repository paths | `allowed_repo_paths` | git-mcp | Fail-closed: no repo access if empty |
| GitHub repositories | `allowed_repos` | github-mcp | Fail-closed: no repo access if empty |

**Common shape**: All allowlists are lists of absolute paths or repository identifiers. An empty list means "deny all" (fail-closed). Paths must be absolute and are normalized via `Path.resolve()` before comparison.

*Source: `mcp_05_01_access-control-and-allowlists.md`*

## Command allowlists

Tools that execute commands (shell, git, github CLI) enforce command allowlists:

- **Shell MCP**: `command_allowlist` in `config/shell_mcp_server.toml` — deny by default. The basename of `argv[0]` must be listed (shipped: `python`, `python3`, `git`, `ruff`, `mypy`) and the arguments must match that command's shape in `_COMMAND_ARG_CONTRACT`; a listed command without a contract entry is denied
- **Git MCP**: no subcommand allowlist exists. The tool surface is a fixed, named dispatch table (`git_status`, `git_checkout`, `git_pull`, `git_push`, etc.) rather than a free-form command string, and ref-shaped arguments are validated by tool class: write tools validate `branch` against a safe-name allow-list (`git_ref_validation.validate_ref_allowlist()` in `scripts/mcp_servers/git/git_ref_validation.py`) and `remote` against a remote-name pattern (`git_ref_validation.validate_remote()`), while read tools (`commit`, `ref`, and `git_log` `branch`) reject only values that start with `-` (`git_ref_validation.validate_ref()`) — see `mcp_04_05_git.md` Command-specific guard status. Approval is an Agent-side (client) concern, not something the Git MCP server itself checks (see Layered protection model above).
- **GitHub MCP**: Uses GitHub API directly; no shell command execution

*Source: `mcp_05_01_access-control-and-allowlists.md` Command Allowlist*

## Argument validation

Argument validation has two entry paths that agree for File tools:

- **Agent preparation path**: arguments are validated against the tool's
  `inputSchema` in `agent/tool_arg_validator.py::validate_tool_arguments()`,
  called from `agent/tool_preparation.py`.
- **Direct HTTP path (`POST /v1/call_tool`)**: the whole argument object is
  validated through the tool-name-to-request-model registry in
  `mcp_servers/tool_validators.py`, run by `CallToolRequest.validate_args()` in
  the route handler before the dispatch call, so validation precedes durable
  dedup acquisition. The handlers that run it are `file-read-mcp`,
  `file-write-mcp`, `file-delete-mcp`, `git-mcp`, and web-search-mcp; a server
  whose handler does not call it relies on the Agent preparation path alone, so
  a direct HTTP call to that server gets no registry check.

The shared checks on both paths:

- **Schema validation**: arguments validated against the tool's input schema;
  the field set is defined in `mcp_07_tool_schema_export_policy.md`
- **Type coercion**: primitive types coerced; complex types rejected if malformed
- **Constraint checking**: numeric bounds, string length, enum values enforced
- **Path validation**: file paths checked against `allowed_dirs`/`allowed_repo_paths`
  after `Path.resolve()`

Failure shape differs by path. The direct HTTP path returns the handler-level
error result — `CallToolResponse` with `is_error: true` and HTTP 200, not a
422 — because FastAPI never runs this validator. The Agent path reports the
validation failure to the caller. Both paths are fail-closed: a rejected call
never reaches the tool handler, and on the write and delete servers a rejected
call never consumes an idempotency key.

*Source: `agent_06_01_tool-execution-and-approval-execution.md`; wire contract
proof: `tests/mcp_servers/file/test_call_tool_validation.py`*

## Path-traversal prevention

**All filesystem-touching tools resolve paths via `Path.resolve()` before comparison against the allowlist root.**

This normalizes:
- Relative paths (`.`, `..`, `../etc/passwd`)
- Symlinks (resolved to target)
- Redundant separators (`//`, `./`)

The resolved absolute path is then checked against the allowlist using component-aware containment (path components are compared, not string prefixes, so a sibling such as `/allowed-evil` is not inside an `/allowed` root). If the resolved path is not contained in any allowlisted root, access is denied.

This generalizes the path-traversal prevention language currently found only in `mcp_04_04_mdq.md` / `mcp_05_05_mdq-enforcement-and-lockdown.md` to all filesystem-touching high-risk tools (file-write, file-delete, shell, git).

*Source: `mcp_04_04_mdq.md`, `mcp_05_05_mdq-enforcement-and-lockdown.md`; representative enforcement point: `scripts/mcp_servers/file/common.py`*

## Symlink-traversal prevention

**`Path.resolve()` follows and normalizes symlinks before the allowlist check.**

This prevents symlink-based traversal attacks where a symlink inside an allowed directory points outside the allowlist. The resolution happens before the allowlist comparison, so the target of the symlink must also be within the allowlist.

This generalizes the symlink-traversal prevention language from the mdq docs to all filesystem-touching high-risk tools.

## Approval requirements mapped explicitly to risk tiers

The following table summarizes the approval-to-tier mapping defined in `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` Risk Tier Classification. The tier is the value each tool's producer declares as `agent_safety_tier`; it maps to the approval risk through `_TIER_TO_RISK`, and no per-tool configuration overrides it:

| Risk Tier | Description | Approval Required | Example Tools |
|---|---|---|---|
| `READ_ONLY` | Read-only operations; no side effects | None (auto-approved, risk `none`) | `read_text_file`, `list_directory`, `github_list_issues` |
| `WRITE_SAFE` | Write operations with limited blast radius | Auto-approved (risk `none`) | `write_file`, `create_directory`, `github_create_issue` |
| `WRITE_DANGEROUS` | Destructive or high-impact writes | User approval (mandatory): `y/N` (risk `medium`); full `yes` when a protected path or high-risk branch escalates the call to `high` | `delete_file`, `delete_directory`, `github_push_files`, `github_merge_pull_request` |
| `ADMIN` | Administrative/privileged operations | Full-word `yes` approval (risk `high`); approval decisions are audited | `shell_run` |

**Cross-linked with approval-execution flow**: `agent_06_01_tool-execution-and-approval-execution.md` and `agent_06_02_tool-execution-and-approval-approval.md` define how approval is requested, granted, and audited.

*Source: `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` Risk Tier Classification*

## Control split: Agent-side and server-side

High-risk tool protection is split across two processes and the two sides must not duplicate each other's checks (ADR-014 INV-03; ADR-012 INV-04):

- **Agent-side (Orchestrator process)**: risk classification and the approval gate (`agent/tool_policy.py`, `agent/tool_approval.py`), the `allowed_root` path jail, and the Agent-side allowlists (`approval_github_allowed_repos`, `command_allowlist`, `allowed_repo_paths`).
- **Server-side (MCP process)**: the Git MCP's own enforcement — branch/remote refspec pattern rejection, protected-branch rejection, and no forced update through the normal tool path (`git-mcp-server`, ADR-012 INV-01/INV-02/INV-03).

The Git MCP endpoint does not consult Agent-side approval state: the two checks are independent, and a call that passes the Agent's approval gate is still subject to the server's own validation.

## Audit fields

All high-risk tool executions append one audit record per call through the client; the record shape is owned by `mcp_02_03_audit-logging-and-errors.md` Audit Log Format and is not restated here.

The record carries a server-specific `target_id` (repository slug, truncated command, a query or pattern hash, or a root-relative identifier for a path inside an authorized root) rather than the full tool arguments.

*Source: `mcp_02_03_audit-logging-and-errors.md`*

## Production restrictions

The restrictions below apply
unconditionally in every environment.

| Restriction | Enforcement |
|---|---|
| Missing or unrecognized declared `agent_safety_tier` in a tool definition | Rejected at registration (fail-closed) |
| Config naming a removed per-tool map (for example `tool_safety_tiers`) | Rejected at load as an unknown key (fail-closed) |
| `approval_github_allowed_repos` empty | Deny all GitHub write operations |
| MCP server bind address | Loopback (`127.0.0.1`/`::1`) only, unconditionally — any other host raises `ValueError` at startup |
| Bearer token (`auth_token`) | Required and non-empty for every HTTP MCP server — an empty token raises `ValueError` at startup |

*Source: `mcp_06_13_pre-production-fail-open-checklist.md`*

## Failure behavior

**Fail-closed by default** — all high-risk operations default to denial unless explicitly allowed by configuration and approval.

This is cross-linked with `security_01_architecture-and-trust-boundaries.md` Fail-open-vs-fail-closed behavior table.

The fail-closed posture applies to:
- Allowlist checks (empty = deny)
- Missing or unrecognized declared tool safety tiers (rejected at registration)
- Unknown command prefixes (denied)
- Path resolution outside allowlist (denied)
- Missing approval for `WRITE_DANGEROUS`/`ADMIN` tools (denied)

## Tool-specific exceptions

**Exceptions live in each tool's own documentation, not in this common policy body.**

This policy defines the common baseline. Tool-specific deviations are documented in each tool's own documentation with clear references back to this policy. Examples:

- **GitHub MCP**: `protected_branches` must be non-empty (an empty value is rejected at config load); an empty `path_denylist` is the registered ADR-004 exception (rationale pending) (documented in `mcp_05_01_access-control-and-allowlists.md`).
- **Git MCP**: `GitConfig.protected_branches` must be non-empty (an empty value is rejected at config load) and `git_ref_validation.validate_protected()` enforce a protected-branch policy for checkout, pull and push, including the implicit-target case. Force Push is prevented by the write-ref allow-list (`git_ref_validation.validate_ref_allowlist()`), which rejects refspec forms such as a leading `+` or `:` in `branch`, not by the absence of a `force` parameter (ADR-012 Decision Details #2 and #3). Dirty-Worktree/Detached-HEAD guards and postcondition verification are implemented, and the postconditions cannot be bypassed. Verification: `test_git_security_compliance.py` (protected-branch denial, dry-run precondition handling, postcondition bypass prevention).
- **Shell MCP**: `approval_shell_safe_prefixes` gates the executable, and an agent-side safe-shape rule decides subcommand and flag acceptability, so only listed `shell_run` command shapes are auto-approved (deny by default otherwise; `git` is not in the shipped list because it can run programs named in the repository's git configuration, see `agent_06_02_tool-execution-and-approval-approval.md`); interpreters and test runners always take the approval prompt (documented in `mcp_04_02_file-write-file-delete-shell.md`)

Tool-specific docs must include a "See also: `security_02_high-risk-tool-common-policy.md`" reference.

## Keywords

- security
- policy
- high-risk-tools
- path-traversal
- approval
- audit
- symlink-traversal
