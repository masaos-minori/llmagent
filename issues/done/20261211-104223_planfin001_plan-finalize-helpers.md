# Remove the manual steps of plan finalization

## Priority
Medium

## Summary
Finishing a Plan takes four manual edits that were repeated for nine Plans in one session and scripted by hand each time: writing the Evidence revision into the Plan, creating the Requirement Traceability table, filling its Source and Status columns, and replacing the `TODO: author judgment` cells of Affected areas. Let the existing tools write these directly.

## Background
- `check_evidence_freshness.py record PLAN` prints the `- **Evidence revision**:` line and does not write it (`tools/check_evidence_freshness.py` line 191), so the line was pasted or substituted by `sed` for each Plan (Operationally observed).
- `generate_requirement_traceability.py --insert` refused with `refused: no placeholder row to replace` until a header and a placeholder row were added by hand, and it leaves the Source Issue section and Status columns empty (Operationally observed).
- `fill_affected_areas.py` prints rows with `TODO: author judgment` for Blast Radius and does not accept values (Operationally observed; options at lines 263-270).
- `finalize_plan.py` first reported the release unit block as `- **Unit**: ...` with a bullet and an unbracketed phase list, a format error fixed by hand (Operationally observed; format in `templates/plan.md`).
- Nine Plans were finalized this way on 2026-12-11; the scratchpad helpers (a plan builder, a trace filler, a finish script) are not repository tools (Operationally observed).

## Problem
The finalization is mechanical but split over four tools whose outputs must be merged by hand, which invites mistakes and breaks the rule that a 3-times repeated operation becomes a tool.

## Reason for Change
`AGENTS.md` Global Rule 7 requires extracting an operation repeated three or more times into a tool; the session repeated this nine times.

## Implementation Intent
Give each existing tool a write mode, and let `finalize_plan.py --apply` run them in order: `record --write` patches the Evidence revision; `generate_requirement_traceability.py` creates the table when absent and reads optional Source/Status/Test values from a small sidecar (JSON) next to the Plan; `fill_affected_areas.py` accepts Blast Radius values by file.

## Target Files or Areas
- `tools/check_evidence_freshness.py`
- `tools/generate_requirement_traceability.py`
- `tools/fill_affected_areas.py`
- `tools/finalize_plan.py`
- `tests/tools/test_check_evidence_freshness.py`
- `tests/tools/test_generate_requirement_traceability.py`
- `tests/tools/test_fill_affected_areas.py`
- `tests/tools/test_finalize_plan.py`

## Required Changes
- Add `record --write PLAN` that replaces the Evidence revision value in place and refuses when the field is missing.
- Let the traceability generator add the table skeleton and fill optional columns from a sidecar.
- Let `fill_affected_areas.py` accept `FILE=Low|Medium|High[: reason]` values.
- Wire the three into `finalize_plan.py --apply` behind explicit flags, and add tests for each write mode.

## Constraints
- Existing print-only behavior of each tool stays the default.
- The sidecar is optional and never replaces `Implementation Target Files` as the source of scope.
- Each tool stays below the 32768-byte gate (largest today: 10426 bytes).

## Acceptance Criteria
- A Plan can be finalized with the four steps run by one command and no scratch script.
- Each write mode has a test that fails before the change.
- `finalize_plan.py` still reports the same findings for a malformed Plan.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows and, if the procedure changes, `skills/issue-to-plan/workflow.md` Step 5, 7, and 8 wording (check `tools/check_skill_size.py --headroom` first).

## Out of Scope
- Changing the Plan template or the freeze rules.
- Judging Blast Radius automatically.

## Dependencies
- N/A: none. The tools are not targeted by an open Plan.

## Unresolved Questions
- Sidecar format and file name (`不明`; the batch tools `generate_issue_batch.py` and `build_batch_close_records.py` use JSON or Markdown specs and are the precedent).

## AI Implementation Instruction
Keep print-only as the default. Add tests first. Measure sizes. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104223
- **Related target files**: `tools/check_evidence_freshness.py`, `tools/generate_requirement_traceability.py`, `tools/fill_affected_areas.py`, `tools/finalize_plan.py`, `tests/tools/test_check_evidence_freshness.py`, `tests/tools/test_generate_requirement_traceability.py`, `tests/tools/test_fill_affected_areas.py`, `tests/tools/test_finalize_plan.py`
