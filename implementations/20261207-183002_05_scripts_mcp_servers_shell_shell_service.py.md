## Goal
Make the shell service a reporter on both paths: the dry-run branch runs the same decision order as the applied path through the plan builder, and the applied path consumes the same plan record instead of re-deriving values (REQ-002, REQ-003, REQ-004, REQ-009, REQ-010).

## Scope
**Release unit**: preview parity

One branch rebuild plus the call-site change on the applied path. The service decides what to report per path; it decides no values.

## Assumptions
- The dry-run branch today returns text built from request fields before any policy check (`scripts/mcp_servers/shell/shell_service.py:553-557`), and the applied path clamps its own values (`scripts/mcp_servers/shell/shell_service.py:504-505`), so both call sites become consumers of the plan record plan row 1 produces.
- The plan record carries the resolved effective CWD, so the placeholder produced at `scripts/mcp_servers/shell/shell_service.py:554` has no source left once this row reports the plan (AC-8).
- The environment display is the key-name view plan row 2 exposes; the service passes the already filtered mapping to the plan builder and reports names only (REQ-009).
- The denial is reported through the typed handler result and the code mapping the frozen shellmcp002 Plan defines (`plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` rows 3, 4); this row adds no code and no response field.
- The preview payload stays inside the handler's text payload plus the existing `dry_run` flag, because the response envelope shape is owned by that Plan (plan Assumptions, REQ-010).
- Preview takes no dedup acquisition and reports `execution_mode="preview"` and `side_effect_applied=False` unchanged (`scripts/mcp_servers/dispatch.py:511-529`), so no change to `scripts/mcp_servers/dispatch.py` is needed (plan Out-of-Scope).
- The rendered plan text must stay inside `_DRY_RUN_TEXT_LIMIT = 300` (`scripts/agent/tool_approval.py:102`, `:171-172`), which is why the plan record carries names, numbers, and identifiers only (UNK-02, Non-blocking).
- Baseline: `scripts/mcp_servers/shell/shell_service.py` is 91% covered (missing 225, 230, 235, 262, 300-305, 339, 377-378, 432-433, 437, 576, 583) and 22165 B against the 32768 B bound; `tests/mcp_servers/shell -q` = 147 passed (plan Tests, Historical analysis).

## Design decisions
- Reporting stays in the service and deciding stays in the plan builder, so the two paths cannot report different values for the same request (REQ-003).
- A preview denial is reported as an error result, not as a special preview shape, because the existing blocking path already reads it (`scripts/agent/tool_approval.py:168-170`, `:270-282`), which is what AC-7 requires without changing the Agent.
- Preview skips only process creation, resource-limit application, side effects, audit emission, and the dedup terminal state; everything else runs (REQ-005, REQ-011).

## Alternatives considered
- Keep the preview text as a formatted summary of request fields and add the derived values to it: rejected, because REQ-010 states the text is rendered from the plan record, and a summary of raw fields is the defect this Plan removes.
- Raise a domain exception from the dry-run branch for a denial: rejected, because the dispatch preview branch turns a handler exception into an error result only for the exception path, so the same denial would be reported differently on the two paths (AC-2).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
1. In `fmt_run_command` (`scripts/mcp_servers/shell/shell_service.py:543-557`), replace the dry-run branch body with a call to the plan builder and render the returned record as the preview text from that record (REQ-010).
2. On a denial record, return the same typed outcome and the same registry code the applied path reports, so a denied request produces no preview (REQ-004, AC-2).
3. Report the resolved effective CWD and the environment key names, and remove the placeholder branch (`scripts/mcp_servers/shell/shell_service.py:554`) (REQ-009, AC-8).
4. On the applied path, consume the plan record for the normalized vector, the resolved executable, the CWD, the environment, and the effective limits, so `_check_command` (`scripts/mcp_servers/shell/shell_service.py:322-345`), `_resolve_cwd` (`scripts/mcp_servers/shell/shell_service.py:365`), `_filter_env` (`scripts/mcp_servers/shell/shell_service.py:349-361`), and the clamp block (`scripts/mcp_servers/shell/shell_service.py:504-505`) read the record instead of recomputing (REQ-002).
5. Keep `subprocess_runner.build_argv()` (`scripts/mcp_servers/shell/subprocess_runner.py:36-40`) as the applied-path consumer of the plan's vector, receiving the same values the plan reports (AC-1).
6. Do not call the limit applier on the preview path (REQ-005, AC-3).

### Method
One branch body replaced and four call sites changed to read the record; no new public symbol on this file.

### Details
- The preview text is the plan record rendered in field order, so the same request yields the same text on both paths except for what preview skips (REQ-003, AC-1).
- The service must not state that a limit is enforceable; it reports effective values, per UNK-01, and the documentation row carries the wording that preview does not prove enforcement.
- `_DRY_RUN_TEXT_LIMIT` truncation is not raised here; the plan record is kept compact so it fits (UNK-02).

### Companion test files
N/A: plan row 9 carries its own document for `tests/mcp_servers/shell/test_shell_mcp_service.py`, so this row has no companion.

## Compatibility considerations
- The behavior change is that preview now denies requests it previously previewed, so a caller that relied on preview-only inspection changes behavior and an approval that previously showed a preview now denies (plan Risk); the denial path is the existing error path.
- The dry-run pins at `tests/mcp_servers/shell/test_shell_mcp_service.py:769-800` assert the current preview text and the placeholder CWD, and are replaced by plan row 9; no other Plan asserts those pins (plan Assumptions).
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py` must keep passing when preview runs the contract check (AC-10).
- `scripts/mcp_servers/shell/shell_server.py` is coverage-omitted, so the parity assertions live in the measured module and the endpoint test reads the wire payload (plan Design).

## Security considerations
- A preview that approves a request the policy refuses is the trust defect at the ADMIN tier; the tier is the declared `agent_safety_tier` of the entry (`scripts/mcp_servers/shell/shell_tools.py:59`), mapped through `_TIER_TO_RISK` (`scripts/agent/tool_policy.py:77-82`).
- The preview path shows names and identifiers only, never environment values, so the masked, truncated prompt cannot carry a credential (REQ-009, AC-6).

## Rollback considerations
- Reverting this row alone leaves the plan builder unused and restores the placeholder text; the test row that asserts the parity must be reverted with it, so the rollback is the preview-parity unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_service.py`, `uv run mypy scripts/mcp_servers/shell/shell_service.py`.
- `uv run pytest tests/mcp_servers/shell -q` against the 147-passed baseline (plan Validation plan).
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (`rules/toolchain.md` section 7).
- `uv run radon cc scripts/mcp_servers/shell -s -n C` after the move, which is the check that the argument-shape decision is no longer split into two paths (plan Risk).
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- For the same request, the plan the preview reports is the plan applied execution uses, field by field (AC-1), and a request denied on apply is denied in preview with the same outcome and code and no preview (AC-2).
- No placeholder CWD string is produced, and the preview shows environment key names only (AC-6, AC-8).

## Out of Scope
- The plan builder itself (plan row 1) and the helper split it consumes (plan row 2).
- The outcome and code vocabulary (frozen shellmcp002 Plan) and any change to `scripts/mcp_servers/dispatch.py` or `scripts/agent/tool_approval.py` (plan Out-of-Scope).
- Audit emission, which preview does not perform (frozen shellmcp003 Plan).
- The parity and display tests, which plan rows 6, 7, and 9 write.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1 and 2; the typed result and code mapping come from plan shellmcp002. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Tests are plan rows 6, 7, and 9; the replaced pins are recorded in row 9. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | File is 91% covered today; new lines must reach 90%. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan rows 13 and 14. |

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
- **Requirement ID**: REQ-002, REQ-003, REQ-004, REQ-009, REQ-010
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`
