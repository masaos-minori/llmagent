## Goal
- `rules/env.md` shows every root package and every SQLite database with its DDL owner.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `.importlinter` declares seven root packages including `audit_store`.
- The architecture and SQLite sections of `rules/env.md` list neither `audit_store` nor `audit.sqlite`, `mcp_dedup.sqlite`, or `mdq.sqlite`.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: `.importlinter` has seven root packages; `rules/env.md` lists six and four databases.

## Problem
The canonical layer diagram is wrong, and other documents copy it.

## Reason for Change
Readers and agents plan changes from this file.

## Implementation Intent
Update the architecture and SQLite sections.

## Requirements
- `REQ-001`: The layer list matches `.importlinter` root packages.
- `REQ-002`: The database list names all seven stores and their DDL owners.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/env.md` | Modify: add the layer and three databases. | Both lists are incomplete. | REQ-001, REQ-002; AC-1, AC-2 | `root_packages` in `.importlinter` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Compare with `.importlinter`.
- `AC-2` (`REQ-002`): Compare with the DDL modules; document checks pass.

## Tests
- Document checks.

## Documentation Impact
rules/env.md.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/env.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Seven layers: add `audit_store → shared` to the diagram and table. Database list: add `audit.sqlite` (`scripts/audit_store/ddl.py`), `mcp_dedup.sqlite` (`scripts/shared/mcp_dedup_schema.py`), and `mdq.sqlite` (`scripts/shared/mdq_schema.py`).

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `rules/env.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The file exceeds a size limit → **Mitigation**: Keep the additions to one row each.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130430 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121749_01_rules_env.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115036_envdoc001_correct-layer-database-overview.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120329
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `rules/env.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/env.md` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/env.md` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121749 -->
