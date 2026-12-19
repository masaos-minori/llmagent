## Goal

Pass the context tracker to the `SessionPersister` the transition service constructs (`REQ-007`, the service path of the session gate).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `SessionPersister` construction in `scripts/agent/services/session_transition.py`.
- Out of scope: the persister itself (unchanged); the REPL construction (row 11).

## Assumptions
- Same optional-keyword shape as row 11; the persister gate code is untouched.

## Design decisions

- Same construction-time wiring as row 11: one shared tracker from the context monitor, no per-instance sampling here (freshness is refreshed by the monitor, not by the service).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/services/session_transition.py`

### Procedure
1. At `scripts/agent/services/session_transition.py:93` (`SessionPersister(ctx, store, sink)`), pass `capacity=ctx.<capacity attribute>.tracker`.

### Method
Add the keyword to the existing positional call; nothing else in the factory changes.

### Details
N/A: single-line wiring into an existing optional keyword (see `scripts/agent/session_persister.py:155`).

## Compatibility considerations

`tests/agent/services/test_session_transition.py` constructs the service; a context without the capacity attribute (older test fixtures) must keep working — the wiring must read the attribute defensively only if the Plan's row-10 attribute is optional; prefer letting the fixture provide a monitor (row 18 adds wiring coverage), matching the Plan `Assumptions` that existing tests construct gates with the optional default.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Phase gate: `uv run pytest tests/agent/services/test_session_transition.py -q` passes.

## Completion criteria

- A session transition persists through the tracker-backed gate exactly like the REPL path (`AC-2` coverage of the session store's second construction site).

## Out of Scope

- Freshness-call placement: the persist entry in row 11 owns it; the service reuses the persister that already carries the tracker.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass the tracker into the constructed persister (`REQ-007`) | Completed | 2026-12-19 | 2026-12-19 | `capacity=ctx.capacity_monitor.tracker` added to `for_context`'s `SessionPersister` call |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-19 | 2026-12-19 | Fixture compatibility per Compatibility row: the `SimpleNamespace` ctx fixture now supplies a real inert `CapacityMonitor` (preferred option in the row); new coverage stays with row 18 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; `tests/agent/services/test_session_transition.py` 23 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-007` (tracker reaches the session gate on the service path)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/services/session_transition.py`
