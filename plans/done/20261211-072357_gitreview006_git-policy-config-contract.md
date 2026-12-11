## Goal
- Give the Git MCP server one fail-closed input and policy contract: allowed roots validated at config load, one path and branch normalization used by every stage, a canonical remote identity compared instead of raw strings, published tool schemas generated from the request models, and stable condition codes that clients and tests read instead of `[DENIED]` message text.

## Priority
Medium

## Scope
- **In-Scope**: config-load validation of `allowed_repo_paths` (absolute/canonical, duplicates, existence), one shared path normalization for config, posture, availability and request-time authorization; a canonical remote-identity function and its use in remote authorization plus URL redaction; `inputSchema` generated from the Pydantic request models and the `extra` policy decision; a Git condition-code set registered in the shared closed code vocabulary and used in the MCP result, audit record and tests; one protected-branch normalization shared by the early and the authoritative check; the affected Git test modules and the three documents named by the Documentation Impact section.
- **Out-of-Scope**: outcome attribution and the postcondition rules (the write-outcome-evidence plan); pull strategy and push reconciliation (the pull-preview and push-verification plans); audit exactly-once emission (the audit-exactly-once plan); any change to another server's code set; changes to the audit event contract itself; `conf.d/git-mcp`, which carries comments only and no policy values (see Design).
- **Dependencies**: `N/A: none` for the code contract itself.
  - **Depends on**: N/A: none. This Plan defines the condition-code names the other Git MCP plans use, so its code part is the first unit of the batch; its documentation rows are re-checked by the tests-and-docs synchronization pass, which is ordered after this Plan by title only.

## Background
The Git MCP review note found that policy surfaces drift between config load, startup posture, availability, and request time. Re-verified at HEAD `31b542d65`.

- `Explicit in code`: `GitConfig.from_dict` in `scripts/mcp_servers/git/git_models.py` (lines 72, 88) expands a leading `~` with `os.path.expanduser` only; it does not require an absolute or canonical path, rejects no duplicates, and does not check existence. `GitConfig.load()` rejects an empty `protected_branches` list, so the fail-closed convention exists for other fields but not for roots.
- `Explicit in code`: `_authorize_remote` in `scripts/mcp_servers/git/format_output.py` (lines 181-192) compares `url not in cfg.allowed_remote_urls` as raw string equality; `config/git_mcp_server.toml` line 9 documents the list as "normalized remote URLs", which the code never normalizes.
- `Explicit in code`: the `inputSchema` entries in `scripts/mcp_servers/git/git_tools.py` are hand-written dictionaries, while the enforced constraints live in the Pydantic models in `scripts/mcp_servers/git/git_models.py`; the models set no `model_config` and therefore no `extra` policy, so an undeclared argument is accepted with its default.
- `Explicit in code`: rejection reasons are free-form strings beginning `[DENIED]` at 21 sites (`git_ref_validation.py` 6, `git_security.py` 4, `git_server.py` 4, `repository_state.py` 4, `format_output.py` 1, `git_service.py` 1, `write_protection_pipeline.py` 1), and `scripts/mcp_servers/git/errors.py` defines only `GitServiceError` and `GitPolicyError` with no code field.
- `Explicit in code`: `validate_protected` in `scripts/mcp_servers/git/git_ref_validation.py` (lines 81-89) tests `branch in protected_branches` exactly, while `_matches_protected` in `scripts/mcp_servers/git/repository_state.py` (lines 348-362) compares normalized, case-insensitive names, so the early check and the authoritative check can disagree on the same branch spelling.
- `Confirmed by repository evidence`: `tests/mcp_servers/git/test_git_models.py` (lines 25, 38) exercises `expanduser` behavior with a patched `HOME`, and `tests/shared/test_error_codes.py` pins that the audit registry derives the closed code set instead of restating it, so new codes must be registered in `scripts/shared/error_codes.py`.

## Problem
Equivalent spellings pass one stage and fail another; operator mistakes at config load (relative, non-canonical, duplicate, or nonexistent roots) are not caught at the documented stage; the published schema can differ from what the models enforce; and clients depend on message text that is not a contract.

## Reason for Change
Config load, startup posture, availability, and request time are four reads of the same policy. Without one normalization and one code vocabulary they keep drifting, and the docs already describe a normalization the code does not perform. Medium: a consistency and correctness problem with no evidence of an exploited gap.

## Implementation Intent
- Validate allowed roots once, at config load, with one documented rule, and use that same normalized form at posture, availability, and request time.
- Define a canonical remote identity, compare identities, redact URLs in output, and re-evaluate the remote's current URL on every pull and push as the code already does.
- Generate `inputSchema` from the request models, then add the static metadata that `validate_tool_schema_v2()` requires; decide `extra="forbid"` for the request models.
- Register the Git condition codes in the shared closed code vocabulary, read them from a Git subset module, and carry the code on the typed rejection so the response, the audit record, and the tests read a code rather than text.
- Use one protected-branch normalization in both checks.

## Requirements
- `REQ-001`: Allowed roots are validated at config load: absolute and canonical, no duplicates, and existence decided by one documented rule; the parent-root and repository-root cases are stated.
- `REQ-002`: One path normalization is used by config load, startup posture, tool availability, and request-time authorization.
- `REQ-003`: Remote authorization compares a canonical remote identity (scheme, host case, default port, `.git` suffix, no user information, SCP-like and local-path handling) instead of raw strings, and remote URLs stay redacted in output.
- `REQ-004`: Every runtime model constraint appears in the published schema; schemas are generated from the models; the `extra` policy is stated; the repository-root requirement and the non-empty branch constraint are published.
- `REQ-005`: Stable condition codes exist for the Git rejections and are used in the MCP result, the audit record, and the tests; message text remains redacted human-readable detail, not a contract.
- `REQ-006`: The early protected-branch check and the authoritative check use one normalization.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the six
sibling Git MCP plans, which run after this Plan — see Assumptions. Verified by
`uv run python tools/finalize_plan.py plans/20261211-072357_gitreview006_git-policy-config-contract.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/error_codes.py` | Modify | Register the Git condition codes in the closed `ERROR_CODES` set, so the audit boundary validates them against the same set the registry reads | `REQ-005`, AC-4 | `ERROR_CODES` is the frozen union enumerated 2026-12-03 (`:18-72`); `audit_store/events.py:33,242` validates against it; the shell codes are already registered there (`:73-88`) | `tests/shared/test_error_codes.py` | Verified |
| `scripts/mcp_servers/git/errors.py` | Modify | Carry a stable condition code on `GitPolicyError` (and on the typed rejections the pipeline raises), with redacted detail kept separate | `REQ-005`, AC-4 | Only `GitServiceError` and `GitPolicyError` exist, no code field (`scripts/mcp_servers/git/errors.py`, 346 bytes) | `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/mcp_servers/git/git_models.py` | Modify | Validate `allowed_repo_paths` at load (absolute, canonical, no duplicates, existence rule); add `model_config` with the `extra` policy to the request models | `REQ-001`, `REQ-004`, AC-1, AC-3 | `from_dict` uses `expanduser` only (`:72,88`); no `model_config`/`extra` policy anywhere in the module | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `scripts/mcp_servers/git/git_ref_validation.py` | Modify | Use the one protected-branch normalization and return the condition code with the rejection | `REQ-005`, `REQ-006`, AC-4, AC-5 | `validate_protected` compares exact membership (`:81-89`) while `repository_state.py` normalizes (`:348-362`) | `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/mcp_servers/git/git_security.py` | Modify | Read the shared path normalization at posture and availability time, and return codes instead of `[DENIED]` text | `REQ-002`, `REQ-005`, AC-1, AC-4 | Four `[DENIED]` sites (`:59,64,74` and the allowlist entry); normalization at `:66` is `os.path.normpath` on the resolved path | `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/git/test_git_security_validation.py` | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Modify | Read the one normalization for the authoritative protected-branch check and emit condition codes on pre- and post-condition rejections | `REQ-002`, `REQ-005`, `REQ-006`, AC-4, AC-5 | `_matches_protected` (`:348-362`) and `_normalize_branch_name` (`:316-323`) are the authoritative forms; four `[DENIED]` sites | `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_write_postconditions.py` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Modify | Add the canonical remote-identity function and use it in `_authorize_remote`; keep remote URLs redacted | `REQ-003`, AC-2 | `_authorize_remote` (`:181-192`) is raw string equality against `cfg.allowed_remote_urls` | `tests/mcp_servers/git/test_format_output.py` | Verified |
| `scripts/mcp_servers/git/git_tools.py` | Modify | Generate `inputSchema` from the request models' `model_json_schema()` and keep the static metadata fields separate | `REQ-004`, AC-3 | Hand-written schema dictionaries, for example `git_pull` at `:271-291` | `tests/mcp_servers/test_tool_schema_contract.py`, `tests/mcp_servers/test_mcp_tool_schema_exports.py`, `tests/mcp_servers/git/test_tools_endpoint.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify | Report the condition code in the MCP result and as the audit `error_code` instead of assembling `[DENIED]` text | `REQ-005`, AC-4 | Four `[DENIED]` sites in `call_tool`; `_emit_audit_event` already takes `error_code` (`:195-231`) | `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | State the load-time root rule, the canonical remote identity, the generated schemas, and the condition codes; remove the stale `[DENIED]`-as-current-state statement | `REQ-001`-`REQ-006` | Line 9 of `config/git_mcp_server.toml` and the document's current `[DENIED]` statement | `tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Modify | Describe the one normalization and the stages that read it, and the remote-identity comparison | `REQ-002`, `REQ-003` | MCP security model task row in `docs/00_index.md` "Document References by Task" | `tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Record the config-load validation rule for `allowed_repo_paths` and the remote-list wording | `REQ-001`, `REQ-003` | The inventory row for `config/git_mcp_server.toml` | `tools/check_docs_quality.py` | Verified |
| `tests/shared/test_error_codes.py` | Modify | Assert the Git codes are members of the closed set and of the Git subset module | `REQ-005`, AC-4 | `test_every_shell_code_is_a_closed_set_member` (`:45`) is the pattern to follow | this row | Verified |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Add config-load cases for relative, non-canonical, duplicate, and nonexistent roots, and the `extra="forbid"` case | `REQ-001`, `REQ-004`, AC-1, AC-3 | `:25,38` exercise `expanduser` only | this row | Verified |
| `tests/mcp_servers/git/test_git_security.py` | Modify | Replace exact-message assertions with code assertions and add the equivalent-spelling cases | `REQ-002`, `REQ-005`, AC-4, AC-5 | `[DENIED]` text assertions in this module | this row | Verified |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify | Assert the same normalization at posture and request time | `REQ-002`, AC-1 | Conditional message assertion at `:96` | this row | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Add remote-identity equivalence and unsupported-form cases | `REQ-003`, AC-2 | `_authorize_remote` is exercised through the pull and push paths | this row | Verified |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify | Add the model-to-schema equivalence test for every Git tool | `REQ-004`, AC-3 | `:54,141` note that an empty response would make the current assertion pass | this row | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Remove the `[DENIED]` text dependencies and add the early-versus-authoritative agreement test | `REQ-005`, `REQ-006`, AC-4, AC-5 | `[DENIED]` assertions and the schema-invalid `refspec` arguments at `:933,1075` | this row | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Read the condition code in the response and the persisted `error_code` instead of `[DENIED]` text | `REQ-005`, AC-4 | `[DENIED]` text assertions in this module and the `autouse` fixture at `:27` | this row | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Assert the code on pre- and post-condition rejections; replace the conditional assertion forms | `REQ-002`, `REQ-005`, `REQ-006`, AC-4, AC-5 | 5 conditional-assertion forms, including `:131` and `:1193` | this row | Verified |
| `config/git_mcp_server.toml` | Modify | Make the `allowed_repo_paths` and `allowed_remote_urls` comments state the rule the code enforces | `REQ-001`, `REQ-003` | Line 9 says "normalized remote URLs"; line 7 stores `~/llmagent`, which is not canonical before load | this row, `tests/mcp_servers/git/test_git_models.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | The request-time allowlist re-check and the write-tool rejection that must read the same normalization | `REQ-002`, `REQ-005` |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Stage 1-7 order and the place the code-carrying rejection is classified | `REQ-005`, `REQ-006` |
| `scripts/shared/write_outcome.py` | The closed write-outcome vocabulary that the condition codes must not disturb | `REQ-005` |
| `scripts/shared/tool_metadata.py` | The closed metadata vocabulary `validate_tool_schema_v2()` reads for the generated schema | `REQ-004` |
| `scripts/shared/resource_scope.py` | The schema-2.1 contract the generated `inputSchema` must still satisfy | `REQ-004` |
| `scripts/audit_store/events.py` | `DETAILS_ALLOW_LIST` and `validate_event()` code validation against the shared registry | `REQ-005` |
| `scripts/mcp_servers/mdq/mdq_error_codes.py` | The established pattern of a per-server code module that is a subset of the shared registry | `REQ-005` |
| `rules/persisted-schema-change.md` | Applies only if a stored shape changes; this Plan records it as not applicable | `REQ-001` |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Its auto-generated port-and-tool block is the drift check for the tool inventory; no row of it is edited by hand here | `REQ-004` |
| `registry/manifests/mcp_endpoints.yaml` | Read to confirm the published tool inventory does not change | `REQ-004` |
| `registry/manifests/tool_ownership.yaml` | Read to confirm the ownership rows for the Git tools are unchanged | `REQ-004` |
| `conf.d/git-mcp` | Read to confirm it carries comments only, so no policy row is needed | `REQ-001` |
| `skills/DESIGN.md` | Import layer contract and the Docs content policy | `REQ-002`, `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): a relative, non-canonical, or duplicate root fails at config load, and the caller path and the policy root use the same normalized form at every stage.
- `AC-2` (`REQ-003`): equivalent approved remote URLs compare consistently, unsupported forms fail closed, and no credential or raw URL appears in output or audit.
- `AC-3` (`REQ-004`): every runtime model constraint appears in the published schema, and a schema-equivalence test compares the generated schema with the model.
- `AC-4` (`REQ-005`): clients and tests read a code, not `[DENIED]` text; the code is the same in the MCP result, the audit record, and the test.
- `AC-5` (`REQ-006`): the early and the authoritative protected-branch checks agree on a case-variant or `refs/heads/`-prefixed spelling.

## Tests
- `REQ-001`: config-load cases for relative, non-canonical, duplicate, nonexistent, and parent-root entries in `tests/mcp_servers/git/test_git_models.py`.
- `REQ-002`: one normalization test that reads the same value at posture, availability, and request time in `tests/mcp_servers/git/test_git_security_validation.py` and `tests/mcp_servers/git/test_git_security.py`.
- `REQ-003`: remote-identity cases in `tests/mcp_servers/git/test_format_output.py` — host case, default port, `.git` suffix, SCP-like form, `file://` and a local path, each asserted against the documented decision.
- `REQ-004`: model-to-schema equivalence for all ten Git tools in `tests/mcp_servers/git/test_tools_endpoint.py`, plus the existing `tests/mcp_servers/test_tool_schema_contract.py` and `tests/mcp_servers/test_mcp_tool_schema_exports.py` contract runs; an `extra` case for an undeclared argument.
- `REQ-005`: closed-set membership and subset tests in `tests/shared/test_error_codes.py`, and the replacement of message-text assertions in `tests/mcp_servers/git/test_git_security_compliance.py`.
- `REQ-006`: an early-versus-authoritative agreement test for a case-variant branch in `tests/mcp_servers/git/test_git_security_compliance.py`.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker when the docs rows change.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide and `22_mcp/mcp_01_system_overview.md` for the server spec, and `22_mcp/mcp_05_01_access-control-and-allowlists.md` for the allowlist and fail-closed model. `REQ-001` drives `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`; `REQ-002` drives `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`; `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006` drive `docs/22_mcp/mcp_04_05_git.md`, which is also the target of the tests-and-docs synchronization pass. Generated guard blocks in `docs/22_mcp/mcp_01_tool_ownership_matrix.md` are not hand-edited; the tool inventory does not change, so no generated block is refreshed by this Plan. Documentation is current-specification-only English.

## Assumptions
- The condition codes join the shared closed registry rather than staying Git-local, because `scripts/audit_store/events.py` validates every reported code against `shared.error_codes.ERROR_CODES` and the shell codes are already registered there; a Git subset module follows `scripts/mcp_servers/mdq/mdq_error_codes.py`.
- Roots must exist at load time (fail closed), because a nonexistent root cannot contain a repository at request time and a load-time failure is the stage the document names.
- `file://` and local-path remotes are not accepted by default: a local path can point outside `allowed_repo_paths`, so the accepted forms stay the network schemes the config example shows, and a new form needs an owner decision before it is accepted.
- `conf.d/git-mcp` carries comments only, so it records no policy value and is not a modification target.
- Overlap by title only: the pull-preview, push-verification, write-outcome, dedup, and audit plans share `scripts/mcp_servers/git/format_output.py`, `git_tools.py`, `errors.py`, `repository_state.py`, several Git test modules, and `docs/22_mcp/mcp_04_05_git.md`; those plans run after this one, so this Plan's rows are the first definition of the shared contract and each later Plan re-reads the file before editing.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which remote forms are accepted beyond the network schemes the config example shows (`file://`, local paths) | No repository statement decides it; `config/git_mcp_server.toml` shows only an `https` example | Recommendation: accept `https://` and `ssh://` only, reject `file://` and local paths at authorization, and record the decision in the access-control document; needs the owner's confirmation before a form is added | no |
| UNK-02 | Whether roots must exist at config-load time | No documented rule; the code checks existence only at request time | Recommendation: require existence at load and keep the request-time containment check; state both in the inventory document | no |
| UNK-03 | Whether `conf.d/git-mcp` carries policy values | Read of the file shows comments only, no assignment | Resolved by inspection: no policy values, so no row; confirm the deploy sync writes the comment text unchanged | no |
| UNK-04 | Whether a `~` form remains accepted at load after the canonicalization rule | The current code accepts it; the recommended rule rejects non-canonical entries at load | Owner decision: either reject non-canonical entries or canonicalize `~` at load and record which stage reports the failure; the test row covers both outcomes | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/error_codes.py` | Modify | 8 direct importers plus the audit registry and every server code module; the closed set is read by `derive_audit_outcome()` | 2 | 1 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/errors.py` | Modify | 4 importers, all inside the Git package | 0 | 1 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_models.py` | Modify | 3 importers inside the Git package plus the config-inventory tests | 2 | 3 | None: `scripts/` is rsynced; `config/git_mcp_server.toml` is copied by its existing `cp` line |
| `scripts/mcp_servers/git/git_ref_validation.py` | Modify | 1 importer (`git_service.py`), reached through every write handler | 0 | 1 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_security.py` | Modify | 2 importers; startup posture and availability read the same check | 0 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/repository_state.py` | Modify | 6 importers, the widest fan-in in the Git package; also read by the secrets masker test surface | 2 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/format_output.py` | Modify | 1 importer, but every read and write formatter path runs through it | 2 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_tools.py` | Modify | 1 importer; the published schema is read by the Agent runtime tool registry and three cross-server contract tests | 1 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_server.py` | Modify | 0 importers; the HTTP call boundary for all ten tools | 6 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Read by the docs quality checker and the Git task mapping | 7 | 2 | None |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Modify | MCP security task mapping | 0 | 2 | None |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Config inventory and the auto-generated reference blocks | 0 | 2 | None |
| `tests/shared/test_error_codes.py` | Modify | Pins the closed set for every server | 1 | 1 | None |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Git config surface | 0 | 2 | None |
| `tests/mcp_servers/git/test_git_security.py` | Modify | Git posture surface | 0 | 1 | None |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify | Git allowlist surface | 0 | 1 | None |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Formatter surface shared with the outcome and pull plans | 1 | 2 | None |
| `tests/mcp_servers/git/test_tools_endpoint.py` | Modify | Published-schema surface | 0 | 1 | None |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Compliance surface with pinned message text | 0 | 2 | None |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Dispatch and audit-surface tests that read the response text and the persisted `error_code` | 0 | 1 | None |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Pre- and post-condition assertion surface, 5 conditional-assertion forms | 0 | 1 | None |
| `config/git_mcp_server.toml` | Modify | Comment wording only; the shipped values are unchanged | 4 | 2 | Yes: `config/*.toml` is copied by an individual `cp` line in `deploy.sh`; the existing git line covers this file, no new line is needed |

## Design
- Architecture: the code vocabulary stays in `shared` because the audit boundary validates a reported code against the shared set and `shared` cannot import `audit_store` (`skills/DESIGN.md` Import layer contract). A Git subset module follows `scripts/mcp_servers/mdq/mdq_error_codes.py:34`, so Git declares only the codes it emits and reads the closed set from `shared`. No per-server code module duplicates the registry.
- The condition codes this Plan registers are the enumeration the sibling Git MCP plans read: `path_not_allowed`, `remote_not_allowed`, `refspec_not_allowed`, `protected_branch_denied`, `dirty_worktree_denied`, `detached_head_denied`, `read_only_denied`, `postcondition_unverifiable`, `postcondition_mismatch`, plus the already-registered `validation_error`, `denied`, `tool_disabled`, and `timeout`. `postcondition_unverifiable` and `postcondition_mismatch` are the two names the write-outcome-evidence plan uses to separate an evidence gap from a mismatched postcondition.
- Normalization: one function owns path normalization and one owns branch normalization; config load, `git_security.py`, `git_ref_validation.py`, and `repository_state.py` call them instead of holding their own form. Path normalization resolves and canonicalizes; branch normalization keeps the existing `refs/heads/<name>` lower form, which is the authoritative one.
- Remote identity: a pure policy function in `scripts/mcp_servers/git/format_output.py` that returns the canonical identity and never the raw string; authorization compares identities, and the existing redaction path continues to produce the human-readable form. Candidate consumers from `tools/scan_change_consumers.py`: `scripts/mcp_servers/git/git_service.py` (target row, uses the returned code), `scripts/audit_store/events.py` (reference row, validates the code), `scripts/shared/error_codes.py` (target row), `tests/mcp_servers/git/test_format_output.py` (target row), `docs/22_mcp/mcp_04_05_git.md` (target row); `scripts/shared/security/*` is not affected because it validates token form, not remote identity.
- Predictable fallout check: the size gates that exist were run. `uv run python tools/check_skill_size.py` covers `skills/`, `rules/`, `prompts/`, `templates/`, `routing.md`, `AGENTS.md`, `CLAUDE.md` at a 20480 B ceiling and does not cover `docs/`, `plans/`, or `tools/`; the largest template row is `templates/plan.md` at 13,207 B. `uv run python tools/check_module_size.py` reports every `scripts/` module at most 32768 B, and the largest target row is `git_server.py` at 21,131 B, so the code additions must keep each target module under its ceiling and schema generation must not add explanatory prose. `tools/check_docs_quality.py` has no size limit, so the docs rows carry no ceiling. This Plan document itself is over the 8192 B figure `rules/skill-runtime.md` Plan size gate gives, and no checker in this repository enforces a plan size (`max_plan_bytes` is not configured), so the size is recorded here as a finding rather than as a gate result. No pinned tool count changes: `docs/22_mcp/mcp_01_tool_ownership_matrix.md`'s generated block counts ten Git tools and the tool names do not change. `tests/shared/test_tool_constants.py` pins the declared retry policies against `RETRYABLE_TOOLS`; this Plan changes no policy value, so that test is not affected. The `[DENIED]` text assertions in `tests/mcp_servers/git/` are the callers the code replacement removes.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes.
- Idempotency and dedup: unchanged here; the dedup plan owns the retry-policy change.
- Historical evidence: the closed code set was enumerated on 2026-12-03 and extended by plans shellmcp002 and shellmcp003 through commits, which is the precedent for registering Git codes; `validate_protected` predates the normalization in `repository_state.py`, which is the drift this Plan removes.
- Operational dependency inspection: `git-mcp` is a mandatory component in `registry/manifests/component_mandatoriness.yaml` (`component_id: git`, fail-closed safety role), the service runs on port 8014, and `conf.d/git-mcp` carries no policy assignment; `pip-audit` reports nine advisories against the installed `gitpython` 3.1.50 (`PYSEC-2026-3947` and others, fixed in 3.1.51-3.1.60), which is recorded here as a runtime dependency note and is not part of this Plan's scope.
- Validation quality baseline: the Git package complexity is grade A except `format_output.py` at B (5.07 average, largest function `format_show` A(2)); `vulture` at 80% confidence reports 8 findings, two of them in `scripts/mcp_servers/git/repository_state.py:130` (`exc_tb`, `exc_val`); `bandit` reports 44 low, 0 medium, 0 high across `scripts/`, all in the subprocess and path-handling patterns this Plan preserves; the coverage baseline run reported no measurable diff coverage for unchanged files, and CI's only coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7.

## Implementation steps
1. **Phase 1: Shared code vocabulary**
   - [ ] Register the Git condition codes in the closed set and add the Git subset module reference check (REQ-005; `scripts/shared/error_codes.py`)
   - [ ] Carry the code on the typed rejection in the Git domain module (REQ-005; `scripts/mcp_servers/git/errors.py`)
2. **Phase 2: Config-load validation and the model policy**
   - [ ] Validate allowed roots at load with the documented rule (REQ-001; `scripts/mcp_servers/git/git_models.py`)
   - [ ] Add the `extra` policy to the request models (REQ-004; `scripts/mcp_servers/git/git_models.py`)
3. **Phase 3: One normalization**
   - [ ] Use the shared branch normalization in the early protected check and return codes (REQ-006, REQ-005; `scripts/mcp_servers/git/git_ref_validation.py`)
   - [ ] Use the shared path normalization at posture and availability and return codes (REQ-002, REQ-005; `scripts/mcp_servers/git/git_security.py`)
   - [ ] Use the shared normalization in the authoritative check and return codes (REQ-002, REQ-005, REQ-006; `scripts/mcp_servers/git/repository_state.py`)
4. **Phase 4: Remote identity and schema generation**
   - [ ] Add the canonical remote identity function and use it in authorization (REQ-003; `scripts/mcp_servers/git/format_output.py`)
   - [ ] Generate `inputSchema` from the models and keep the metadata fields separate (REQ-004; `scripts/mcp_servers/git/git_tools.py`)
   - [ ] Report the code in the MCP result and as the audit `error_code` (REQ-005; `scripts/mcp_servers/git/git_server.py`)
5. **Phase 5: Documentation**
   - [ ] Update the Git server document for the stages, codes, schemas, and remote identity (REQ-001-REQ-006; `docs/22_mcp/mcp_04_05_git.md`)
   - [ ] Update the allowlist document for the one normalization and the identity comparison (REQ-002, REQ-003; `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`)
   - [ ] Update the config inventory for the load-time root rule (REQ-001, REQ-003; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`)
6. **Phase 6: Tests**
   - [ ] Closed-set membership and Git subset tests (REQ-005; `tests/shared/test_error_codes.py`)
   - [ ] Config-load and `extra` tests (REQ-001, REQ-004; `tests/mcp_servers/git/test_git_models.py`)
   - [ ] Posture and availability normalization tests (REQ-002; `tests/mcp_servers/git/test_git_security.py`)
   - [ ] Request-time normalization equivalence tests (REQ-002; `tests/mcp_servers/git/test_git_security_validation.py`)
   - [ ] Remote-identity equivalence and fail-closed form tests (REQ-003; `tests/mcp_servers/git/test_format_output.py`)
   - [ ] Model-to-schema equivalence tests for all ten Git tools (REQ-004; `tests/mcp_servers/git/test_tools_endpoint.py`)
   - [ ] Code-based rejection tests replacing `[DENIED]` text (REQ-005, REQ-006; `tests/mcp_servers/git/test_git_security_compliance.py`)
   - [ ] Response and audit record read the code rather than the message text (REQ-005; `tests/mcp_servers/git/test_mcp_git.py`)
   - [ ] Pre- and post-condition rejections carry the code, replacing the conditional assertion forms (REQ-005, REQ-006; `tests/mcp_servers/git/test_repository_state.py`)
7. **Phase 7: Deployment and verification**
   - [ ] Confirm the shipped config comments match the enforced rule and that no new config file needs a `deploy.sh` `cp` line (REQ-001, REQ-003; `config/git_mcp_server.toml`)
   - [ ] Run the full validation sequence, including the `repo_scan` docs checker for the changed docs rows (all requirements; `config/git_mcp_server.toml`)

### Release units
**Unit**: code-vocabulary pair | **Phases**: 1, 6 | **Reason**: the code set and its membership test are one contract; the test fails until the registry entry exists, so neither phase validates alone.
**Unit**: normalization set | **Phases**: 3, 6 | **Reason**: the early and authoritative checks are compared by a test that needs both to read the same normalization.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/error_codes.py` | Unit | `uv run pytest tests/shared/test_error_codes.py` | Git codes are members of the closed set and of the Git subset |
| `scripts/mcp_servers/git/git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | Relative, duplicate, and nonexistent roots fail at load |
| `scripts/mcp_servers/git/git_ref_validation.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | Early and authoritative checks agree on a case-variant branch |
| `tests/mcp_servers/git/test_mcp_git.py` | Unit | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Response and audit record read the code, not `[DENIED]` text |
| `tests/mcp_servers/git/test_repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py` | Pre- and post-condition rejections carry the code; no conditional assertion remains |
| `scripts/mcp_servers/git/git_security.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_security_validation.py` | Posture, availability, and request time return the same code |
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | Equivalent URLs authorize; unsupported forms fail closed |
| `scripts/mcp_servers/git/git_tools.py` | Unit/contract | `uv run pytest tests/mcp_servers/test_tool_schema_contract.py tests/mcp_servers/test_mcp_tool_schema_exports.py tests/mcp_servers/git/test_tools_endpoint.py` | Generated schema equals the model constraints |
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Response and audit carry the code |
| `docs/` rows | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Risks
- **Risk**: canonicalizing roots at load rejects an operator configuration that works today (`~/llmagent` in the shipped example) → **Mitigation**: canonicalize the `~` form and fail only on a relative or duplicate entry, and state the stage that reports the failure in the config inventory document.
- **Risk**: schema generation publishes constraints the models enforce loosely, changing what clients send → **Mitigation**: publish only constraints the models enforce; the equivalence test compares generated and hand-written forms before the hand-written dictionaries are removed.
- **Risk**: replacing `[DENIED]` text breaks tests that assert message text → **Mitigation**: convert those tests in the same unit; keep the redacted human-readable detail as a separate field so the human message survives.
- **Risk**: shared-module growth for codes Git alone uses → **Mitigation**: register only the codes Git emits, follow the mdq subset pattern, and let the membership test report any code registered but never emitted.
- **Risk**: overlap with the five later Git MCP plans on `format_output.py`, `git_tools.py`, `errors.py`, `repository_state.py`, and `docs/22_mcp/mcp_04_05_git.md` → **Mitigation**: this Plan defines the contract first and each later Plan re-reads the files before editing; the overlap is recorded in Assumptions.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: shared code vocabulary | Completed | — | 20261211-174332 |  |
| 2 | Phase 2: config-load validation and model policy | Completed | — | 20261211-174337 |  |
| 3 | Phase 3: one normalization | Completed | — | 20261211-174341 |  |
| 4 | Phase 4: remote identity and schema generation | Completed | — | 20261211-174348 |  |
| 5 | Phase 5: documentation | Completed | — | 20261211-160437 |  |
| 6 | Phase 6: tests | In Progress | 20261211-175500 | — | Executed rows in this step: 14, 16, 19 as procedure documents; 13, 17, 18, 20 as the companion test steps of procedures 01, 07, 08, 09 (modules green: 248 passed across the seven executed test modules). Rows 15 (test_git_security.py) and 21 (test_repository_state.py) have no procedure document in the cycle list, so those modules still assert message text and fail against the Rejection contract (15 and 38 failures). No procedure document was invented for them and nothing was forced. |
| 7 | Phase 7: deployment and verification | In Progress | 20261211-175500 | — | Phase 7 checks: shipped config comments confirmed against the enforced rule (procedure 22 applied the gate); no new config file, so deploy.sh needs no cp line (config/git_mcp_server.toml already copied at deploy/deploy.sh:169). Full validation sequence run: ruff clean on the diff scope (4 findings outside it, pre-existing), bandit 5 B101 findings pre-existing, diff-cover 90% (exit 0), repo_scan docs checker run separately (32 passed, the 1 failure is the pre-existing memory-surface inventory test). Only open finding was the Reference-File annotation blocker: the owner approved the deviation and the annotations in `git_service.py` and `write_protection_pipeline.py` were widened to `str | Rejection` (annotation-only, no behavior change), so `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` is clean. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 4 | Accepted remote forms beyond the network schemes are not decided (UNK-01) | yes | 20261211-174200 |
| 6 | Rows 15 (`tests/mcp_servers/git/test_git_security.py`) and 21 (`tests/mcp_servers/git/test_repository_state.py`) have no procedure document: the test modules are unchanged, so their `[DENIED]` text assertions stay red against the code that now returns `Rejection` | no | — |
| 7 | Mypy findings in Reference Files (`scripts/mcp_servers/git/git_service.py:134`, `scripts/mcp_servers/git/write_protection_pipeline.py:180,191,254`): the target files now return `tuple[bool, Rejection]` while these files still annotate `tuple[bool, str]`. They cannot be fixed inside this Plan because Reference Files must not be modified; needs the owner's decision on which plan owns the annotations | yes | 20261211-180500 |
| 6 | Rebase conflict with upstream `a4dc6d377` (plan 20261211-075616_gitreview002, Stage 7 captured evidence): Stage 7 had two shapes, this Plan's `tuple[bool, Rejection]` and the shipped `PostconditionResult`. Resolved by the owner's decision to base on `PostconditionResult` and derive `rejection` from its `condition` and `message`, so the upstream pins and this Plan's code pins both hold; `WriteOutcomeError` stays in `errors.py` (row 2, the closed-set owner) and the code-enumeration conflict is the union. One compliance pin followed the base shape: the push-bypass test asserts `postcondition_mismatch`, the code the captured push rule decides | yes | 20261211-190714 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-091411_01_scripts_shared_error_codes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-091411_02_scripts_mcp_servers_git_errors.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-091411_03_scripts_mcp_servers_git_git_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-091411_04_scripts_mcp_servers_git_git_ref_validation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-091411_05_scripts_mcp_servers_git_git_security.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-091411_06_scripts_mcp_servers_git_repository_state.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-091411_07_scripts_mcp_servers_git_format_output.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-091411_08_scripts_mcp_servers_git_git_tools.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-091411_09_scripts_mcp_servers_git_git_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-091411_10_docs_22_mcp_mcp_04_05_git.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-091411_11_docs_22_mcp_mcp_05_01_access-control-and-allowlists.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-091411_12_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-091411_14_tests_mcp_servers_git_test_git_models.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-091411_16_tests_mcp_servers_git_test_git_security_validation.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-091411_19_tests_mcp_servers_git_test_git_security_compliance.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-091411_22_config_git_mcp_server.toml.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-072357
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `scripts/shared/error_codes.py`, `scripts/mcp_servers/git/errors.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_ref_validation.py`, `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/git_server.py`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `tests/shared/test_error_codes.py`, `tests/mcp_servers/git/test_git_models.py`, `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_repository_state.py`, `config/git_mcp_server.toml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet on `GitConfig.from_dict` | `scripts/mcp_servers/git/git_models.py` | 2 | AC-1 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on config-load validation | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 5 | AC-1 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on config-load validation | `config/git_mcp_server.toml` | 7 | AC-1 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-002 | Background bullet on `validate_protected` versus `_matches_protected` | `scripts/mcp_servers/git/git_security.py` | 3 | AC-1 | `tests/mcp_servers/git/test_git_security.py` | Confirmed by repository evidence |
| REQ-002 | Background bullet on `validate_protected` versus `_matches_protected` | `scripts/mcp_servers/git/repository_state.py` | 3 | AC-1 | `tests/mcp_servers/git/test_git_security_validation.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent, one documented rule | `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | 5 | AC-1 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-003 | Background bullet on `_authorize_remote` (`:181-192`) | `scripts/mcp_servers/git/format_output.py` | 4 | AC-2 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria bullet on equivalent URLs | `config/git_mcp_server.toml` | 7 | AC-2 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-004 | Background bullet on hand-written `inputSchema` | `scripts/mcp_servers/git/git_tools.py` | 4 | AC-3 | `tests/mcp_servers/git/test_tools_endpoint.py` | Confirmed by repository evidence |
| REQ-004 | Background bullet on the missing `extra` policy | `scripts/mcp_servers/git/git_models.py` | 2 | AC-3 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-005 | Background bullet on the 21 `[DENIED]` sites | `scripts/shared/error_codes.py` | 1 | AC-4 | `tests/shared/test_error_codes.py` | Confirmed by repository evidence |
| REQ-005 | Background bullet on `errors.py` having no code | `scripts/mcp_servers/git/errors.py` | 1 | AC-4 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on the code set | `scripts/mcp_servers/git/git_server.py` | 4 | AC-4 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on caller message dependence | `tests/mcp_servers/git/test_git_security_compliance.py` | 6 | AC-4 | this row | Confirmed by repository evidence |
| REQ-006 | Background bullet on the disagreement between the two checks | `scripts/mcp_servers/git/git_ref_validation.py` | 3 | AC-5 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-006 | Implementation Intent, one shared normalization | `scripts/mcp_servers/git/repository_state.py` | 3 | AC-5 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on caller message dependence | `tests/mcp_servers/git/test_mcp_git.py` | 6 | AC-4 | this row | Confirmed by repository evidence |
| REQ-006 | Required Changes bullet on one normalization | `tests/mcp_servers/git/test_repository_state.py` | 6 | AC-5 | this row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-091411 -->
