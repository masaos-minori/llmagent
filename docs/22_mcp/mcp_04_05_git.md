---
title: "MCP Server Catalog: git-mcp"
area: mcp
tags:
  - mcp
  - server-catalog
  - git
related:
  - mcp_00_document-guide.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_04_02_file-write-file-delete-shell.md
  - mcp_04_03_rag-pipeline-and-cicd.md
  - mcp_04_04_mdq.md
  - security_02_high-risk-tool-common-policy.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - governance_03_issue-and-uncertainty-management.md
  - mcp_03_06_tool-runtime-availability-metadata.md
  - adr_02_03_012_mcp-git-server-side-write-enforcement.md
---

# MCP Server Catalog: git-mcp

Tool membership and risk tiers are owned by [mcp_01_tool_ownership_matrix.md](mcp_01_tool_ownership_matrix.md); tiers come from the `agent_safety_tier` declaration in the tool definitions under `scripts/mcp_servers/`. The git-mcp server does not determine or maintain tiers. Health response semantics common to all servers: [mcp_02_02](mcp_02_02_startup-modes-and-health.md).

## git-mcp

**Purpose:** Local git repository operations with two-stage safety guards.
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/git_mcp_server.toml` (defaults are owned by this file)
**Authentication:** No GITHUB_TOKEN required; uses local git credentials. Calls to the server itself are authenticated with the Bearer `auth_token` (resolved from `MCP_GIT_AUTH_TOKEN`), which must match the Agent-side `[mcp_servers.git]` entry.
**Remote authorization:** `allowed_remote_urls` lists the remote identities that `git_pull` and `git_push` may use. A URL is compared through the canonical identity `format_output.py::remote_identity()`, which accepts only the `https://` and `ssh://` forms: scheme and host are lowercased, the scheme's default port is dropped, a trailing `/.git` and trailing slashes are removed, user information is discarded so no credential enters the comparison, and the SCP-like `user@host:path` form is read as an `ssh://` URL. Equivalent spellings of one remote therefore match, and a `file://` URL or a schemeless local path is not an accepted form and is refused. The list is fail-closed: an empty list denies every remote, and an entry that is not an accepted form never matches. It does not affect which tools are enabled, so `git_pull` and `git_push` stay listed but reject every call until a remote URL is added.

All tools are `config_dependent: true`. The write tools (`git_add`, `git_commit`, `git_checkout`, `git_pull`, `git_push`) are blocked when `read_only=true`. The write tools except `git_pull` support `dry_run`; `git_pull` declares `preview_capability: none` and its request model has no `dry_run` field. `CallToolRequest.validate_args()` runs the model registered for the tool name, and `scripts/mcp_servers/git/git_tools.py` registers every Git request model at import, so a `dry_run` argument sent to `git_pull` is a `validation_error` rejection that never reaches the pull pipeline. `git_pull`'s approval preview is the Agent's static masked preview, and no tool execution runs before approval.

### Availability metadata

`/v1/tools` reports `enabled`/`disabled_reason` per tool ([mcp_03_06](mcp_03_06_tool-runtime-availability-metadata.md)). Precedence when several conditions could disable a tool:

1. `allowed_repo_paths` empty: every tool is disabled (reason `"allowed_repo_paths is empty"`), regardless of other settings.
2. `read_only=true`: only write tools are disabled (reason `"read_only=true"`).

A disabled tool called via `/v1/call_tool` returns `Tool disabled: <reason>`.

### Configuration semantics

- `allowed_repo_paths`: fail-closed; empty rejects all. Config load is the single validation point for this list: each entry is put through the one normalization (`repository_state.py::normalize_path()`, which expands a leading `~` to the server user's home directory), and the stored value is the canonical absolute path that the posture, availability, and request-time checks read, so no later stage re-normalizes it. A relative or non-canonical entry, a duplicate of an earlier entry, or a path that does not exist at config load is refused at load, and the error names the field path and the rule, never the configured value. The caller's `repo_path` is resolved through the same normalization and checked for component-aware containment under a configured entry.
- `read_only`: unless explicitly set to false, write tools are disabled. The availability reason is `read_only=true`, reported at `/v1/call_tool` with the audit `error_code` `tool_disabled`; the write guard in `git_security.py` reports the same condition as `read_only_denied`, while `GitService._validate_repo()` still returns the message text for a direct service call.
- `protected_branches`: branch names protected against write tools (see Protected branch authority); required, must be non-empty — an empty or absent value is rejected at config load.
- `allow_detached_head`: when true, the detached-HEAD precondition is skipped for non-dry-run write calls; the default is fail-closed.
- `pull_timeout` / `push_timeout`: optional per-operation timeout (seconds) for `git_pull`/`git_push`, applied inside the `git` subprocess call. When the deadline fires the child's process group is stopped by the bounded sequence in `format_output.py::_terminate_group`: `SIGTERM`, the `termination_grace_seconds` grace window, `SIGKILL` escalation, and the `final_wait_seconds` bounded final wait. The step that confirmed the stop is recorded as data, not inferred from text, and reaches the call boundary through `WriteOutcomeError`. The reported outcome is the reconciliation decision, not a fixed label: `termination_unconfirmed` with `postcondition_unverifiable` when the bounded final wait could not confirm the stop, otherwise the verdict the reconciliation attributed, with `outcome_unknown` as the fallback when the verdict passed and attributed nothing. Unset means no deadline.
- `max_log_entries` limits `git_log`; the `git_log` `inputSchema` `max_entries` has its own default. `git_show` output is truncated at a fixed character limit.
- `/health`: `dependencies.git` reports `git` not found in PATH (degraded, HTTP 503).
- Audit: Git appends one record per audited call through the audit client to the single audit store, like github-mcp, shell-mcp, and file-delete-mcp; there is no configured audit path. A refused append is counted through the shared best-effort counter and reported on `/health` as `audit_failure_count`; it is not propagated.

### Request schemas

Each tool's `inputSchema` is generated from its request model by `build_input_schema()` in `scripts/mcp_servers/request_contract.py`, so the model is the single source for what clients see: field descriptions, required fields, defaults, and the validation keywords the model declares (`additionalProperties: false` from `extra="forbid"`, `minItems` on `git_add` `paths`, `minLength` on `git_commit` `message`, `minimum`/`maximum` on `git_log` `max_entries`). The same model is what the boundary enforces: `CallToolRequest.validate_args()` runs the handwritten validator registered for the tool name in `scripts/mcp_servers/tool_validators.py`, then the request model `scripts/mcp_servers/git/git_tools.py` registers under that name at import, so the published schema and the call boundary check the same set. The handwritten validators for `git_commit` and `git_push` stay registered and run before the model, so a call that fails one keeps its handwritten message. A rejected call reports the `validation_error` code, which is what a rejected envelope, a model rejection, a repository-path validation failure, or a registered validator produces. Only presentation-only `title` keys are removed from the generated schema.

### Implementation Notes

- All five write tools share one path through `GitService._run_tool()`: `_validate_repo()` checks `allowed_repo_paths` and then the `read_only` guard, and the call runs through `WriteProtectionPipeline` (authorization, preconditions, HEAD re-check, execution, postcondition). `git_checkout`/`git_pull`/`git_push` additionally run `validate_ref_allowlist()` and `validate_protected()` on `branch` (and `validate_remote()` on `remote` for pull/push) before the pipeline. There is no Forced-Checkout rejection; pull-strategy enforcement is the fast-forward-only contract stated in the `git_pull` policy section. Force Push is prevented by the `branch` allow-list (it rejects refspec forms such as a leading `+` or `:`); the absence of a `force` field is a supporting fact, not the control (ADR-012 Rationale). Enforcement points: `git_service.py`, `git_ref_validation.py`, `repository_state.py`, `write_protection_pipeline.py` under `scripts/mcp_servers/git/`.
- `git_commit` raises `GitPolicyError("denied", "nothing staged to commit")` if `dry_run=false` and nothing is staged. This is a policy rejection, not a server error: `/v1/call_tool` returns HTTP 200 with `is_error=True`, and the audit `outcome` is `"rejected"` with `error_code` `denied`.
- Repositories are opened with `search_parent_directories=False`, so `repo_path` must be the repository root (the directory containing `.git`); a subdirectory yields a `GitServiceError` wrapping `git.InvalidGitRepositoryError`.

## Write protection policy

See also: `security_02_high-risk-tool-common-policy.md` Layered protection model for the general framework this section instantiates.

### Purpose

Agent-side approval confirms user intent; it does not verify that a `git_checkout`/`git_pull`/`git_push` call is technically safe. Git MCP MUST enforce its own technical constraints independently of Agent-side approval. This section states the current enforcement behavior.

### Common guard

`git_server.py::call_tool` rejects a disabled tool (`tool_disabled`, reason `allowed_repo_paths is empty` or `read_only=true`) before anything else, then validates the arguments (`validation_error`), resolves `repo_path` with `Path.resolve()` and checks component-aware containment in `allowed_repo_paths` through the single path normalization (`path_not_allowed`; symlink- and traversal-based escapes are rejected), and then confirms that the resolved path exists, is readable, and is a Git repository (`validation_error`). `GitService._validate_repo()` repeats the allowlist check (`path_not_allowed`) and rejects write tools when `read_only` is true (`read_only_denied`). These checks cover all five write tools uniformly. Additionally, `WriteProtectionPipeline` (`scripts/mcp_servers/git/write_protection_pipeline.py`) runs `RepositoryState.verify_authorization()` (protected destination and ref validity) and `RepositoryState.verify_preconditions()` (both in `scripts/mcp_servers/git/repository_state.py`), a HEAD-identity re-check, and `RepositoryState.verify_postcondition()` around the mutating call. The pipeline captures two snapshots per write request: the pre-operation one the caller passes in, and a fresh post-operation one taken inside the per-repository lock, so Stage 7 compares two distinct states. Each write runs inside that pipeline on a worker thread (`asyncio.to_thread`) rather than on the event loop, so `/health` and read tools stay responsive while a slow `git_pull`/`git_push` is in flight; the pipeline also holds a per-repository serialisation lock, so writes to the same repository are ordered one at a time. Network writes carry a configurable per-operation deadline — `git_pull`/`git_push` run the mutating `git` call as a subprocess in its own process group (`format_output.py::_run_git_write`, `start_new_session=True`) and terminate that group with the bounded sequence when `pull_timeout`/`push_timeout` elapses — while local writes (`git_add`/`git_commit`/`git_checkout`) run without one. The deadline is applied inside the subprocess call rather than at the async boundary: a synchronous worker-thread call has no cancellation point, so an `asyncio.wait_for` timeout would leave the thread running the write past the deadline. A pull or push stopped by the deadline is reconciled inside the same per-repository lock, before the lock is released, so a reconciled timeout outcome cannot be observed by a racing writer.

### Command-specific guard status

Git MCP enforces command-specific guards for `git_checkout`, `git_pull` and `git_push` independently of Agent-side approval (see ADR-012 in `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`).

- **Protected branch**: the decision is made on the operation destination, not on the current branch (see Protected branch authority). `git_ref_validation.validate_protected()` rejects early, and `RepositoryState.verify_authorization()` is the authoritative check.
- **Ref validation**: write tools validate `branch` with `git_ref_validation.validate_ref_allowlist()`, an allow-list equivalent to `git check-ref-format --branch`. It rejects `+`, `:`, `^`, `~`, `?`, `*`, `[`, backslash, `..`, `@{`, whitespace, control characters, values starting with `refs/`, and `HEAD`. Read tools (`git_log` `branch`, `git_diff` `commit`, `git_show` `ref`) use `git_ref_validation.validate_ref()`, which rejects only a leading `-`, so `git_show`'s default `ref="HEAD"` and tag refs keep working.
- **Remote validation**: `git_pull` and `git_push` validate `remote` with `git_ref_validation.validate_remote()`, which rejects a leading `-` and any value outside the `[A-Za-z0-9._-]+` pattern. The remote URL is additionally gated by `allowed_remote_urls`.
- **Not provided**: Forced-Checkout rejection. Force Push is prevented by the `branch` allow-list above, which rejects refspec forms such as a leading `+` or `:`; the absence of a `force` field is not itself the control (ADR-012 Rationale).
- **Pull strategy**: enforced as fast-forward only. `format_output.py::_run_git_write()` states the strategy with explicit command-line configuration (`-c pull.rebase=false -c pull.ff=only`), so the repository's or environment's ambient `git` configuration cannot select one, and the apply step is `git merge --ff-only` after an explicit fetch. Fast-forward eligibility is decided from the exit status of `git merge-base --is-ancestor HEAD <remote>/<branch>`, never from `git` message text; when HEAD is not an ancestor of the authorized remote's ref, the call is refused as `GitPolicyError` with `non_fast_forward` and the apply step never runs.

`git_status`, `git_branch`, `git_add`, and `git_commit` take no ref argument.

### `git_checkout` policy

`verify_preconditions()` rejects a dirty worktree for `git_checkout` and `git_pull` only (the pipeline passes `ignore_dirty` for every other write tool) and a detached HEAD for every write tool (unless `allow_detached_head`/`dry_run` apply). There is no distinction between branch checkout and path checkout, no Forced-Checkout rejection, and no submodule-side-effect handling.

### `git_pull` policy

Before any mutating call, the remote's current URL is resolved and its canonical identity must appear in `GitConfig.allowed_remote_urls` (an empty list denies all; a refused remote is reported as `remote_not_allowed` with the redacted URL, never the raw URL, in the detail). Authorization runs before any subprocess call, so a refused remote is never contacted. The tool then runs one explicit `git fetch` of the authorized remote and applies the result with `git merge --ff-only`, both through `format_output.py::_run_git_write()`, which runs each call in its own process group so the configured deadline can terminate the whole group. The pull strategy is stated on the command line with `-c pull.rebase=false -c pull.ff=only`, so ambient `git` configuration cannot select a strategy. Fast-forward eligibility comes from the exit status of `git merge-base --is-ancestor HEAD <remote>/<branch>` (`format_output.py::_fast_forward_ancestor`), not from message text; when HEAD is not an ancestor of the fetched ref, the call is refused as `GitPolicyError` with `non_fast_forward` and the apply step never runs. `verify_preconditions()` applies the same dirty-worktree/detached-HEAD guard as all write tools. A non-zero exit of a fetch or merge step is whatever `git`'s own failure produces, wrapped into `GitServiceError`; `verify_postcondition()` reads the captured conflict and merge-state facts, which under this contract can only be a conflict state the repository already held before the call.

### `git_push` policy

`GitConfig.protected_branches` is enforced (see Protected branch authority). `git_ref_validation.validate_ref_allowlist()` rejects refspec forms in `branch` (a leading `+`, `:`, or a `refs/` prefix) before any GitPython call, so Force Push, ref deletion, and multiple-ref pushes cannot be expressed through this tool. This allow-list is the control; the absence of a `force` field in `GitPushRequest` and the absence of `--force` in `format_push()` are supporting facts, not the control. The remote's current URL must appear in `GitConfig.allowed_remote_urls` before the push runs (the same gate as `git_pull`). `format_push()` runs `git push` through `_run_git_write()` and then reconciles the write through `reconcile_write()`, the package's one reconciliation component: it queries the requested remote — the name the caller was authorized for — for the pushed branch through one bounded query (`query_remote_ref_shas()`), so a tracking ref captured under another remote is never evidence, and compares the answer with the HEAD captured in the pre-operation snapshot. The query runs under the configured query window the model computes from the timeout plus the two termination windows (`GitConfig.query_window()`, `scripts/mcp_servers/git/git_models.py`), so a remote that does not answer cannot hold the per-repository lock past the caller's envelope. `verify_postcondition()` delegates the push check to the same component. A non-zero `git push` exit raises `GitServiceError` (HTTP 500), which Stage 6 propagates unchanged, so a push that `git` itself reports as failed is an execution error rather than a Stage 7 rejection.

### Protected branch authority

`GitConfig.protected_branches` (a `list[str]`, configured via `git_mcp_server.toml`) is the policy source. The policy source cannot be empty at runtime: `GitConfig.load()` rejects an empty or absent `protected_branches` as a load error. The decision is made by one authoritative Stage 3 check plus a pre-pipeline early-rejection layer:

- Authoritative Stage 3 check: `RepositoryState.verify_authorization()` (taking `tool_name`/`requested_branch`/`protected_branches`), called by `WriteProtectionPipeline.run()` at Stage 3, compares the operation **destination** — `req.branch` for `git_pull`/`git_push`, the switch target for `git_checkout`, current HEAD for `git_add`/`git_commit` — against `GitConfig.protected_branches`, read through the single branch form (`git_ref_validation.normalize_branch_name()`, normalized to `refs/heads/<name>` and compared case-insensitively). It is the single authoritative check: a protected destination is rejected even if the pre-pipeline check is bypassed. The rejection carries `protected_branch_denied`, and the detail names the actually rejected destination, not a fixed string.
- Pre-pipeline early-rejection layer: `git_ref_validation.validate_protected()` runs before the pipeline as defense-in-depth, comparing the same destination through the same branch form and reporting `protected_branch_denied` with the actually rejected branch name in the detail. It rejects an empty branch as `validation_error`, which is unreachable for `git_pull`/`git_push` because `branch` is required in their schemas.

Consequence: `git_checkout` away from a protected branch (target = unprotected) is allowed; only checkout *into* a protected branch is rejected.

Unlike GitHub MCP's `protected_branches` (a distinct, unrelated setting on `GitHubConfig`), which supports fnmatch patterns, the git-mcp list has no pattern support; the two settings MUST NOT be assumed equivalent.

### Approval level

`git_checkout`/`git_pull`/`git_push` are `WRITE_DANGEROUS`-tiered tools: their effective risk follows from the tier mapping (`medium`) plus the escalation conditions (protected paths, high-risk branches), which raise them to `high` when matched — see `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`.

### Condition codes

Rejections are reported as a code plus human-readable detail, rendered as `<code>: <detail>`. The code set is the git subset of the closed execution-code vocabulary stated in [mcp_02_03_audit-logging-and-errors.md](mcp_02_03_audit-logging-and-errors.md); the subset lives in `scripts/mcp_servers/git/errors.py` (`GIT_DOMAIN_ERROR_CODES`) as members of the shared vocabulary source `scripts/shared/error_codes.py`. The response code and the audit `error_code` are read from the same typed rejection, so the two never disagree, and the message text is detail only: clients and tests read the code, not the text. A detail never carries a credential, and a remote detail carries the redacted URL.

Codes git-mcp reports, with the condition each names:

| Code | Condition |
|---|---|
| `validation_error` | argument validation; an empty branch; an invalid write-tool ref or remote name; an option-like ref on a read tool; and a repository path that does not exist, is not readable, or is not a Git repository at the call boundary |
| `path_not_allowed` | `allowed_repo_paths` is empty, or `repo_path` is not contained under a configured root |
| `tool_disabled` | a call to a tool disabled by the availability precedence |
| `read_only_denied` | a write tool under `read_only=true` |
| `protected_branch_denied` | the operation destination is a protected branch (the detail names the actually rejected destination, read through the single branch form) |
| `refspec_not_allowed` | a refspec form in `branch` for a write tool |
| `remote_not_allowed` | the remote's identity is not in `allowed_remote_urls`, or its form is not one of the accepted forms |
| `dirty_worktree_denied`, `detached_head_denied` | `verify_preconditions()` |
| `postcondition_unverifiable`, `postcondition_mismatch` | `verify_postcondition()` (`pull` unresolved merge conflicts or a merge/rebase still in progress, `add` nothing staged, `commit` HEAD unchanged or author mismatch, `checkout` branch mismatch, `push` remote-tracking ref mismatch) |
| `non_fast_forward` | the `git_pull` apply is refused because HEAD is not an ancestor of the authorized remote's fetched ref, decided from `git merge-base --is-ancestor` exit status |
| `denied` | the generic code for a policy rejection with no more specific code, currently `git_commit` when nothing is staged |

`timeout` is a member of the git subset that this package does not report: a `git_pull`/`git_push` deadline that fires is recorded as the write outcome `outcome_unknown` rather than a code. `non_fast_forward` is reported, because the fast-forward-only contract above is what decides the condition. A non-zero `git push` exit is an execution error (`GitServiceError`, HTTP 500), not a policy rejection. `git_checkout` also rejects a branch mismatch from `format_checkout()` under `postcondition_mismatch`. A config-load refusal is not one of these codes: it is `ConfigFieldTypeError`, which names the field path and the rule, not the value.

### Postcondition verification: implemented

`RepositoryState.verify_postcondition(post_state, tool_name, requested_branch)` (`scripts/mcp_servers/git/repository_state.py`) implements one Stage 7 check per write tool, evaluated against the fresh post-operation snapshot. It returns a structured `PostconditionResult(ok, message, condition, outcome)`. Every check reads only the facts `RepositoryState.snapshot()` captured at snapshot time, never the `post_state._repo` handle, so a closed or absent handle cannot change a verdict:

- `git_pull`: the reconciliation component's conflict and merge-state verdict — the captured `unmerged_entry_count` must be zero, and neither `merge_in_progress` nor `rebase_in_progress` may be true. Under the fast-forward-only contract the tool's own apply cannot leave a conflict or merge state, so this check is the verdict on a state the repository already held before the call; the remote-ref match is the `git_push` check, not this one.
- `git_add`: the captured `staged_entry_count` must be greater than zero.
- `git_commit`: post `head_commit_hexsha` must differ from `head_commit_hexsha` captured at the pre-operation snapshot, and the captured `head_commit_author` must match the repository's configured `user.name`. Reading HEAD lazily through the pre-state handle would return the live post-operation repository and could never detect an unchanged HEAD, which is why the value is captured at snapshot time.
- `git_checkout`: the captured post-state `active_branch` must equal `requested_branch`, compared through `_normalize_branch_name()`; an empty `requested_branch` is not checked. A detached post-state is not rejected here, because `allow_detached_head` is not available at Stage 7 and a no-op checkout onto the branch already checked out is legitimate; the exact branch-name match is also enforced inside `format_checkout()` (`scripts/mcp_servers/git/format_output.py`), which holds the request.
- `git_push`: `reconcile_write()` queries the requested remote for `requested_branch`'s ref through the bounded query and requires the answer to equal the expected SHA, the HEAD captured at the pre-operation snapshot, compared through `_normalize_branch_name()`. When `requested_branch` is empty the captured post-state active branch is used. A missing remote, an unanswerable query, or an unreadable HEAD is the `postcondition_unverifiable` evidence gap, not a pass; a remote with no ref for the branch is `confirmed_not_applied`, and an answer that contradicts the expected SHA is `postcondition_mismatch`.

Per-tool evidence set, captured once at snapshot time: `git_add` — `staged_entry_count` plus the dirty flag; `git_commit` — `head_commit_hexsha`, `head_commit_author`; `git_checkout` — `active_branch`; `git_pull` — `unmerged_entry_count`, `merge_in_progress`, `rebase_in_progress`; `git_push` — the per-remote `remote_ref_shas` map. A fact that could not be read at snapshot time is captured as `None` and reads as the `postcondition_unverifiable` condition with the `outcome_unknown` outcome, because no fact proves non-application. Stage 7 is skipped for a dry run, which performs no write. The method is called from `WriteProtectionPipeline.run()` (`scripts/mcp_servers/git/write_protection_pipeline.py`) before returning a success result.

Stage 7 runs after the mutating call (Stage 6) has finished, so a Stage 7 failure shows that the expected post-state was not observed; the attributed outcome is decided from the same captured facts the failure reads, not from a fixed label. A failure whose evidence proves the state is unchanged — nothing staged for `git_add`, an unchanged HEAD commit for `git_commit`, HEAD still on the pre-operation branch for `git_checkout`, a tracking ref still at its captured value for `git_push` — keeps `confirmed_not_applied`, the vocabulary's replay-safe value. A failure whose evidence shows a change that contradicts the expectation — a commit landed with the wrong author, a pull that left unmerged entries, a checkout onto a branch nobody requested, a push whose tracking ref moved elsewhere — reports `outcome_unknown`, a member of `NO_AUTO_RETRY_OUTCOMES`, because automatic replay must not treat a possible application as safe. A missing or unreadable captured fact reports the `postcondition_unverifiable` condition with `outcome_unknown`; a captured fact that contradicts the expectation reports `postcondition_mismatch`. The two condition names are members of the closed code set (`scripts/shared/error_codes.py`) and reach the audit record's `error_code` and the client response's `error_code`. An execution timeout at Stage 6 reports `outcome_unknown` instead. Proven by `tests/mcp_servers/git/test_git_write_postconditions.py` (`test_fails_when_nothing_is_staged`, `test_fails_when_head_does_not_advance`, `test_fails_with_unknown_outcome_when_the_author_is_wrong`, `test_fails_when_head_stays_on_the_original_branch`, `test_fails_on_unmerged_blobs`, `test_fails_when_the_remote_ref_differs_from_local_head`, `test_closed_handle_before_postcondition_still_rejects`).

The five Git write tools declare `never`, so an expired lease, an interrupted attempt, or a degraded store never authorizes automatic re-execution of a Git write. A new attempt is allowed only after reconciliation evidence proves `confirmed_not_applied`, and that proof can come only from a fresh call's Stage 7 postcondition check.

### Audit

`git_server.py::call_tool` appends exactly one record per authenticated call through the `AuditEmission` guard in `scripts/mcp_servers/audit.py`, from the single `finally` emission, so no branch can return before the record is written: the path covers a disabled tool, an argument-validation rejection, a policy rejection, a landed write, an unexpected exception raised during dispatch, and a failing post-snapshot. Completion-audit failures are reported as the audit-write failure policy states in `mcp_02_03_audit-logging-and-errors.md`, so a landed write whose completion record was refused is reported as `applied_audit_failed` rather than as a plain success. On a dispatched call, `target` is the identity `audit.py::path_identifier()` produces for the resolved repository path: the path relative to the authorized root that textually contains it, or the same 16 hex characters used for a hashed value when no configured root contains it, because the record contract refuses a raw absolute path in any carried value. `pre_condition`/`post_condition` carry the serialized `RepositoryState` (path as that same identity, dirty flag, head type, active branch, untracked-file count, protected-branch flag, ref validity); for a write the serialized post-state is the pipeline's fresh post-operation snapshot, so the record shows the state the postcondition was checked against. On a path-resolution, path-containment, or repository-existence rejection, `target` is empty and `pre_condition`/`post_condition` are null. The record also carries `canonical_target`, the same identity `path_identifier()` computes from the resolved path, and, when the caller supplies a value, `requested_target` (the sanitized pre-resolution path), so requested and canonical targets can be correlated. Outcome values are `"ok"` (operation succeeded), `"error"` (operation failed with an exception), or `"rejected"` (operation rejected by a policy guard before execution). A write call can also carry a classified outcome from `scripts/shared/write_outcome.py`: `outcome_unknown` when the deadline fired before the write could be confirmed or when the Stage 7 evidence shows a change it cannot confirm as applied, `confirmed_not_applied` when Stage 7's captured facts prove the write did not land, and the failure's condition name — `postcondition_unverifiable` or `postcondition_mismatch` — in `error_code`. These values come from `WriteOutcomeError` (`scripts/mcp_servers/git/errors.py`), a `GitServiceError` subclass carrying `outcome` and `condition` that `GitService._run_tool()` raises with the values Stage 7 attributed, and the audit record is written before that exception is re-raised, so a write whose outcome cannot be confirmed still produces a record. The same pair reaches the client: the `WriteOutcomeError` handler returns HTTP 500 with `detail`, `error_code`, and `write_outcome`, so a caller cannot see a value the record does not have; the durable dedup row for the same call closes as `failed` with its `result_code` naming the handler rejection. `GitServiceError` raises HTTP 500 (internal server error), while `GitPolicyError` raises HTTP 200 with `is_error=True` (policy rejection, not a server error).


## Keywords

- mcp
- server-catalog
- git
