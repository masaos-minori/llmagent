## Goal
- Remove `MemoryServices.store` and `ExtractionPolicy.max_entries`, which add wiring and a second knob without effect.

## Priority
Low

## Scope
- **In-Scope**: The two elements, their references, and the `Callee` line of the reference doc.
- **Out-of-Scope**: `MemoryStore`, other `MemoryServices` members, the configuration key.
- **Dependencies**: N/A: none

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/memory/`.

## Problem
- `scripts/agent/memory/services.py` `MemoryServices.__init__` takes and stores `store`; `rg '\.store\b' scripts/agent` shows no read of this member (the other matches are `MaintenanceJob.store`). `MemoryIngestionService` receives the `MemoryStore` directly from `_build_memory_services` in `scripts/agent/factory.py`.
- `scripts/agent/memory/extract.py` `extract_memories` caps one call at `min(policy.max_events_per_session, policy.max_entries)`. Both bound the same list. `_build_memory_services` sets both from `memory_max_events_per_session`, and both defaults are 20 (`MAX_ENTRIES` in `scripts/agent/memory/extract.py`, `MEMORY_MAX_EVENTS_PER_SESSION` in `scripts/shared/memory_defaults.py`).

## Reason for Change
Unused wiring and a second knob for one limit make the memory configuration look richer than it is.

## Implementation Intent
Keep `max_events_per_session` as the single cap; the store stays owned by `MemoryIngestionService`.

## Requirements
- `REQ-001`: `MemoryServices` takes and stores no `store`.
- `REQ-002`: `extract_memories` caps by `policy.max_events_per_session` only; `max_entries` and `MAX_ENTRIES` are removed and the effective production cap is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/services.py` | Modify `MemoryServices.__init__`: remove `store` and its import. | Never read. | `REQ-001` | `self.store = store`; no `.store` read of the facade (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify `ExtractionPolicy`, the slice, and the module docstring. | Duplicate cap. | `REQ-002` | `min(_policy.max_events_per_session, _policy.max_entries)` (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/factory.py` | Modify `_build_memory_services`: drop `max_entries=` and the facade `store=`. | Follows both signature changes. | `REQ-001`, `REQ-002` | both values come from `memory_max_events_per_session` (checked in Step 2) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Remove `store=` from the two facade constructions. | Signature change. | `REQ-001` | `TestMemoryServicesFacade` and `TestMemoryCounters` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_extract.py` | Replace `test_per_call_cap_is_separate_from_the_session_limit` with a single-cap check and drop the `MAX_ENTRIES` import. | It asserts the removed knob. | `REQ-002` | `ExtractionPolicy(... max_entries=2)` (checked in Step 2) | itself | Verified |
| `tests/agent/test_agent_factory.py` | Remove the `max_entries` assertion. | Attribute removed. | `REQ-002` | `ingestion._extraction_policy.max_entries == 25` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify the `MemoryServices` `Callee` line. | The facade no longer holds the store. | `REQ-001` | `**Callee:** `MemoryStore`, ...` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | Owns the `MemoryStore` reference | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `MemoryServices` has no `store` attribute and factory tests pass.
- `AC-2` (`REQ-002`): `rg -n 'max_entries|MAX_ENTRIES' scripts/agent tests/agent` returns nothing and memory tests pass.

## Tests
Constructor updates (`REQ-001`); one test that the configured cap limits the result, covered by the existing session-limit test plus the factory assertion (`REQ-002`).

## Documentation Impact
`docs/23_agent/agent_12_reference-api.md` `Callee` line (`REQ-001`).

## Assumptions
- No caller outside the repository builds `ExtractionPolicy` with `max_entries`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/services.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B: more than 3 files. Keep `max_events_per_session` as the single cap; the store stays owned by `MemoryIngestionService`. No module boundary, schema, or configuration changes.

## Implementation steps
1. **Phase 1: Remove the unused store member and the duplicate cap**
   - [ ] Remove the facade `store` and `max_entries`, and update the factory (`REQ-001`, `REQ-002`; `scripts/agent/memory/services.py`, `scripts/agent/memory/extract.py`, `scripts/agent/factory.py`)
   - [ ] Update the tests and the reference line (`REQ-001`, `REQ-002`; `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/test_agent_factory.py`, `docs/23_agent/agent_12_reference-api.md`)
   - [ ] Run `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py` (`REQ-002`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/memory/` | Unit | `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py` | All pass | Pass; `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: The effective cap changes. → **Mitigation**: Both knobs were set from one configuration value and both defaults are 20.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the unused store member and the duplicate cap | Completed | — | 20261225-180557 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-175920_01_scripts_agent_memory_services.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175920_02_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175920_03_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175920_04_tests_agent_memory_test_memory_layer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175920_05_tests_agent_memory_test_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175920_06_tests_agent_test_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175920_07_docs_23_agent_agent_12_reference-api.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164714_memunused001_remove-the-unused-memoryservices.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-175718
- **Evidence revision**: aba1018d777e735984d4246f5cefd4701e4001a9
- **Related target files**: `scripts/agent/memory/services.py`, `scripts/agent/memory/extract.py`, `scripts/agent/factory.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/test_agent_factory.py`, `docs/23_agent/agent_12_reference-api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 | `scripts/agent/memory/services.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Required Changes 2-4 | `scripts/agent/memory/extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-001 | Required Changes 1 | `scripts/agent/factory.py` | 1 | AC-1 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-002 | Required Changes 2-4 | `scripts/agent/factory.py` | 1 | AC-2 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Required Changes 1 | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Required Changes 2-4 | `tests/agent/memory/test_memory_extract.py` | 1 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-002 | Required Changes 2-4 | `tests/agent/test_agent_factory.py` | 1 | AC-2 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Required Changes 1 | `docs/23_agent/agent_12_reference-api.md` | 1 | AC-1 | `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-175920 -->
