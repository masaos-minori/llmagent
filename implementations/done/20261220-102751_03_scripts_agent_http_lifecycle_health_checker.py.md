## Goal

When the startup poll times out for a server whose catalog `required_capability` was resolved and whose last parsed body was non-legacy, extend the timeout reason to name that capability and its last observed state (or its absence), so the log states why readiness was refused (REQ-004: reason string only; proof, timeout, and retry untouched).

## Scope
**Release unit**: reason-and-tripwire

- In scope: the poll loop and the timeout reason construction in `scripts/agent/http_lifecycle_health_checker.py`.
- Out of scope: the proof rule (`HealthChecker.is_ready` and the contract), the poll interval and timeout values, the retry count, the terminate/cleanup branches, and the masked-and-truncated stderr shape.

## Assumptions

- The poll already resolves `required_capability` before the loop (it is the same value `scripts/agent/http_lifecycle.py:343` feeds the checker) and parses every successful poll response (lines 189-198), so no new parsing is needed.
- A legacy server (no capability block) is exactly `report.is_legacy` (`scripts/shared/mcp_health_contract.py:229-230`), so the plain-string branch is decided by the same property the proof uses.

## Design decisions

- Track the last parsed report in a local initialized to None before the loop and assigned after each successful `HealthChecker.parse_report` inside the try. Reusing the loop variable is rejected: it is unbound when every poll raised, which would turn a timeout message into a crash.
- Reason shape: keep `timeout_reason` (`scripts/agent/http_lifecycle_health_checker.py:228`) byte-identical as the base; when a required capability was resolved and the last report is non-legacy, append `; required capability <name> last reported state <state>` when `required_capability` is a key of the report's `capabilities` mapping, else `; required capability <name> absent from the last capability block`. For a legacy last report, an unresolved capability, or no successful parse, the base string alone. Anything else was rejected — a new contract field is out of the Issue's scope and the Plan's drop condition for the companion change is unmet.

## Alternatives considered

- Emit the whole last body to stderr: rejected — the stderr channel is masked and truncated, and the state vocabulary plus the constant name are the only values needed for diagnosis.
- Extend the reason only when the state is non-`ok`: rejected — the name-absent case is today's actual production failure (`shell: general: did not become healthy within 30s` with a prerequisite-only body); naming it is the reason this row exists.

## Implementation
### Target file
`scripts/agent/http_lifecycle_health_checker.py`
### Procedure
Initialize the last-report tracker before the poll loop; assign it after each parsed non-None report; at the timeout construction (line 228) build the reason through a small local helper or inline branch implementing the shape above; both `_raise_startup_failure` and `_raise_startup_failure_unconfirmed` call sites keep consuming the same single string.
### Method
Extend the existing loop and reason construction in place; no change to the terminate, cleanup, retry, or logging call sites.
### Details
- The capability's last state is `report.capabilities[required_capability].state` (`HealthReport.capabilities` is a `Mapping[str, CapabilityState]`); the appended values are vocabulary names and a catalog constant, so nothing unmasked enters the reason.
- Module size 13085 B against the 32768 B ceiling (headroom 19683 B): no baseline row moves.

### Companion test files
- `tests/agent/test_http_lifecycle_health_check.py`
  - Procedure: add cases asserting the reason names the capability with its last state for a non-legacy body, names it as absent when the block lacks the name (the production shell shape today), and stays byte-identical for a legacy last body, for a server with no resolved capability, and when every poll failed; existing proof/timeout/retry cases pass unchanged.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_lifecycle.py` — the startup suite (legacy-body modeling) must pass unmodified.

## Compatibility considerations

- Every existing assertion on the plain timeout string stays green: legacy fixtures and no-capability fixtures hit the base-only branch. The only string that changes is one that today always indicates the very defect this Plan fixes.
- The failure raised carries the same exception type and the same masked stderr tail; downstream handlers of `_raise_startup_failure` are untouched.

## Security considerations

- The appended text is a constant capability name plus a closed-vocabulary state name; no body content, credential, or host detail is added to logs or stderr.

## Rollback considerations

- Revert the commit: the reason returns to the base string for every case. No data or config migration involved.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Unit (reason) | `uv run pytest tests/agent/test_http_lifecycle_health_check.py` | Suffix cases pass; base-string cases byte-identical |
| Poll regression | `uv run pytest tests/agent/test_startup_mcp_lifecycle.py` | Green unmodified (legacy path untouched) |
| Gates | `uv run python tools/run_validation_gates.py` | No gate failure |

## Completion criteria

- A timeout for a non-legacy body whose capability block lacks the required name produces a reason containing the capability name and an "absent" clause (AC-4's reason half); a timeout for a legacy body produces the pre-change string byte-for-byte; both agent suites pass.

## Out of Scope

- The producer and shell rows (1, 2), the two agreement tests (rows 6, 7), the documentation rows, and every startup semantics value the Issue lists as constraints.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | Files: `scripts/agent/http_lifecycle_health_checker.py` (`last_report` tracker, `_startup_timeout_reason` helper); reason shape per Decision D4 byte-checked in the tests |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-20 | 2026-12-20 | `TestTimeoutReasonNamesTheRequiredCapability` (5 cases) added; `tests/agent/test_startup_mcp_lifecycle.py` green unmodified (58 passed together) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | Release unit `reason-and-tripwire`: unit full suite Pass (rc=0) and diff-cover Pass after row 10. ruff/mypy clean; fast gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 2026-12-20 | No docs row belongs to this document |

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
- **Requirement ID**: REQ-004 (name the refused capability in the startup timeout reason)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`, `tests/agent/test_http_lifecycle_health_check.py`
