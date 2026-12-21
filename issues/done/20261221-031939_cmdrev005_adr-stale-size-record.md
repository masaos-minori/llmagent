# Refresh the stale token_display size in the ADR-019 approved-candidates table

## Priority
Low

## Summary
ADR-019's approved-candidates table lists `agent/commands/token_display.py` at 1685 B; the module is now 1575 B after the landed cmdrev004 change removed a local annotation, an MRO comment, and a type-only import. The fan-in figure (1) is still correct.

## Background
`wc -c scripts/agent/commands/token_display.py` reports 1575 B. The ADR table row reads "`agent/commands/token_display.py` (1685 B) | 1 | `agent/commands/cmd_context.py`". The landed cmdrev004 procedure cites 1685 B as the pre-change size. The ADR presents its candidate table as a verified inventory.

## Problem
An owner approving the pending merge reads a size that no longer matches the file; the table's "verified inventory" framing is weakened.

## Reason for Change
ADR-019's own posture is that candidate rows carry scan-verified figures.

## Implementation Intent
Refresh the recorded size for the commands rows in the same commit that lands the still-open ADR rows from cmdrev007-009, with `tools/scan_import_graph.py` re-run as the evidence.

## Target Files or Areas
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

## Required Changes
- The `token_display.py` row's size matches a fresh measurement; fan-in re-confirmed.

## Constraints
- Do not re-decide the merge itself here (already approved, awaiting execution).
- Pair with the cmdrev007-009 ADR-row updates to avoid two table edits.

## Acceptance Criteria
- The recorded size equals `wc -c` at the commit that lands the update.

## Testing Expectations
None (document update).

## Documentation Impact
The ADR table row.

## Out of Scope
`models.py` and `cmd_tooling.py` row updates except where they land in the same commit; executing the merges.

## Dependencies
- `implementations/20261220-210550_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md`, `implementations/20261220-211320_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md`, `implementations/20261220-211630_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md` (open, Pending) — the ADR-row updates this should ride with.

## Unresolved Questions
- None.

## AI Implementation Instruction
Size refresh only, with a fresh scan quoted in the row's evidence trail.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-031939
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `scripts/agent/commands/token_display.py`
