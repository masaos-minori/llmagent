# Tighten the size ceiling of the stale-reference detector after it shrank

## Priority
Low

## Summary
`tools/detect_stale_references.py` shrank from 40884 to 40812 bytes in the stale001 change, and the size gate reports the baseline can be tightened. The plan forbade editing the baseline file, so the ceiling still allows 72 bytes of growth. Tighten it and decide whether Plans may include the baseline row when a tool shrinks.

## Background
- The tools size gate printed `detect_stale_references.py: 40884 B -> 40812 B` and `OK - no new violations` after the change (Operationally observed).
- `tools/check_module_size.py` documents that a baselined file that shrank is reported so the baseline can be tightened, and that the baseline is a ceiling, not a license (module docstring) (Explicit in code).
- The stale001 Plan listed the baseline file as a read-only reference and its constraint said not to edit it (Explicit in the archived Plan).

## Problem
The recorded ceiling no longer matches the file, so 72 bytes of growth would pass the gate unnoticed.

## Reason for Change
The baseline exists to make the module shrink only; leaving slack defeats that.

## Implementation Intent
Run the documented update for the single row (`check_module_size.py --update-baseline` or a one-row edit) and note in the Plan template guidance that a shrinking tool's Plan may carry the baseline row as a target.

## Target Files or Areas
- `tools/check_module_size_tools_baseline.txt`

## Required Changes
- Set the `detect_stale_references.py` row to its current size (40812) and confirm the gate passes.
- Decide whether `templates/plan.md` or the issue-to-plan workflow should mention the baseline row for shrinking tools, and file a separate Issue if so.

## Constraints
- Only the one row changes; other rows stay as recorded.
- `--update-baseline` must not be run with a broader effect than the one row (check the diff).

## Acceptance Criteria
- The baseline row equals the file size and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` passes.
- `git diff` shows one changed row.

## Testing Expectations
Run the size gate before and after and inspect the diff.

## Documentation Impact
N/A: no documentation change.

## Out of Scope
- Changing any other baseline row or the 32768-byte limit.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether the policy sentence belongs in the Plan template (`不明`).

## AI Implementation Instruction
Change one row only. Report the gate output and the diff.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104232
- **Related target files**: `tools/check_module_size_tools_baseline.txt`
