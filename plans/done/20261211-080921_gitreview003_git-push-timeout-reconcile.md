## Goal
- Make push verification decide from the requested (remote, branch, expected SHA) tuple against the authoritative remote rather than any local tracking ref, bound every termination step after a timeout, and reconcile a timed-out pull or push under the repository serialization lock before the lock is released.

## Priority
High

## Scope
- **In-Scope**: the remote-only push reconciliation component and its delegation from the formatter and Stage 7; the bounded termination sequence (SIGTERM to the process group, bounded grace, SIGKILL escalation, bounded final wait) with a recorded termination result; reconciliation of timed-out pulls and pushes under the lock using captured state or a bounded remote query; the two configurable termination windows; registration of the `termination_result` detail key; the propagation of the requested remote and expected SHA through the pipeline context; the named test modules, `config/git_mcp_server.toml`, and the three documents in the Documentation Impact section.
- **Out-of-Scope**: pull strategy (the pull-preview plan); outcome attribution rules and the evidence-set definition (the write-outcome-evidence plan, which this Plan extends); dedup retry-policy changes (the dedup plan); audit exactly-once emission (the audit-exactly-once plan); condition-code registration and the remote identity normalization, which the completed policy-config-contract plan owns; any change to the write-outcome vocabulary.
- **Dependencies**: the attribution rules and the structured postcondition result come from the write-outcome-evidence plan, and the condition-code names and the canonical remote identity come from the completed policy-config-contract plan.
  - **Depends on**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md` | phase 1 | the condition codes `postcondition_unverifiable` and `postcondition_mismatch` and the remote-identity comparison this Plan reads are registered there.
  - **Depends on**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md` | phase 2 | the per-tool evidence set and the structured postcondition result the reconciliation component reads are defined there; this Plan adds the requested remote and expected SHA to that set.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `31b542d65`.

- `Explicit in code`: the `git_push` branch of `RepositoryState.verify_postcondition` (`scripts/mcp_servers/git/repository_state.py:266-294`) loops over all remotes and passes when any remote-tracking ref whose name equals or ends with `/<branch>` equals HEAD; `verify_postcondition` receives only the tool name and requested branch, not the requested remote.
- `Explicit in code`: `_remote_ref_matches` (`scripts/mcp_servers/git/format_output.py:240-264`) reads a local tracking ref for the requested remote, which can be stale; no path in the Git package runs `git ls-remote` or otherwise queries the remote.
- `Explicit in code`: `_run_git_write` (`scripts/mcp_servers/git/format_output.py:225-234`) sends SIGTERM to the process group on timeout and then calls `proc.wait()` with no timeout, so a child that ignores SIGTERM blocks the per-path lock indefinitely; there is no SIGKILL escalation.
- `Explicit in code`: on `subprocess.TimeoutExpired` the pipeline reports `outcome_unknown` with a post snapshot (`scripts/mcp_servers/git/write_protection_pipeline.py:219-234`); it does not query the remote or inspect merge and rebase state.
- `Explicit in code`: the audit record writes `pre_condition`, `post_condition`, `requested_target`, and `canonical_target` as details (`scripts/mcp_servers/git/git_server.py:448-456`); `termination_result` is not in `DETAILS_ALLOW_LIST` for `mcp_tool_exec` (`scripts/audit_store/events.py:81-123`), so recording it needs a key registration, kept as UNK-03.
- Corrected against the issue: `termination_unconfirmed` is already a `WriteOutcome` member (added by the earlier shell plans after the 2026-12-04 decision the issue cites), so mapping an unconfirmed termination does not need a new outcome; this Plan maps it to the existing member and to `outcome_unknown` for confirmed terminations that reconciliation cannot resolve.
- `Confirmed by repository evidence`: no test in `tests/mcp_servers/git/` uses a child that ignores SIGTERM — the timeout tests mock `os.killpg` (`tests/mcp_servers/git/test_format_output.py:521,543`, `tests/mcp_servers/git/test_git_write_postconditions.py:416`) — and no test has two remotes sharing a branch name; `tests/mcp_servers/git/test_git_service_dispatch.py:857` runs `os.killpg` against a real process group but the child does not resist SIGTERM.
- Consumer scan (`tools/scan_change_consumers.py --seed _run_git_write --seed format_push --seed verify_postcondition`): 235 candidates — 11 direct scripts, 75 direct tests, 10 direct docs, 37 patch-or-import, 83 adr-test citations, 19 testmon; every test module with more than 10 candidates is a target row; `tests/mcp_servers/git/test_git_approval_independence.py` is an import-path candidate only and asserts no timeout or termination behavior, so it is not a target row.
- The earlier Issue `issues/done/20261119-140515_mcpai008_git-postcondition-lifecycle.md` moved the writes to a process group; the bounded wait and the reconciliation remain open.

## Problem
A push to one remote can be accepted because another remote has the same branch at the same commit; a local tracking ref can be stale; a stuck child can hold the repository serialization lock forever; and a timeout is recorded without any evidence that reconciles what landed.

## Reason for Change
Push success and timeout handling need authoritative evidence and bounded steps. High: correctness of remote writes, and an unbounded wait can block a repository indefinitely.

## Implementation Intent
- Preserve the requested remote, branch, and expected local SHA in the pipeline context and verify only that tuple; a remote query runs against the authorized remote only, using the canonical identity the completed policy-config-contract plan defines.
- Consolidate the formatter-level and Stage 7 push checks into one reconciliation component that can use the remote; a failed remote query is `postcondition_unverifiable` and therefore `outcome_unknown`; a confirmed unexpected SHA is `postcondition_mismatch` and therefore `outcome_unknown`, because the remote evidence shows a state the local snapshot cannot prove unchanged.
- Bound termination: SIGTERM to the process group, a bounded grace period, SIGKILL if still running, a bounded final wait, and a recorded termination result (`exited_after_term`, `exited_after_kill`, or unconfirmed, mapped to `outcome_unknown` for a confirmed stop and to the existing `termination_unconfirmed` for an unconfirmed one).
- After a pull or push timeout, inspect HEAD, index, merge, and rebase state or query the remote ref before deciding the outcome, and keep the repository serialization lock until reconciliation completes; record termination and reconciliation results in the audit record.

## Requirements
- `REQ-001`: only the requested remote can satisfy the push postcondition; the check verifies the exact (remote, branch, expected SHA) tuple and a local tracking ref is not the sole evidence.
- `REQ-002`: the remote SHA is compared with the expected SHA; a failed remote query is `postcondition_unverifiable` reporting `outcome_unknown`; a confirmed unexpected SHA is `postcondition_mismatch` reporting `outcome_unknown`.
- `REQ-003`: every termination step is bounded: SIGTERM, bounded grace, SIGKILL escalation, bounded final wait; no timeout path waits indefinitely.
- `REQ-004`: the termination result (`exited_after_term`, `exited_after_kill`, unconfirmed) is recorded and unconfirmed termination is distinguishable from an ordinary timeout in the audit record.
- `REQ-005`: timed-out pulls and pushes are reconciled from captured state or a bounded remote query, and reconciliation completes before the repository lock is released.
- `REQ-006`: the grace and final wait are configuration values; the remote query uses the authorized remote only and never widens the authorized set.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the
completed policy-config-contract plan and with the sibling Git MCP plans that run after this
Plan — see Risks. Verified by
`uv run python tools/finalize_plan.py plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | Modify | Add the bounded termination window fields (grace and final wait) with the documented defaults and reject negatives | `REQ-006`, AC-6 | `GitConfig.from_dict` today has no termination window fields; `rules/persisted-schema-change.md` does not apply | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Modify | Add the requested remote and expected SHA to the push evidence set, capture merge and rebase state, remove the all-remote scan, and own the one reconciliation component the formatter and Stage 7 both call | `REQ-001`, `REQ-002`, `REQ-005`, AC-1, AC-2 | `verify_postcondition:266-294` scans all remotes and receives no remote name; `format_output.py` imports this module, so the shared component sits at this level | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `scripts/mcp_servers/git/format_output.py` | Modify | Bound the termination sequence with SIGKILL escalation and a bounded final wait, record the termination result, and delegate the push postcondition to the reconciliation component instead of the local tracking ref | `REQ-003`, `REQ-001`, `REQ-002`, AC-2, AC-3 | `_run_git_write:225-234` waits unbounded after SIGTERM; `_remote_ref_matches` reads a local tracking ref | `tests/mcp_servers/git/test_format_output.py` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Reconcile a timed-out pull or push under the lock before release and carry the termination result into the pipeline result | `REQ-003`, `REQ-005`, AC-3, AC-5 | The timeout branch at `:219-234` reports `outcome_unknown` with a snapshot and no reconciliation | `tests/mcp_servers/git/test_git_write_postconditions.py` | Verified |
| `scripts/mcp_servers/git/git_service.py` | Modify | Pass the requested remote and the expected SHA into the pipeline context and carry the recorded termination and reconciliation values through the dispatch result | `REQ-001`, `REQ-004`, AC-4 | `git_pull`/`git_push` handlers read `remote` from args but the pipeline receives only tool name and branch | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `scripts/audit_store/events.py` | Modify | Register `termination_result` as an allowed `mcp_tool_exec` detail key per the 2026-12-05 registration convention | `REQ-004`, AC-4 | `DETAILS_ALLOW_LIST` at `scripts/audit_store/events.py:81-123` lists no key that can carry the termination result | `tests/audit_store/test_events.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify | Carry the recorded termination result, condition code, and attributed outcome into the audit record and the client response | `REQ-004`, AC-4 | `_emit_audit_event` already takes `error_code` and `write_outcome`; the response path reads `exc.outcome` | `tests/mcp_servers/git/test_mcp_git.py` | Verified |
| `config/git_mcp_server.toml` | Modify | Record the two termination-window values with the recommended defaults | `REQ-006`, AC-6 | The config file has no termination window entries today | `tests/mcp_servers/git/test_git_models.py` | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Register the `termination_result` detail key in the details-key table and state the unconfirmed-versus-ordinary-timeout distinction | `REQ-004`, AC-4 | The details-key table at `:29` and the key row at `:58` are the document's current registration surface | `tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Describe the remote-only push verification, the bounded termination sequence, and reconciliation under the lock | `REQ-001`, `REQ-003`, `REQ-005` | The document covers push postconditions and timeouts but describes neither the remote query nor the bounded steps | `tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Record the two new `config/git_mcp_server.toml` keys and their defaults | `REQ-006`, AC-6 | The inventory row for `config/git_mcp_server.toml` | `tools/check_docs_quality.py` | Verified |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Default and negative-value cases for the two termination window fields | `REQ-006`, AC-6 | `:25,38` exercise `expanduser` only; no termination window cases exist | this row | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Modify | A real child that ignores SIGTERM reaches the SIGKILL escalation and the bounded final wait; a successful push followed by a remote-query failure reports unverifiable | `REQ-002`, `REQ-003`, AC-2, AC-3 | `:516-545` mock `os.killpg` only, so the escalation and bounds are untested | this row | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Two remotes sharing a branch name: only the requested remote satisfies the postcondition; merge and rebase evidence cases | `REQ-001`, `REQ-005`, AC-1 | No two-remote test exists in `tests/mcp_servers/git/` | this row | Verified |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Reconciliation precedes the lock release; attribution through remote evidence follows the completed write-outcome-evidence rules | `REQ-002`, `REQ-005`, AC-2, AC-5 | `:410-416` mock the timeout without reconciliation; `:109` asserts the mapping the earlier Plan replaced | this row | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | The dispatch context carries the requested remote and expected SHA and the recorded termination result | `REQ-001`, `REQ-004`, AC-4 | `:857` is the only real-process-group test and does not resist SIGTERM | this row | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | The audit record distinguishes unconfirmed termination from an ordinary timeout and the response carries the same values | `REQ-004`, AC-4 | The audit assertions read `write_outcome` and `error_code` but no termination result | this row | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | The remote query runs against the authorized remote only and does not widen the authorized set | `REQ-006`, AC-6 | Compliance tests cover remote authorization at the call boundary; the query path is new | this row | Verified |
| `tests/audit_store/test_events.py` | Modify | Assert `termination_result` is an allowed `mcp_tool_exec` detail key | `REQ-004`, AC-4 | `tests/audit_store/test_events.py` pins the details allow list | this row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/write_outcome.py` | The closed vocabulary the termination and reconciliation mappings read; unchanged | `REQ-002`, `REQ-004` |
| `scripts/shared/error_codes.py` | The closed code set that already registers `postcondition_unverifiable` and `postcondition_mismatch` through the completed policy-config-contract plan | `REQ-002` |
| `scripts/shared/tool_constants.py` | The Git write tools pinned there; no pinned value changes | `REQ-006` |
| `skills/DESIGN.md` | Import layer contract: `format_output.py` cannot import `git_service.py`, so the shared reconciliation component sits at the `repository_state.py` level | `REQ-001` |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Citation-only consumer of 83 scan candidates; read to confirm no statement contradicts the new rules; not edited | `REQ-001`, `REQ-003` |
| `tests/mcp_servers/git/test_git_approval_independence.py` | Import-path consumer checked by the scan; asserts no timeout or termination behavior, so it is not a target row | Consumer scan |

## Acceptance Criteria
- `AC-1` (`REQ-001`): only the requested remote can satisfy the push postcondition, and a local tracking ref is not the sole evidence.
- `AC-2` (`REQ-002`): the remote SHA is compared with the expected SHA; a failed remote query reports `postcondition_unverifiable` with `outcome_unknown`, and a confirmed unexpected SHA reports `postcondition_mismatch` with `outcome_unknown`.
- `AC-3` (`REQ-003`): no timeout path waits indefinitely, and a SIGTERM-resistant child is escalated to SIGKILL and then bounded by the final wait.
- `AC-4` (`REQ-004`): unconfirmed termination is distinguishable from an ordinary timeout in the audit record, through the recorded termination result and the mapped outcome.
- `AC-5` (`REQ-005`): reconciliation completes before the repository serialization lock is released.
- `AC-6` (`REQ-006`): the two windows are configuration with the documented defaults, and the remote query uses the authorized remote only.

## Tests
- `REQ-001`: two remotes sharing a branch name in `tests/mcp_servers/git/test_repository_state.py` — a push verified against one remote must not be satisfied by the other.
- `REQ-002`: a successful push followed by a simulated remote-query failure in `tests/mcp_servers/git/test_format_output.py` asserts `postcondition_unverifiable` and `outcome_unknown`; a confirmed different SHA asserts `postcondition_mismatch`.
- `REQ-003`: a real child that ignores SIGTERM in `tests/mcp_servers/git/test_format_output.py` asserts the SIGKILL escalation, the bounded grace, the bounded final wait, and the recorded result.
- `REQ-005`: a reconciliation test in `tests/mcp_servers/git/test_git_write_postconditions.py` asserts reconciliation runs inside the lock block before the lock is released.
- `REQ-004`: `tests/mcp_servers/git/test_mcp_git.py` distinguishes unconfirmed termination from an ordinary timeout in the audit record and the response; `tests/audit_store/test_events.py` pins the key registration.
- `REQ-006`: defaults and negative-value cases in `tests/mcp_servers/git/test_git_models.py`; an authorized-remote-only query case in `tests/mcp_servers/git/test_git_security_compliance.py`.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker for the changed docs rows and the diff-cover gate on the changed lines.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide and `22_mcp/mcp_01_system_overview.md` for the server spec. `REQ-001`, `REQ-003`, and `REQ-005` drive `docs/22_mcp/mcp_04_05_git.md` (push verification, timeout, and reconciliation); `REQ-004` drives `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (the details-key table row for `termination_result`); `REQ-006` drives `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`. Documentation is current-specification-only English.

## Assumptions
- Unconfirmed termination maps to the existing `termination_unconfirmed` member rather than a new outcome; `outcome_unknown` remains the value for a confirmed stop whose landing cannot be reconciled. The issue's "unless the owner approves a dedicated outcome" was written before that member existed in the vocabulary.
- The reconciliation component lives in `scripts/mcp_servers/git/repository_state.py` because `format_output.py` imports that module, `repository_state.py` cannot import `format_output.py`, and a component both stages call must sit below both in the import layer.
- The remote query runs as a bounded `git ls-remote` subprocess against the canonical identity of the authorized remote only, reusing the existing per-call timeout window; no unbounded wait is introduced anywhere.
- Recommended defaults for the two windows are 3 seconds each as configuration values (UNK-01); the owner can change the numbers without a design change.
- Registering `termination_result` in `DETAILS_ALLOW_LIST` follows the 2026-12-05 owner convention that live key=value pairs the entry files emit are registered in the shared allow list (UNK-03); no other detail key is added.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The grace period and final wait values | No repository statement decides the numbers | Recommendation: 3 seconds each as configuration; proceed with the recommended defaults and record them in the config inventory | no |
| UNK-02 | Whether a post-push remote query needs credentials the server holds | `Needs confirmation`; the query path does not exist yet | Recommendation: query only the already-configured authorized remote through its existing remote configuration; if the query fails on credentials, report `postcondition_unverifiable` with `outcome_unknown` and never widen the authorized set | no |
| UNK-03 | Whether `termination_result` may be registered as an `mcp_tool_exec` detail key | `Needs confirmation`; the 2026-12-05 convention covers keys the entry files emit, and no recorded decision covers this key | Recommendation: register it, because the audit record has no other allowed key that can carry the termination result without weakening a comparability claim | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | Modify | 3 importers inside the Git package plus the config-inventory tests | 2 | 3 | None: `scripts/` is rsynced; `config/git_mcp_server.toml` is copied by its existing `cp` line |
| `scripts/mcp_servers/git/repository_state.py` | Modify | 6 importers, the widest fan-in in the Git package; the reconciliation component is read by the formatter and the pipeline | 2 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/format_output.py` | Modify | 1 importer, but every write formatter path runs through it; the termination sequence changes runtime behavior | 2 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | 1 importer (`git_service.py`), reached by every mutating call; the lock scope extends over reconciliation | 3 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_service.py` | Modify | 1 importer; dispatch and every write handler | 2 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/audit_store/events.py` | Modify | 7 importers plus every audit writer; the allow list is validated at append time | 5 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/git/git_server.py` | Modify | 0 importers; the HTTP call boundary for all ten tools, 8 audit call sites | 6 | 3 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `config/git_mcp_server.toml` | Modify | Two new keys; loaded by `GitConfig.load()` | 4 | 2 | Yes: `config/*.toml` is copied by an individual `cp` line in `deploy.sh`; the existing git line covers this file, no new line is needed |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Details-key table read by the docs checker | 17 | 2 | None |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Git task mapping and docs checker surface | 7 | 2 | None |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Config inventory and generated reference blocks | 0 | 2 | None |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Git config surface | 0 | 2 | None |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Formatter and termination surface shared with sibling Git MCP plans | 1 | 1 | None |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Post-condition assertion surface | 5 | 2 | None |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Attribution, timeout, and lock-scope surface | 1 | 1 | None |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Dispatch context surface | 3 | 2 | None |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Response and audit-surface tests | 3 | 2 | None |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Compliance surface with live write cases | 4 | 2 | None |
| `tests/audit_store/test_events.py` | Modify | Details-allow-list pin for every server | 6 | 2 | None |

## Design
- Architecture: one reconciliation component owns the push decision. It sits in `scripts/mcp_servers/git/repository_state.py` (`format_output.py` imports it; `repository_state.py` cannot import `format_output.py` per the import direction `git_service -> format_output`, so a component called by both the formatter and Stage 7 must be at the `repository_state.py` level or below). The formatter and the `git_push` branch of `verify_postcondition` both delegate to it; the all-remote scan is removed. The component verifies only the (requested remote, branch, expected SHA) tuple: the expected SHA is the local HEAD captured at snapshot time, and the authoritative value is a bounded `git ls-remote` query against the canonical identity of the requested authorized remote. A query failure is `postcondition_unverifiable` → `outcome_unknown`; a confirmed different SHA is `postcondition_mismatch` → `outcome_unknown`, because remote state cannot be proven unchanged from a local snapshot.
- Bounded termination: SIGTERM to the process group, a grace window, SIGKILL if still running, a bounded final wait. Returncode `-15` records `exited_after_term`, `-9` records `exited_after_kill`, and a final wait that cannot confirm the stop records `unconfirmed`, mapped to `outcome_unknown` for confirmed stops and to the existing `termination_unconfirmed` for unconfirmed ones. No `proc.wait()` without a timeout remains in the write path.
- Lock scope: the timeout reconciliation runs inside the existing per-canonical-path lock block before release, so a reconciled outcome cannot be observed by a racing writer; the reconciliation query itself is bounded by the existing per-call timeout window plus the two configured windows, so no new unbounded wait exists.
- Audit mapping: `error_code` carries the condition code, `write_outcome` carries the attributed outcome, and `termination_result` carries the termination result as a registered `mcp_tool_exec` detail key; the response and the dedup `result_code` read the same values through the existing propagation.
- Predictable fallout check: `uv run python tools/check_module_size.py` reports every `scripts/` module at most 32768 B, and the largest target row is `git_server.py` at 21,131 B (`repository_state.py` 17,665 B, `format_output.py` 12,842 B), so the component, the windows, and the delegation must keep each target module under its ceiling. `tools/check_skill_size.py` does not cover `docs/`, `plans/`, or `tools/`. No pinned tool count changes: `tests/shared/test_tool_constants.py` pins the Git write tools against `RETRYABLE_TOOLS`; no pinned value changes, and a timeout already reports a non-retryable member, so the gate behavior only sharpens.
- Validation quality baseline: radon per target file — `format_output.py` B (5.07 average), `repository_state.py` A (3.85), `git_server.py` A (3.31), `write_protection_pipeline.py` A (2.45), `git_service.py` A (1.74), `git_models.py` A (1.44); the timeout branch growth in `format_output.py` should not push the module beyond grade B, the current average. vulture at 80% confidence reports 8 findings across the Git package, none in the paths this Plan changes; bandit over `scripts/mcp_servers/git/` reports 5 findings, all severity low, all in the subprocess patterns this Plan extends; the baseline full-suite run reported 6 failed / 19110 passed, none in the Git package or audit-store modules; CI's coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7.
- Architecture graph facts (grimp over `mcp_servers`, `shared`, `db`): fan-in/fan-out — `repository_state.py` 6/0, `format_output.py` 1/3, `git_service.py` 1/10, `git_server.py` 0/18, `write_protection_pipeline.py` 1/3, `git_models.py` 3/4, `audit_store/events.py` reaches no `mcp_servers` module, `shared.error_codes` 7/1. The reconciliation component in `repository_state.py` keeps it a leaf; cycle enumeration is unavailable in the installed grimp version and `lint-imports` is not installed. Missing tooling for this Path B pass: `pyan3`, `lint-imports`, `universal-ctags`, `git-fame`, `semgrep`.
- Operational dependency inspection: `git-mcp` is a mandatory component in `registry/manifests/component_mandatoriness.yaml` (fail-closed safety role, port 8014); the reconciliation query runs inside the service process with the same remote configuration the write uses, so no new credential surface is opened; `pip-audit` gitpython advisories recorded in the completed policy-config-contract plan are unchanged; `deploy.sh` rsyncs `scripts/` wholesale and copies `config/git_mcp_server.toml` by the existing `cp` line.
- Historical evidence: `issues/done/20261119-140515_mcpai008_git-postcondition-lifecycle.md` moved the writes to a process group and left the bounded wait and reconciliation; the 2026-12-04 outcome decision and the later shell-plan additions are the precedent this Plan follows by mapping only to existing members.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes; the `termination_result` registration is a details-key entry, not an event-contract field change.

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

1. **Phase 1: Termination window configuration**
   - [ ] Add the grace and final wait fields with the documented defaults and reject negatives (REQ-006; `scripts/mcp_servers/git/git_models.py`)
2. **Phase 2: One reconciliation component**
   - [ ] Add the requested remote and expected SHA to the evidence set, capture merge and rebase state, and own the reconciliation component (REQ-001, REQ-002, REQ-005; `scripts/mcp_servers/git/repository_state.py`)
   - [ ] Remove the all-remote scan and delegate the `git_push` branch to the component (REQ-001; `scripts/mcp_servers/git/repository_state.py`)
3. **Phase 3: Bounded termination**
   - [ ] Replace the unbounded wait with the bounded sequence and the recorded termination result (REQ-003, REQ-004; `scripts/mcp_servers/git/format_output.py`)
   - [ ] Delegate the push postcondition to the reconciliation component (REQ-001, REQ-002; `scripts/mcp_servers/git/format_output.py`)
4. **Phase 4: Reconciliation under the lock**
   - [ ] Reconcile timed-out pulls and pushes inside the lock block before release and carry the termination result into the pipeline result (REQ-003, REQ-005; `scripts/mcp_servers/git/write_protection_pipeline.py`)
5. **Phase 5: Context propagation**
   - [ ] Pass the requested remote and expected SHA into the pipeline context and carry the recorded values through the dispatch result (REQ-001, REQ-004; `scripts/mcp_servers/git/git_service.py`)
6. **Phase 6: Details-key registration**
   - [ ] Register `termination_result` for `mcp_tool_exec` (REQ-004; `scripts/audit_store/events.py`)
7. **Phase 7: Call boundary**
   - [ ] Carry the termination result, condition code, and attributed outcome into the audit record and the response (REQ-004; `scripts/mcp_servers/git/git_server.py`)
8. **Phase 8: Config values**
   - [ ] Record the two window values with the recommended defaults (REQ-006; `config/git_mcp_server.toml`)
9. **Phase 9: Documentation**
   - [ ] Register the detail key and the unconfirmed-versus-timeout distinction (REQ-004; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
   - [ ] Describe the remote-only verification, bounded termination, and reconciliation under the lock (REQ-001, REQ-003, REQ-005; `docs/22_mcp/mcp_04_05_git.md`)
   - [ ] Record the new config keys in the inventory (REQ-006; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`)
10. **Phase 10: Tests**
    - [ ] Window defaults and negative-value cases (REQ-006; `tests/mcp_servers/git/test_git_models.py`)
    - [ ] Real SIGTERM-resistant child, SIGKILL escalation, bounded final wait, and remote-query failure (REQ-002, REQ-003; `tests/mcp_servers/git/test_format_output.py`)
    - [ ] Two remotes sharing a branch name and merge/rebase evidence cases (REQ-001, REQ-005; `tests/mcp_servers/git/test_repository_state.py`)
    - [ ] Reconciliation precedes the lock release (REQ-002, REQ-005; `tests/mcp_servers/git/test_git_write_postconditions.py`)
    - [ ] Dispatch context carries the remote, expected SHA, and recorded values (REQ-001, REQ-004; `tests/mcp_servers/git/test_git_service_dispatch.py`)
    - [ ] Audit record and response distinguish unconfirmed termination from an ordinary timeout (REQ-004; `tests/mcp_servers/git/test_mcp_git.py`)
    - [ ] Authorized-remote-only query cases (REQ-006; `tests/mcp_servers/git/test_git_security_compliance.py`)
    - [ ] Details-allow-list pin for the registered key (REQ-004; `tests/audit_store/test_events.py`)
11. **Phase 11: Deployment and verification**
    - [ ] Run the full validation sequence, including the `repo_scan` docs checker for the changed docs rows and the diff-cover gate; confirm `scripts/` is covered by the existing `deploy.sh` rsync and the existing `config` `cp` line (all requirements; `scripts/mcp_servers/git/format_output.py`)

### Release units
**Unit**: bounded termination | **Phases**: 3, 10 | **Reason**: the recorded termination result and the bounded wait break the mocked-`os.killpg` assertions until the real-child test lands; neither phase validates alone.
**Unit**: reconciliation component and its pins | **Phases**: 2, 4, 6, 10 | **Reason**: the component delegation fails the two-remote and lock-scope tests until Phase 10, and the details-key pin in `tests/audit_store/test_events.py` fails until Phase 6 registers the key.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | Window defaults apply; negative values fail at load |
| `scripts/mcp_servers/git/repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py` | Only the requested remote satisfies the push postcondition; two remotes sharing a branch name are decided independently |
| `scripts/mcp_servers/git/format_output.py` | Unit | `uv run pytest tests/mcp_servers/git/test_format_output.py` | A SIGTERM-resistant child reaches SIGKILL within the bounded windows; a query failure reports `postcondition_unverifiable` |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py` | Reconciliation completes before the lock is released |
| `scripts/mcp_servers/git/git_service.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | The context carries the remote, expected SHA, and recorded values |
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_events.py` | `termination_result` is an allowed `mcp_tool_exec` detail key |
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Unconfirmed termination and an ordinary timeout are distinguishable in the record and the response |
| `docs/` rows | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the details-key table lists the registered key |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Risks
- **Risk**: the remote query runs under the repository lock, so a slow or failing network increases lock hold time → **Mitigation**: the query is bounded by the per-call timeout window and the two configured windows; a failed query resolves quickly to `postcondition_unverifiable` and releases the lock.
- **Risk**: changing `verify_postcondition` behavior for pushes breaks tests that accept any remote's tracking ref → **Mitigation**: every test module with scan candidates above 10 is a target row; the two-remote case is added in the same unit.
- **Risk**: mapping unconfirmed termination to `termination_unconfirmed` changes the value the dedup gate and the agent recorder see for Git timeouts → **Mitigation**: the member is already in `NO_AUTO_RETRY_OUTCOMES`, so retry behavior only sharpens; `tests/shared/test_tool_constants.py` confirms no pinned value changes.
- **Risk**: SIGKILL escalation can kill a child that was about to finish cleanly if the grace period is too short → **Mitigation**: the grace period is configuration; the recorded result distinguishes `exited_after_term` from `exited_after_kill`, so an operator can tune the window without changing semantics.
- **Risk**: overlap with sibling Git MCP plans on `repository_state.py`, `format_output.py`, `git_server.py`, `test_format_output.py`, `test_repository_state.py`, `test_git_write_postconditions.py`, `test_git_service_dispatch.py`, `test_mcp_git.py`, `test_git_security_compliance.py`, and `docs/22_mcp/mcp_04_05_git.md` → **Mitigation**: this Plan runs after the write-outcome-evidence plan in the batch order and re-reads each file before editing; the condition codes and remote identity were frozen by the completed policy-config-contract plan.
- **Risk**: the details-key registration needs an owner decision that has not been recorded (UNK-03) → **Mitigation**: the registration is a one-key addition following the 2026-12-05 convention; if the owner declines, the termination result stays inside `error_kind` and the plan rows collapse to the existing key.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: termination window configuration | Completed | 20261211-103232 | 20261211-233318 | Procedure document generated this cycle. |
| 2 | Phase 2: one reconciliation component | Completed | 20261211-103232 | 20261211-233318 | Procedure document generated this cycle. |
| 3 | Phase 3: bounded termination | Completed | 20261211-103232 | 20261211-233318 | Procedure document generated this cycle; release unit member, cannot be validated alone. |
| 4 | Phase 4: reconciliation under the lock | Completed | 20261211-103232 | 20261212-000459 | Procedure document generated this cycle; release unit member, cannot be validated alone. |
| 5 | Phase 5: context propagation | Completed | 20261211-103232 | 20261212-010000 | Procedure document generated this cycle. |
| 6 | Phase 6: details-key registration | Completed | 20261211-103232 | 20261212-010237 | Procedure document generated this cycle; release unit member, cannot be validated alone. |
| 7 | Phase 7: call boundary | Completed | 20261211-103232 | 20261212-011111 | Procedure document generated this cycle. |
| 8 | Phase 8: config values | Completed | 20261211-103232 | 20261212-011241 | Procedure document generated this cycle. |
| 9 | Phase 9: documentation | Completed | 20261211-103232 | 20261212-012456 | Procedure documents generated this cycle. |
| 10 | Phase 10: tests | Completed | 20261211-103232 | 20261212-021145 | Procedure documents generated this cycle; release unit member, cannot be validated alone. |
| 11 | Phase 11: deployment and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Window values proceed with the recommended defaults pending owner confirmation (UNK-01) | no | — |
| 2 | Query credentials pending confirmation; proceeding with the authorized-remote-only recommendation (UNK-02) | no | — |
| 6 | `termination_result` key registration pending confirmation; proceeding with the recommended registration (UNK-03) | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-095110_01_scripts_mcp_servers_git_git_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-095110_02_scripts_mcp_servers_git_repository_state.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-095110_03_scripts_mcp_servers_git_format_output.py.md | 3,11 | Procedure | Completed | — | — |
| implementations/20261211-095110_04_scripts_mcp_servers_git_write_protection_pipeline.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-095110_05_scripts_mcp_servers_git_git_service.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-095110_06_scripts_audit_store_events.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-095110_07_scripts_mcp_servers_git_git_server.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261211-095110_08_config_git_mcp_server.toml.md | 8 | Procedure | Completed | — | — |
| implementations/20261211-095110_09_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 9 | Procedure | Completed | — | — |
| implementations/20261211-095110_10_docs_22_mcp_mcp_04_05_git.md.md | 9 | Procedure | Completed | — | — |
| implementations/20261211-095110_11_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 9 | Procedure | Completed | — | — |
| implementations/20261211-095110_12_tests_mcp_servers_git_test_git_models.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261211-095110_18_tests_mcp_servers_git_test_git_security_compliance.py.md | 10 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-080921
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/audit_store/events.py`, `scripts/mcp_servers/git/git_server.py`, `config/git_mcp_server.toml`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `tests/mcp_servers/git/test_git_models.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/audit_store/test_events.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet on the all-remote scan (`:266-294`) | `scripts/mcp_servers/git/repository_state.py` | 2 | AC-1 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on the pipeline context | `scripts/mcp_servers/git/git_service.py` | 5 | AC-1 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on consolidating the push checks | `scripts/mcp_servers/git/format_output.py` | 3 | AC-1 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-001 | Acceptance Criteria bullet on the requested remote only | `docs/22_mcp/mcp_04_05_git.md` | 9 | AC-1 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-002 | Background bullet on the local tracking ref (`scripts/mcp_servers/git/format_output.py:240-264`) | `scripts/mcp_servers/git/format_output.py` | 3 | AC-2 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent, query failure and mismatch mapping | `tests/mcp_servers/git/test_git_write_postconditions.py` | 10 | AC-2 | this row | Confirmed by repository evidence |
| REQ-003 | Background bullet on the unbounded `proc.wait()` | `scripts/mcp_servers/git/format_output.py` | 3 | AC-3 | `tests/mcp_servers/git/test_format_output.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent, bounded steps | `docs/22_mcp/mcp_04_05_git.md` | 9 | AC-3 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-004 | Background bullet on the details-key surface | `scripts/audit_store/events.py` | 6 | AC-4 | `tests/audit_store/test_events.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes bullet on recording termination | `scripts/mcp_servers/git/git_server.py` | 7 | AC-4 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-004 | Acceptance Criteria bullet on the distinguishable record | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 9 | AC-4 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-005 | Background bullet on the unreconciled timeout | `scripts/mcp_servers/git/write_protection_pipeline.py` | 4 | AC-5 | `tests/mcp_servers/git/test_git_write_postconditions.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on reconciliation under the lock | `scripts/mcp_servers/git/repository_state.py` | 2 | AC-5 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-006 | Unresolved Questions bullet on the window values | `scripts/mcp_servers/git/git_models.py` | 1 | AC-6 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes bullet on the config values | `config/git_mcp_server.toml` | 8 | AC-6 | `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-006 | Constraints bullet on the authorized remote only | `tests/mcp_servers/git/test_git_security_compliance.py` | 10 | AC-6 | this row | Confirmed by repository evidence |
| REQ-006 | Implementation Intent, documented defaults | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 9 | AC-6 | `tools/check_docs_quality.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-095110 -->
