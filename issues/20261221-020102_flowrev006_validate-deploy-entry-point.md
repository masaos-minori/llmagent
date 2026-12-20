# Record agent.workflow.validate's deploy entry-point use on the ADR-019 row

## Priority
Low

## Summary
ADR-019's inventory lists `agent/workflow/validate.py` with fan-in 0 in the dead-code-review class, but `deploy/deploy.sh` runs it twice as `python -m agent.workflow.validate`, a live required workflow-artifact validation step. Correct the row's disposition so a future dead-code pass does not propose removing a live launch path.

## Background
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` records zero-importer leaves as reported for dead-code review because the candidate rule cannot name a target module. `tools/scan_import_graph.py` reports fan-in 0 for `agent.workflow.validate` (1785 B). `deploy/deploy.sh` invokes `python -m agent.workflow.validate` twice as required validation, and the workflow-observability documentation documents the same command. The ADR's entry-point exemption rationale ("entry points are launch paths") is reasoned for `__main__.py` files; a `python -m` launch path on a regular module is the same substance and is not yet recorded.

## Problem
The ADR's graph-based inventory can only see import edges; run-as-module launch usage is invisible to it. Left as-is, the row invites a future dead-code deletion of a step the deploy gate depends on.

## Reason for Change
ADR-019 states its table "is read as graph evidence rather than a grep result"; this is the known blind spot of graph evidence, and the correction belongs on the ADR row at the next review touch rather than being discovered destructively later.

## Implementation Intent
A docs-only correction: annotate the `agent/workflow/validate.py` row with its deploy entry-point usage, and extend the ADR's exemptions/rationale paragraph to cover `python -m <module>` launch paths discovered via deploy scripts and docs, keeping the fan-in reading as the primary rule.

## Target Files or Areas
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (inventory row, rationale)
- optionally `scripts/agent/workflow/validate.py` docstring (note the entry-point role)

## Required Changes
- Row annotation citing `deploy/deploy.sh` and the observability doc.
- Rationale sentence covering run-as-module launch paths not named `__main__.py`.

## Constraints
- No source-code change; no re-scan of the whole inventory required (this corrects one verified row).
- Keep the accepted status and scan-revision language intact (add the correction as an implementation-reference note, per the ADR's own convention).

## Acceptance Criteria
- The ADR row no longer reads as a dead-code case.
- `uv run python tools/check_docs_consistency.py` (ADR rows) reports no drift after the edit.

## Testing Expectations
Not required (docs-only).

## Documentation Impact
This is the documentation change itself. Keep the ADR concise: one annotation plus one rationale sentence.

## Out of Scope
Re-deciding ADR-019 rule mechanics; other fan-in 0 rows (only this one was verified as a live launch path).

## Dependencies
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the record being corrected.

## Unresolved Questions
- None.

## AI Implementation Instruction
Edit only the ADR (plus optionally the module docstring). If the edit would change a decision statement rather than annotate evidence, stop and report.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-020102
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `scripts/agent/workflow/validate.py`
