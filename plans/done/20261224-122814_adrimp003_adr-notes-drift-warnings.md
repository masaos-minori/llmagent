## Goal
- Clear the eight Implementation Notes drift warnings of ADR-002, ADR-003, and ADR-008 by adding each reported path to the ADR's Implementation References.

## Priority
Low

## Scope
- **In-Scope**: One edit to the Implementation References section of each of three ADR files.
- **Out-of-Scope**: Decision Details, Invariants, Approval Records, and the Implementation Notes text.
- **Dependencies**: N/A: none.


## Background
- ADR-002 Notes (line 264): `scripts/shared/tool_catalog.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_startup_mcp_starter.py`.
- ADR-003 Notes (line 433): `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/shared/tool_catalog.py`.
- ADR-008 Notes (line 369): `scripts/eventbus/db_conn.py`.
- Source: `uv run python tools/check_adr_structure.py 2>&1 | rg WARNING` (eight lines).
- Adversarial verification (2026-12-24, issue-to-plan): all seven distinct paths named by the eight warnings exist in the repository (`ls`), so none is stale; the choice is only where each belongs.

## Problem
The same fact is in two sections or only in a section the drift check does not track.

## Reason for Change
Warnings train readers to ignore the checker output. No behavioral impact; do when touching these ADRs.

## Implementation Intent
Every reported path exists and is a real subject of its Notes sentence (the catalog reader, the discovery fetch module, the EventBus connection opener), so the lower-risk fix is to list it in References and keep the Notes text unchanged. Remove nothing.

## Requirements
- `REQ-001`: Each of the eight reported paths appears in the Implementation References section of its ADR and `uv run python tools/check_adr_structure.py` reports none of the eight warnings.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Modify the Implementation References by adding `scripts/shared/tool_catalog.py` and extending the Tests line with the four reported test files. | Five paths are named only in Notes. | `REQ-001`, `AC-1` | Warnings at line 264; the paths exist (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify the Implementation References by adding `scripts/agent/services/mcp_tool_discovery_fetch.py` and `scripts/shared/tool_catalog.py`. | Two paths are named only in Notes. | `REQ-001`, `AC-1` | Warnings at line 433 (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify the Implementation References by adding `scripts/eventbus/db_conn.py`. | One path is named only in Notes. | `REQ-001`, `AC-1` | Warning at line 369 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_adr_structure.py` | Source of the warnings and the pass criterion. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run python tools/check_adr_structure.py` prints none of the eight warnings; `check_adr_reference.py` and `uv run python tools/run_validation_gates.py` pass; the diff touches only the three References sections.

## Tests
- `REQ-001`: documentation only; run `uv run python tools/check_adr_structure.py` before and after and compare the warning list.

## Documentation Impact
- Three ADR References sections (`REQ-001`).

## Assumptions
- Compatible overlap with other Plans that edit these ADR files in other sections (ADR-008 Verification and Approval; ADR-017 is not touched).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers removing the paths from Notes instead. | No owner statement. | Reviewer choice at diff review. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: add to References. Rejected: removing the paths from Notes (loses the sentences' pointers; larger edit).
- Path A: three documentation files (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: References**
   - [ ] Update the References of ADR-002 (`REQ-001`; `docs/10_adr/adr_02_01_002_platform-config-isolation.md`).
   - [ ] Update the References of ADR-003 (`REQ-001`; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`).
   - [ ] Update the References of ADR-008 (`REQ-001`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the three ADRs | Documentation checks | `uv run python tools/check_adr_structure.py` | none of the eight warnings | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: a References edit changes an Approval line → **Mitigation**: edit only the References bullets; review the diff.
- **Risk**: a path is mistyped → **Mitigation**: the checker and `ls` confirm each.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the eight paths to the three References sections | Completed | — | 20261224-125654 |  |
| 2 | Verify the warnings are gone | Completed | — | 20261224-125654 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-125532_01_docs_10_adr_adr_02_01_002_platform-config-isolation.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-125532_02_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-125532_03_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-122335_adrimp003_adr-notes-drift-warnings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-122814
- **Evidence revision**: af41dd46631491d4377fb29676a384aab2b6549c
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Acceptance Criteria | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Acceptance Criteria | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Acceptance Criteria | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 1, 2 | AC-1 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-125532 -->
