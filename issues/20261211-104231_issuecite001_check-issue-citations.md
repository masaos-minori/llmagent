# Verify the file and line citations of an Issue before it is filed

## Priority
Low

## Summary
Issues cite `path:line` evidence that drifts before the Issue is planned: three of the Issues planned on 2026-12-11 (llmgate001, binswap001, adrdev001) held a stale line number or ceiling. `check_plan_citations.py` prints the cited lines for a Plan; let it accept an Issue and add it to the issue-creator checklist.

## Background
- Stale citations found by adversarial verification on 2026-12-11: llmgate001 (`start_agent.sh:309` is 312; guide `:353` is 355), binswap001 (`manage_binaries.py:274-343` is 314-343, guide `:265` is 267, `build_binaries.sh:676` is 677), adrdev001 (the ADR-008 size ceiling 66597 was already corrected to 68132) (Operationally observed).
- `tools/check_plan_citations.py` (2791 bytes) takes a Plan path and prints each cited source line without a pass/fail (`--help`) (Explicit in code).
- `skills/issue-creator/workflow.md` has a final checklist (Phase 9) that does not run a citation check (Explicit in docs).

## Problem
A stale citation costs a correction cycle in the planning step and can point an implementer at the wrong line.

## Reason for Change
The check exists for Plans; extending it is a small change that moves detection to the filing step.

## Implementation Intent
Let `check_plan_citations.py` accept an Issue path, print each cited line, and exit 1 when a cited path does not exist or the line is past the end of the file; add the command to the issue-creator Phase 9 checklist.

## Target Files or Areas
- `tools/check_plan_citations.py`
- `tests/tools/test_check_plan_citations.py`
- `skills/issue-creator/workflow.md`

## Required Changes
- Accept `issues/*.md` and `plans/*.md`, and add an exit code for a missing path or out-of-range line.
- Add tests for both document kinds.
- Add one line to the Phase 9 checklist, keeping the skill within its size ceiling.

## Constraints
- Default output for a Plan stays the same; the exit code change applies only to missing paths and out-of-range lines.
- The tool cannot judge whether a line still means what the Issue claims; it only prints it.

## Acceptance Criteria
- An Issue with a missing path or an out-of-range line exits 1 with the citation named.
- The checklist line exists and `check_skill_size.py` passes.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data). `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md`.

## Documentation Impact
One checklist line in the skill.

## Out of Scope
- Judging semantic staleness.

## Dependencies
- N/A: none.

## Unresolved Questions
- How to treat range citations such as `:274-343` (`不明`; check the end line).

## AI Implementation Instruction
Keep the Plan behavior. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104231
- **Related target files**: `tools/check_plan_citations.py`, `tests/tools/test_check_plan_citations.py`, `skills/issue-creator/workflow.md`
