## Goal
- Detect stale `Line Number` values of open Needs Confirmation entries with a non-gating warning.

## Priority
Medium

## Scope
- **In-Scope**: A new check in the NC inventory checker, its tests, its descriptions, and the two policy statements.
- **Out-of-Scope**: Fixing current values, other tools, the exit-status contract, and the flat source lookup of `check_stale_resolved_markers`.
- **Dependencies**: The line-citation Plan (gov003) supplies the corrected inventory this check is accepted against
  - **Depends on**: plans/20261223-072921_gov003_stale-line-citations.md | phase all | the acceptance run needs the re-anchored inventory

## Background
The checker reads no `Line Number`; a run on a stale inventory reports nothing.

## Problem
Citations drift without detection.

## Reason for Change
The inventory is the single tracking place for open items.

## Implementation Intent
Parse `Section` and `Line Number`, resolve the source file, and warn when the line is not a non-blank line of the cited section.

## Requirements
- `REQ-001`: An open entry whose line is missing, not an integer, out of range, or blank gets a WARNING; so does an unresolvable source file.
- `REQ-002`: An open entry whose line lies outside its cited section, or whose section cannot be found, gets a WARNING.
- `REQ-003`: Warnings do not change the exit status, and entries without an inline marker stay valid.
- `REQ-004`: The docstring, `tools/TOOL_DESCRIPTIONS.md`, governance_04 section 3, and governance_03 Part 2 describe the check and the `Line Number` rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_needs_confirmation_inventory.py` | Modify: add one test per new branch. | The new check needs coverage. | REQ-001, REQ-002, REQ-003 / AC-1 | `tests/tools/test_check_needs_confirmation_inventory.py` `TestExitCodeBehavior` (checked in Step 3) | itself | Verified |
| `tools/check_needs_confirmation_inventory.py` | Modify: add `section` and `line_number` to `NcEntry`, parse them, add `check_line_numbers`, call it from `main()`, update the docstring. | No code reads the line number. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2 | `tools/check_needs_confirmation_inventory.py` `NcEntry`, `_parse_inventory_entries`, `main` (checked in Step 3) | `tests/tools/test_check_needs_confirmation_inventory.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: describe the new check in the checker's row. | The description lists the checks. | REQ-004 / AC-3 | `tools/TOOL_DESCRIPTIONS.md` L279 (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify: add the check to section 3's check list. | The list must match the tool. | REQ-004 / AC-3 | `governance_04` `### 3. Needs Confirmation Inventory Check` (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: state the `Line Number` rule and that an inline marker is not required, next to the Part 2 field list. | The policy is unstated. | REQ-003, REQ-004 / AC-3 | `governance_03` L202 field list (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_docs_consistency_lib.py` | `Issue` and `report_and_exit` contract. | REQ-003 |
| `tools/_docs_markdown.py` | `discover_md_files`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): A stale-line fixture and a wrong-section fixture each produce one WARNING; a valid fixture produces none.
- `AC-2` (`REQ-003`): The checker exits 0, and on the inventory after the line-citation Plan it reports no line warning.
- `AC-3` (`REQ-004`): `check_tool_descriptions_sync.py` passes and the four descriptions name the check.

## Tests
- `REQ-001`: missing value, non-integer, out of range, blank line, unresolvable source (one test each).
- `REQ-002`: heading section match, nested ` > ` path, bold-label section, heading-like line inside a fenced block, unknown section, line outside section.
- `REQ-003`: non-open entry skipped; marker-less entry with a valid line passes; warnings-only run returns 0.

## Documentation Impact
governance_04 section 3 and governance_03 Part 2 (REQ-004).

## Assumptions
- RACI approval of the two governance-document edits is given when the implementation is requested.
- The owner instruction to proceed with recommendations covers the severity and marker decisions; the owner may override them before implementation.
- Overlap with the other governance_04 and governance_03 Plans is compatible: they edit different sections.
- Overlap with the skip-procedure-small-tasks Plan (wfflow001) on `tools/TOOL_DESCRIPTIONS.md` is compatible: each edits a different tool's row.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | None open | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_check_needs_confirmation_inventory.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/check_needs_confirmation_inventory.py` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 141 | High (100% single author) | not applicable (not rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | 58 | High (100% single author) | not applicable (rsynced) |

## Design
- Source resolution: a `Source File` containing `/` is repository-relative; otherwise search `docs/` recursively for that basename and require one match.
- Section resolution: drop a trailing parenthetical, split on ` > `, and match leading segments as nested headings; ignore headings inside fenced code blocks. If the first segment is no heading, match a line starting with `**{segment}**`; its span ends at the next heading. Unmatched trailing segments such as `item 14 (...)` are ignored.
- Prototype on the current inventory (planning): warnings for NC-013, NC-014, NC-015 (outside section) and NC-022 (blank line); none for NC-003; NC-021 needs the bold-label rule (`**Concurrency admission**`, L24).
- Drift inside the same section onto a non-blank line is not detected. Accepted: matching statement text would need a new inventory field.
- Consumers: `NcEntry` is constructed in this module and its tests; the new fields are keyword defaults, so existing constructions stay valid. No mocked method.
- Module size: 20,258 B now, gate 32,768 B; not affected. Tool inventory: no tool added. Pinned counts and generated blocks: not affected.
- Path B analyses: no new imports beyond the standard library; runs inside `governance-docs-consistency.yml` and the gate unchanged; cost is one read per open entry.

## Implementation steps
1. **Phase 1: Add tests**
   - [ ] Add the tests listed in Tests to `tests/tools/test_check_needs_confirmation_inventory.py` and confirm they fail (REQ-001, REQ-002, REQ-003).
2. **Phase 2: Implement the check**
   - [ ] Implement `check_line_numbers` in `tools/check_needs_confirmation_inventory.py` and run the tests (REQ-001, REQ-002, REQ-003).
3. **Phase 3: Describe the tool**
   - [ ] Update the row in `tools/TOOL_DESCRIPTIONS.md` (REQ-004).
4. **Phase 4: Describe the check**
   - [ ] Update section 3 in `docs/00_governance/governance_04_documentation-checks.md` (REQ-004).
5. **Phase 5: State the rule and verify**
   - [ ] Add the rule to `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, run the Validation plan commands, and confirm no line warning remains (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/tools/test_check_needs_confirmation_inventory.py` | Unit | `uv run pytest tests/tools/test_check_needs_confirmation_inventory.py -q` | All pass | 32 passed |
| `tools/check_needs_confirmation_inventory.py` | Integration | `uv run python tools/check_needs_confirmation_inventory.py` | Exit 0, no line warning after gov003 | No issues found, exit 0 |
| `tools/TOOL_DESCRIPTIONS.md` | Checker | `uv run python tools/check_tool_descriptions_sync.py` | Pass | Pass |
| `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Documentation checks | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_needs_confirmation_inventory.py` | No new finding compared with the baseline | quality, content policy, NC inventory: exit 0. Structure: exit 1 before any change (ADR-008 file exceeds its size limit), so expect no new finding |
| `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Gate run | `uv run python tools/run_validation_gates.py` | No new failure compared with the baseline | Not run on host: the shared working tree holds another session's uncommitted changes; hand off to the implementer. Known pre-existing: `check_issue_inventory_conformance.py` fails on AAL-023 |

## Risks
- **Risk**: A future `Section` value uses a form neither rule matches. → **Mitigation**: It surfaces as a non-gating warning naming the entry; adjust the value or the rule.
- **Risk**: The check runs before the values are re-anchored and reports four warnings. → **Mitigation**: Implement after the line-citation Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add tests | Completed | — | 20261223-095916 |  |
| 2 | Implement the check | Completed | — | 20261223-095916 |  |
| 3 | Describe the tool | Completed | — | 20261223-095916 |  |
| 4 | Describe the check | Completed | — | 20261223-095916 |  |
| 5 | State the rule and verify | Completed | — | 20261223-095916 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093515_02_tools_check_needs_confirmation_inventory.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093515_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-093515_04_docs_00_governance_governance_04_documentation-checks.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-093515_05_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003420_gov006_nc-line-number-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-072931
- **Evidence revision**: 8259fc6f7c82d304f13b70606dad3344a11d1390
- **Related target files**: `tests/tools/test_check_needs_confirmation_inventory.py`, `tools/check_needs_confirmation_inventory.py`, `tools/TOOL_DESCRIPTIONS.md`, `docs/00_governance/governance_04_documentation-checks.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tests/tools/test_check_needs_confirmation_inventory.py` | 1 | AC-1 | `tests/tools/test_check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `tests/tools/test_check_needs_confirmation_inventory.py` | 1 | AC-1 | `tests/tools/test_check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-003 | Constraints, Verification Results | `tests/tools/test_check_needs_confirmation_inventory.py` | 1 | AC-1 | `tests/tools/test_check_needs_confirmation_inventory.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tools/check_needs_confirmation_inventory.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `tools/check_needs_confirmation_inventory.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-003 | Constraints, Verification Results | `tools/check_needs_confirmation_inventory.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_needs_confirmation_inventory.py` | Derived from confirmed evidence |
| REQ-004 | Documentation Impact, Verification Results | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-3 | `check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact, Verification Results | `docs/00_governance/governance_04_documentation-checks.md` | 4 | AC-3 | `check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-003 | Constraints, Verification Results | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-3 | Unit tests, checker run | Derived from confirmed evidence |
| REQ-004 | Documentation Impact, Verification Results | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-3 | `check_tool_descriptions_sync.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093515 -->
