## Goal
Read the exception from the decided module and carry the attributed outcome and the condition code through the audit record and the client response, so the three views of one call show the same value (REQ-005, one value decided at the attribution point; REQ-004, one exception module).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The condition names postcondition_unverifiable and postcondition_mismatch are registered in `scripts/shared/error_codes.py`. Verification (20261211): they are **not registered yet** — the policy-config-contract plan (`plans/20261211-072357_gitreview006_git-policy-config-contract.md`) has generated its procedures but its batch has not landed, and `scripts/shared/error_codes.py` at HEAD holds no `postcondition_*` code. Row `implementations/20261211-091411_01_scripts_shared_error_codes.py.md` of that plan registers exactly these codes; this batch lands that registration additively as a prerequisite step before this row, and this document reports them as the `error_code` field.
- The outcome value itself is decided upstream by `scripts/mcp_servers/git/repository_state.py` (another row); this file only propagates it.
- `scripts/audit_store/events.py` validates the reported code against the shared registry, so a code this file reports must already be a registered member.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the audit-exactly-once plan owns the emission semantics and runs after this Plan.

## Design decisions
- The record keeps `outcome` as the call outcome and the classified write outcome in `write_outcome`, matching the existing separation; the condition name moves into `error_code` rather than into the message.
- The client response reports the same condition value the record carries, so a caller cannot see a code the audit row does not have.

## Alternatives considered
N/A: no alternative propagation shape is needed; the exception path already reaches this boundary.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`
### Procedure
Change the import at `scripts/mcp_servers/git/git_server.py:64` to read the exception from `scripts/mcp_servers/git/errors.py`, and pass the condition name carried by the structured result into `_emit_audit_event` at `:195-231` plus the client response, keeping `write_outcome` as the classified value read at `:418`.
### Method
The handler order stays: the outcome-specific handler runs before the generic `GitServiceError` handler, so a write outcome keeps `outcome="error"` and the classified value in `write_outcome`. The response builder reads the same exception instance the record uses, so no second decision exists.
### Details
Current shape at HEAD `31b542d65`: the import at `:64`, the `except WriteOutcomeError` clause at `:418`, and an `error_code` argument already filled at six call sites (`tool_disabled`, `validation_error` four times, `denied`); the Stage 7 emission passes no code today. Eight audit call sites in this module.

### Companion test files
- `tests/mcp_servers/git/test_mcp_git.py`
  - Procedure: assert the same value in the response, the audit record, and the persisted dedup `result_code` for each attribution rule, using the audit-client fixture already bound to this boundary.
  - Validation: `uv run pytest tests/mcp_servers/git/test_mcp_git.py`.

## Compatibility considerations
Operators who relied on automatic retry after a Stage 7 rejection see new non-retryable states; that is the intended behaviour and the documentation row states it. Message text remains as detail, so logs keep their content.

## Security considerations
No change to redaction: the audit fields keep the sanitized target and the redacted remote identity.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | Response, audit record, and dedup `result_code` carry the same outcome value |
| `scripts/mcp_servers/git/git_server.py` | Gate | `uv run python tools/check_module_size.py` | Stays under the 32768 B ceiling (21,131 B at HEAD) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
One call reports one outcome value and one condition value in the response, the audit record, and the dedup ledger read path.

## Out of Scope
The audit emission semantics (the audit-exactly-once plan) and the dedup retry policy (the dedup plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-163610 | 20261211-163610 | WriteOutcomeError handler and the audited condition code landed; verified against tests/mcp_servers/git/test_mcp_git.py. |
| 2 | Add or update tests per Validation plan (companion) | Completed | 20261211-163610 | 20261211-163610 | Companion test row landed in the same batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-163610 | 20261211-163610 | ruff, mypy, targeted tests, full suite, diff-cover 100% on the target files. end-of-batch full suite: 19270 passed, 1 skipped (exit 0); coverage xml + diff-cover --fail-under=90: 100 percent, 0 missing lines on the six scripts/ target files; run_validation_gates: every reported gate Pass; repo_scan docs selection recorded in the commit record |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-163610 | 20261211-163610 | docs/22_mcp/mcp_04_05_git.md is the docs row of this plan. |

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
- **Requirement ID**: `REQ-004` (one exception module), `REQ-005` (the same outcome value through the call boundary)
- **Source issue**: `issues/done/20261207-121306_gitreview002_git-write-outcome-evidence.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-075616_gitreview002_git-write-outcome-evidence.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093707
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_mcp_git.py`
