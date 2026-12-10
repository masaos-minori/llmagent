## Goal
- Pin the health-state vocabulary contract in `tests/shared/test_mcp_health.py`: an unregistered key reports `HEALTHY` through the default and is never blocked by health, and the enum is exactly the four ADR-guarded names after `UNKNOWN` is removed.

## Scope
**Release unit**: admission contract and its pins

- The unregistered-key default pin and the four-member vocabulary pin (`REQ-004`, `REQ-005`, `REQ-009`; `AC-04`, `AC-05`).

## Assumptions
- The existing file imports `McpServerHealthRegistry` and `McpServerHealthState` already (`:16-17`), so the new classes need no new imports.
- The removal of `UNKNOWN` is owned by the `scripts/shared/mcp_health.py` row; this document only pins the resulting vocabulary so the removal is not assumed.

## Design decisions
- Two small classes, one per statement: the default behavior of an unregistered key, and the closed membership of the enum. Membership is asserted as the set of member names, so a future fifth member fails the pin the way an ADR guard would.
- The default pin uses a registry that has other registered keys (one degraded, one unavailable) so "unregistered" is proven against a registry that is not empty — stronger than asserting a fresh registry reads healthy, which the existing threshold test already covers incidentally (`:24-33`).

## Alternatives considered
- Assert the four names by counting members (`len`): rejected because counting pins the number but not which names, and INV-11 guards the names themselves.
- Extend `TestFailureThresholdAndReset` with the default assertions: rejected because that class pins failure accumulation; the default and the vocabulary are separate statements each of which should fail with its own test name.
- Pin `UNKNOWN` absence with a `hasattr`-style attribute check: rejected because iterating the enum members pins the whole closed vocabulary in one readable assertion.

## Implementation
### Target file
`tests/shared/test_mcp_health.py`

### Procedure
- Add `TestUnregisteredKeyDefault` (new): build a registry, drive two keys into `DEGRADED` and `UNAVAILABLE` with `record_failure`; for a key that was never registered assert `get_state` returns `McpServerHealthState.HEALTHY`, `is_unavailable` returns `False`, `cooldown_remaining` returns 0.0, `retry_after_seconds` returns `None`, and `trial_in_flight` returns `False`.
- Add `TestHealthStateVocabulary` (new): assert the set of member names of `McpServerHealthState` is exactly `HEALTHY`, `DEGRADED`, `UNAVAILABLE` and `HALF_OPEN` (so the removed member is absent), and that each member's string value is unchanged (`healthy`, `degraded`, `unavailable`, `half_open`).
- Do not modify any existing class or pin in the file.

### Method
- Additive test classes only; the file already imports both names from the target module.

### Details
- The vocabulary assertion names the four guarded members so a failure message shows which name drifted; the value pin prevents a rename from passing a names-only assertion with changed wire strings.
- The default pin asserts the full read-only surface for an unregistered key, matching the contractual default stated in the `scripts/shared/mcp_health.py` row.

## Compatibility considerations
- The existing pins — `TestFailureThresholdAndReset` (`:21`), `TestHalfOpenCooldownAndTrialDispatch` (`:51`), `TestHalfOpenTrialOutcomes` (`:89`), `TestHalfOpenSingleTrialFlag` (`:131`), `TestRetryAfterDerivation` (`:196`) — must keep passing unchanged (`REQ-009`).
- `tests/shared/test_mcp_health_contract.py` validates the separate readiness vocabulary and is untouched.

## Security considerations
- No security-relevant surface; the pins are read-only assertions against registry state.

## Rollback considerations
- Deleting the two new classes restores the file exactly; the vocabulary class pairs with the enum removal in the `scripts/shared/mcp_health.py` row and rolls back with it.

## Validation plan
- `uv run pytest tests/shared/test_mcp_health.py` — passes; existing pins unchanged.
- `uv run pytest tests/shared/test_mcp_health_contract.py` — passes unchanged.
- `uv run ruff format && uv run ruff check && uv run mypy` — clean.

## Completion criteria
- AC-04: the unregistered key reports `HEALTHY` through the default with a passing pin, and the four guarded names are pinned as the whole vocabulary.
- AC-05: the default pin shows an unregistered key is never blocked by health.

## Out of Scope
- The enum removal itself (owned by the `scripts/shared/mcp_health.py` row).
- The `DEGRADED` dispatch pin through the invoker (owned by `tests/shared/test_tool_transport_invoker.py`).
- Any change to health-registry behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-034035 | 20261211-034035 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-034035 | 20261211-034035 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-034035 | 20261211-034035 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-034035 | 20261211-034035 |  |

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
- **Requirement ID**: `REQ-004`, `REQ-005`, `REQ-009`
- **Source issue**: `issues/done/20261204-102137_shared003_concurrency-health-error-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-154151_shared003_concurrency-health-error-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-005512
- **Related target files**: `tests/shared/test_mcp_health.py`
