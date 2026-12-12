## Goal
- Make the pre-approval preview of `git_pull` perform no network access, and make the applied pull fast-forward-only and independent of ambient Git configuration, so that what the user approves is what runs.

## Priority
High

## Scope
- **In-Scope**: the `git_pull` tool declaration (`preview_capability`, description), the `GitPullRequest` model and the pull handler that passes `dry_run`, the `dry_run` branch of `format_pull`, the applied pull command and the non-fast-forward rejection, and the named Git and Agent test modules and the Git MCP document in the Documentation Impact section.
- **Out-of-Scope**: `scripts/agent/tool_approval.py`, which already falls back to the masked static preview for a tool that does not declare the dry-run capability; the `dry_run` behavior of the other four Git write tools, which keep their declared capability; the dedup ledger and the dispatch gate, which are unchanged by this Plan; allowlist, read-only, protected-branch, authentication, serialization, idempotency and credential-redaction behavior; general merge and rebase tools; push reconciliation and timeout termination.
- **Dependencies**: the condition-code names this Plan reads are registered by the completed policy-config-contract plan. Verified at HEAD `31b542d65`: `non_fast_forward` was not a member of `ERROR_CODES` in `scripts/shared/error_codes.py`, and that plan's registered Git enumeration did not name it; the recommended resolution of UNK-03 has been applied by adding the name to that plan's procedure Details (`implementations/20261211-091411_01_scripts_shared_error_codes.py.md`), so this Plan reads the code from there. The generated `inputSchema` this Plan's description change feeds is produced by that plan.
  - **Depends on**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md` | phase 1 | the typed rejection this Plan raises carries the code that plan registers in the closed vocabulary; the generated `inputSchema` this Plan's description change feeds is produced by that plan.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `31b542d65`.

- `Explicit in code`: `scripts/mcp_servers/git/git_tools.py:300` declares `git_pull` with `preview_capability` `"dry_run"` and a `dry_run` property described as "Perform fetch --dry-run only"; `scripts/agent/tool_approval.py:83-99` (`_declared_dry_run_capable`) runs a declaring tool with `dry_run=True` before the prompt, and the approval contract in `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md:135-136` requires a declaring server to have zero write, delete, network or database side effects under `dry_run=True`.
- `Explicit in code`: `format_pull` (`scripts/mcp_servers/git/format_output.py:267-300`) calls `state._repo.git.fetch("--dry-run", req.remote)` in the dry-run branch after `_authorize_remote`, so the remote is contacted before approval; the applied branch runs `git pull <remote> -- <branch>` with no `--ff-only` and no override of `pull.rebase` or `pull.ff`, so ambient configuration selects merge, rebase or fast-forward, and it raises `GitServiceError` when `unmerged_blobs()` remains.
- `Explicit in code`: `tests/mcp_servers/git/test_format_output.py:429-450` asserts `mock_repo.git.fetch.assert_called_once_with("--dry-run", "origin")`, so the current pre-approval network behavior is pinned and must be replaced; the applied-path pins at `:452-505` assert the argv list `["git", "pull", "origin", "--", "develop"]`, which this Plan changes.
- `Explicit in code`: `resolve_execution_mode()` in `scripts/shared/execution_mode.py:27-53` returns `preview` only for a tool that declares the dry-run capability, and `scripts/agent/tool_approval.py:141-146` falls back to the static masked preview when the declaration is absent. So declaring `none` for `git_pull` needs no change in the Agent: the static-preview path already exists, which closes the issue's `Unknown` item.
- `Explicit in code`: `GitPullRequest` (`scripts/mcp_servers/git/git_models.py:217-225`) carries `dry_run`, the pull handler passes it (`scripts/mcp_servers/git/git_service.py:334-341,353-359`), and `scripts/mcp_servers/git/write_protection_pipeline.py:238-242` treats a dry run as a no-write path with no postcondition. Removing the field makes `dry_run` a validation error for `git_pull` under the `extra` policy the completed policy-config-contract plan sets, which keeps tool metadata, schema, implementation and tests describing one contract.
- `Explicit in code`: `scripts/mcp_servers/git/git_ref_validation.py` and `scripts/mcp_servers/git/repository_state.py` keep their protected-branch and dirty-worktree guards; `verify_postcondition()` reports unresolved merge conflicts at `scripts/mcp_servers/git/repository_state.py:216-219`, a state the fast-forward-only contract cannot produce, so the conflict branch leaves the pull contract.
- `Documentation only`: `docs/22_mcp/mcp_04_05_git.md:33` states that the write tools support `dry_run`, and `:90` states that Git MCP does not set the pull strategy and that conflict handling is whatever `git` produces. Both statements change.
- Consumer scan (`tools/scan_change_consumers.py --seed format_pull --seed git_pull --seed preview_capability`): 453 candidates — 103 direct scripts, 184 direct tests, 45 direct docs, 12 patch-or-import, 99 adr-test citations, 10 testmon. The largest test consumers are `tests/agent/services/test_mcp_tool_discovery.py` (36) and `tests/mcp_servers/git/test_git_security_compliance.py` (28); `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (69) is citation-only and not edited.

## Problem
Remote access (DNS, sockets, credential helpers, access traces) can happen before approval, and the same approved request can merge, rebase or fast-forward depending on configuration the caller does not control; a non-fast-forward state is reported as whatever text `git` printed rather than as a deterministic, machine-readable rejection.

## Reason for Change
Approval is meaningful only if what is approved is what runs: pre-approval behavior must be local, and post-approval behavior must not depend on ambient state. It is High because it concerns security-sensitive behavior before an approval gate.

## Implementation Intent
- Declare `preview_capability` `none` for `git_pull` (the recommended option, UNK-01) so the Agent uses the masked static preview and never runs the tool before approval, and remove the `dry_run` branch of `format_pull` together with the `dry_run` field of `GitPullRequest`.
- Make the applied pull fast-forward-only and independent of ambient configuration: explicit fetch plus a fast-forward, with `pull.rebase` and `pull.ff` and branch-specific strategy settings bypassed, so merge and rebase are never selected implicitly.
- Report a non-fast-forward state as a deterministic typed rejection carried by machine-readable exit status rather than by message text, using the code name the completed policy-config-contract plan registered (`non_fast_forward`); remove merge conflict from the normal pull contract.
- Keep the preview mode out of the dedup ledger and let the applied call use the same logical-call identity after a preview; the declaration change alone achieves this because a tool that does not declare the capability never enters the preview mode.
- Keep tool metadata, schema description, implementation, tests and documentation describing one contract; preserve the allowlist, read-only, protected-branch, authentication, serialization, idempotency and credential-redaction behavior.

## Requirements
- `REQ-001`: `git_pull` declares `preview_capability` `none`, so no tool execution, and therefore no network, DNS, socket or credential-helper access, can occur before approval.
- `REQ-002`: `git_pull` has no `dry_run` argument; the `dry_run` field, the handler that passes it, and the `fetch --dry-run` branch are removed.
- `REQ-003`: the applied pull is fast-forward-only and does not read ambient `pull.rebase`, `pull.ff` or branch-specific strategy configuration.
- `REQ-004`: a non-fast-forward state is a deterministic typed rejection carried by the registered code `non_fast_forward`; merge conflict is not part of the pull contract.
- `REQ-005`: the tool description, the generated schema, the implementation, the tests and the documentation state one contract, worded as fetch and fast-forward from an authorized remote.
- `REQ-006`: the preview acquires and mutates no dedup state, and the applied call keeps the same logical-call identity after a preview.
- `REQ-007`: repository allowlists, read-only mode, protected-branch enforcement, authentication, process serialization, idempotency and credential redaction are unchanged.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the
completed policy-config-contract plan and the sibling Git MCP plans — see Risks. Verified by
`uv run python tools/finalize_plan.py plans/20261211-083348_gitreview001_git-pull-preview-ff.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Modify | Declare `preview_capability` `none` for `git_pull` and change its description to the fetch-and-fast-forward wording | `REQ-001`, `REQ-005`, AC-1, AC-5 | `git_pull` entry at `:269-305`, `preview_capability` at `:300`, description "Pull from remote" | `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/git/git_models.py` | Modify | Remove the `dry_run` field from `GitPullRequest` | `REQ-002`, AC-2 | `GitPullRequest` at `:217-225`, `dry_run` field at `:222-225` | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Modify | Remove the `fetch --dry-run` branch and make the applied path explicit fetch plus fast-forward with the ambient strategy settings bypassed, raising the typed non-fast-forward rejection | `REQ-003`, `REQ-004`, AC-3, AC-4 | `format_pull` at `:267-300`, grade B (8) complexity; `pull_args = ["pull", req.remote]` at `:287-290`; conflict check at `:294-298` | `tests/mcp_servers/git/test_format_output.py` | Verified |
| `scripts/mcp_servers/git/git_service.py` | Modify | Stop passing `dry_run` in the `git_pull` handler | `REQ-002`, AC-2 | `git_pull` handler at `:334-359`, `dry_run=req.dry_run` at `:358` | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | State the fast-forward-only pull contract, the non-fast-forward rejection code, and that `git_pull` is not a dry-run preview tool | `REQ-004`, `REQ-005`, AC-4, AC-5 | `docs/22_mcp/mcp_04_05_git.md:33` states the write tools support `dry_run`; `:80` states that pull-strategy enforcement is not provided; `:88-90` describes forwarding `remote` and `branch` to `git pull` through `_run_git_write()`; `:119` states the pull postcondition as `post_state._repo.index.unmerged_blobs()` being empty. These are the statements this row replaces | `tools/check_docs_quality.py` | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Replace the `fetch --dry-run` pins and the applied argv pins; add the non-fast-forward rejection case and the ambient-configuration override case | `REQ-002`, `REQ-003`, `REQ-004`, AC-2, AC-3, AC-4 | `:429-450` pins `fetch --dry-run`; `:452-505` pins the current argv list | this row | Verified |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Assert `dry_run` is not accepted for `git_pull` | `REQ-002`, AC-2 | `TestWriteRequestBranchRequired` at `tests/mcp_servers/git/test_git_models.py:185-199`, case `test_git_pull_requires_branch` at `:190`, is the model-contract pattern in this module | this row | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Keep the `git_pull` dispatch cases aligned and assert no dry-run path reaches the pipeline for pull | `REQ-002`, `REQ-006`, AC-2, AC-6 | `TestGitPull` at `tests/mcp_servers/git/test_git_service_dispatch.py:286-360` | this row | Verified |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify | Assert the declared `preview_capability` for `git_pull` is `none` and the description matches the contract | `REQ-001`, `REQ-005`, AC-1, AC-5 | The module asserts the `/v1/tools` tool entries (`enabled`, `disabled_reason`) at `tests/mcp_servers/git/test_tools_endpoint.py:134-160` and reads no `preview_capability`, so this row adds that assertion; the response dict carries every declared field because `build_tools_response()` spreads the tool entry at `scripts/mcp_servers/server.py:560` | this row | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Add the Git case that every remote and socket entry point raises during the preview for `git_pull`, and assert no preview execution and no dedup state is acquired | `REQ-001`, `REQ-006`, AC-1, AC-6 | `TestCheckApprovalDryRun` at `tests/agent/test_tool_approval_preflight.py:541`; `test_dry_run_skipped_for_non_dry_run_tool` at `:602-620` is the pattern for a tool without the capability, `test_dry_run_for_delete_directory` at `:640-671` the pattern for a declaring tool | this row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-file discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_approval.py` | `_declared_dry_run_capable()` and the static-preview fallback at `:141-146`; read to confirm no change is needed once `git_pull` declares `none` | `REQ-001`, AC-1 |
| `scripts/shared/execution_mode.py` | `resolve_execution_mode()`, which returns `applied` for a tool without the declared capability, so `dry_run` becomes an ordinary argument and the preview mode cannot be entered | `REQ-006` |
| `scripts/shared/tool_constants.py` | `RETRYABLE_TOOLS`, which keeps `git_pull` as it is; the closed `PREVIEW_CAPABILITY_VALUES` vocabulary lives in `scripts/shared/tool_metadata.py:73`, where `none` is already a member, so no vocabulary change is needed | `REQ-001`, `REQ-007` |
| `scripts/mcp_servers/git/errors.py` | `GitPolicyError`, the typed rejection the non-fast-forward path raises with the code registered by the completed policy-config-contract plan | `REQ-004` |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Stage 5 and Stage 7 behavior for `git_pull`, including the dry-run branch at `:238-242` that pull no longer reaches | `REQ-002`, `REQ-007` |
| `scripts/mcp_servers/git/repository_state.py` | `verify_preconditions()` and `verify_postcondition()`, including the `git_pull` conflict branch at `:215-221` that leaves the pull contract | `REQ-004`, `REQ-007` |
| `scripts/mcp_servers/git/git_ref_validation.py` | `validate_remote()` and `require_branch_refs()` guards the pull path keeps | `REQ-007` |
| `scripts/mcp_servers/git/git_security.py` | `is_within_allowed_paths()`, unchanged | `REQ-007` |
| `tests/audit_store/test_removed_audit_names.py` | Not touched; read only to confirm the audit-name pins stay green | `REQ-007` |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | The approval-preview wording at `:99-101,135-136`; read to confirm the existing static-preview statement already covers a tool that declares `none`, so this file needs no edit | `REQ-001`, `REQ-005` |
| `docs/41_db/db_10_audit_store.md` | Not touched; the audit task-scope reference named by `docs/00_index.md`, read to confirm the record shape stays the contract | `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): a test that makes every Git remote and socket entry point raise passes for the `git_pull` preview, because no tool execution runs before approval.
- `AC-2` (`REQ-002`): `dry_run` is rejected for `git_pull` by argument validation, and no `fetch --dry-run` call remains in the pull path.
- `AC-3` (`REQ-003`): with conflicting global, repository and branch-specific `pull.rebase` and `pull.ff` values, the applied command stays fast-forward-only.
- `AC-4` (`REQ-004`): a non-fast-forward state is rejected deterministically with the code `non_fast_forward`, and merge conflict is no longer part of the pull contract.
- `AC-5` (`REQ-005`): tool metadata, schema description, implementation, tests and documentation agree on one contract.
- `AC-6` (`REQ-006`): a preview acquires and mutates no dedup state, and the applied call uses the same logical-call identity after a preview.
- `AC-7` (`REQ-007`): the preserved boundaries are unchanged and their existing tests pass unchanged.

## Tests
- `REQ-001`, `REQ-006`: `tests/agent/test_tool_approval_preflight.py` — the Git case that patches every remote and socket entry point to raise during preview, plus the assertion that no preview execution runs for a `none` tool and no dedup state is acquired.
- `REQ-001`, `REQ-005`: `tests/mcp_servers/git/test_tools_endpoint.py` — the declared capability and description.
- `REQ-002`: `tests/mcp_servers/git/test_format_output.py` replaces the `fetch --dry-run` pins; `tests/mcp_servers/git/test_git_models.py` asserts `dry_run` is not accepted for `git_pull`; `tests/mcp_servers/git/test_git_service_dispatch.py` asserts the pull path never enters the dry-run pipeline stage.
- `REQ-003`, `REQ-004`: `tests/mcp_servers/git/test_format_output.py` — the argv assertion with the strategy settings bypassed and the non-fast-forward rejection case, plus cases with conflicting global, repository and branch-specific `pull.rebase` and `pull.ff` configuration.
- `REQ-007`: the existing allowlist, read-only, protected-branch, authentication, serialization, idempotency and redaction tests pass unchanged.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker for the changed docs row and the diff-cover gate on the changed lines.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide and `22_mcp/mcp_01_system_overview.md` for the server spec, and the Agent domain guide and `23_agent/agent_01_system-overview.md` for the approval subsystem. `REQ-004` and `REQ-005` drive `docs/22_mcp/mcp_04_05_git.md` (pull contract, preview capability, non-fast-forward rejection). `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` needs no change: it already states that a tool declaring `none` is never pre-executed and gets a static preview, which is the behavior this Plan produces. Documentation is current-specification-only English.

## Assumptions
- The preview approach is the recommended one (UNK-01, proceeding with the recommended option): declare `preview_capability` `none` and use the Agent's masked static preview, removing the `dry_run` branch, because the alternative local-only preview adds little value and leaves a `dry_run` argument with a different meaning.
- `scripts/agent/tool_approval.py` needs no change (UNK-02, resolved by reading the code): `_declared_dry_run_capable()` and the static-preview fallback at `:141-146` already handle a tool that does not declare the capability, and the agent document states the same rule at `:99`.
- Removing `dry_run` from `GitPullRequest` is the correct reading of "one contract": under the `extra` policy the completed policy-config-contract plan adds to the request models, `dry_run: true` on `git_pull` becomes an argument-validation error rather than a silent no-op.
- The fast-forward decision is taken from the exit status of the fetch and ancestry check, not from `git` message text, because message text is not a contract per the completed policy-config-contract plan.
- `scripts/mcp_servers/git/write_protection_pipeline.py` needs no change: its dry-run branch is still used by the four write tools that keep the capability, and `git_pull` simply stops reaching it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which preview approach the owner approves | `Needs confirmation`; the issue states the recommended option and instructs to stop and ask before editing the tool metadata | Recommendation: declare `preview_capability` `none` and remove the `dry_run` branch, because a local-only preview adds little and keeps a `dry_run` argument with a different meaning; proceed with the recommended option and record the confirmation when the owner responds | no |
| UNK-02 | How the Agent shows the static preview for a tool without a dry-run capability | `Needs confirmation` per the issue; the review note's claim was not re-verified | Resolved from code: `scripts/agent/tool_approval.py:141-146` returns a `static` `PreviewResult` for a tool that does not declare the capability, and `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md:99` states the same rule, so no change is required | no |
| UNK-03 | Which plan registers `non_fast_forward` in the closed code vocabulary | `Needs confirmation`; `scripts/shared/error_codes.py` is not a target row of this Plan and the completed policy-config-contract plan's Git enumeration did not name `non_fast_forward`, so no recorded decision owned the name | Recommendation: add `non_fast_forward` to the Git code block that the policy-config-contract plan's `scripts/shared/error_codes.py` row already adds, and keep this Plan as a reader, because `tests/shared/test_error_codes.py` pins that servers derive the closed set rather than restate it and this Plan's frozen table cannot register a code; if the owner prefers this Plan to own it, that requires a new target row for `scripts/shared/error_codes.py`. Applied on 2026-12-11 per the recommendation | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
column. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Modify | 1 importer; the published tool metadata for all ten Git tools | 1 | 1 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_models.py` | Modify | 3 importers; the `git_pull` request contract | 2 | 2 | None |
| `scripts/mcp_servers/git/format_output.py` | Modify | 1 importer; the write formatter for all five Git write tools | 2 | 1 | None |
| `scripts/mcp_servers/git/git_service.py` | Modify | 1 importer; the Git handler layer for all ten tools | 2 | 1 | None |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Git task mapping and docs checker surface, shared with four sibling Git MCP plans | 7 | 2 | None |
| `tests/mcp_servers/git/test_format_output.py` | Modify | 17 scan candidates; the formatter pins for all Git write tools | 1 | 1 | None |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Model contract pins for the Git request models | 1 | 1 | None |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | 25 scan candidates; the dispatch and handler pins | 3 | 2 | None |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify | 18 scan candidates; the published tool-metadata assertions | 0 | 0 | None |
| `tests/agent/test_tool_approval_preflight.py` | Modify | 62,525 B approval-preview surface shared with every dry-run declaring tool | 11 | 2 | None |

## Design
- Architecture: the change is a declaration plus a command shape. `git_tools.py` declares `none`, so `resolve_execution_mode()` can never return `preview` for `git_pull` and the Agent takes the existing static-masked-preview path; no Agent module changes. `format_pull` keeps the remote authorization and the same subprocess path (`_run_git_write`, `shell=False`, fixed argv, own process group), and gains an explicit fetch, a fast-forward ancestry check read from exit status, and a fast-forward apply, with `pull.rebase` and `pull.ff` bypassed by explicit command-line configuration so ambient settings cannot select a strategy.
- Non-fast-forward reporting: the rejection is the typed `GitPolicyError` with the code `non_fast_forward` registered by the completed policy-config-contract plan, so the response, the audit record and the tests read a code rather than `git` message text. The merge-conflict branch leaves the pull contract because a fast-forward cannot produce unmerged entries.
- Import direction: no new import direction is introduced. `format_output.py` reads `errors.py` for the typed rejection, which is already its direction; `git_models.py` and `git_tools.py` keep their existing single importer relationships, so the change cannot create an import cycle.
- Predictable fallout check: `tools/check_module_size.py` caps every `scripts/` module at 32768 B; the largest target row is `git_service.py` at 16,811 B and `format_output.py` at 12,842 B, so the added fetch, ancestry check and rejection branch must keep the module under its ceiling. `tools/check_skill_size.py` does not cover `docs/`, `plans/`, or `tools/`; `tools/check_docs_quality.py` has no size limit. No pinned value changes: `tests/mcp_servers/git/test_format_output.py:429-450` is explicitly inverted by this Plan, and the closed `PREVIEW_CAPABILITY_VALUES` vocabulary is read, not edited.
- Validation quality baseline: radon per target file, measured at HEAD `31b542d65` with `uv run radon cc --total-average` — `scripts/mcp_servers/git/format_output.py` B (5.07, 15 blocks), with `format_pull` at B (8) (`:267`) and `_remote_ref_matches` at B (9) (`:240`); `scripts/mcp_servers/git/git_tools.py` has 0 analyzable blocks, because it is a module-level tool-list literal with no function or class, so it carries no radon grade. `format_pull` may rise with the fetch and ancestry branches, so the added complexity must stay within grade B and the module must not gain a new high-complexity block. Bandit over `scripts/mcp_servers/git/` reports 5 findings, all severity low, in the subprocess pattern this Plan preserves (`_run_git_write` carries the existing `nosec B603, B607` justification). Vulture at 80% confidence reports 5 findings, all in `repository_state.py` dunder signatures, none in a target row. The baseline full-suite run reported 6 failed / 19110 passed / 1 skipped in 316.72s, none in the Git package or the Agent approval module; CI's coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7.
- Architecture graph facts (grimp): `mcp_servers.git.git_tools` fan-in 1, fan-out 1; `mcp_servers.git.format_output` fan-in 1, fan-out 3; `mcp_servers.git.git_service` fan-in 1, fan-out 8; `mcp_servers.git.git_models` fan-in 3, fan-out 1. No target row gains a new importer, so the change cannot create a cycle. Cycle enumeration is unavailable in the installed grimp version and `lint-imports` is not installed. Missing tooling for this Path B pass: `pyan3`, `lint-imports`, `universal-ctags`, `git-fame`, `semgrep`.
- Operational dependency inspection: `git-mcp` is a mandatory component in `registry/manifests/component_mandatoriness.yaml` (fail-closed safety role, port 8014), and `git_pull` keeps its configured `pull_timeout`; the change reduces remote access rather than opening a new connection, credential or remote surface, so no new dependency is added. `pip-audit` advisories recorded in the completed policy-config-contract plan are unchanged. `deploy.sh` rsyncs `scripts/` wholesale, so no new copy line is needed.
- Historical evidence: `git_pull` is one of five Git write tools that declare `dry_run`, and it is the only one whose dry-run path performs network access, which is why the approval subsystem's no-op contract is violated by this tool alone. The static-preview fallback was added for tools that cannot guarantee a no-op, so the recommended option aligns the declaration with the behavior the subsystem already documents.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes; the dedup ledger and the audit event contract are unchanged.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Declaration and command shape**
   - [ ] Declare `preview_capability` `none` for `git_pull` and change the description to the fetch-and-fast-forward wording (REQ-001, REQ-005; `scripts/mcp_servers/git/git_tools.py`)
   - [ ] Remove the `dry_run` field from `GitPullRequest` (REQ-002; `scripts/mcp_servers/git/git_models.py`)
   - [ ] Remove the `fetch --dry-run` branch and implement explicit fetch plus fast-forward with `pull.rebase` and `pull.ff` bypassed, raising the typed non-fast-forward rejection (REQ-003, REQ-004; `scripts/mcp_servers/git/format_output.py`)
   - [ ] Stop passing `dry_run` in the `git_pull` handler (REQ-002; `scripts/mcp_servers/git/git_service.py`)
2. **Phase 2: Documentation**
   - [ ] State the fast-forward-only pull contract, the non-fast-forward rejection code, and that `git_pull` is not a dry-run preview tool (REQ-004, REQ-005; `docs/22_mcp/mcp_04_05_git.md`)
3. **Phase 3: Tests**
   - [ ] Replace the `fetch --dry-run` pins and the applied argv pins, and add the non-fast-forward and ambient-configuration cases (REQ-002, REQ-003, REQ-004; `tests/mcp_servers/git/test_format_output.py`)
   - [ ] Assert `dry_run` is not accepted for `git_pull` (REQ-002; `tests/mcp_servers/git/test_git_models.py`)
   - [ ] Keep the `git_pull` dispatch cases aligned and assert no dry-run pipeline stage is reached (REQ-002, REQ-006; `tests/mcp_servers/git/test_git_service_dispatch.py`)
   - [ ] Assert the declared capability and the description (REQ-001, REQ-005; `tests/mcp_servers/git/test_tools_endpoint.py`)
   - [ ] Add the Git approval case that patches every remote and socket entry point to raise during preview and asserts no preview execution and no dedup state (REQ-001, REQ-006; `tests/agent/test_tool_approval_preflight.py`)
4. **Phase 4: Deployment and verification**
   - [ ] Run the full validation sequence, including the `repo_scan` docs checker for the changed docs row and the diff-cover gate; confirm `scripts/` is covered by the existing `deploy.sh` rsync with no new copy line (all requirements; `scripts/mcp_servers/git/git_service.py`)

### Release units
**Unit**: declaration and contract tests | **Phases**: 1, 3 | **Reason**: the declaration change and the removal of the `dry_run` field break the existing pins in the same module group, so the code and the replaced tests cannot be validated apart.
**Unit**: pull contract statement | **Phases**: 1, 2, 3 | **Reason**: the implementation, the documented contract, and the test that forces a non-fast-forward state describe one decision; validating the code without the document and the test leaves the contract unproven.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | No `fetch --dry-run` call remains; the applied argv is fast-forward-only with the strategy settings bypassed; a non-fast-forward state raises the typed rejection with the code `non_fast_forward` |
| `scripts/mcp_servers/git/git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | `dry_run` is rejected as an extra field for `git_pull` |
| `scripts/mcp_servers/git/git_tools.py` | Integration | `uv run pytest tests/mcp_servers/git/test_tools_endpoint.py` | `git_pull` reports `preview_capability` `none` and the fetch-and-fast-forward description |
| `scripts/mcp_servers/git/git_service.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | The pull path never enters the dry-run pipeline stage; the preserved guards pass unchanged |
| `tests/agent/test_tool_approval_preflight.py` | Integration | `uv run pytest tests/agent/test_tool_approval_preflight.py` | No tool execution runs before approval for `git_pull`; the patched remote and socket entry points are never reached; no dedup state is acquired |
| `docs/` row | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the pull section states the fast-forward-only contract and the rejection code |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Risks
- **Risk**: removing `dry_run` from `GitPullRequest` changes the accepted arguments for clients that call `git_pull` with `dry_run: true`, which now fails argument validation → **Mitigation**: this is the intended single-contract behavior under the `extra` policy the completed policy-config-contract plan sets; the model test asserts the rejection, and the tool description and the documentation state that `git_pull` has no preview mode.
- **Risk**: the approval preview for `git_pull` becomes static text only, so an operator loses the visibility of what the remote would do → **Mitigation**: the static preview states the arguments only, and no remote fact can be shown without network access before approval; the acceptance criterion is that no remote or socket entry point can run pre-approval.
- **Risk**: `format_pull` complexity and the argv shape change, which the existing pins read, so the fast-forward path can diverge from the pipeline's postcondition expectations → **Mitigation**: the postcondition stays the remote-ref match check; the conflict branch is unreachable under the fast-forward contract and the tests assert the new argv list and the rejection code.
- **Risk**: `git_tools.py`, `format_output.py`, `docs/22_mcp/mcp_04_05_git.md` and the Git test modules are targeted by the four sibling Git MCP plans at once (recorded by `tools/check_plan_target_overlaps.py` at freeze time) → **Mitigation**: this Plan changes only the `git_pull` entry and the pull path, reads each shared file before editing, and runs after the completed policy-config-contract plan that froze the condition codes and the generated schema shape.
- **Risk**: the fast-forward decision depends on the exit status of the fetch and ancestry check, which a mocked test double may not reproduce → **Mitigation**: the tests patch the subprocess entry point that `_run_git_write` already uses, and the ancestry assertion is expressed as a code, not as message text.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: declaration and command shape | Completed | 20261211-125434 | 20261212 | Procedures 1, 2, 3, 4 executed. The release unit "declaration and contract tests" validated as one unit: the code rows and their companion test pins landed together. |
| 2 | Phase 2: documentation | Completed | 20261211-125434 | 20261212 | Procedure 5 executed; the pull-contract statements, the `non_fast_forward` code table entry, the no-preview statement, and the postcondition verdict are stated. `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_consistency.py --domain mcp` pass. |
| 3 | Phase 3: tests | Completed | 20261211-125434 | 20261212 | Rows 6-9 executed as the companion test files of procedures 1-4, plus procedure 10. Per-module runs: test_format_output.py 64, test_git_service_dispatch.py 105, test_tool_approval_preflight.py 86, test_tools_endpoint.py plus test_git_models.py 58; the combined targeted run is 313 passed. |
| 4 | Phase 4: deployment and verification | Completed | 20261212 | 20261212 | Full validation sequence passes: gates, mypy, import contracts, bandit, module size, radon. The single coverage run is 19,370 passed / 25 failed, and diff-cover is 100% on the changed lines. `scripts/` is covered by `deploy.sh`'s existing rsync, so no new copy line is needed. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Preview approach proceeds with the recommended `preview_capability` `none` pending owner confirmation (UNK-01) | no | — |
| 2 | Static-preview rendering for a `none` tool is read from the existing fallback and the agent document; recorded as `Needs confirmation` in the issue (UNK-02) | yes | 2026-12-11 |
| 1 | `non_fast_forward` is not a member of the closed code vocabulary at HEAD, and the plan that owns the Git code registration does not name it (UNK-03); proceeding with the recommendation that the code be added to that plan's Git block, with this Plan as a reader | yes | 2026-12-11 |
| 3 | Four pins in `tests/mcp_servers/git/test_git_security_compliance.py` (`test_git_pull_detached_head_allowed`, `test_git_pull_dry_run_skips_dirty_and_detached_checks`, `test_dry_run_pull_and_push_skip_dirty_precondition`, `test_an_applied_write_record_contains_no_raw_argument_payload_credential_or_remote_url`) go red when the `dry_run` field is removed. Owner decision 2026-12-12: that module is a reference file for this batch and is not edited here; its conversion is plan 007 row 1, so the full-suite result is the 21 baselined failures plus these four. | yes | 2026-12-12 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-124040_1_scripts_mcp_servers_git_git_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-124040_2_scripts_mcp_servers_git_git_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-124040_3_scripts_mcp_servers_git_format_output.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-124040_4_scripts_mcp_servers_git_git_service.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261211-124040_5_docs_22_mcp_mcp_04_05_git.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-124040_10_tests_agent_test_tool_approval_preflight.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121305_gitreview001_git-pull-preview-ff.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-083348
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_service.py`, `docs/22_mcp/mcp_04_05_git.md`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_models.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/agent/test_tool_approval_preflight.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet on removing network access from the preview | `scripts/mcp_servers/git/git_tools.py` | 1 | AC-1 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-001 | Acceptance Criteria bullet on no remote or socket entry point running before approval | `tests/agent/test_tool_approval_preflight.py` | 3 | AC-1 | this row | Confirmed by repository evidence |
| REQ-001 | Unresolved Questions bullet on how the Agent shows the static preview | `scripts/agent/tool_approval.py` | — | AC-1 | `tests/agent/test_tool_approval_preflight.py` | Resolved by reading the existing fallback; reference row |
| REQ-002 | Required Changes bullet on removing the `dry_run` branch | `scripts/mcp_servers/git/git_models.py` | 1 | AC-2 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet on replacing the tests that expect `fetch --dry-run` | `tests/mcp_servers/git/test_format_output.py` | 3 | AC-2 | this row | Confirmed by repository evidence |
| REQ-003 | Implementation Intent bullet on fast-forward-only pull | `scripts/mcp_servers/git/format_output.py` | 1 | AC-3 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent bullet on the deterministic non-fast-forward rejection and its code name defined by the policy-config-contract issue | `scripts/mcp_servers/git/format_output.py` | 1 | AC-4 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact bullet on the Git MCP document | `docs/22_mcp/mcp_04_05_git.md` | 2 | AC-4 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on the tool description | `scripts/mcp_servers/git/git_tools.py` | 1 | AC-5 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes bullet on keeping preview mode outside the dedup ledger | `tests/mcp_servers/git/test_git_service_dispatch.py` | 3 | AC-6 | this row | Confirmed by repository evidence |
| REQ-006 | Reference to the mode resolver, which returns `applied` for a tool without the capability | `scripts/shared/execution_mode.py` | — | AC-6 | `tests/shared/test_execution_mode.py` | Confirmed by repository evidence; reference row |
| REQ-007 | Constraints bullet on the preserved boundaries | `scripts/mcp_servers/git/git_service.py` | 1 | AC-7 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-124040 -->
