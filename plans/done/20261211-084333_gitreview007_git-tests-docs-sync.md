## Goal
- Make the Git MCP test suite an executable specification of the contracts the six preceding plans deliver, and make the Git MCP documents describe the same behavior, including the audit statements that are already stale at HEAD.

## Priority
Low

## Scope
- **In-Scope**: the Git test modules carrying the inventoried quality findings — conditional or missing assertions, disjunctive response-text assertions, schema-invalid `refspec` arguments, global-state mutation, closed-handle characterization pins, and `[DENIED]`-text pins; the already-stale audit statements in `docs/22_mcp/mcp_04_05_git.md`; the ADR-012 decision statements affected by the delivered contracts; and the generated tool-ownership matrix through its generator only.
- **Out-of-Scope**: any production code change — this Plan edits tests and documents only; the contract conversions the preceding plans already own in their own test rows (code-based rejection assertions replacing `[DENIED]` text, the networked-preview pins replaced by the pull contract, the exactly-once audit assertions) are not re-executed here, only aligned; the documents already confirmed current by the inventory (`docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`, `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`) are read, not edited.
- **Dependencies**: runs after all six sibling Plans; the assertions it writes read the contracts those Plans deliver.
  - **Depends on**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md` | phase all | the condition-code names and the `extra` policy whose assertions this pass aligns
  - **Depends on**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md` | phase all | the outcome-attribution and fail-closed postcondition contracts whose pins this pass replaces
  - **Depends on**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md` | phase all | the timeout-termination and reconciliation contracts whose pins this pass replaces
  - **Depends on**: `plans/20261211-081656_gitreview004_git-dedup-uncertain-retry.md` | phase all | the uncertain-write retry-refusal contract; the `autouse` fixture that disables the dispatch side-effect classification becomes obsolete once the Git write tools leave the retryable set
  - **Depends on**: `plans/20261211-082427_gitreview005_git-audit-exactly-once.md` | phase all | the exactly-once audit contract that the already-stale "not audited" statement contradicts
  - **Depends on**: `plans/20261211-083348_gitreview001_git-pull-preview-ff.md` | phase all | the no-network preview and fast-forward-only pull contract that the ADR-012 dry-run exception names

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `31b542d65`. The issue's Unresolved Questions items (conditional assertions, placeholder tests, global-state isolation) were inventoried in this pass and are resolved by the findings below.

- `Explicit in code`, conditional assertions: `tests/mcp_servers/git/test_git_security_compliance.py:989,1035,1081` — pipeline stage-order assertions run only `if len(recorded_stages) >= 4`, and `:1685-1689` asserts only on the matching parametrized branch name; `tests/mcp_servers/git/test_git_security_validation.py:95` — assertion runs only when a root is truthy; `tests/mcp_servers/git/test_repository_state.py:433` — the postcondition assertion runs only when the snapshot handle is not closed.
- `Explicit in code`, missing assertions: two test functions reach no assertion, mock assertion, or helper assertion — `tests/mcp_servers/git/test_git_health_posture.py:125` (calls `_enforce_posture_gate()` and asserts nothing) and `tests/mcp_servers/git/test_repository_state.py:128` (`pass`, comment states the outcome is contingent).
- `Explicit in code`, disjunctive response-text assertions: `tests/mcp_servers/git/test_git_security_compliance.py:861` and `:940` accept `is_error is True or "failed"/"rejected" in str(body).lower()`, so a test passes on either shape of result. The block at `:1075-1084` is the `refspec` argument plus a conditional stage-order assertion, not a disjunctive one.
- `Explicit in code`, schema-invalid arguments: `refspec` is not a field of `GitPushRequest` (`scripts/mcp_servers/git/git_models.py:228-236`, fields `remote`, `branch`, `dry_run`), yet `tests/mcp_servers/git/test_git_security_compliance.py:933,1075` send `"refspec": "main:main"` in `args`. Under the `extra` policy the policy-config-contract plan adds, these become typed argument-validation rejections, so the tests must assert the typed rejection, not an "either shape" response. The pin at `tests/mcp_servers/git/test_git_security_compliance.py:401-430` (`test_git_pull_dry_run_skips_dirty_and_detached_checks`) passes `dry_run: true` in `args` and asserts the response text `"[DRY RUN]"`; once the pull plan removes `GitPullRequest.dry_run` the `dry_run` key becomes a schema-invalid argument under the `extra` policy, so row 1 converts it to the typed-validation-rejection assertion with the same `refspec` pattern.
- `Explicit in code`, closed-handle characterization pins: the helper at `tests/mcp_servers/git/test_git_write_postconditions.py:89-101` asserts `result.post_state is None or result.post_state._repo is None`, and six tests (`:349,366,378,389,425,441`) assert the same closed-handle condition; the same pattern does not appear as an assertion in `tests/mcp_servers/git/test_format_output.py`: its helper branches at `:97,136` conditionally construct mocks rather than pin a closed handle, so the module stays a read-only reference file and its preview pins are replaced by the pull plan's own row. These pin the snapshot-closed implementation detail rather than the postcondition outcome the write-outcome-evidence plan makes the contract.
- `Explicit in code`, global-state mutation: `tests/mcp_servers/git/test_mcp_git.py:421-431` assigns `git_server._cfg.allowed_repo_paths` and `git_server._cfg.read_only` directly on the module-level config object, as does `tests/mcp_servers/git/test_git_security_compliance.py:604-624`; `tests/mcp_servers/git/test_git_service_dispatch.py:1268-1269,1300-1301` mutate a `mock_cfg` that is a per-test local `MagicMock` passed as an argument, not a config shared with the service, so this module is confirmed already isolated at HEAD and row 7 keeps it isolated. Order dependence is recorded in the compliance module's own fixture comment (`:62-66`): results depend on which fixture ran earlier.
- `Explicit in code`, `autouse` fixtures: `tests/mcp_servers/git/test_git_security_compliance.py:28` (audit-client fixture bound to the call boundary) and `:48` (disables `dispatch._is_side_effecting` for every test in the file, which becomes obsolete once the Git write tools leave the retryable set per the dedup plan); `tests/mcp_servers/git/test_mcp_git.py:27`. The issue's item is to make the fixture scope explicit where it hides order dependence; the compliance audit fixture already matches the recorded-payload pattern (`records()` at `:43-45`), and this pass aligns the remaining response-text assertions with it.
- `Explicit in code`, `[DENIED]`-text pins: six modules assert the free-form `[DENIED]` string — `test_git_service_dispatch.py`, `test_git_security.py`, `test_repository_state.py`, `test_mcp_git.py`, `test_git_write_postconditions.py`, `test_git_security_compliance.py`. The conversion to code assertions is owned by the policy-config-contract plan; this pass ensures no module retains a text pin after that plan lands.
- `Explicit in code`, the already-stale audit statements: `docs/22_mcp/mcp_04_05_git.md:131` says a disabled-tool or schema-validation rejection is not audited, but `scripts/mcp_servers/git/git_server.py:308-334` appends a `rejected` record for both (`tool_disabled`, `validation_error`); the document says `target` is the resolved canonical repository path, while the boundary persists `path_identifier()` output (`scripts/mcp_servers/audit.py:127-139`, applied at `scripts/mcp_servers/git/git_server.py:218-231`.
- `Documentation only`, ADR statements affected by the delivered contracts: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` decision 5 names `git_pull` under the `dry_run` precondition exception, which the pull plan removes; decision 6 requires conflict detection for pull, which the fast-forward-only contract makes unreachable; decision 7 states the `target` field carries the resolved path, which contradicts the persisted `path_identifier()` identity. Decision 2's refspec rejection stays valid as a branch-argument rule; the tests' invalid `args` `refspec` key is a separate schema violation, not the decision's refspec syntax.
- `Documentation only`, already satisfied: the per-tool approval-risk maps are stated only as removed keys rejected at load in `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, and `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`; `docs/22_mcp/mcp_06_05_reading-audit-logs.md:16,55` correctly states there is no audit log file and that application logs are never audit sources, so the audit schema and physical log destination are not conflated. All twelve documents the issue lists exist.
- `Explicit in code`, generated documents: `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is generated by `tools/generate_reference_table.py`; `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD. Generated guard blocks are not edited by hand.
- Consumer scan (`tools/scan_change_consumers.py --seed path_identifier --seed verify_postcondition --seed mcp_04_05_git.md`): 336 candidates — 72 direct tests, 29 direct scripts, 22 direct docs, 52 patch-or-import, 87 adr-test citations, 73 testmon, 1 inventory. Largest consumers: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (62), `tests/mcp_servers/git/test_git_security_compliance.py` (33), `tests/mcp_servers/git/test_git_service_dispatch.py` (25), `tests/mcp_servers/git/test_repository_state.py` (17).

## Problem
Tests pin intermediate or incidental behavior and pass on contingent conditions, so they would block the six preceding corrections or certify contracts that were never delivered; the Git MCP audit document describes states the code contradicts today, and ADR-012 statements will contradict the contracts once those plans land.

## Reason for Change
Documentation and tests must describe the final contracts, not intermediate ones. It is Low because it is a synchronization pass that follows the other Issues, although the already-stale audit statements could be fixed earlier.

## Implementation Intent
- Replace the inventoried weak pins with direct positive and negative tests of the delivered contracts: unconditional assertions, typed-rejection assertions for the schema-invalid `refspec` cases, postcondition-outcome assertions in place of closed-handle implementation pins, and recorded-payload assertions in place of response-text substrings.
- Remove direct mutation of the module-level config object and the shared mock config; make per-test configuration isolated and restored through fixtures, so the modules are order-independent.
- Align the `autouse` fixture scope where it hides order dependence, and drop the dispatch side-effect-disabling fixture once the Git write tools leave the retryable set.
- Correct the already-stale audit statements in `docs/22_mcp/mcp_04_05_git.md`: every call that passes argument validation is audited, and the persisted target identity is the `path_identifier()` form.
- Update ADR-012 decision statements for the delivered contracts: the dry-run exception scope no longer names `git_pull`, conflict detection leaves the pull contract, and the `target` field statement matches the persisted identity form.
- Regenerate the tool-ownership matrix through its generator only, and run the generator drift check after the sibling plans land.
- Add the missing positive and negative coverage the preceding plans left for each contract, without re-executing the conversions those plans already own.

## Requirements
- `REQ-001`: no Git test retains a pin of behavior the preceding plans intentionally remove; every approved contract has direct positive and negative coverage.
- `REQ-002`: no Git test asserts conditionally or asserts nothing; every test function carries an unconditional assertion.
- `REQ-003`: no Git test sends schema-invalid arguments; argument-validation rejection cases assert the typed rejection with the registered code.
- `REQ-004`: no Git test mutates the module-level config object or a config object shared with the service under test; per-test configuration is isolated and restored through fixtures.
- `REQ-005`: audit assertions read the recorded contract event payload, not response-text substrings or disjunctive shapes.
- `REQ-006`: `docs/22_mcp/mcp_04_05_git.md` matches the call boundary: every call that passes argument validation is audited, and the persisted `target` is the `path_identifier()` identity.
- `REQ-007`: ADR-012 decision statements match the delivered contracts: dry-run exception scope, pull conflict detection, and the target identity form.
- `REQ-008`: generated documents change only through their generators; `tools/generate_reference_table.py --check` reports no drift after the sibling plans land.
- `REQ-009`: the Git test modules are deterministic and order-independent.

## Implementation Target Files
**Freeze status**: Frozen (all rows Verified per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory/glob/component/group/vague-phrase
rows; no citation issues or pending `--apply` wraps; recorded overlap by title only with the
six sibling Git MCP plans at `tests/mcp_servers/git/test_git_security_compliance.py`,
`tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_repository_state.py`,
`tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_mcp_git.py`,
`tests/mcp_servers/git/test_git_service_dispatch.py`, and `docs/22_mcp/mcp_04_05_git.md` — see Risks. Verified by
`uv run python tools/finalize_plan.py plans/20261211-084333_gitreview007_git-tests-docs-sync.md --stage post-freeze`.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Replace the four conditional stage-order assertions and the two disjunctive response-text assertions with unconditional typed-rejection and recorded-payload assertions; drop the obsolete dispatch side-effect-disabling `autouse` fixture; move the direct `_cfg` mutation into an isolated fixture; convert the `git_pull` dry-run pin at `:401-430` to the typed-validation-rejection assertion per the pull plan's model change | `REQ-001`, `REQ-003`, `REQ-005`, `REQ-009`, AC-1, AC-3, AC-5, AC-9 | Conditional asserts at `:989,1035,1081,1685`; disjunctive asserts at `:861,940`; `refspec` args at `:933,1075`; the `git_pull` dry-run pin at `:401-430`; `autouse` fixtures at `:28,48`; `_cfg` mutation at `:604-624` | this row | Verified |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify | Replace the conditional assertion with an unconditional one over the full root set | `REQ-002`, AC-2 | Conditional assert at `:95` | this row | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Add the missing assertion to the no-assert bare-repo test and replace the conditional postcondition assertion with the outcome assertion the write-outcome-evidence plan delivers | `REQ-001`, `REQ-002`, `REQ-005`, AC-1, AC-2, AC-5 | No-assert test at `:128`; conditional assert at `:433` | this row | Verified |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Replace the closed-handle snapshot pins with direct postcondition-outcome assertions; align the `[DENIED]`-text pins with the condition codes | `REQ-001`, `REQ-005`, AC-1, AC-5 | Helper pin at `:89-101`; pins at `:349,366,378,389,425,441`; `[DENIED]` pins in this module | this row | Verified |
| `tests/mcp_servers/git/test_git_health_posture.py` | Modify | Add the missing assertion to the no-assert posture test | `REQ-002`, AC-2 | No-assert test at `:125` | this row | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Move the direct `git_server._cfg` mutation into an isolated per-test fixture; keep the `autouse` audit fixture and read condition codes in response and recorded payload | `REQ-004`, `REQ-005`, `REQ-009`, AC-4, AC-5, AC-9 | Direct `_cfg` assignment at `:421-431`; `autouse` fixture at `:27`; `[DENIED]` pins in this module | this row | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Confirm the two mock-config sites use per-test local mocks passed as arguments and keep configuration isolated per test; align the `[DENIED]`-text pins with the condition codes | `REQ-004`, `REQ-005`, `REQ-009`, AC-4, AC-5, AC-9 | Per-test local `mock_cfg` at `:1268-1269,1300-1301`, confirmed not shared with the service; `[DENIED]` pins in this module | this row | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Correct the already-stale audit statements: every call that passes argument validation is audited, and the persisted `target` is the `path_identifier()` identity; final consistency read against the contracts the sibling plans state in their own rows | `REQ-001`, `REQ-006`, AC-1, AC-6 | `:131` states the non-audited claim and the resolved-canonical `target`; `scripts/mcp_servers/git/git_server.py:308-334` audits both rejections; `:218-231` persists `path_identifier()` output | `tools/check_docs_quality.py` | Verified |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Update decision statements for the delivered contracts: dry-run exception scope without `git_pull`, conflict detection removed from the pull contract, and the `target` identity form | `REQ-001`, `REQ-007`, AC-1, AC-7 | Decisions 5, 6, 7 at `:59-61`; the `docs/` row above is the current-specification record this ADR must agree with | `tools/check_docs_quality.py`, `tools/check_adr_structure.py` | Verified |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Modify | Regenerate through `tools/generate_reference_table.py` only if the drift check reports drift after the sibling plans land; no hand edits to generated guard blocks | `REQ-008`, AC-8 | `--check` reports no drift at HEAD; the generated block counts ten Git tools | `tools/generate_reference_table.py --check` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-file discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | The call boundary the audit document must match: `tool_disabled` and `validation_error` rejections are audited, and `path_identifier()` supplies the persisted target | `REQ-006`, AC-6 |
| `scripts/mcp_servers/audit.py` | `path_identifier()`, the identity form the corrected audit statement states | `REQ-006` |
| `scripts/audit_store/events.py` | `carry_value()`/`detail_value()`, the normalization authority behind the persisted identity | `REQ-006` |
| `scripts/mcp_servers/git/git_models.py` | `GitPushRequest` fields at `:228-236`, which prove the tests' `args` `refspec` key is schema-invalid | `REQ-003` |
| `scripts/shared/error_codes.py` | The closed condition-code vocabulary the aligned tests read instead of `[DENIED]` text | `REQ-001` |
| `scripts/shared/tool_constants.py` | `RETRYABLE_TOOLS`, from which the dedup plan removes the Git write tools, making the compliance module's side-effect-disabling fixture obsolete | `REQ-001` |
| `tests/mcp_servers/git/test_git_security.py` | `[DENIED]`-text pins owned by the policy-config-contract plan's own row; read to confirm they are converted there, not re-converted here | `REQ-001`, Out-of-Scope |
| `tests/mcp_servers/git/test_format_output.py` | Closed-handle helper guards at `:97,136`; the networked-preview pins are replaced by the pull plan's own row, not here | `REQ-001`, Out-of-Scope |
| `tests/mcp_servers/test_audit_redaction.py` | The recorded-payload assertion pattern the aligned audit tests follow | `REQ-005` |
| `tests/shared/test_tool_constants.py` | The retry-policy pin the dedup plan changes; read to confirm this pass does not duplicate it | `REQ-001`, Out-of-Scope |
| `tests/shared/test_execution_mode.py` | The preview-mode contract the aligned pull tests read; read only | `REQ-001`, Out-of-Scope |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | The audit contract owner document; read to confirm the corrected Git statements agree with it | `REQ-006` |
| `docs/41_db/db_10_audit_store.md` | The audit record shape and the persisted-value rules the corrected statements must not conflate with the physical store | `REQ-006` |
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Listed by the issue; read to confirm it is current and needs no edit | Out-of-Scope |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Listed by the issue; read to confirm the removed-key statement is satisfied | Out-of-Scope |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Listed by the issue; read to confirm it is current | Out-of-Scope |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | Listed by the issue; read to confirm the audit schema and log destination are not conflated | Out-of-Scope |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Listed by the issue; read to confirm the static-preview statement is current | Out-of-Scope |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Listed by the issue; read to confirm the removed-key statement is satisfied | Out-of-Scope |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Listed by the issue; read to confirm it carries no Git-specific statement affected by the delivered contracts | Out-of-Scope |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Listed by the issue; read to confirm the registry-field statement is current | Out-of-Scope |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Listed by the issue; read to confirm the removed-key statement is satisfied | Out-of-Scope |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Listed by the issue; read for the ADR amendment and approval-entry rules that govern the ADR row | `REQ-007` |
| `docs/00_governance/governance_01_documentation-policy.md` | Docs content policy and the ADR acceptance-evidence standard the ADR row must satisfy | `REQ-007` |
| `tools/generate_reference_table.py` | The generator that owns the matrix row; `--check` is the drift gate | `REQ-008` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no test pins removed behavior; the replaced pins assert the delivered contracts, and every contract has a direct positive and negative case.
- `AC-2` (`REQ-002`): every test function carries an unconditional assertion; no conditional assert or no-assert test remains in `tests/mcp_servers/git/`.
- `AC-3` (`REQ-003`): the `refspec` cases send schema-valid arguments or assert the typed validation rejection with its registered code.
- `AC-4` (`REQ-004`): no module mutates the module-level config object or a config shared with the service under test; configuration is isolated per test and restored by fixture teardown.
- `AC-5` (`REQ-005`): audit assertions read the recorded contract event payload through the audit fixture.
- `AC-6` (`REQ-006`): the corrected audit section matches the boundary: every validated call is audited, and `target` is the `path_identifier()` identity.
- `AC-7` (`REQ-007`): ADR-012 decisions 5, 6, and 7 agree with the delivered contracts, and `tools/check_adr_structure.py` passes.
- `AC-8` (`REQ-008`): `uv run python tools/generate_reference_table.py --check` reports no drift after the sibling plans land, and the matrix is changed only through the generator.
- `AC-9` (`REQ-009`): the Git test modules pass in isolation and in a randomized or shuffled order, and no fixture comment describes order dependence.

## Tests
- `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-009`: the seven test-module rows run under `uv run pytest tests/mcp_servers/git/`; the replaced assertions are the tests themselves, plus an order-independence run over the affected modules.
- `REQ-001`: the assertion that no `[DENIED]` text pin remains is a grep gate over `tests/mcp_servers/git/` plus the full-suite run; the positive and negative coverage the sibling plans add is executed by their own test rows, not duplicated here.
- `REQ-006`, `REQ-007`: `uv run python tools/check_docs_quality.py` and `uv run python tools/check_adr_structure.py` for the two docs rows.
- `REQ-008`: `uv run python tools/generate_reference_table.py --check` after the sibling plans land.
- Full validation per `rules/toolchain.md`, including the `repo_scan` docs checker for the docs rows and the diff-cover gate on the changed test lines.

## Documentation Impact
Yes. The task mapping in `docs/00_index.md` "Document References by Task" names the MCP domain guide for the two `22_mcp` docs rows, the governance documents for the ADR row, and `41_db/db_10_audit_store.md` for the audit-shape references. `REQ-006` drives `docs/22_mcp/mcp_04_05_git.md` (already-stale audit statements); `REQ-007` drives `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (decisions 5, 6, 7); `REQ-008` drives the generated `docs/22_mcp/mcp_01_tool_ownership_matrix.md` through its generator only. The other listed documents are confirmed current by the inventory and are not edited. Documentation is current-specification-only English.

## Assumptions
- The issue's Unresolved Questions items are resolved by this pass's inventory: the conditional, placeholder, and global-state findings are the seven concrete sites listed in Background; no further confirmation is needed to act on them.
- Contract conversions already owned by a sibling plan's own test row are not re-executed here; this pass aligns and completes them (for example the `[DENIED]`-to-code conversion in `tests/mcp_servers/git/test_git_security.py` stays with the policy-config-contract plan).
- The closed-handle pins are implementation-detail characterization tests; the postcondition outcome is the contract, so the pins are replaced rather than kept.
- The ADR row is an amendment of decision statements to match delivered contracts, following `docs/00_governance/governance_01_documentation-policy.md`; it does not reopen an approved decision.
- The matrix row changes only if the generator reports drift; it is included because it is a generated document the issue lists and the acceptance criterion covers.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the generator reports matrix drift after the six sibling plans land | `Needs confirmation`; no drift at HEAD, and the sibling plans change constants the matrix cell text could read (tiers, mode, tool names unchanged) | Run `tools/generate_reference_table.py --check` after those plans land; regenerate only on reported drift | no |
| UNK-02 | Whether any ADR-012 decision amendment requires a governance approval entry | `Needs confirmation`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md` requires cited entry IDs for pending approvals, and ADR-012 carries no pending-approval bullet at HEAD | Read the governance rules at implementation time; if the statements merely restate contracts already approved by the sibling plans, no entry is required | no |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
column. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | 33 scan candidates; the compliance surface shared with four sibling plans | 4 | 2 | None: tests are not deployed |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify | Single conditional site; no scan consumers as a named seed | 0 | 0 | None |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | 17 scan candidates; the snapshot and postcondition pins shared with three sibling plans | 5 | 2 | None |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | The pipeline postcondition pins shared with two sibling plans | 1 | 1 | None |
| `tests/mcp_servers/git/test_git_health_posture.py` | Modify | Single no-assert test; no scan consumers | 0 | 0 | None |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | 10 scan candidates; the call-boundary pins shared with four sibling plans | 3 | 2 | None |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | 25 scan candidates; the dispatch pins shared with three sibling plans | 3 | 2 | None |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | 5 scan candidates; targeted by six sibling plans at once | 7 | 2 | None |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | 62 scan candidates, citation-only consumers plus the ADR structure checker | 10 | 2 | None |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Modify | Generator-owned; drift-check gate only | 2 | 2 | None |

## Design
- Architecture: no production code changes. The pass moves assertion sources from response text and contingent conditions to recorded contract payloads, typed rejections, and delivered outcomes, and moves configuration ownership from module-level objects to per-test fixtures. Import direction is unchanged; `tests/` modules are not graph nodes in the `scripts/` import contract, so no cycle is possible.
- Predictable fallout check: `tools/check_module_size.py` covers `scripts/` only, so the test modules carry no size ceiling; `tools/check_skill_size.py` does not cover `docs/`, `plans/`, or `tools/`; `tools/check_docs_quality.py` has no size limit. No pinned value changes here: the `[DENIED]`-text pins and closed-handle pins are explicitly replaced by this Plan, and the pinned tool count in the generated matrix does not change because no tool name changes.
- Validation quality baseline: `uv run radon cc` over `tests/mcp_servers/git/` reports A (2.717, 619 blocks); `uv run vulture --min-confidence 80 tests/mcp_servers/git/` reports 29 findings, all unused variables: 25 in `tests/mcp_servers/git/test_git_security_compliance.py` (including `:1129,1147,1231,1232,1278,1279,1322,1323`) and 4 in `tests/mcp_servers/git/test_repository_state.py` (`:195,214,230,880`), which are recorded here and not fixed in this pass because they are not part of the inventoried findings. Bandit and pip-audit are unchanged: no production code changes. The baseline full-suite run reported 6 failed / 19110 passed / 1 skipped in 316.72s (`-n logical --cov=scripts`), none in `tests/mcp_servers/git/`; CI's coverage gate is `diff-cover --fail-under=90` per `rules/toolchain.md` section 7. `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD. Missing tooling for this Path B pass: `pyan3`, `lint-imports`, `universal-ctags`, `git-fame`, `semgrep`.
- Operational dependency inspection: no component, port, service, or configuration surface changes; `deploy.sh` copies no test or docs files, so no new copy line is needed.
- Persisted schema: `rules/persisted-schema-change.md` does not apply — no DDL, schema version, or migration step changes.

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

1. **Phase 1: test-quality pass**
   - [ ] Replace the conditional and disjunctive assertions, drop the obsolete side-effect-disabling fixture, and isolate the config mutation (REQ-001, REQ-003, REQ-005, REQ-009; `tests/mcp_servers/git/test_git_security_compliance.py`)
   - [ ] Replace the conditional assertion with an unconditional one (REQ-002; `tests/mcp_servers/git/test_git_security_validation.py`)
   - [ ] Add the missing assertion and replace the conditional postcondition assertion with the outcome assertion (REQ-001, REQ-002, REQ-005; `tests/mcp_servers/git/test_repository_state.py`)
   - [ ] Replace the closed-handle pins with postcondition-outcome assertions and align the `[DENIED]` pins with the condition codes (REQ-001, REQ-005; `tests/mcp_servers/git/test_git_write_postconditions.py`)
   - [ ] Add the missing assertion to the posture test (REQ-002; `tests/mcp_servers/git/test_git_health_posture.py`)
   - [ ] Move the `_cfg` mutation into an isolated per-test fixture (REQ-004, REQ-005, REQ-009; `tests/mcp_servers/git/test_mcp_git.py`)
   - [ ] Replace the shared mock-config mutation with injected isolated configuration (REQ-004, REQ-005, REQ-009; `tests/mcp_servers/git/test_git_service_dispatch.py`)
2. **Phase 2: documentation**
   - [ ] Correct the already-stale audit statements and run the final consistency read against the sibling plans' contracts (REQ-001, REQ-006; `docs/22_mcp/mcp_04_05_git.md`)
   - [ ] Update the decision statements for the delivered contracts (REQ-001, REQ-007; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`)
3. **Phase 3: verification**
   - [ ] Run the generator drift check after the sibling plans land and regenerate only on reported drift (REQ-008; `docs/22_mcp/mcp_01_tool_ownership_matrix.md`)
   - [ ] Run the full validation sequence, including the `repo_scan` docs checkers for the docs rows, the ADR structure checker, the diff-cover gate, and an order-independence run over the affected modules (all requirements; `tests/mcp_servers/git/test_git_security_compliance.py`)

### Release units
**Unit**: contract synchronization | **Phases**: 1, 2, 3 | **Reason**: the replaced assertions and the corrected documents describe the same delivered contracts, so validating the tests without the documents — or before the six sibling plans land — certifies nothing; the phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/` | Unit | `uv run pytest tests/mcp_servers/git/` | All replaced assertions pass; no conditional assert, no no-assert test, no schema-invalid `refspec` argument, no `[DENIED]`-text pin remains |
| Affected test modules | Integration | `uv run pytest tests/mcp_servers/git/ -p no:randomly` and a shuffled-order run | Order-independent, deterministic results |
| `docs/` rows | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, generated-reference, and ADR structure checks pass; the audit section states every validated call is audited and names the `path_identifier()` identity |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Generator drift | `uv run python tools/generate_reference_table.py --check` | No drift after the sibling plans land |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` then `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` plus the `repo_scan` docs checker | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed test lines |

## Risks
- **Risk**: this pass lands after the six sibling plans, so its replacement assertions read contracts that may shift during their implementation → **Mitigation**: the replaced pins cite the sibling plans' registered codes and outcomes, not their message text; the full-suite run after all plans land is the gate.
- **Risk**: seven test modules are targeted by multiple sibling plans at once (recorded by `tools/check_plan_target_overlaps.py` at freeze time), so the same assertion site could be converted twice → **Mitigation**: this pass converts only the sites the sibling rows do not own; each shared file is read at implementation time before editing.
- **Risk**: removing the `autouse` side-effect-disabling fixture re-enables the dispatch duplicate cache for the compliance module's live write cases, which share one empty idempotency key → **Mitigation**: the affected tests set distinct `x-idempotency-key` headers already at `:936,1078`; the order-independence run confirms the remaining cases.
- **Risk**: isolating config mutation changes fixtures that other tests in the same module depend on → **Mitigation**: the isolation fixture restores the service state by reference, following the existing snapshot helper comment at `tests/mcp_servers/git/test_git_security_compliance.py:69-73`.
- **Risk**: the ADR row edits decision statements, which the documentation policy treats as approval-governed content → **Mitigation**: the edits restate contracts approved through the sibling plans; `tools/check_adr_structure.py` and the governance rules are checked before editing, and no pending-approval entry exists on this ADR at HEAD (UNK-02).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: test-quality pass | Completed | 20261211-133741 | 20261212-172226 | Procedure documents generated (seven test rows, all standalone). Rows 1-7 landed; per-module ordered+shuffled runs green; gittest003/gittest004 closed. Post-landing shape scan (`tools/scan_test_assert_shapes.py`, with `_assert_rejected_at_stage_7` passed as the assertion helper) reported five shapes the landing left unconverted; they are converted by the resolution recorded in the Blocker Log and the scan reports all seven modules clean. |
| 2 | Phase 2: documentation | Completed | 20261211-133741 | 20261212-172226 | Procedure documents generated (two docs rows). Rows 8-9 landed (mcp_04_05_git corrections; ADR-012 DD-05/06/07 amendments with approval bullets). |
| 3 | Phase 3: verification | Completed | 20261211-133741 | 20261212-172226 | Procedure document generated for the generator-drift row, later verified in place. Row 10 verified drift-free (generate_reference_table.py --check). Full suite: 21 baseline-registered reds, no new failures; diff-cover pass; repo_scan red baseline-registered. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Generator drift after the six sibling plans lands pending confirmation (UNK-01) | yes | 2026-12-12 |
| 2 | ADR amendment approval entry pending confirmation (UNK-02) | yes | 2026-12-12 |
| 1 | Rows 1-7 diverged during the rebase against the upstream landing `62ca1c1a4`, which had already executed rows 2-10 with its own fixtures and docs text. Resolved per the owner decision 20261212: the landed form is the base for every row, and only the assertion shapes the landing left unconverted are re-applied — the three implicit-target code disjunctions and the conditional parametrized branch-name case in row 1, and the disjunctive closed-handle pin at `tests/mcp_servers/git/test_git_write_postconditions.py:383` in row 4, plus the model-boundary `git_pull` dry-run case. The row 1 procedure document keeps the landed record with the re-applied conversion marked as the supersession, and row 4 records the same supersession in Design decisions. | Yes | 2026-12-12 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-131037_1_tests_mcp_servers_git_test_git_security_compliance.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261211-131037_2_tests_mcp_servers_git_test_git_security_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-131037_3_tests_mcp_servers_git_test_repository_state.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-131037_4_tests_mcp_servers_git_test_git_write_postconditions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-131037_5_tests_mcp_servers_git_test_git_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-131037_6_tests_mcp_servers_git_test_mcp_git.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-131037_7_tests_mcp_servers_git_test_git_service_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-131037_8_docs_22_mcp_mcp_04_05_git.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-131037_9_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-131037_10_docs_22_mcp_mcp_01_tool_ownership_matrix.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-084333
- **Evidence revision**: 31b542d65cfc4f021b667d1451c7c086e1b797d8
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `docs/22_mcp/mcp_04_05_git.md`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/22_mcp/mcp_01_tool_ownership_matrix.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet on replacing or deleting unsafe characterization tests | `tests/mcp_servers/git/test_git_write_postconditions.py` | 1 | AC-1 | this row | Confirmed by repository evidence |
| REQ-001 | Required Changes bullet on adding the missing positive and negative tests for each preceding Issue | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-1 | this row | Confirmed by repository evidence |
| REQ-001 | Background bullet on the already-stale audit statements | `docs/22_mcp/mcp_04_05_git.md` | 2 | AC-1, AC-6 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-001 | Background bullets on the ADR decision statements affected by the delivered contracts | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 2 | AC-1, AC-7 | `tools/check_adr_structure.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent bullet on removing conditional or missing assertions | `tests/mcp_servers/git/test_git_security_validation.py` | 1 | AC-2 | this row | Confirmed by repository evidence |
| REQ-002 | Inventory finding resolved from code: the two no-assert tests | `tests/mcp_servers/git/test_git_health_posture.py` | 1 | AC-2 | this row | Confirmed by repository evidence (inventory pass) |
| REQ-003 | Background bullet on schema-invalid `refspec` arguments | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-3 | this row | Confirmed by repository evidence |
| REQ-004 | Implementation Intent bullet on removing global-state leakage | `tests/mcp_servers/git/test_mcp_git.py` | 1 | AC-4 | this row | Confirmed by repository evidence |
| REQ-004 | Inventory finding resolved from code: the shared mock-config mutation | `tests/mcp_servers/git/test_git_service_dispatch.py` | 1 | AC-4 | this row | Confirmed by repository evidence (inventory pass) |
| REQ-005 | Implementation Intent bullet on inspecting real audit payloads | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-5 | this row | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria bullet on the documents matching the audit behavior | `docs/22_mcp/mcp_04_05_git.md` | 2 | AC-6 | `tools/check_docs_quality.py` | Confirmed by repository evidence |
| REQ-007 | Acceptance Criteria bullet on the documents matching the delivered contracts | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 2 | AC-7 | `tools/check_adr_structure.py` | Confirmed by repository evidence |
| REQ-008 | Implementation Intent bullet on regenerating generated documents through their generators | `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | 3 | AC-8 | `tools/generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-009 | Acceptance Criteria bullet on deterministic, order-independent tests | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-9 | this row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-131037 -->
