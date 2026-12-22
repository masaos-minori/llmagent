## Goal
- Make the check numbering of governance_04 consistent with its Automated/Manual split and repair every citation of the renumbered sections.

## Priority
Medium

## Scope
- **In-Scope**: Move the Test Taxonomy Check under Automated Checks, renumber Manual Checks, and update three section citations.
- **Out-of-Scope**: Renaming check titles, changing checker behavior, reordering the existing Automated Checks items.
- **Dependencies**: `N/A: none`

## Background
governance_04 declares Automated Checks as items 1-16 and Manual Checks as items 17-22. Item 23 sits under Manual Checks and names `check_test_taxonomy.py`.

## Problem
The stated item range is false, and citations in governance_01, governance_05, and a tool comment point at the wrong section numbers.

## Reason for Change
Governance documents are contract documents; agents resolve these citations mechanically.

## Implementation Intent
`check_test_taxonomy.py` runs automatically in CI, so item 23 is an automated check. Move it and renumber.

## Requirements
- `REQ-001`: Item 23 becomes item 17 at the end of Automated Checks; Manual Checks become items 18-23; the numbering sentence states 1-17 and 18-23.
- `REQ-002`: governance_01 cites section 20 for ADR Section Header Compliance.
- `REQ-003`: governance_05 cites section 21 for Area Dependency Graph Validation.
- `REQ-004`: The comment in `tools/check_adr_structure.py` cites section 20.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Modify: move the Test Taxonomy Check section and renumber headings and the numbering sentence. | Item 23 contradicts the Manual Checks range. | REQ-001 / AC-1 | `governance_04` L283-L285 and `### 23. Test Taxonomy Check` (L353); `.github/workflows/ci.yml` L56-L57 (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_01_documentation-policy.md` | Modify: replace `§18` with `§20` in the ADR Section Header Standardization paragraph. | The cited number is stale. | REQ-002 / AC-2 | `governance_01` L405 `§18 "ADR Section Header Compliance"` (checked in Step 2) | N/A: documentation | Verified |
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Modify: replace "19." with "21." in the cycle-check sentence. | The cited number is stale. | REQ-003 / AC-2 | `governance_05` L115 "19. Area Dependency Graph Validation" (checked in Step 2) | N/A: documentation | Verified |
| `tools/check_adr_structure.py` | Modify: replace `§18` with `§20` in the comment above `_REQUIRED_HEADINGS`. | The cited number is stale. | REQ-004 / AC-2 | `tools/check_adr_structure.py` L167 (checked in Step 3) | N/A: comment-only change | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.github/workflows/ci.yml` | Confirms the taxonomy check runs automatically. | REQ-001 |
| `rules/tool-gates.md` | Confirms the taxonomy gate row. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Automated Checks end with item 17, Manual Checks are 18-23, and the numbering sentence matches.
- `AC-2` (`REQ-002`, `REQ-003`, `REQ-004`): Each of the three citations names the heading that carries the cited number.

## Tests
- `REQ-001` to `REQ-003`: documentation checks in the Validation plan, plus a manual comparison of each cited number with its heading.
- `REQ-004`: `uv run python tools/check_adr_structure.py` still exits 0.
- No design branch is added, so no new test.

## Documentation Impact
The three governance documents are the change (REQ-001 to REQ-003).

## Assumptions
- The repository owner's approval of this governance-class change (RACI) is given when the implementation is requested.
- Overlap with the checker-table, trigger-count, matrix, and line-citation Plans is compatible: each edits different lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | None open | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_01_documentation-policy.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/check_adr_structure.py` | Modify | Low | 4 | High (100% single author) | not applicable (not rsynced) |

## Design
- Decision: move rather than reword, because the check runs automatically (CI `lint` job). It is not a pre-commit hook; the section text already states no enforcement claim that needs editing.
- Alternative: keep number 23 under Automated Checks. Rejected: the numbering would not be monotonic.
- Consumers of the numbers were searched with `rg` over `docs/`, `rules/`, `skills/`, `tools/`, `tests/`: the targets above are all stale hits. `tools/check_adr_reference.py` cites section 12 and governance_01 cites section 10; both are not affected.
- Module size: not affected (comment keeps its length). Pinned counts, tool inventory, generated blocks: not affected (the generated mirror in governance_01 is built from constants, not from the comment).
- Path B analyses: no import or runtime dependency changes; no operational dependency beyond CI, which is unchanged.

## Implementation steps
1. **Phase 1: Restructure governance_04**
   - [ ] Move the `check_test_taxonomy.py` section above `## Manual Checks` as item 17 and renumber items 17-22 to 18-23 in `docs/00_governance/governance_04_documentation-checks.md` (REQ-001).
2. **Phase 2: Repoint governance_01**
   - [ ] Replace the section number in `docs/00_governance/governance_01_documentation-policy.md` (REQ-002).
3. **Phase 3: Repoint governance_05**
   - [ ] Replace the section number in `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` (REQ-003).
4. **Phase 4: Repoint the tool comment and verify**
   - [ ] Replace the section number in `tools/check_adr_structure.py` and run the Validation plan commands (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Documentation checks | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_needs_confirmation_inventory.py` | No new finding compared with the baseline | quality, content policy, NC inventory: exit 0. Structure: exit 1 before any change (ADR-008 file exceeds its size limit), so expect no new finding |
| `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Gate run | `uv run python tools/run_validation_gates.py` | No new failure compared with the baseline | Not run on host: the shared working tree holds another session's uncommitted changes; hand off to the implementer. Known pre-existing: `check_issue_inventory_conformance.py` fails on AAL-023 |
| `tools/check_adr_structure.py` | Checker run | `uv run python tools/check_adr_structure.py` | Exit 0 | exit 0 |

## Risks
- **Risk**: A later edit between planning and implementation shifts the section numbers. → **Mitigation**: Re-read the headings before editing and cite the number found then.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Restructure governance_04 | Pending | — | — | |
| 2 | Repoint governance_01 | Pending | — | — | |
| 3 | Repoint governance_05 | Pending | — | — | |
| 4 | Repoint the tool comment and verify | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003415_gov001_manual-check-numbering.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-072857
- **Evidence revision**: 8259fc6f7c82d304f13b70606dad3344a11d1390
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`, `tools/check_adr_structure.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary, Required Changes | `docs/00_governance/governance_04_documentation-checks.md` | 1 | AC-1 | Documentation checks | Explicit in issue |
| REQ-002 | Required Changes | `docs/00_governance/governance_01_documentation-policy.md` | 2 | AC-2 | Documentation checks | Explicit in issue |
| REQ-003 | Required Changes | `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | 3 | AC-2 | Documentation checks | Explicit in issue |
| REQ-004 | Verification Results | `tools/check_adr_structure.py` | 4 | AC-2 | `check_adr_structure.py` run | Confirmed by repository evidence |
