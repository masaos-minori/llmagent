## Goal
Remove the leftovers of the consumer-less ACK path.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: drop `cfg` and the `get_config()` call in `ack_event()`, rename `_principal` in the helper, move imports to the top.

## Assumptions
N/A: none

## Design decisions
- Keep the helper; call through the module where a test patches the source.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/eventbus/ack_route.py`
### Procedure
Modify: drop `cfg` and the `get_config()` call in `ack_event()`, rename `_principal` in the helper, move imports to the top.
### Method
Edit in place; no behavior change.
### Details
Unused parameter and deferred imports.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
`authorize_event_pair()` stays before every delivery write.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/eventbus -q`, ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`ruff check --preview --select ARG001 scripts/eventbus/ack_route.py` is clean. `tests/eventbus` and `uv run lint-imports` pass without weakened assertions.

## Out of Scope
NACK rules and authorization.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-201758 | 20261225-201758 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-201758 | 20261225-201758 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-201758 | 20261225-201758 | Implemented and verified |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-170231_ackleft001_remove-ack-path-leftovers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-201528_ackleft001_remove-ack-path-leftovers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-201534
- **Related target files**: `scripts/eventbus/ack_route.py`
