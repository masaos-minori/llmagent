# Replace broken line-number and moved-plan references in the tool_runner docstring

## Priority
Low

## Summary
`_recorded_call`'s docstring cites `scripts/agent/tool_preparation.py:37` — a line that today holds a `TYPE_CHECKING` import, not the error-row shape described — and `plans/20261023-004538_plan.md`, which lives at `plans/done/20261023-004538_plan.md`. Line-number citations in source docstrings also conflict with this repository's no-source-line-numbers policy.

## Background
`scripts/agent/tool_runner.py` `_recorded_call` docstring: "the same six-field error row the preparation phase produces (scripts/agent/tool_preparation.py:37)" and "(plans/20261023-004538_plan.md)". `sed -n '35,40p' scripts/agent/tool_preparation.py` shows the cited line is `from agent.shared.models import ApprovalGrant` inside the `TYPE_CHECKING` block; `ls plans/` shows no `20261023-004538_plan.md` (it is in `plans/done/`). No repository gate inspects in-source citations: `tools/detect_stale_references.py` runs only against open `implementations/*.md` procedures per `rules/tool-gates.md`.

## Problem
The docstring sends a reader to the wrong file location and a nonexistent plan path; the line-number form guarantees future rot on every edit of the cited file.

## Reason for Change
Symbol-based citations are the repository policy; stale path references are the same failure class the reference-detection tools fight in documents.

## Implementation Intent
Replace `scripts/agent/tool_preparation.py:37` with the symbol that produces the preparation failure tuple (name the function/method), and correct the plan path to its `plans/done/` location. No other docstring rewrites.

## Target Files or Areas
- `scripts/agent/tool_runner.py` (`_recorded_call` docstring)

## Required Changes
- Symbol-based internal citation and corrected plan path.

## Constraints
- No behavior change; docstring text only.
- Do not invent a new gate for in-source references as part of this issue.

## Acceptance Criteria
- `rg "tool_preparation.py:37" scripts/agent/tool_runner.py` returns nothing; the plan path resolves to an existing file.

## Testing Expectations
None (docstring-only).

## Documentation Impact
None (in-source docstring).

## Out of Scope
Repo-wide sweeps of in-source line references (only this verified site is changed); extending `detect_stale_references` to source docstrings (tracked as an idea in the review record, not this issue).

## Dependencies
- `rules/tool-gates.md` — the gate scope that leaves in-source citations unchecked.

## Unresolved Questions
- None.

## AI Implementation Instruction
Two-reference docstring fix only.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-025653
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/tool_preparation.py`
