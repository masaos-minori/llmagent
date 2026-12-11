## Goal
Report the condition code in the MCP result and as the audit `error_code` instead of assembling `[DENIED]` text at the call boundary (REQ-005, code in the response and the record).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `_emit_audit_event()` already accepts `error_code` (`:195-231`), so this row changes only what value is passed, not the audit contract.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; the audit-exactly-once plan changes the emission path after this row.

## Design decisions
- The call boundary reads the code from the typed rejection, so it never reconstructs a reason from message text.
- The human-readable detail stays in the result as detail, not as the contract field.

## Alternatives considered
- Keeping `[DENIED]` text for clients and adding a code field only to the audit record: rejected, that leaves two authorities for the same rejection.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`
### Procedure
In `call_tool`, read the code from the typed rejection instead of assembling `[DENIED]` text, and pass that code as `error_code` to `_emit_audit_event()`.
### Method
Use the code field the errors row defines; keep the validation and disabled-tool rejections mapped to `validation_error` and `tool_disabled`, which are already registered.
### Details
Verification against the current source corrected two claims. (1) The four `[DENIED]` sites the Plan cites as "in `call_tool`" are the four returns of `_validate_pre_snapshot()` (`git_server.py:140-152` at the pre-change file); `call_tool()` only forwards their text, so this row changes that helper to the `(ok, Rejection)` shape and `call_tool()` reads `reason.code`. (2) The code is read from `Rejection` (the errors row), not from `GitPolicyError`, on the three pre-dispatch paths; `GitPolicyError` is the form the guard functions raise through `require_ok()` and is what the post-dispatch branch reads. The result renders one form for both: `<code>: <detail>` through a small `_rejection_text()` helper. `git_service.py`'s read_only `[DENIED]` text (the fifth site in the issue's count) is a Reference File row of this Plan and is not changed here. The audit `target`/`path_identifier()` identity and the exactly-once emission rules are other plans' rows; this row changes only the reported value.

### Companion test files
- `tests/mcp_servers/git/test_mcp_git.py`
  - Procedure: read the condition code in the response and the persisted `error_code` instead of `[DENIED]` text. For the guard-level assertions this means reading `Rejection.code`; for the service-level rejections, the code is read from the `Rejection` the `ValueError` carries, plus one boundary test that compares the response code with the persisted record's `error_code` for the same rejection.
  - Validation: `uv run pytest tests/mcp_servers/git/test_mcp_git.py`.

## Compatibility considerations
Clients that matched `[DENIED]` in the message must read the code; this is the documented contract change, and the message text remains as detail.

## Security considerations
Fail-closed classifications (`tool_disabled`, `validation_error`) are unchanged; no user data is added to the code field.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Response and audit record carry the same code |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass; module stays under its 32768 B ceiling |

## Completion criteria
The MCP result, the audit record, and the test read the same registered code for the same rejection.

## Out of Scope
Audit emission semantics (the audit-exactly-once plan) and the outcome vocabulary (the write-outcome-evidence plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-154859 | 20261211-154859 | The four [DENIED] returns are in _validate_pre_snapshot(), not in call_tool(); that helper now returns (ok, Rejection) with validation_error on all four branches, and call_tool() reads the code from the returned Rejection. The result renders one shape for both the guard path and the GitPolicyError path through _rejection_text(code, detail); the call_tool availability variable was renamed to disabled_reason so the rejection name is no longer reused across str and Rejection. The audit error_code is the same code the result carries. git_service.py's read_only [DENIED] text is left as is (Reference File row). |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261211-154859 | 20261211-154859 | test_mcp_git.py: the guard assertions read Rejection.code (path_not_allowed, validation_error) and OK_REJECTION instead of [DENIED] text or an empty string; the three raises tests read the code from the Rejection the ValueError carries; added one boundary test that compares the response code with the persisted record's error_code for the same rejection. 25 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-154859 | 20261211-174200 | Fast gates pass for this file (ruff/format, bandit clean: one pre-existing B101 assert, module under its 32768 B ceiling at 21952 B, lint-imports 10 kept, 12 static checkers). Full sequence deferred to the plan-batch end run. plan-batch end run: full suite 124 failed / 19157 passed / 1 skipped: every failure is a sibling-plan row or the pre-existing memory-surface inventory failures; no failure in this unit files. diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Documentation rows are other Plan rows (procedures 10, 11, 12). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | A rejection raised inside a service handler reaches the boundary as `ValueError`, so the code is lost on that path: `git_service.py:168` raises `ValueError(err)` with `err` a `Rejection`, `dispatch_tool()` formats the message before `call_tool()` sees it, and the post-dispatch record is written without an `error_code`. `git_service.py` is a Reference File of this Plan and a target row of sibling plan gitreview002 (`20261211-093707_02`), which runs after this Plan, so the raise is not changed here; the companion test reads the code through the pre-dispatch path only. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (stable condition codes read by clients and tests)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_mcp_git.py`
