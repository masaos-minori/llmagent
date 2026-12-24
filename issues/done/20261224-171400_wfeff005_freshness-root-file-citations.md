# Check repository-root files in the evidence freshness check

## Priority
High

## Summary
`tools/check_evidence_freshness.py` ignores cited repository-root files, so it can report a document as fresh although a cited file changed. Include them.

## Background
Found while implementing the dot-leading step citation fix.

## Problem
`Explicit in code`: `_PATH_RE` requires at least one `/`. `cited_paths` over backticked `pyproject.toml`, `AGENTS.md`, `.importlinter`, and `rules/env.md` returns only `rules/env.md` (verified by running it). `cited_ranges` uses the same pattern.

## Reason for Change
`rules/ai-execution.md` Adversarial Verification treats exit 0 as "do not re-verify". An omitted root file makes that verdict unsound.

## Implementation Intent
Treat a backticked token without a slash as a path only when it names a file at the repository root, now or at the recorded revision, so that ordinary words and dotted names are still not paths.

## Target Files or Areas
- `tools/check_evidence_freshness.py`
- `tests/tools/test_check_evidence_freshness.py`

## Required Changes
- Include existing and deleted root files in the cited paths and line ranges.
- Apply the same rule in `check` and `record`.
- Add tests for a changed, a deleted, and a dot-leading root file, and for a non-file token.

## Constraints
Paths with a slash are treated as before. The tool stays read-only except `record --write`.

## Acceptance Criteria
- A later commit to a cited root file is reported as changed.
- A backticked word or module name that is no root file is not counted.
- `uv run pytest tests/tools/test_check_evidence_freshness.py` passes.

## Testing Expectations
Unit tests, lint, type check, and the validation gates.

## Documentation Impact
The tool docstring states which paths are cited.

## Out of Scope
Other tools' path patterns; re-recording existing documents.

## Dependencies
N/A: none

## Unresolved Questions
Whether a bare root name written as an example rather than a citation changes verdicts in existing open Plans needs confirmation.

## AI Implementation Instruction
Reproduce with a failing test first.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-164521_wfpath001_dotfile-step-citation-parsing.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-171400
- **Related target files**: `tools/check_evidence_freshness.py`, `tests/tools/test_check_evidence_freshness.py`
