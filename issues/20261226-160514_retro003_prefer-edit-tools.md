# Edit files with edit tools instead of inline scripts

## Priority
Medium

## Summary
Sessions often change files through inline Python. Add a rule that says which means to use for a single edit, a bulk edit, and a repeated document fill.

## Background
- `Operationally observed`, from a one-off scan of the Claude Code session transcripts of this host for 2026-12-20 to 2026-12-26 (approximate pattern counts, not reproducible from the repository): about 630 Bash calls ran inline Python that writes files, against 242 `Edit` calls. About 170 calls created a throwaway `.py` file through a heredoc. On 2026-12-26 the inline share fell to 26 of 611 Bash calls.
- `Explicit in code`: no statement in `rules/`, `skills/*/workflow*.md`, or `AGENTS.md` chooses between an edit tool and a script (`rg -ni 'Edit tool|heredoc' rules skills AGENTS.md`). `AGENTS.md` Global Rule 7 covers only an operation repeated three times.
- `issues/done/20261223-192405_wfimp011_plan-scaffold-guard-prefill.md` and `issues/done/20261223-174404_wfeff005_procedure-bookkeeping-auto.md` automated parts of the document filling.

## Problem
An inline script hides the diff from review and skips the exact-match check of the edit tool.

## Reason for Change
A wrong replacement can go unnoticed until a gate or a reviewer finds it.

## Implementation Intent
Add a short rule: the edit tool for a targeted change, a `tools/` script for a bulk or repeated change. Then measure which document fills still need throwaway scripts before proposing a new tool.

## Target Files or Areas
- `rules/ai-execution.md`

## Required Changes
- State the choice between the edit tool, the write tool, and a `tools/` script.
- List the document fills that still used throwaway scripts after 2026-12-23, and file a tool Issue only for those no existing tool covers.

## Constraints
- The always-loaded size of the rules must not grow without an offsetting cut.

## Acceptance Criteria
- The rule is stated once.
- The list of uncovered document fills is recorded, or states that there are none.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py`, which covers the skill reference, skill size, and document checks for the changed files.

## Documentation Impact
No `docs/` change. The changed rule or skill text is the documentation.

## Out of Scope
- Writing a new fill tool.
- Changing permission settings.

## Dependencies
N/A: none

## Unresolved Questions
- The counts include writes to scratch files, so they overstate edits of repository files.

## AI Implementation Instruction
Check `tools/TOOL_DESCRIPTIONS.md` before naming a gap.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-160514
- **Related target files**: `rules/ai-execution.md`
