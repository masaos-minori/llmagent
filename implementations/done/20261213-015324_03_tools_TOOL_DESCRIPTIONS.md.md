## Goal
- Extend the `check_known_deviation_sync.py` catalog row so it names the printed canonical and reference counts, the
  empty-reference-scan guard, and the excluded `### Approval Record` region (REQ-008, REQ-009; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `check_known_deviation_sync.py` row of `tools/TOOL_DESCRIPTIONS.md` — the catalog table row and the
  generated-inputs row.
- Out of scope: every other catalog row, the tool implementation (row 2), and the governance rule text (row 4).

## Assumptions
- The catalog already documents the whole-corpus ERROR scan, which the corrected code now performs, so that wording
  stays and the added facts are the counts, the guard, and the excluded region.
- `check_tool_descriptions_sync.py` compares the catalog against the live directory, so the row text must match the
  implemented behavior at the time the check runs; extend the row in the same change as the implementation.
- Cross-plan overlap on this file with the ovlap001, testref001, and testhost001 Plans is compatible: those Plans
  extend other rows of the same catalog; re-read the file before editing and keep the edit to this tool's rows.

## Design decisions
- Add the guard as a labeled detect item in the same sentence group the row already uses for its ERROR classes, so the
  row keeps one structure and the sync check's text comparison stays stable.

## Alternatives considered
- Adding a separate catalog row for the guard: rejected, the catalog has one row per tool and the guard is a finding of
  the same run.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
- Extend the `check_known_deviation_sync.py` catalog row with: the canonical and reference document counts printed in
  text mode, the ERROR finding when the reference scan covers no document, and the excluded `### Approval Record`
  region for the dangling-reference scan.
- State the canonical scope as the ledger documents found by `_CANONICAL_SUFFIX` plus the explicit `governance_03`
  add, matching the corrected discovery.
- Keep the `--format json` statement as a list of findings, since the counts are not part of the payload.
- Change nothing in the other rows.

### Method
- One clause per added fact, in the row's existing style, and no change history in the row.

### Details
- The catalog row is the one the sync check compares; run the check after the implementation lands so the text and the
  behavior agree.

## Compatibility considerations
- `uv run python tools/check_tool_descriptions_sync.py` is the gate for this row; `rules/tool-gates.md` requires the
  row and the tool to change in the same change.
- The generated blocks of the catalog are untouched.

## Security considerations
- N/A: catalog text.

## Rollback considerations
- Revert the commit; the row then documents behavior the tool does not perform, which the sync check reports.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The row names the counts, the guard, and the excluded region, and the sync check passes.

## Out of Scope
- The tool implementation and the governance rule text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the catalog and extend this tool's rows | Completed | 2026-12-13 | 2026-12-13 | Rows 126 and 277 extended (counts, guard, `### Approval Record` exclusion, canonical discovery) |
| 2 | Run `check_tool_descriptions_sync.py` and the validation gates | Completed | 2026-12-13 | 2026-12-13 | Sync check exit 0; `run_validation_gates.py` exit 0 (all gates Pass) after row 4 landed |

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
- **Requirement ID**: `REQ-008` (the catalog names the counts and the guard), `REQ-009` (`### Approval Record` exclusion)
- **Source issue**: issues/20261211-104221_kdsync001_known-deviation-sync-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-190041_kdsync001_known-deviation-sync-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-015324
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
