---
title: "MCP Security and Safety Model: Access Control, Paths, Repos and Allowlists"
area: mcp
tags:
  - mcp
  - security
  - safety-model
  - access-control
related:
  - mcp_00_document-guide.md
  - mcp_05_02_auth-profiles-and-sandboxing.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - mcp_05_04_mdq-rag-boundary.md
  - mcp_05_05_mdq-enforcement-and-lockdown.md
  - security_02_high-risk-tool-common-policy.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_04_05_git.md
---

# MCP Security and Safety Model: Access Control, Paths, Repos and Allowlists

- Server Catalog → [mcp_04_01_web-search-file-read-github.md](mcp_04_01_web-search-file-read-github.md)

## Purpose

To document a common security model across servers. It covers access control, allowlist/denylist patterns, fail-open vs fail-closed policies, sandboxing, output restrictions, risk tiers, and notes on AI safety.

---

## Per-Server Access Control

| Server | Control Mechanism | Default Policy |
|---|---|---|
| file-read-mcp | `allowed_dirs` | Path jail restricted to configured directories |
| file-write-mcp | `allowed_dirs` (write) | Path jail restricted to configured directories |
| file-delete-mcp | `allowed_dirs` | Path jail restricted to configured directories |
| github-mcp | `allowed_repos` | Fail-closed (empty = all repository access denied, reads and writes) |
| shell-mcp | `command_allowlist` + `shell_cwd_allowed_dirs` | Deny-all (both are empty by default) |
| cicd-mcp | `repo_allowlist` + `workflow_allowlist` | Both: fail-closed; entries are compared as canonical values |
| git-mcp | `allowed_repo_paths` + `read_only` | Fail-closed (empty paths = all denied); `read_only=true` |
| mdq-mcp | `allowed_dirs` | Fail-closed (default `[]` = all denied); raises `MdqAuthorizationError` |

---

## Control API Authorization

- The control paths (`/v1/call_state/{key}` and its `/reconcile` subpath, see
  [mcp_02_01_endpoints-and-transport.md](./mcp_02_01_endpoints-and-transport.md)) authenticate with a dedicated Bearer
  credential: the server's own `[control]` table (`MCP_<NAME>_CONTROL_TOKEN`) and the Agent's `control_auth_token`. The
  two are separate credentials from the tool token.
- A tool token is rejected on control paths and a control token is rejected on tool paths. Control paths are answered by
  the control middleware, which runs before tool authentication, so the two credentials never accept each other's requests.
- Fail-closed rules: an unset or empty control token closes only the control paths with 401. Tool authorization keeps the
  semantics of [ADR-017](../10_adr/adr_02_03_017_mcp-authentication.md) INV-03 — an empty, missing, or wrong tool token
  still denies the request, and accept-all is not a supported mode. Loopback binding is unchanged.
- Control responses are structured evidence only: closed-vocabulary values and opaque identifiers. A caller cannot obtain
  raw tool result text, arguments, credentials, signed URLs, raw exceptions, or internal paths through the control API.
- Definitions: `scripts/mcp_servers/control_api.py`; the middleware registration order that gives control paths precedence
  is in `scripts/mcp_servers/server.py`.

---

## Path Control

### `allowed_dirs` (File Servers)

- All paths are resolved via `Path.resolve()` before comparison (eliminating `../` and symbolic links).
- Access outside `allowed_dirs` returns HTTP 403.
- An empty list denies all access (fail-closed).

### `allowed_repo_paths` (git-mcp)

- One normalization owns the path form for this allowlist: `normalize_path()` in `scripts/mcp_servers/git/repository_state.py`. Config load is the only validation point, and it is where the rule is applied: each entry is put through that normalization, a leading `~` expands to the server user's home directory, and the stored value is the canonical absolute path. A relative or otherwise non-canonical entry, a duplicate of an earlier entry, or an entry whose path does not exist at config load is refused at load, and the error names the field path and the rule, never the configured value.
- The stored canonical value is read, not re-normalized, by the four stages that act on this list: config load (the validation point), the security posture, the tool-availability report, and the request-time containment check. The caller-supplied `repo_path` is resolved with `Path.resolve()` (which removes `../` and symbolic links) and put through the same normalization before component-aware containment, so the request-time guard compares the same form the load rule produced.
- Empty denies all repository access (fail-closed); all git tools are reported disabled with reason `allowed_repo_paths is empty`.
- `read_only` (default true) disables the write tools; `protected_branches` rejects write tools on matching branches and must also be non-empty (an empty or absent value is rejected at config load); see [mcp_04_05_git.md](./mcp_04_05_git.md).

---

## Repository Control

### `allowed_repos` (github-mcp)

- Empty denies all repository access (fail-closed), reads and writes included; otherwise only listed repositories are allowed. The check runs inside `_get_repo()` (`github_service_security.py`) before the first API call, so a repository-scoped read (`get_file_contents`, `list_issues`, `get_issue`, `list_pull_requests`, `get_pull_request`, `list_branches`, `list_commits`, `get_commit`) is refused with `GitHubAuthorizationError` before GitHub is contacted.
- Applies to every repository-scoped operation: reads, and every write (branch, file, issue, comment, and pull request create/update/merge, plus delete and push). The tool list is owned by [mcp_01_tool_ownership_matrix.md](mcp_01_tool_ownership_matrix.md).
- Repository identity is one canonical key: `Owner/Repo` and `owner/repo` are the same key, the lowercase form, and it is what the guard compares, what the API slug carries, what the authorization error names, and what the audit record writes. Input that is already canonical is unchanged. An allowlist entry that is not in canonical form is reported at the guard instead of silently matching nothing (`shared/repo_identity.py`).
- Search tools are scoped at query-construction time. With `allow_global_search=false` (the default) `_resolve_search_query()` adds a `repo:` qualifier for every allowlisted repository, and a caller `repo:`/`org:`/`user:` qualifier naming something outside the boundary is rejected before the API call. `allow_global_search=true` is an explicit opt-in to global search and the posture reports it as `server.global_search=warning`.

### `repo_allowlist` (cicd-mcp)

- Empty denies all (fail-closed).
- Entries are normalized with the shared `owner/repo` policy above: the guard compares the request value and the stored entries as canonical keys, so an entry that differs from the request only by case matches. An entry the canonicalizer rejects is reported at the guard instead of silently matching nothing.
- An allowlist larger than the hard maximum is rejected at config load, so the server never starts with an unbounded entry set.

### `allowed_remote_urls` (git-mcp)

- Empty denies all remote operations (fail-closed).
- Entries are compared as canonical identities, not as written strings: the remote's current URL and each entry are put through the same canonical identity form (owned by `format_output.py::remote_identity()`), so spellings of one remote match — scheme and host are read case-insensitively, a scheme's default port and a trailing `/.git` are not part of the identity, user information is not part of it, and the SCP-like `user@host:path` form is the same identity as the equivalent `ssh://` URL. The identity form is the single comparison the authorization boundary uses, so no stage compares the raw text.
- Accepted forms are `https://` and `ssh://` only. A `file://` URL and a schemeless local path are refused at authorization, and an entry in a refused form never matches, so the boundary stays fail closed. The reason for the refusal is that a local path can point outside `allowed_repo_paths`: a remote allowlist cannot authorize a location the path allowlist would deny, so accepting a filesystem form would create a second, weaker boundary for the same access.
- Credentials never enter the comparison, and a refusal reports the redacted URL rather than the configured or raw value.

---

## Branch and Path Denylists (github-mcp)

### `protected_branches`

- fnmatch patterns (for example `main`, `release/*`); applies to write operations targeting a matching branch. Must be non-empty; an empty or absent value is rejected at config load. An omitted `branch=""` resolves the default branch via the API before checking.
- A match always raises `GitHubAuthorizationError` (`_assert_allowed_branch`). No approval flow can override it: Agent-layer approval and github-mcp's `protected_branches` are independent layers.

### `path_denylist`

- fnmatch glob patterns (for example `.github/**`, `Dockerfile*`); applies to `github_create_or_update_file`, `github_push_files`, and `github_delete_file`. Empty (default) allows all paths — the registered ADR-004 exception (rationale pending in ADR-004 Group 1); it is the only empty safety list permitted to relax a boundary.
- A matching change (for example to GitHub Actions workflows or Docker files) is blocked regardless of approval status.

### `allow_force_push`

- Default `false`. It only controls whether `merge_method="rebase"` can be used with `merge_pull_request` (`scripts/mcp_servers/github/github_service_pull_requests.py`); if `false`, rebase merges are rejected with `GitHubAuthorizationError`.
- Keep `false` in production: rebase merging rewrites history and can disrupt team collaboration. github-mcp has no tool that executes a force-push itself. A legitimate force-push (ref update) must not be enabled through this setting; use the GitHub UI with appropriate permissions.

### `require_pr_review`

- Default `true`. `github_merge_pull_request` rejects the merge with `GitHubAuthorizationError` unless the pull request has at least one `APPROVED` review. If `false`, a pull request can be merged without an approved review (subject to other protections).
- It does not control direct commits: writes targeting a branch matched by `protected_branches` are rejected by `protected_branches`, independent of this setting. Keeping mainline branches out of direct writes is the job of `protected_branches`.

---

## Command Allowlist (shell-mcp)

- `command_allowlist` matches the base name of `argv[0]`; empty denies all commands (fail-closed).
- An allowlisted base name is permitted only when it also has an argument-shape contract entry; an entry with no contract entry is denied, so an allowlist entry is not by itself permission to execute. The contract itself is defined once in the Execution contract of [mcp_04_02](./mcp_04_02_file-write-file-delete-shell.md#shell-mcp).
- If `shell_cwd_allowed_dirs` is empty, all `cwd` values are denied.
- Allowlist-contract drift is reported at startup: the check `server.allowlist_contract_coverage` reports `failed` when an allowlist entry has no contract entry, so the disagreement is observable before the server binds its port (see the startup-validation table in [mcp_05_03](./mcp_05_03_fail-open-fail-closed-and-risk-tiers.md)).

### Environment Variable Filtering

The order of command, argument-shape, working-directory, environment, sandbox, and execution-user checks, including how `req.env` is filtered and how credential-shaped variables are removed, is defined once in the Execution contract of [mcp_04_02](./mcp_04_02_file-write-file-delete-shell.md#shell-mcp).

---

## Workflow Allowlist (cicd-mcp)

**Policy: fail-closed.** If `workflow_allowlist` is empty, all workflow trigger requests are rejected with a `CicdAuthorizationError`. This is consistent with `repo_allowlist`.

`trigger_workflow` compares the request's `workflow` value with the entries as canonical identifiers produced by `canonical_workflow_id()`, so both identifier forms reach the same entry: a workflow file name such as `ci.yml` (not a repository path) and a numeric workflow id. The checked-in configuration uses the file-name form. A value the canonicalizer rejects — a path separator, percent-encoding, or a wildcard — is denied, and an entry with a rejected form is reported at startup by `server.workflow_pattern_valid` as unreachable configuration rather than rewritten. An allowlist larger than the hard maximum is rejected at config load, so the server never starts with an unbounded entry set.

An empty `workflow_allowlist` is reported by the cicd-mcp server process in two ways:

- **Server log:** `CiCdGuards.__init__` (`scripts/mcp_servers/cicd/cicd_service_guards.py`) logs a warning that all workflow triggers will be denied.
- **Security Posture:** `validate_cicd_security()` reports `server.workflow_allowlist` as `failed` with reason `allowlist_empty`, so cicd-mcp refuses to bind its HTTP port and Agent startup aborts. Each server validates its own settings; the Agent does not audit server configuration (see [ADR-004](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md)). The same function reports `server.github_credential` as `failed` with reason `auth_token_missing` when no effective credential is available for the write-capable start; the effective value is supplied by the credential module, so the posture function never reads the environment itself. `server.github_credential` is an added check id, and the posture contract allows extra checks beyond the required ones.

## Keywords

- mcp
- security
- safety-model
- access-control
- control-token
- call-state
- allowed-dirs
- allowed-repos
- allowed-repo-paths
- protected-branches
- path-denylist
- command-allowlist
- workflow-allowlist
- read-only
