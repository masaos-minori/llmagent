## Goal
Add the case that a preview denial for `shell_run` denies approval through the existing blocking path, with `scripts/agent/tool_approval.py` unchanged (REQ-004, REQ-014).

## Scope
**Release unit**: preview parity

Modification of one existing test module: one added case in the `check_approval()` dry-run section. The production approval module is a verified consumer and is not modified.

## Assumptions
- The blocking path is `scripts/agent/tool_approval.py:162-170`, which raises `ApprovalPreviewBlockingError` on an error result, and `:266-282`, which denies for a HIGH risk tool (`required = risk == RiskLevel.HIGH` at `:266`); `shell_run`'s tier is the declared `agent_safety_tier` of the entry (`scripts/mcp_servers/shell/shell_tools.py:59`), mapped to `RiskLevel.HIGH` by `_TIER_TO_RISK` (`scripts/agent/tool_policy.py:78`). `scripts/agent/tool_policy.py:35` lists `shell_run` as an exec tool, which is a different decision (Step 3a correction, 2026-12-07; citations corrected 2026-12-09).
- The approval flow displays the preview as masked, truncated text (`scripts/agent/tool_approval.py:171-172`, `_DRY_RUN_TEXT_LIMIT = 300` at `:102`) and does not parse it, so the case asserts the denial decision, not the text content (plan Corrections, UNK-02).
- The gate consults the preview only when the risk is above `RiskLevel.NONE` (`scripts/agent/tool_approval.py:253-264`), and the shipped `approval_shell_safe_prefixes` match `git log`, so the plain vector classifies as auto-approved and no preview runs at all. The case's vector carries a protected-path positional, which `_check_positional_args()` (`scripts/agent/tool_policy.py:264-279`) escalates to HIGH; both cases share that vector, so the CWD is the only difference between them. Measured with the file's `_make_cfg()` at 2026-12-09: `classify_risk(cfg, "shell_run", {"argv": ["git", "log", "/etc/hostname"], "cwd": ...})` returns `high`, and the same call with `{"argv": ["git", "log"]}` returns `none`, so the escalation is attributable to the positional. Recorded 2026-12-09.
- The refusal is taken at the CWD stage, because an argument-shape denial records no reason code and resolves to `unexpected_error`, while the CWD stage records `REASON_CWD_NOT_VALIDATED`, which the shared table maps to `cwd_not_allowed` (`scripts/shared/error_codes.py:141`). The compared code is therefore one the closed vocabulary names. Recorded 2026-12-09.
- `dispatch_tool()` refuses a side-effecting call when the boundary has no client bound (`scripts/mcp_servers/dispatch.py:556-560`), so the group binds the shared audit fixture through `configure_audit_client()`; the same client is the sink the approval record is read from. Recorded 2026-12-09.
- The case reads the shell service fixtures from `tests/mcp_servers/shell/test_shell_mcp_service.py`, the first cross-area test helper import in `tests/agent`. No checker forbids it: `tools/check_test_taxonomy.py` states no import rule, and the `agent-mcp-config-models` contract (`/.importlinter:83-92`) covers `agent` modules, not test modules, so the test reads the plan builder directly. Recorded 2026-12-09.
- The existing pin `test_dry_run_exception_does_not_abort_approval` (`tests/agent/test_tool_approval_preflight.py:600`) states that a raised exception does not abort the approval flow; the new case must assert the error-result path, so it does not use an exception as its trigger, which keeps that pin true.
- `tests/agent/test_tool_approval_preflight.py` is an unclassified module tracked at `tools/test_taxonomy_baseline.txt:147`, whose entry cites `issues/done/20261119-145310_cliplc012_characterization-test-split.md`, and it carries no `pytestmark` today, so the new case must not add a module marker or a test-level taxonomy marker; adding one would trigger `tools/check_test_taxonomy.py` finding 4 (baseline-entry-classified). The case names the requirement ID in its docstring, which is the file's existing style.
- Baseline: `tests/agent/test_tool_arg_validator.py` and `tests/agent/test_tool_approval_preflight.py` together = 115 passed (plan Tests). This file is the highest-churn test target in the Plan (11 commits in 30 days, plan Historical analysis). New cases add to the count. Applied 2026-12-09: this file reads 84 passed (82 baseline + 2), and the pair reads 123 passed.

## Design decisions
- **Step 3a correction (2026-12-09)**: the trigger is an error result for a refused request, and it reaches the approval gate through the dispatch exception branch, not as a handler return value: `dispatch.py:561-570` fixes `is_error=False` for a normally returned handler result, so a returned denial can never block. The gate blocks only on `is_error` (`scripts/agent/tool_approval.py:162`), and the exception branch sets `is_error=True` with `error_type=code` (`scripts/agent/repository_gateway.py:49-56`). The service therefore raises the denial as `ShellAuthorizationError` carrying the reason code (row 5), and this test proves the parity claim at the approval boundary through that path. Corrected 2026-12-09: `repository_gateway._denied_result()` reports `error_type="denied"`, the fallback class, for a denial the gateway itself decides, not the record's code. The code reaches the Agent through the shell error envelope, `_error_body()` (`scripts/mcp_servers/shell/shell_server.py:189`), which writes `error_type` only when the exception carries a reason code, and the transport parse `_validate_reported_code()` (`scripts/shared/http_transport.py:177`). The case reproduces that conversion, so a boundary that reported a fallback class instead of the record's code would fail the assertion.
- The case asserts the denial outcome, not the risk-tier computation, so it does not re-derive the tier mapping; the mapping is read from the entry as declared.
- The preview text is not asserted here, since the display assertions belong to plan row 9 and the payload shape to plan row 10.

## Alternatives considered
- Assert the denial by having the handler return an error result, following the original wording of this row: rejected on 2026-12-09, because a normally returned handler result is always `is_error=False` at `dispatch.py:561-570`, so a returned denial cannot deny approval. Reversed with the user; the denial is observed through the exception branch.
- Assert the denial by raising `ApprovalPreviewBlockingError` inside the handler: rejected, because that would duplicate the existing exception pin at `:600` and would not show that a policy refusal denies approval.

## Implementation
### Target file
`tests/agent/test_tool_approval_preflight.py`
### Procedure
1. Add the case that `check_approval()` for `shell_run` denies when the preview call returns the denial shape the plan builder produces: the same outcome and the same registry code, with `is_error` true (REQ-004, AC-7).
2. Assert the denial through the existing blocking path, so no change to `scripts/agent/tool_approval.py` is required and none is made (AC-7).
3. Add the positive control inside the same group: an allowed preview does not deny, so the denial is attributable to the refusal (AC-7).
4. Name the requirement ID in each case so the requirement-to-test mapping is readable from the file.

### Method
One added case group in the existing dry-run section; no fixture change, no taxonomy marker, no change to the approval module.

### Details
- The case does not assert that the operator sees every plan field, because the prompt truncates at 300 characters; the compact-record rule is recorded as UNK-02 and no change to the limit is in scope.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- Applied 2026-12-09: the added group is `TestCheckApprovalShellRunPreviewDenial` at `tests/agent/test_tool_approval_preflight.py:817`, inside the dry-run section; the autouse boundary fixture is at `:840`, the transport stand-in at `:858`, the record helper at `:902`, and the two cases at `:917` and `:960`.
- The procedure-time citations in this document (`:52`, `:87`, `:600`) are positions at the evidence revision. The import block this row added shifts the file by 20 lines, so the same constructs now read `:72`, `:107`, and `:620`. Recorded 2026-12-09.

### Companion test files
N/A: this row's path is named only in its own Related Tests cell, so it carries its own document and no companion.

## Compatibility considerations
- The existing dry-run cases in `TestCheckApprovalDryRun` (`tests/agent/test_tool_approval_preflight.py:521-799`), including `test_dry_run_exception_does_not_abort_approval` at `:600`, must keep passing unchanged (AC-10). Corrected citation, 2026-12-09: the document recorded `:518-700`, which overlaps the next class at `:800`.
- The file depends on plan rows 1, 4, and 5 landing in plan order, because the denial shape it asserts is produced by the plan builder through the service branch.
- `tools/test_taxonomy_baseline.txt` needs no change: the module stays unclassified, which is the condition the checker reports no findings for.

## Security considerations
- This is the control that a preview cannot grant approval for a request the policy refuses at the ADMIN tier (plan Reason for Change, AC-7).

## Rollback considerations
N/A: remove the added case group; the module reverts to its baseline state in one commit.

## Validation plan
- `uv run ruff check tests/agent/test_tool_approval_preflight.py`.
- `uv run pytest tests/agent/test_tool_approval_preflight.py -q` against the 115-passed combined baseline with the arg-validator file (plan Validation plan).
- `uv run python tools/check_test_taxonomy.py --root . --baseline tools/test_taxonomy_baseline.txt` for the baseline entry check.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- A preview denial for `shell_run` denies approval through the existing blocking path with `scripts/agent/tool_approval.py` unchanged, and an allowed preview does not deny (AC-7).

## Out of Scope
- The display and payload assertions, which plan rows 9 and 10 write.
- The prompt limit question, which is UNK-02 and outside this Plan.
- The tier mapping itself, which `scripts/agent/tool_policy.py` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-193000 | 20261209-193000 | Depends on plan rows 1, 4, and 5; no taxonomy marker added, module stays baseline-tracked. Applied 2026-12-09. One added group TestCheckApprovalShellRunPreviewDenial at tests/agent/test_tool_approval_preflight.py:817 inside the dry-run section: two cases at :917 and :960, boundary fixture at :840, stand-in at :858, record helper at :902. No taxonomy marker, no fixture change to the file, no change to scripts/agent/tool_approval.py. The refusal is observed through the dispatch exception branch and the code is read through the production mapping, so the case compares the code the gate saw with the code the record carries. |
| 2 | Add or update tests per Validation plan | Completed | 20261209-193000 | 20261209-193000 | This row is the test row; the existing exception pin at :600 stays passing. This row is the test row. 84 passed in this file, 82 baseline plus 2 new; the pair with the arg-validator file reads 123 passed against the 115-passed baseline, AC-10. The existing exception pin at :600 and the other dry-run cases pass unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-193000 | 20261209-195000 | Highest-churn test target in the Plan (11 commits in 30 days). Baseline 115 passed with the arg-validator file. ruff check and format, mypy with only the pre-existing tests/conftest.py:364 finding, check_test_taxonomy with the baseline file, check_mock_patch_targets, check_docstrings, check_module_size, detect_stale_references and run_validation_gates pass. Coverage and the full-suite run are pending at end of batch, AC-11. Full-suite run at end of batch (2026-12-09): 18663 passed, 4 skipped, 0 failed with the plan marker filter; diff-cover 95 percent against the 90 threshold. The first run reported one failure in tests, and no target file of this batch is affected: the failing case tests/agent/test_agent_session.py TestSessionIdConcurrency test_concurrent_starts_all_persisted passes in isolation and on rerun, so it is a flaky parallel-execution failure unrelated to this batch. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is plan row 14. Documentation is plan rows 13 and 14. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-014
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `tests/agent/test_tool_approval_preflight.py`
