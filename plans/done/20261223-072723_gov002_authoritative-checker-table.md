## Goal
- Point governance_04's authoritative checker-table citation at the document that actually holds the table.

## Priority
Medium

## Scope
- **In-Scope**: One sentence in governance_04.
- **Out-of-Scope**: Changing `routing.md`, `rules/pipeline.md`, `rules/tool-gates.md`, or any checker.
- **Dependencies**: `N/A: none`

## Background
governance_04 states that `routing.md` holds the authoritative checker table. `routing.md` holds no such table.

## Problem
A reader cannot find the authoritative table from the stated pointer.

## Reason for Change
A stale authority pointer creates competing claims of authority.

## Implementation Intent
Name `rules/tool-gates.md` "When to run which tool", which `rules/pipeline.md` also points to.

## Requirements
- `REQ-001`: governance_04's Automated Checks introduction names `rules/tool-gates.md` "When to run which tool" as the authoritative table and keeps the pre-commit/CI wording.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Modify: replace `routing.md` with the table location in the sentence under `## Automated Checks`. | The named document holds no checker table. | REQ-001 / AC-1 | `governance_04` L26; `rules/pipeline.md` "Checkers by situation" delegates to `rules/tool-gates.md` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/tool-gates.md` | Holds the cited table. | REQ-001 |
| `rules/pipeline.md` | Shows the delegation. | REQ-001 |
| `routing.md` | Confirms it holds no checker table. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The cited file and section contain the checker table.

## Tests
- `REQ-001`: documentation checks in the Validation plan and a manual read of the cited section. No design branch is added.

## Documentation Impact
governance_04 is the change (REQ-001).

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Overlap with other governance_04 Plans is compatible: they edit different lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | None open | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Decision: cite `rules/tool-gates.md` directly. The Issue's first proposal, `rules/pipeline.md`, only delegates, so it would leave a two-hop pointer.
- Predictable fallout: not affected (no code, inventory, or instruction-file change).

## Implementation steps
1. **Phase 1: Repoint the sentence**
   - [ ] Replace the authority pointer in `docs/00_governance/governance_04_documentation-checks.md` and run the Validation plan commands (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Documentation checks | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_needs_confirmation_inventory.py` | No new finding compared with the baseline | quality, content policy, NC inventory: exit 0. Structure: exit 1 before any change (ADR-008 file exceeds its size limit), so expect no new finding |
| `docs/00_governance/governance_04_documentation-checks.md` | Gate run | `uv run python tools/run_validation_gates.py` | No new failure compared with the baseline | Not run on host: the shared working tree holds another session's uncommitted changes; hand off to the implementer. Known pre-existing: `check_issue_inventory_conformance.py` fails on AAL-023 |

## Risks
- **Risk**: The table heading in `rules/tool-gates.md` is renamed before implementation. → **Mitigation**: Read the heading at implementation time and cite it as found.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the sentence | Completed | — | 20261223-095848 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093506_01_docs_00_governance_governance_04_documentation-checks.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003416_gov002_authoritative-checker-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-072723
- **Evidence revision**: 8259fc6f7c82d304f13b70606dad3344a11d1390
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Verification Results | `docs/00_governance/governance_04_documentation-checks.md` | 1 | AC-1 | Documentation checks | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093506 -->
