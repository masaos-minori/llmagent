## Goal

Extend the capacity-policy integration test with the wired entry-point case for the owning processes (`REQ-012`, an entry-point case alongside the synthetic collector cases).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: a new entry-point case class/cases in `tests/integration/test_capacity_policy_invariant.py`.
- Out of scope: the existing per-owning-path cases (keep them); the wiring rows (9 to 23).

## Assumptions
- The interim pairs are the approved shipped-shaped thresholds for the entry-point case (Plan `Assumptions`).

## Design decisions

- The case drives one owning entry point end to end against a temp store with shipped-shaped thresholds (the monitor + gate chain is the ADR-010 invariant's production shape): today the file builds synthetic `CapacityCollector` objects (line 117, 280) but no process entry point, so the invariant is proven at the vocabulary layer only.

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`tests/integration/test_capacity_policy_invariant.py`

### Procedure
1. Add a case that runs the Agent monitor chain (row 9 module + one gate) against a temp `session` store: startup refresh records a level, a critical pair refuses the write, an ok pair admits it.
2. Keep the existing `TestInvariantPerOwningPath` cases (the ADR index cites them) and add the entry-point case beside them so both halves of `AC-2` are visible in one file.

### Method
Use the file's existing temp-store and threshold helpers; import the Agent monitor module for the entry-point half (`tests/` may import `scripts/agent` modules like the existing integration cases do).

### Details
N/A: no fixture renames; the file's current structure (line 117 synthetic collector construction, line 280 case layering) stays intact.

## Compatibility considerations

This case only passes after Phase 3 lands (row 9's module exists); the Phase 6 gate runs it after Phases 1 to 5.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/integration/test_capacity_policy_invariant.py -q` — all cases pass, including the new entry-point case (AC-2).

## Completion criteria

- The integration file proves the invariant for the wired owning-process entry point with real thresholds (`AC-2` completion at the integration layer).

## Out of Scope

- Live-service `/health` verification (Plan Phase 8); the unit wiring files (rows 18, 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the entry-point case (`REQ-012`) | Completed | 2026-12-19 | 2026-12-19 | `TestAgentMonitorEntryPoint` added: `CapacityMonitor` measures both owned temp stores at startup and `SessionPersister.persist_session_memories` consults the recorded level; refusal case uses this file's explicit crossing pair (`_thresholds()`), admission case the shipped interim 200/500 pair (Assumptions); the context follows the shape pinned in `tests/agent/test_capacity_monitor.py`; module docstring's path list updated for the Agent tracker's activation |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff check/format clean; targeted run 9 passed; mypy's `files` scope covers `scripts/`, `tests/eventbus`, `tools` only, so `tests/integration` is outside the type gate (CI command unchanged) |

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
- **Requirement ID**: `REQ-012` (entry-point case in the capacity invariant test)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `tests/integration/test_capacity_policy_invariant.py`
