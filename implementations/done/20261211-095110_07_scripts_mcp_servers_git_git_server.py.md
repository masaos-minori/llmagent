## Goal
Carry the recorded termination result, the condition code, and the attributed outcome into the audit record and the client response, so an unconfirmed termination is distinguishable from an ordinary timeout at the call boundary (REQ-004, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The exception module, the structured postcondition result, and the outcome propagation are the completed write-outcome-evidence plan's decisions; this row adds only the termination result to the same propagation.
- `termination_result` is the detail key the earlier row of this Plan registers in `scripts/audit_store/events.py` (another row); this document emits it, it does not register it.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit-exactly-once plan owns the emission semantics and runs after this Plan, and the pull-preview plan adds its own response cases to the same boundary.
- The Plan's row-17 evidence reads as forward-looking: at HEAD `tests/mcp_servers/git/test_mcp_git.py` has no outcome or code assertion yet, so the values this row reports come from the earlier plan's assertions plus the termination result this row adds.

## Design decisions
- The termination result is reported as a `details_json` entry, not as a new record field, because the record shape is owned by the audit contract and the outcome field already carries the classified outcome.
- The response and the record read the same values from the same exception instance, so a caller cannot see a termination result the record does not have.

## Alternatives considered
- Encoding the termination result in the response message: rejected, message text is not a contract, and the record would then hold a value the response derives from text.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`
### Procedure
Pass the recorded termination result into the `details` mapping of `_emit_audit_event` at `scripts/mcp_servers/git/git_server.py:195-231` for the write path, and report the same value in the client response alongside `error_code` and `write_outcome` read at `:418`. Landed: the dispatch-path `details` is built as a variable at `:501-506` with the conditional key at `:507-511` (the same exception instance the handler reads), and the response handler `:282-300` adds `termination_result` to the payload only when the instance carries one. (Completed)
### Method
The handler order is unchanged: the outcome-specific handler runs before the generic `GitServiceError` handler, so a write outcome keeps `outcome="error"` and the classified value in `write_outcome`, while the termination result stays a detail entry; no new classification is introduced here.
### Details
Current shape at HEAD `31b542d65`: `_emit_audit_event` already takes `error_code`, `write_outcome`, and `details`, and eight audit call sites exist in this module; the response path reads `exc.outcome` at `:418`. Corrected at implementation time: HEAD has seven call sites plus the definition (the earlier count included the definition), and the response read is now in the handler at `:282-300` with the call-path read at `:482`. Module size post-implementation is 23,807 B against the 32768 B gate.

### Companion test files
- `tests/mcp_servers/git/test_mcp_git.py`
  - Procedure: assert the record distinguishes an unconfirmed termination from an ordinary timeout through the registered detail key, and that the response carries the same values, using the audit-client fixture already bound to this boundary (`:28-39`, now `:44-56`). Landed in `TestAttributedOutcomeConsistency`: `test_unconfirmed_stop_reports_the_recorded_step_in_all_three_views` (`:632`) and `test_unconfirmed_stop_reads_differently_from_a_term_confirmed_stop` (`:675`). The class's two `TestCheckWrite` message-text assertions were converted to denial-code assertions per the red baseline (`Rejection.code == "read_only_denied"`, `err == OK_REJECTION`). (Completed)
  - Validation: `uv run pytest tests/mcp_servers/git/test_mcp_git.py`.

## Compatibility considerations
Operators who read a timeout as one indistinguishable state now see two; the dedup `result_code` and the agent recorder read the same mapped value, which is already a non-retryable member, so retry behaviour only sharpens.

## Security considerations
No change to redaction: the record keeps the sanitized target, the redacted remote identity, and the sha256-hex rule for path-shaped detail values.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Unconfirmed termination and an ordinary timeout are distinguishable in the record and the response |
| `scripts/mcp_servers/git/git_server.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
One timed-out call reports the condition code, the attributed outcome, and the termination result in both the record and the response, and an unconfirmed termination reads differently from an ordinary timeout.

## Out of Scope
The details-key registration in `scripts/audit_store/events.py` and the bounded termination sequence in `scripts/mcp_servers/git/format_output.py` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-011104 | 20261212-011104 |  |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261212-011104 | 20261212-011104 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-011104 | 20261212-011104 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212-011104 | 20261212-011104 | Documentation row is another Plan row. |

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
- **Requirement ID**: `REQ-004` (the termination result reaches the record), AC-4
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_mcp_git.py`
