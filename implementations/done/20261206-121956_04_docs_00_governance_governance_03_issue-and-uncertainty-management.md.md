## Goal

Reword the SHARED-003 `Recommended Action` line so it cites the ADR-008 Verification section as the canonical evidence record instead of a workitem path (REQ-009), and keep the open scope of INV-21 stated there.

## Scope
**Release unit**: N/A: not part of a release unit

Phase 4 (row 4) of Plan `plans/20261206-111649_amem010_final-validation-gate.md`.

## Assumptions

- Active documents must not cite `issues/`/`plans/`/`implementations/` `done/` paths (`docs/00_governance/governance_04_documentation-checks.md:41`). Step 3a finding: the current citation in the SHARED-003 entry names `issues/20261127-085938_amem010_final-validation-gate.md` without `done/`, so no checker error exists today; the reason to change it is that the file has moved to `issues/done/` and the citation no longer resolves, while writing the archived `done/` path form is rejected by the rule. The ADR-008 Verification section is the conforming evidence record.
- The overlap on this file with Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` (its procedure `implementations/20261204-120758_29_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md`, Needs Confirmation entries at other lines) is compatible, not a conflict: that procedure adds entries, this document changes one `Recommended Action` line.
- The pre-existing `tools/check_issue_inventory_conformance.py` error at line 94 (MCP-003 `Related` value citing ADR-004) is reported, not fixed, by this Plan.

## Design decisions

- Keep the entry and its open-scope statement; only the citation form changes (workitem path to the ADR-008 Verification section). The entry is removed only when the enablement switch and the memory-model scope of INV-21 are verified.

## Alternatives considered

N/A: the conformance rule rejects workitem `done/` path citations in active documents, so a reworded citation is the only conforming form for a retained entry.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Replace the workitem path citation in the SHARED-003 `Recommended Action` line (line 151) with the ADR-008 Verification section as the evidence record.

### Method
State that the memory-model scope of INV-21 is recorded as open in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (`### Manual Review`, the canonical evidence record), and keep the removal condition stated. Do not claim the scope is verified.

### Details
The edit is one line, which limits overlap with the concurrent auditsql004 work on the same file.

## Compatibility considerations

The file is read by `tools/check_issue_inventory_conformance.py`, `tools/check_known_deviation_sync.py`, `tools/check_needs_confirmation_inventory.py`, and the docs structure and quality checkers; the change keeps the entry, so inventory IDs are unchanged.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_known_deviation_sync.py`: passes.
- `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_structure.py docs/00_governance/*.md docs/10_adr/*.md`: pass, and the line keeps no `done/` path citation.
- `uv run pytest tests/tools/test_check_issue_inventory_conformance.py`: passes; the checker still reports only the pre-existing MCP-003 error at line 94, which is reported, not fixed (AC-7).

## Completion criteria

The SHARED-003 entry cites no `done/` path, keeps the open scope of INV-21 stated, and the conformance check shows no new finding (AC-7).

## Out of Scope

Fixing the pre-existing MCP-003 conformance error; removing the SHARED-003 entry; any change to Needs Confirmation entries owned by Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261206-125724 | Single-line change Completed. SHARED-003 Recommended Action now cites the ADR-008 Verification section (### Manual Review) as the evidence record instead of the archived issue path; the open scope is stated, not claimed as verified. |
| 2 | Run the documentation checkers per Validation plan (`rules/tool-gates.md`) | Completed | — | 20261206-125724 | check_known_deviation_sync passes; check_docs_quality and check_docs_structure pass; check_issue_inventory_conformance reports only the pre-existing MCP-003 conformance error recorded in the Validation plan, reported not fixed (AC-7); tests/tools/test_check_issue_inventory_conformance.py passes. Coverage gate N/A: docs-only change. |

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
- **Requirement ID**: REQ-009 (canonical evidence citation instead of a workitem path in the SHARED-003 entry)
- **Source issue**: `issues/20261127-085938_amem010_final-validation-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-111649_amem010_final-validation-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-121956
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
