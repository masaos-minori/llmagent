# Procedure 20261212-202104_03 — `tools/_docs_size_exceptions.py`

Plan: `plans/done/20261211-101441_adrdev001_adr008-known-deviation-drift.md` (table row 3)

## Goal

Raise the recorded ADR-008 size ceiling from 68132 to the rewritten file's measured size, with the
dated comment the governance_04 owner-approved per-file exceptions rule requires (REQ-005).

## Scope
**Release unit**: Unit 1 `adr008-known-deviations` (with table row 1; one commit)

Modifies only the `SIZE_EXCEPTIONS` entry for
`adr_02_05_008_db-seven-sqlite-store-separation.md` and the comment block above it. No other
record, no code, no test changes.

## Assumptions
- Each ceiling "equals the file's accepted size, so any further growth fails" (module docstring);
  the new ceiling is the `wc -c` value measured after procedure 01 lands (expected 68251; use the
  measured value).
- The owner approval is the same standing-instruction approval recorded in procedure
  20261212-202104_01 (memo2 recommended-option instruction), matching how the auditops003 and
  ci004 comments record owner approval.

## Design decisions
- Comment follows the existing precedent format: "Added/Corrected <date> by procedure
  <id> (plan <name>): <what takes the file to N bytes ...>. Approved by the repository owner on
  <date>, per the owner-approved per-file exceptions rule of governance_04."
- The value is a size record, not a policy widening: growth beyond the new size still fails
  `check_docs_structure.py`.

## Alternatives considered
- Wording compression to stay under 68132: measured infeasible (minimum +119 bytes; Plan Findings
  correction 20261212).
- Raising `MAX_SIZE` itself: rejected — a global widening instead of the sanctioned per-file
  exception.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure
1. Append to the comment block above `SIZE_EXCEPTIONS`:
   `# Raised 2026-12-12 by procedure 20261212-202104_01/03 (plan adrdev001): the rewrite of the
   # SHARED-005 and SHARED-006 Known Deviations bullets takes the file to <measured> bytes; the
   # minimum wording carrying the approved statements measures 119 bytes above the previous
   # 68132 ceiling, so compression cannot hold it. Approved by the repository owner on
   # 2026-12-12, per the owner-approved per-file exceptions rule of governance_04.`
2. Set the entry value to the measured size (expected 68251).

### Method
- Comment + single value change; commit in the same commit as procedure 01's bullet edits.

### Details
- The file is imported unchanged by `tools/check_docs_structure.py`,
  `tests/tools/test_check_docs_structure.py`, and `tests/tools/test_generate_reference_table.py`;
  value-only changes need no test edits.

## Compatibility considerations
- `check_tool_descriptions_sync.py` covers `tools/TOOL_DESCRIPTIONS.md` entries for runnable
  tools; this private module is not listed there, so no description update applies.
- `check_module_size.py --scripts-dir tools` baseline: the file's size change is comment-only
  (~350 bytes) and stays far below any module limit.

## Security considerations
- N/A: value record.

## Rollback considerations
- Revert the Unit 1 commit; do not revert this row alone (row 1 would exceed the old ceiling).

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `wc -c docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | equals the new recorded ceiling |
| 2 | `uv run python tools/check_docs_structure.py "docs/10_adr/*.md"` | no size finding |
| 3 | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | no new violations |
| 4 | `uv run pytest tests/tools/test_check_docs_structure.py -q` | all pass |

## Step notes
- 20261212: implemented in Unit 1 (measured size recorded in the commit message).
