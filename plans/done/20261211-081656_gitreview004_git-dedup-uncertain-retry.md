## Goal
- Make an uncertain Git write non-retryable in the dedup gate by aligning its declared retry policy with the behavior the gate can actually honor, so that lease expiry, an interrupted attempt, or a degraded store never authorizes re-execution of a Git write that may already have landed.

## Priority
High

## Scope
- **In-Scope**: the declared `retry_policy` of the five Git write tools, decided as `never` (the recommended option); the reference data that must agree with the declaration; the existing gate paths proven for Git tools by tests — interrupted-attempt reacquisition, the degraded storeless fallback, attempt-cap exhaustion, snapshot-matched replay, and truncated results; the metadata validation test that already compares the declarations against the reference data; the named test modules and the two documents in the Documentation Impact section.
- **Out-of-Scope**: outcome attribution (the write-outcome-evidence plan); push reconciliation against the remote and bound termination (the push-timeout-reconcile plan); audit exactly-once emission (the audit-exactly-once plan); pull preview strategy (the pull-preview plan); retry policies of the other nine servers; any change to `NO_AUTO_RETRY_OUTCOMES` or the outcome vocabulary; any change to `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_ledger.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/tool_metadata.py`, or the dedup store schema — the gate already refuses every no-auto-retry outcome for every retry class, so this Plan changes no gate code.
- **Dependencies**: this Plan reads the attribution rules and the condition codes the earlier plans define, and it runs after the attribution unit so the value it stores is the attributed one.
  - **Depends on**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md` | phase 4 | the outcome the gate stores for a Git write is the one that plan's attribution decides; without it a landed write can be recorded as `confirmed_not_applied` and stay retryable.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `31b542d65`.

- `Explicit in code`: `scripts/mcp_servers/git/git_tools.py` declares `retry_policy` `same_logical_call_only` and `reconciliation_policy` `local_state` for `git_add`, `git_commit`, `git_checkout`, `git_pull`, `git_push` (lines 191-192, 221-222, 259-260, 297-298, 335-336); `scripts/shared/tool_metadata.py:48-49` puts `same_logical_call_only` in `RETRY_POLICY_RETRYABLE_VALUES`, so `retry_policy_is_retryable()` returns `True` for all five tools.
- `Explicit in code`: `scripts/mcp_servers/dispatch.py:231-233` resolves `retryable` from the declared policy and `scripts/mcp_servers/dedup_gate.py:281` passes it as `allow_interrupted_recovery=retryable`; the degraded storeless decision at `scripts/mcp_servers/dispatch.py:420-445` lets a retryable tool proceed with the audited `store_error` marker while a non-retryable tool fails closed.
- `Explicit in code`: a persisted outcome that is a member of `NO_AUTO_RETRY_OUTCOMES` is refused for every retry class and routed to reconciliation (`scripts/mcp_servers/dedup_gate.py:188-250`), so the outcome-based rule already exists; what remains open for Git is the interrupted path, the store-error path, and the value that was recorded.
- Corrected against the issue: at HEAD `31b542d65` `NO_AUTO_RETRY_OUTCOMES` has four members — `{outcome_unknown, applied_audit_failed, partially_applied, termination_unconfirmed}` — not two; `partially_applied` and `termination_unconfirmed` were added by the earlier shell plans after the decision the issue cites. The existing refusal already reads the set as a whole, so no gate change follows from the correction.
- `Explicit in code`: `RETRYABLE_TOOLS` in `scripts/shared/tool_constants.py:192-211` lists the five Git write tools, and `tests/shared/test_tool_constants.py::TestRetryClassDriftConsistency` asserts that the declared retryable set equals that reference data, so a policy change must move both sides together; the same class is the metadata validation test the issue asks for.
- `Explicit in code`: the ledger row already carries `result_code` (`scripts/shared/mcp_dedup_rows.py:66,104`), which holds the recorded outcome, so storing the structured outcome needs no schema change and `rules/persisted-schema-change.md` does not apply.
- `Confirmed by repository evidence`: no reconciler can prove `confirmed_not_applied` for a Git tool inside the dedup layer. `store.reconcile_execution()` in `scripts/mcp_servers/dedup_gate.py:342-344` moves the lease row to a reconciled state; it reads no repository facts. The only evidence that can prove non-application is the Git postcondition check, which lives in the Git package and is read through the recorded outcome, not through the gate. This is why the issue's `reconcile_then_retry` option is not available today, per its own instruction to stop and report when a reconciler for a tool does not exist.
- Consumer scan (`tools/scan_change_consumers.py --seed retry_policy_is_retryable --seed allow_interrupted_recovery --seed _retryable --seed RETRYABLE_TOOLS`): 433 candidates — 17 direct scripts, 18 direct tests, 5 direct docs, 108 patch-or-import, 68 adr-test citations, 217 testmon. Every test module above the pin floor is a target row; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (37 candidates) is citation-only and not edited.

## Problem
An add, commit, checkout, pull, or push that may already have changed repository state can be re-executed automatically after a lease expiry, and a retryable declaration lets it run even when the durable store is unavailable, because the gate's generic retry classes cannot know that a Git write landed.

## Reason for Change
Only operation-specific reconciliation can show that a Git write did not land, and no such reconciler exists in the dedup layer, so the declared policy must not claim a retry class the gate cannot honor for Git. High: duplicate repository mutation.

## Implementation Intent
- Declare `never` for the five Git write tools, the recommended option, and move the matching reference membership so the drift check stays green. Keep `reconciliation_policy` `local_state`.
- Do not change the gate or the dispatch decision logic: with `never` the interrupted-recovery flag is `False`, the degraded decision fails closed, and the outcome-based refusal already routes every no-auto-retry outcome to reconciliation. Prove this for Git tools with tests rather than with new branches.
- A new attempt is authorized only after reconciliation evidence exists for the tool, which means a fresh logical call with a new idempotency key after the caller has the postcondition evidence; the gate must not reopen the existing row.
- Keep snapshot-matched replay for completed rows unchanged, and keep the recorded outcome in the existing `result_code` column instead of a formatted output.
- Record that no reconciler proves `confirmed_not_applied` inside the dedup layer, and that the policy value is a decision pending owner confirmation (UNK-01).

## Requirements
- `REQ-001`: each of the five Git write tools declares `retry_policy` `never`; the declaration and the reference data agree through the existing metadata validation test.
- `REQ-002`: an interrupted Git write is never reacquired automatically; lease expiry alone never authorizes re-execution.
- `REQ-003`: in degraded storeless mode a Git write fails closed instead of proceeding with the audited `store_error` marker.
- `REQ-004`: a new attempt is authorized only by reconciliation evidence proving `confirmed_not_applied`; the gate refuses to reopen the row without it.
- `REQ-005`: completed replay stays snapshot-matched with complete stored evidence, and the structured outcome stays readable through the existing `result_code` column; no schema change.
- `REQ-006`: the retry behavior of the other servers' tools is unchanged; this Plan changes no gate or dispatch branch, only the Git declarations and the reference membership.
- `REQ-007`: the documentation states which Git writes are retryable and why, including that the `never` declaration follows from the absence of a dedup-layer reconciler.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the
completed policy-config-contract plan and with the sibling Git MCP plans — see Risks. Verified by
`uv run python tools/finalize_plan.py plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Modify | The declared policy is the retry authority the gate reads, so the Git write tools must state a class the gate can honor for them | `REQ-001`, `REQ-007`, AC-1 | `retry_policy` `same_logical_call_only` at `:191,221,259,297,335` | `tests/shared/test_tool_constants.py`, `tests/mcp_servers/test_tool_schema_contract.py` | Verified |
| `scripts/shared/tool_constants.py` | Modify | Reference data must agree with the declaration; the drift check reports contradiction when the two sources disagree | `REQ-001`, AC-1 | `RETRYABLE_TOOLS` lists the five tools at `:202-207` | `tests/shared/test_tool_constants.py` | Verified |
| `scripts/mcp_servers/dedup_gate.py` | Modify | The interrupted-recovery flag is the resolved declared policy, so the refusal for Git comes from the flag with no Git branch added | `REQ-002`, `REQ-004`, AC-2, AC-4 | `allow_interrupted_recovery=retryable` at `:281`; the outcome-based refusal at `:188-250` already routes every no-auto-retry outcome | `tests/shared/test_mcp_dedup.py`, `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `scripts/mcp_servers/dispatch.py` | Modify | The storeless decision proceeds only for a retryable tool, so a declared `never` Git tool takes the fail-closed path | `REQ-003`, AC-3 | `_degraded_decision` at `:400-445` proceeds only for a retryable tool | `tests/mcp_servers/test_mcp_dispatch.py` | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | The retry-class section states the rule the code now enforces for Git; the document must name the Git declarations and the store-failure exclusion | `REQ-007`, AC-7 | `docs/00_index.md` names this file for the retry-class task scope; `:79` and `:81` state the current rule | `tools/check_docs_quality.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | The Git document must state that a new attempt requires reconciliation evidence proving `confirmed_not_applied` | `REQ-007`, AC-7 | The document states the Stage 7 postcondition boundary at `docs/22_mcp/mcp_04_05_git.md:127` and calls `confirmed_not_applied` safe to replay, but states no retry rule for the Git write tools | `tools/check_docs_quality.py` | Verified |
| `tests/shared/test_tool_constants.py` | Modify | The metadata validation test must assert the Git declarations explicitly, following the GitHub case that already exists in this module | `REQ-001`, `REQ-006`, AC-1, AC-6 | `TestRetryClassDriftConsistency` compares the ten tool tables against `RETRYABLE_TOOLS` at `tests/shared/test_tool_constants.py:106-153`; `test_no_github_tool_is_retryable` at `:93` is the model, in `TestGithubToolClassification` (`:81`), while the Git peer class `TestGitToolClassification` (`:73`) has no retryability case | this row | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | The existing cases read injected policy maps with non-Git tool names, so the Git cases for the six named conditions must be added | `REQ-002`, `REQ-003`, `REQ-005`, AC-2, AC-3, AC-5 | 15 scan candidates; `test_store_error_retryable_proceeds_non_retryable_fails_closed` and the snapshot-mismatch cases at `:800-823` | this row | Verified |
| `tests/shared/test_mcp_dedup.py` | Modify | The interrupted-row permission and attempt-cap pins use a non-Git tool name, so a Git-name case is needed | `REQ-002`, `REQ-004`, AC-2, AC-4 | `:458-504` cover `allow_interrupted_recovery=False` and the capped row | this row | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | The Git call boundary must show the stored `result_code` carries the attributed outcome and that an uncertain row is refused | `REQ-004`, `REQ-005`, AC-4, AC-5 | The Git call-boundary tests reach the dedup gate through `dispatch_tool()` but only one case supplies an idempotency key (`tests/mcp_servers/git/test_mcp_git.py:461`) and no case asserts the stored `result_code` or a refusal | this row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_metadata.py` | `RETRY_POLICY_RETRYABLE_VALUES` and `retry_policy_is_retryable()`; `never` is already a valid value, so no change is needed | `REQ-001` |
| `scripts/shared/mcp_dedup_claim.py` | The acquisition path and `allow_interrupted_recovery` permission the gate passes; read to confirm the refusal comes from the flag, not a Git branch | `REQ-002` |
| `scripts/shared/mcp_dedup_ledger.py` | The `result_code` column that stores the outcome; read to confirm no schema change is needed for `REQ-005` | `REQ-005` |
| `scripts/shared/mcp_dedup_rows.py` | The row read path that projects the stored `result_code`; read to confirm the structured outcome is already readable | `REQ-005` |
| `scripts/shared/write_outcome.py` | `NO_AUTO_RETRY_OUTCOMES` membership the gate reads; unchanged | `REQ-004` |
| `scripts/mcp_servers/git/repository_state.py` | The only source of `confirmed_not_applied` evidence for a Git tool, reached through the recorded outcome rather than through the gate; read to state the boundary correctly in the documents | `REQ-004`, `REQ-007` |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Citation-only consumer of 37 scan candidates; read to confirm no statement contradicts the `never` declaration; not edited | Consumer scan |
| `tests/mcp_servers/test_tool_schema_contract.py` | Pins the policy fields every tool entry must carry; read to confirm the changed declaration stays a valid value | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): all five Git write tools declare `never`, the reference data agrees, and the metadata validation test passes with a Git case added.
- `AC-2` (`REQ-002`): an expired lease or an interrupted Git write never authorizes automatic re-execution; the row is routed to reconciliation.
- `AC-3` (`REQ-003`): with the durable store unavailable a Git write fails closed with `dedup_store_error`; the storeless fallback does not weaken fail-closed behavior.
- `AC-4` (`REQ-004`): only reconciliation evidence proving `confirmed_not_applied` authorizes a new attempt, and the gate does not reopen the existing row without it.
- `AC-5` (`REQ-005`): completed replay stays snapshot-matched with complete stored evidence, and the recorded outcome remains readable through `result_code` without a schema change.
- `AC-6` (`REQ-006`): no other server's retry behavior changes; the gate and dispatch branch logic are untouched.
- `AC-7` (`REQ-007`): the two documents state the Git retry rule and the reason, and the docs checks pass.

## Tests
- `REQ-001`: `tests/shared/test_tool_constants.py` — the drift test plus a new Git case asserting no Git write tool is retryable after the change.
- `REQ-002`: `tests/shared/test_mcp_dedup.py` — `allow_interrupted_recovery=False` for a Git tool name, attempt-cap exhaustion reporting `outcome_unknown`; `tests/mcp_servers/test_mcp_dispatch.py` — expired lease and interrupted attempt cases for commit, checkout, pull, and push.
- `REQ-003`: `tests/mcp_servers/test_mcp_dispatch.py` — degraded store mode refuses a Git write; snapshot mismatch and truncated result cases assert `replay_unavailable`.
- `REQ-004`: `tests/mcp_servers/git/test_mcp_git.py` — a Git write whose recorded outcome is `outcome_unknown` is refused and routed to reconciliation; `tests/shared/test_mcp_dedup.py` asserts the stored row is not mutated by the refusal.
- `REQ-005`: `tests/mcp_servers/git/test_mcp_git.py` asserts the stored `result_code` carries the attributed outcome; `tests/shared/test_mcp_dedup.py` keeps the terminal-row immutability pin.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker for the changed docs rows and the diff-cover gate on the changed lines.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide and `22_mcp/mcp_01_system_overview.md` for the server spec. `REQ-007` drives `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (retry classes and the store-failure exception) and `docs/22_mcp/mcp_04_05_git.md` (which Git writes are retryable and why). Documentation is current-specification-only English.

## Assumptions
- `never` is the recommended policy value (UNK-01), chosen because no reconciler can prove `confirmed_not_applied` inside the dedup layer; `reconcile_then_retry` would claim a capability the gate does not have, which the issue's own instruction says to stop and report.
- The issue's missing files exist and were read at HEAD: `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_ledger.py`, `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/write_outcome.py`. None is a modification target, because the existing refusal and the existing `result_code` column already satisfy what they would need to do.
- The metadata validation test already exists as `TestRetryClassDriftConsistency`; this Plan adds a Git case to it rather than creating a new test module.
- The gate and dispatch code rows exist only to prove behavior with tests for Git tool names; no new branch is added, since the declared policy is already the authority.
- The outcome recorded for a Git write is the attributed one, which the earlier attribution unit decides; this Plan does not re-decide attribution.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The policy value to declare for the Git write tools (`never` or `reconcile_then_retry`) | No owner statement decides it; the review note asks to confirm the metadata | Recommendation: `never`, because no dedup-layer reconciler exists for Git and `reconcile_then_retry` would authorize a retry the gate cannot substantiate; proceed with the recommended value | no |
| UNK-02 | Whether an existing reconciler can prove `confirmed_not_applied` for each Git tool | `Needs confirmation`; repository evidence shows `store.reconcile_execution()` moves the lease row only and reads no repository facts | Recommendation: report that no such reconciler exists and keep the tools non-retryable until the caller has postcondition evidence from a fresh call; the Git postcondition check is the only source of that proof | no |
| UNK-03 | Whether the ADR-004 storeless fail-open exception must be restated as an exclusion for Git | `Needs confirmation`; the document records the exception for retryable tools generally, and a `never` declaration removes Git from it by classification | Recommendation: state in the dispatch document that Git writes fall outside the exception by classification, without adding a new exception entry | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Modify | The tool table read by the schema-export and drift checks; the declared policy is the retry authority | 1 | 1 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/shared/tool_constants.py` | Modify | 10 importers; reference data read by the dispatch gate, the HTTP fail-closed write gate, and the idempotency-key boundary | 10 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/dedup_gate.py` | Modify | Every keyed side-effecting call in all ten servers; the change is a behavior proof, not a new branch | 5 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `scripts/mcp_servers/dispatch.py` | Modify | The dispatch boundary for all ten servers; the storeless decision is shared | 12 | 2 | None: `deploy.sh` rsyncs `scripts/` wholesale |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Retry-class and store-failure sections read by the docs checker | 13 | 2 | None |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Git task mapping and docs checker surface | 7 | 2 | None |
| `tests/shared/test_tool_constants.py` | Modify | The cross-source drift pin for all ten tool tables | 6 | 2 | None |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | The dispatch and dedup decision surface for all servers | 16 | 2 | None |
| `tests/shared/test_mcp_dedup.py` | Modify | Store acquisition and interrupted-row pins | 13 | 2 | None |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Git call-boundary response and audit surface, shared with sibling Git MCP plans | 3 | 2 | None |

## Design
- Architecture: the declared policy is the single authority for retryability; the gate never reads the tool-policy map itself (`scripts/mcp_servers/dedup_gate.py:270-271`, D-4), so declaring `never` for the Git write tools makes the existing interrupted-recovery flag `False` and the existing storeless decision fail closed, with no new branch anywhere. The reference data moves only to keep the drift check honest, per the rule recorded at `scripts/shared/tool_constants.py:213-221` that reference data reports drift and decides nothing.
- Reconciliation boundary: `store.reconcile_execution()` reconciles the lease row, not the repository state. A Git write is reopened only by a fresh logical call with a new idempotency key after the caller has postcondition evidence; the outcome-based refusal in `scripts/mcp_servers/dedup_gate.py:188-250` already implements that refusal for every retry class, so this Plan proves it for Git tool names rather than adding a Git-specific rule.
- Storage: the structured outcome stays in the existing `result_code` column (`scripts/shared/mcp_dedup_rows.py:66,104`); formatted output is not the reconciliation evidence and no column, schema version, or migration step changes, so `rules/persisted-schema-change.md` does not apply.
- Predictable fallout check: `uv run python tools/check_module_size.py` reports every `scripts/` module at most 32768 B, and the largest target row is `dispatch.py` at 28,750 B (`dedup_gate.py` 17,478 B, `mcp_dedup_ledger.py` 15,982 B), so the added test cases must keep each target module under its ceiling. `tools/check_skill_size.py` does not cover `docs/`, `plans/`, or `tools/`. No pinned tool count changes other than the Git membership itself: `tests/shared/test_tool_constants.py` asserts `GIT_TOOLS == GIT_READ_TOOLS | GIT_WRITE_TOOLS` and the drift equality, both of which stay satisfied.
- Validation quality baseline: radon per target file — `dispatch.py` A (3.87), `dedup_gate.py` A (2.81), `tool_constants.py` A (1.00); bandit over `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, and `scripts/shared/tool_constants.py` reports 0 findings; vulture at 80% confidence reports 8 findings across the Git package, none in the declared-policy entries. The baseline full-suite run reported 6 failed / 19110 passed, none in the dedup, dispatch, or shared-constant modules; CI's coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7.
- Architecture graph facts (grimp over `mcp_servers`, `shared`, `db`): fan-in/fan-out — `shared.tool_constants` 10 importers, `shared.tool_metadata` read by `dispatch.py`, `dedup_gate.py`, and `runtime_tool.py`; `dedup_gate.py` and `dispatch.py` are call-boundary modules that no `mcp_servers` module imports, and `shared.write_outcome` 21/0. Cycle enumeration is unavailable in the installed grimp version and `lint-imports` is not installed. Missing tooling for this Path B pass: `pyan3`, `lint-imports`, `universal-ctags`, `git-fame`, `semgrep`.
- Operational dependency inspection: `git-mcp` is a mandatory component in `registry/manifests/component_mandatoriness.yaml` (fail-closed safety role, port 8014); declaring Git writes `never` strengthens the fail-closed posture the registry records, and the dedup store remains the same SQLite ledger with no new connection or credential surface; `pip-audit` advisories recorded in the completed policy-config-contract plan are unchanged; `deploy.sh` rsyncs `scripts/` wholesale, so no new copy line is needed.
- Historical evidence: the audit intent-before-dispatch work also touches `dedup_gate.py` and `dispatch.py`; this Plan changes neither file's decision logic, so the overlap is test coverage only, and both files must be re-read before editing per the issue's own instruction. The earlier shellmcp002 decision recorded the outcome mapping this Plan reads unchanged.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes; `result_code` already exists and the plan adds no column.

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

1. **Phase 1: Declared policy**
   - [ ] Declare `never` for the five Git write tools and keep `reconciliation_policy` `local_state` (REQ-001, REQ-007; `scripts/mcp_servers/git/git_tools.py`)
2. **Phase 2: Reference data**
   - [ ] Remove the five Git write tools from `RETRYABLE_TOOLS` so the declaration is the authority (REQ-001; `scripts/shared/tool_constants.py`)
3. **Phase 3: Interrupted-recovery proof**
   - [ ] Prove the gate refuses reacquisition of an interrupted Git write through the already-resolved non-retryable flag, with no new branch (REQ-002, REQ-004; `scripts/mcp_servers/dedup_gate.py`)
4. **Phase 4: Degraded-mode proof**
   - [ ] Prove the storeless decision fails closed for a declared `never` Git tool (REQ-003; `scripts/mcp_servers/dispatch.py`)
5. **Phase 5: Documentation**
   - [ ] State the Git retry rule and the store-failure exclusion in the dispatch and routing document (REQ-007, AC-7; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`)
   - [ ] State that a new attempt requires reconciliation evidence proving `confirmed_not_applied` (REQ-007, AC-7; `docs/22_mcp/mcp_04_05_git.md`)
6. **Phase 6: Tests**
   - [ ] Add the Git write-tool case to the metadata validation test (REQ-001, REQ-006, AC-1, AC-6; `tests/shared/test_tool_constants.py`)
   - [ ] Interrupted, expired-lease, attempt-cap, snapshot-mismatch, truncated-result, and degraded-store cases for commit, checkout, pull, and push (REQ-002, REQ-003, REQ-005, AC-2, AC-3, AC-5; `tests/mcp_servers/test_mcp_dispatch.py`)
   - [ ] Interrupted-row reopen refusal and attempt-cap cases for a Git tool name (REQ-002, REQ-004, AC-2, AC-4; `tests/shared/test_mcp_dedup.py`)
   - [ ] Git call-boundary refusal and `result_code` assertions (REQ-004, REQ-005, AC-4, AC-5; `tests/mcp_servers/git/test_mcp_git.py`)
7. **Phase 7: Deployment and verification**
   - [ ] Run the full validation sequence, including the `repo_scan` docs checker for the changed docs rows and the diff-cover gate; confirm `scripts/` is covered by the existing `deploy.sh` rsync with no new copy line (all requirements; `scripts/mcp_servers/dispatch.py`)

### Release units
**Unit**: policy and reference data | **Phases**: 1, 2, 6 | **Reason**: the drift equality fails as soon as one side moves, so the declaration, the reference membership, and the added Git case cannot be validated alone.
**Unit**: Git behavior proofs | **Phases**: 3, 4, 6 | **Reason**: the gate and dispatch proofs read the declared policy from Phase 1, so the test modules cannot pass before the declaration lands; the files themselves change only to keep the proof surfaces explicit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/git_tools.py` | Unit | `uv run pytest tests/shared/test_tool_constants.py tests/mcp_servers/test_tool_schema_contract.py` | The five Git write tools declare `never`; the schema-field pin still passes |
| `scripts/shared/tool_constants.py` | Unit | `uv run pytest tests/shared/test_tool_constants.py` | The drift check reports no contradiction after the membership change |
| `scripts/mcp_servers/dedup_gate.py` | Unit | `uv run pytest tests/shared/test_mcp_dedup.py` | An interrupted Git row is refused and routed to reconciliation; the stored row is not mutated |
| `scripts/mcp_servers/dispatch.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` | Degraded store mode refuses a Git write with `dedup_store_error` |
| `tests/mcp_servers/git/test_mcp_git.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | A Git write with a recorded `outcome_unknown` is refused, and `result_code` carries the attributed outcome |
| `docs/` rows | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the retry-class section names the Git rule |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Risks
- **Risk**: operators who relied on automatic replay after a Git lease expiry see new refusals → **Mitigation**: this is the intended behavior; the document rows state it, and the refusal is the same shape the outcome-based rule already produces for every no-auto-retry outcome.
- **Risk**: the storeless fail-open exception recorded as an approved ADR-004 exception no longer covers Git tools, so a degraded-store Git call now fails closed in production → **Mitigation**: Git is removed from the exception by classification only; other servers keep the exception, and the test module proves the fail-closed path explicitly.
- **Risk**: `tests/shared/test_tool_constants.py` compares the ten tool tables against `RETRYABLE_TOOLS`, so a partial edit fails the suite → **Mitigation**: the declaration and the membership land in the same release unit with the added Git case.
- **Risk**: overlap with the audit intent-before-dispatch work and the sibling Git MCP plans on `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/git/test_mcp_git.py`, and `docs/22_mcp/mcp_04_05_git.md` (recorded by `tools/check_plan_target_overlaps.py` at freeze time) → **Mitigation**: this Plan adds no branch to the shared files, changes only the five declared policy values and the reference membership, re-reads both shared files before editing as the issue requires, and runs after the attribution unit in the batch order; the condition codes the sibling plans read were frozen by the completed policy-config-contract plan.
- **Risk**: no reconciler exists to prove `confirmed_not_applied` for Git today, so a reconciled Git row still cannot be reopened automatically → **Mitigation**: the policy value `never` encodes exactly that limitation; if the owner later approves a Git reconciler, only the declared value changes, and this Plan records the absence as UNK-02.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: declared policy | Completed | 20261211-105659 | 20261212-090438 | Procedure document generated. |
| 2 | Phase 2: reference data | Completed | 20261211-105659 | 20261212-090438 | Procedure document generated. |
| 3 | Phase 3: interrupted-recovery proof | Completed | 20261211-105659 | 20261212-090438 | Procedure document generated. |
| 4 | Phase 4: degraded-mode proof | Completed | 20261211-105659 | 20261212-090438 | Procedure document generated. |
| 5 | Phase 5: documentation | Completed | 20261211-105659 | 20261212-090438 | Procedure documents generated. |
| 6 | Phase 6: tests | In Progress | 20261211-105659 | — | Procedure documents generated. Rows 07, 08, 10 executed and archived; row 09 (`tests/shared/test_mcp_dedup.py`) has no procedure document and was excluded from this batch by owner decision, so this phase is not closed. Its Git-name pins for the interrupted-row reopen refusal and the attempt cap still need their own procedure. |
| 7 | Phase 7: deployment and verification | Completed | 20261212-090509 | 20261212-090509 | Full suite run 2 (junit /tmp/opencode/junit_unit2b.xml): 21 failures, all baseline-known, 19354 passed, 1 skipped; run 1 reported 3 new failures that passed in isolation and did not reproduce, classified as load flaky and not baselined. diff-cover: no measurable lines in the diff. repo_scan docs checker: 1 failed is the baselined legacy-memory fence, 32 passed. `scripts/` is synced by deploy/deploy.sh's existing rsync (line 76-80), no new copy line. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Policy value proceeds with the recommended `never` pending owner confirmation (UNK-01) | no | — |
| 1 | No dedup-layer reconciler proves `confirmed_not_applied` for Git; reported per the issue instruction (UNK-02) | no | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-104653_01_scripts_mcp_servers_git_git_tools.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-104653_02_scripts_shared_tool_constants.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-104653_03_scripts_mcp_servers_dedup_gate.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-104653_04_scripts_mcp_servers_dispatch.py.md | 4,7 | Procedure | Completed | — | — |
| implementations/20261211-104653_05_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-104653_06_docs_22_mcp_mcp_04_05_git.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-104653_07_tests_shared_test_tool_constants.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-104653_08_tests_mcp_servers_test_mcp_dispatch.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261211-104653_10_tests_mcp_servers_git_test_mcp_git.py.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121308_gitreview004_git-dedup-uncertain-retry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-081656
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `scripts/shared/tool_constants.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/dispatch.py`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_04_05_git.md`, `tests/shared/test_tool_constants.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_mcp_dedup.py`, `tests/mcp_servers/git/test_mcp_git.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background bullet on the five `same_logical_call_only` declarations | `scripts/mcp_servers/git/git_tools.py` | 1 | AC-1 | `tests/shared/test_tool_constants.py` | Confirmed by repository evidence |
| REQ-001 | Background bullet on the reference-data equality pin | `scripts/shared/tool_constants.py` | 2 | AC-1 | `tests/shared/test_tool_constants.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on the metadata validation test | `tests/shared/test_tool_constants.py` | 6 | AC-1 | this row | Confirmed by repository evidence |
| REQ-002 | Background bullet on `allow_interrupted_recovery=retryable` | `scripts/mcp_servers/dedup_gate.py` | 3 | AC-2 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes bullet on the named test cases | `tests/mcp_servers/test_mcp_dispatch.py` | 6 | AC-2 | this row | Confirmed by repository evidence |
| REQ-003 | Background bullet on the store-error fallback asymmetry | `scripts/mcp_servers/dispatch.py` | 4 | AC-3 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent, attempt only after reconciliation proof | `tests/mcp_servers/git/test_mcp_git.py` | 6 | AC-4 | this row | Confirmed by repository evidence |
| REQ-004 | Background bullet on the existing outcome-based refusal | `scripts/mcp_servers/dedup_gate.py` | 3 | AC-4 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-005 | Implementation Intent on structured outcome storage | `tests/mcp_servers/git/test_mcp_git.py` | 6 | AC-5 | this row | Confirmed by repository evidence |
| REQ-005 | Required Changes bullet on snapshot mismatch and truncated results | `tests/mcp_servers/test_mcp_dispatch.py` | 6 | AC-5 | this row | Confirmed by repository evidence |
| REQ-006 | AI Implementation Instruction on not changing other tools' behavior | `tests/shared/test_tool_constants.py` | 6 | AC-6 | this row | Confirmed by repository evidence |
| REQ-007 | Documentation Impact bullet on which Git writes are retryable | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 5 | AC-7 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes bullet on the reconciliation-evidence rule | `docs/22_mcp/mcp_04_05_git.md` | 5 | AC-7 | `tools/check_docs_quality.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-104653 -->
