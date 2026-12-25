# Justify two unlisted type-ignore suppressions in the memory tests

## Priority
Medium

## Summary
`uv run python tools/check_suppression_justification.py` exits non-zero because two `# type: ignore[arg-type]` comments in memory tests carry no em-dash justification and their files are not allowlisted. Add the justifications so the gate is green again.

## Background
The suppression gate was green at the plan time of `plans/done/20261224-223904_taudit005_suppression-allowlist-pruning.md`. The comments arrived with the memory lifecycle work (`2356d1cdc feat(agent): give memories a lifecycle`, from `git log -3 -- tests/agent/memory/test_memory_lifecycle.py`). The rule is in `rules/coding.md` "Suppression governance".

## Problem
- `tests/agent/memory/test_memory_lifecycle.py:146`: `hits = retriever.search("pool size", limit=10, **kwargs)  # type: ignore[arg-type]`.
- `tests/agent/memory/test_memory_retriever.py:1027`: `**kwargs,  # type: ignore[arg-type]`.
- Measured: `uv run python tools/check_suppression_justification.py` prints `2 issue(s) found`.
- mypy form: the justification goes behind a second `#` (`# type: ignore[code]  # — reason`); text directly after the bracket is rejected by mypy.

A red gate hides the next real violation and blocks any commit that touches the gate's inputs.

## Reason for Change
The gate is a required check; it must stay green.

## Implementation Intent
Add the em-dash justification to both lines, stating why the `**kwargs` of the helper needs the ignore, or replace the ignore with a typed signature if that is smaller.

## Target Files or Areas
- `tests/agent/memory/test_memory_lifecycle.py:146`
- `tests/agent/memory/test_memory_retriever.py:1027`

## Required Changes
- Justify or remove the two suppressions.
- Do not add the files to `DEFAULT_ALLOWLIST`.

## Constraints
- The reason must be true; verify what the keyword arguments are typed as before writing it.

## Acceptance Criteria
- `uv run python tools/check_suppression_justification.py` reports no finding.
- The two tests still pass.

## Testing Expectations
`uv run pytest tests/agent/memory -q`; `uv run ruff check` and `uv run mypy` on both files; the suppression check.

## Documentation Impact
None.

## Out of Scope
Other suppressions; the allowlist.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Comment-level change only. Run the validation gates before committing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; reported in the closing notes of `plans/done/20261224-223904_taudit005_suppression-allowlist-pruning.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164932
- **Related target files**: `tests/agent/memory/test_memory_lifecycle.py`, `tests/agent/memory/test_memory_retriever.py`
