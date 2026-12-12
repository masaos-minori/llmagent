## Goal
Convert the conditional and disjunctive pins in the compliance module into unconditional typed-rejection and recorded-payload assertions, convert the `git_pull` dry-run pin that the pull plan invalidates, drop the obsolete dispatch side-effect-disabling `autouse` fixture, and isolate the direct `_cfg` mutation (REQ-001, REQ-003, REQ-005, REQ-009; AC-1, AC-3, AC-5, AC-9).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: its assertions read the contracts the sibling plans deliver, so the module cannot be certified apart from the documentation rows and the sibling rows.

## Assumptions
- The condition codes are read from the closed vocabulary in `scripts/shared/error_codes.py` (`validation_error` and `tool_disabled` are already members); this row asserts the recorded `error_code`, not response text, and registers nothing.
- The `[DENIED]`-text-to-code conversion in this module, the `refspec` argument removal, and the disjunctive assertion in that block are owned by the completed policy-config-contract plan's own row (`implementations/20261211-091411_19_tests_mcp_servers_git_test_git_security_compliance.py.md`); this row converts the disjunctive assertions the sibling row did not own (`:1123`, `:1166-1168`), follows the existing `records()` pattern at `:55-57`, and aligns the sibling-owned sites by reading their landed form, not by re-converting them.
- The autouse fixture at `:110-128` is obsolete because the completed dedup plan removed the Git write tools from the retryable set, so `dispatch` classifies these calls by their `x-idempotency-key` headers and the duplicate cache no longer replays results.
- The `git_pull` dry-run pin is invalid by the pull plan's model change: `GitPullRequest` (`scripts/mcp_servers/git/git_models.py:347-351`) declares no `dry_run` field and `GitService.git_pull` (`scripts/mcp_servers/git/git_service.py:337-366`) never passes one to `_run_tool()`, so the pull path has no preview branch and Stage 5 always runs for it.
  Corrected at implementation time (Step 3b): this row first read the replacement as a typed `validation_error` rejection. That is refuted at HEAD `05143e243`: no request model is registered for any Git tool (`register_model_validator` in `scripts/mcp_servers/tool_validators.py:52` is called only by the file servers; `grep -rn "register_model_validator" scripts/mcp_servers/git/` returns nothing), so `CallToolRequest.validate_args()` (`scripts/mcp_servers/git/git_server.py:422`) validates the envelope only and an undeclared `dry_run` argument reaches the handler, which ignores it. The row therefore asserts the Stage-5 rejection the delivered contract actually produces, not a `validation_error`, and adds no registration (production code is not a target row of this Plan). User decision 20261212: `docs/22_mcp/mcp_04_05_git.md:33` is corrected by row 8, and the missing Git model registration is filed as its own Issue, landed as `issues/20261212-172109_gitreq001_request-model-registration-gap.md`.
- The live-HTTP cases in this module already set distinct `x-idempotency-key` headers, so removing the fixture is safe. Confirmed at implementation time by measurement at HEAD `05143e243`: deleting the fixture leaves the module result unchanged (`3 failed, 79 passed`, the same three failures), so the fixture is obsolete and its docstring claim that "None of this file's live-HTTP tests set an `x-idempotency-key` header" is stale.

## Design decisions
- The conditional stage-order guards at `:1306,1352,1432` become unconditional assertions on the recorded stage list. `WriteProtectionPipeline.run()` records `Stage 3`, `Stage 5`, `Stage 5b`, `Stage 7` for a write that completes (`scripts/mcp_servers/git/write_protection_pipeline.py:203-242,306-322`); `Stage 6` is recorded only on the Stage 6 timeout path (`:249-291`). The assertion therefore names the recorded list instead of ordering a `Stage 6` entry a completed write never records. The guarded form let a call rejected before the pipeline pass silently: the checkout and pull cases posted `/tmp/test-repo` with no allowlist patch, so `recorded_stages` stayed empty and every assertion inside the guard was skipped.
- The remaining disjunctive response-text assertions are at `:1123` (checkout bypass) and `:1166-1168` (pull bypass), both in `TestPostConditionBypassPrevention`. Both take the landed `git_push` bypass form at `:1244-1254`: `status_code == 500`, `reported_codes(str(body)) == {"postcondition_mismatch"}`, and the single audit record's `outcome` and `write_outcome`. The `:1123` case also carries a two-parameter `verify_postcondition` double while the pipeline calls it with five arguments (`write_protection_pipeline.py:306-312`); the disjunctive assertion hid that because the call never reached Stage 7.
- The conditional branch-name assertion is confirmed already converted: `:2075-2079` asserts `codes == {"refspec_not_allowed"}` for `refs/heads/main` and `codes == {"protected_branch_denied"}` otherwise, landed by the completed policy-config-contract row (`baa6c02a7`). This row reads that form and does not re-convert it, and the `refspec` arguments it replaced are gone at `:1235-1239` and `:1414-1417`.
- Configuration isolation: the cited `_cfg` mutation is not one block at HEAD — it is the inline `original`/`finally` restore discipline repeated through `TestHTTPSiblingPathRejection` (`:860-1075`). This row adds the `_isolated_config` (new) fixture and uses it for every site it edits, following the existing `_snapshot_service_state` by-reference discipline at `:131-143`. The inline `server_cfg`/`server_service` sites in `TestLiveCallToolAuthorization` (`:1621-2216`), landed by the completed policy-config-contract row, keep their landed form.
- Re-applied conversion at the rebase resolution (user decision 20261212: the landed row 1 form is the base, and this row's AC-2 conversion is re-applied on top of it). Four shapes the landed module still carried are converted, because this row's Completion criteria name every test function in the module rather than only the sites it owns: the three implicit-target code disjunctions at `:2058,2105,2152` become unconditional `codes == {"validation_error"}` assertions, and the conditional branch-name case at `:2208` carries its expected code as a parametrization parameter so each case pins its own code without a guard. The assertion-shape scan (`tools/scan_test_assert_shapes.py`) reports the module clean after this.
- The `git_pull` dry-run contract is also pinned at the model boundary in addition to the Stage-5 case this row landed: `GitPullRequest.model_validate()` refuses an undeclared `dry_run` argument as `extra_forbidden`, which is where the model contract is decided, while the Stage-5 case pins what the delivered call path produces. Both cases stay; `pydantic.ValidationError` is the only import this row adds.

## Alternatives considered
- Keeping the disjunctive `is_error or "rejected" in str(body)` shape: rejected — AC-5 requires the recorded payload as the assertion source, and the disjunctive shape certifies neither contract.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
- Delete the autouse fixture that disabled `dispatch`'s duplicate cache at `:110-128`. The audit-client fixture at `:40-52` already states its scope in its docstring, so nothing changes there.
- `test_git_pull_detached_head_allowed` at `:472-513`: give the `subprocess.Popen` double the interface the fast-forward eligibility read consults — `proc.wait.return_value = 0`, because `_fast_forward_ancestor` (`scripts/mcp_servers/git/format_output.py:354-377`) decides eligibility on `proc.wait() == 0` — and drop the undeclared `dry_run` key from the argument dict. Both assertions stay.
- Convert the pull dry-run pin at `:541-570` into `test_git_pull_has_no_preview_path_stage5_denies` (new): drop the `dry_run` key, hand `verify_preconditions` the real Stage-5 rule bound to the double (`RepositoryState.verify_preconditions`, `scripts/mcp_servers/git/repository_state.py:216-240`), keep the dirty-worktree and detached-HEAD facts, and assert the `dirty_worktree_denied` code that rule reports first. No `"[DRY RUN]"` assertion remains on the pull path.
- Convert the live-HTTP pair `test_dry_run_pull_and_push_skip_dirty_precondition` at `:2382-2473` (`issues/20261212-141625_gittest004_pull-contract-stale-pins.md`) into `test_push_dry_run_skips_dirty_precondition_pull_does_not` (new): drop the undeclared `dry_run` key from the pull body only, assert `is_error is True` and `reported_codes(...) == {"dirty_worktree_denied"}` on the pull response, and leave the `git_push` half on its declared `dry_run`. The `git.Git.fetch` neutralization goes: Stage 5 denies the pull before Stage 6 runs, and the push preview returns before the remote is touched.
- Drop the undeclared `dry_run` key from the `git_pull` argument dicts in `TestGitSecurityCompliance` at `:273,288,387,433,509,566,600`. `git_checkout`, `git_commit`, `git_add` and `git_push` keep theirs; those request models declare the field.
- `test_checkout_postcondition_cannot_be_bypassed` at `:1086-1123` and `test_pull_postcondition_cannot_be_bypassed` at `:1125-1169`: run Stage 7 the way the landed push case does — `tmp_path`, a `_validate_pre_snapshot` patch, a `git_service.format_checkout` or `format_pull` no-op, and a five-parameter postcondition verdict — and assert `status_code == 500`, `reported_codes(str(body)) == {"postcondition_mismatch"}`, and the single audit record's `outcome` and `write_outcome`.
- `test_all_stages_execute_in_order_for_checkout`, `..._for_pull` and `..._for_push` at `:1269,1311,1357`: run the pipeline under the same patches and replace each `if len(recorded_stages) >= 4:` guard at `:1306,1352,1432` with the unconditional `recorded_stages == ["Stage 3", "Stage 5", "Stage 5b", "Stage 7"]` assertion, keeping the response and audit-record assertions the push case already carries.
- Add the `_isolated_config` (new) per-test fixture: capture `git_server._cfg` and `git_server._service` configuration attributes before the test and restore them after it, keeping the config object by reference per the existing `_snapshot_service_state` comment at `:131-143`. Use it in place of the inline `original`/`finally` blocks in `TestHTTPSiblingPathRejection` (`:860-1075`) and in every case this row converts.
- Confirm the sibling-owned sites against their landed form and do not re-convert them: `:2075-2079` asserts the per-case `refspec_not_allowed` and `protected_branch_denied` codes, and `:1235-1239` and `:1414-1417` carry no `refspec` argument.
- Re-applied on top of the landed form: convert the implicit-target disjunctions at `:2058,2105,2152` to `codes == {"validation_error"}`, carry `test_parametrized_main_vs_refs_heads_main`'s expected code as a parametrization parameter instead of the `if branch == "refs/heads/main"` guard at `:2208`, and add `test_git_pull_rejects_undeclared_dry_run_argument_at_the_model_boundary` (new) asserting `extra_forbidden` through `GitPullRequest.model_validate()`.
### Method
In-place assertion replacement using the module's existing `client`, `monkeypatch`, `records()`, `reported_codes()` and `rejection_code()` patterns; one new fixture; no new imports beyond the existing audit fixture imports and `pydantic.ValidationError` for the model-boundary case, following the pattern `tests/mcp_servers/git/test_git_models.py` uses, and the `git_server`/`git_service` module patches the landed push case already uses. No existing test is reordered, and only the two pull preview cases are renamed.
### Details
Sites at HEAD `05143e243` (the anchors were captured at `31b542d65` and drifted when the sibling rows landed): stage-order guards `:1306,1352,1432`; disjunctive asserts `:1123,1166-1168` and the landed sibling form at `:1244-1254`; per-case refspec/protected codes at `:2075-2079`; pull dry-run pin `:541-570` (`"[DRY RUN]"` text assertion at `:569`); detached-HEAD pull pin `:472-513` (the `subprocess.Popen` double at `:498-503` carries no `wait()`); `autouse` fixtures `:40-52` (audit) and `:110-128` (duplicate cache); `_cfg` mutation blocks `:860-1075` and `:1224-1257,1402-1444`; the module is 3261 lines and carries no size ceiling.

## Compatibility considerations
The renamed live-HTTP preview case is cited in the ADR-012 verification table; that citation is updated in the same landing so `tools/check_adr_invariant_matrix.py` stays green, and the decision-statement amendments for the ADR remain owned by the row 9 procedure.
The `[DENIED]`-text pins in this module are converted by the completed policy-config-contract plan's own rows; this row reads the module before editing and touches only the sites listed above. Order dependence is removed with the fixture at `:110-128`; the order-independence run is the gate (AC-9). Sibling plans' pins in this module are read, not edited. Two assertions the sibling landing introduced are disjunctive over condition codes (`:1925-1927,1972-1974,2019-2021`, the implicit-target cases) and stayed in their landed form at landing: they are the sibling row's sites, and this row's Completion criteria were read as met by the sites it owns. That reading is superseded at the rebase resolution, where the four shapes the landed module still carried are converted as recorded in Design decisions.

## Security considerations
None added: the changes remove pre-approval and contingent assertions; no real network or socket access is introduced.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py` | No conditional assert, no disjunctive text assert, no `git_pull` dry-run pin, no `[DENIED]`-text pin remains |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
Every test function in the module carries an unconditional assertion that reads the recorded contract payload or the typed rejection, the obsolete fixture is gone, configuration is isolated per test, and the module passes in isolation and in shuffled order.

## Out of Scope
The condition-code registration and the `[DENIED]`-text conversion owned by the completed policy-config-contract plan, including the inline `server_cfg` configuration sites at `:1621-2216`; the implicit-target code disjunctions at `:1925-1927,1972-1974,2019-2021` were read as out of scope because that row landed them, and they are converted by this row at the rebase resolution per user decision 20261212, which is the recorded supersession; the pull contract pins owned by the pull plan; registering a Git request model at the call boundary, which is a production change outside this Plan's frozen target table and is recorded as WI-001, unresolved in `issues/20261212-172109_gitreq001_request-model-registration-gap.md`; the other test modules, which are separate rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | Part of the declared release unit. The four shapes the landed module still carried were converted on top of this landing at the rebase resolution, and the model-boundary `git_pull` case was added. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | Module run: 82 passed, ordered and shuffled seeds. The two `issues/20261212-141625_gittest004_pull-contract-stale-pins.md` baseline entries removed after the repair landed. The assertion-shape scan reports the module clean after the re-applied conversion, and the module passes in isolation, ordered, and in shuffled order. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | ruff check, mypy (no new error classes), lint-imports, check_mock_patch_targets, check_test_taxonomy, check_module_size, run_validation_gates all pass; the full-suite and diff-cover run is executed once for the release unit. End-of-unit run 2026-12-12: full suite 21 failures, all already in `tools/known_test_failures_baseline.txt`, no new failure (`tools/compare_test_baseline.py`), diff-cover pass, `generate_reference_table.py --check` pass, and the `cited-adr-tests` gate reports only the two baseline entries in `tests/mcp_servers/git/test_git_approval_independence.py`. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-12 | 2026-12-12 | Only the ADR-012 verification-table citation for the renamed live-HTTP case; decision statements remain row 9. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | A `git_pull` `dry_run` argument cannot be pinned as a recorded `validation_error` at the HTTP boundary: `register_model_validator` is called only by the file servers, so `CallToolRequest.validate_args()` is a no-op for the Git tools and the handler builds the model from the named arguments alone. The Stage-5 rejection this row landed is what the delivered call path produces; the model contract is pinned separately at `GitPullRequest.model_validate()`. The missing Git model registration is recorded as WI-001. | Yes | 2026-12-12 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| WI-001 | 1 | Follow-up (documentation/governance) | Open | Plan owner | 2026-12-12 |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-005`, `REQ-009`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
