# detect_stale_references pairs backticks across lines and crashes on a long span

## Priority
Medium

## Summary
`tools/detect_stale_references.py` reads a text span between two backticks as an absolute path when the span starts with a slash, and the span may cross line breaks. A closing backtick followed directly by a slash then pairs with the next opening backtick, and the text in between is reported as a missing source file. When that text is longer than 255 bytes the tool stops with an `OSError` traceback. The outcome of this issue is a detector that only reads a path from a single line and never crashes on an unusable name.

## Background
- The tool is Step 2 of `skills/code-implementation/workflow.md` (any mismatch aborts the cycle) and is also run by `run_validation_gates.py` for every changed work item (`rules/tool-gates.md`).
- Found on 2026-12-20 while filing the issue `20261220-121041_testwait001_slow-test-real-waits.md`: a draft containing a bracketed word in backticks, then a slash and plain words, then a later backtick span on the next list line, made the tool exit with `OSError: [Errno 36] File name too long`. A shorter draft of the same shape reported `source_missing: Source file does not exist: /warn text) hold.` and the following line. The authors rewrote the text to avoid it.

## Problem
Fact: `_TARGET_FILE_RE` at `tools/detect_stale_references.py:151` is a pattern that starts with a backtick, a slash, then `[^`]+`, then a backtick. The character class `[^`]+` also matches a line break. So the opening backtick of a match can be the closing backtick of an earlier span.

Fact: `tools/detect_stale_references.py:311` calls `candidate.exists()` on the captured text. A name longer than 255 bytes raises `OSError` (errno 36), and nothing catches it, so the whole check ends with a traceback instead of a finding.

Effect: a document that is correct is reported as stale, or the gate crashes, and the only way out is to reword the document. The gate then shows `Fail` for a reason unrelated to the change.

## Reason for Change
The false positive blocks `code-implementation` Step 2 and the fast gate, and it will recur whenever a document puts a slash right after a backticked word (for example `` `a`/`b` `` style lists).

## Implementation Intent
- Restrict the captured path to one line (exclude the line break in the character class).
- Treat a name that the operating system cannot resolve (`OSError`, `ValueError`) as not found and report it as an ordinary finding, never as a traceback.
- Check the other backtick patterns of the file for the same multi-line reach.

## Target Files or Areas
- `tools/detect_stale_references.py` (lines 151, 155, 311 and the other backtick patterns)
- `tests/tools/test_detect_stale_references.py`

## Required Changes
- Change the path pattern so it cannot cross a line break.
- Catch `OSError` and `ValueError` around the existence checks and report a finding that names the offending text (shortened).
- Add tests: a closing backtick followed by a slash in one line and an opening backtick in a later line gives no path; a very long single-line absolute path gives a finding, not an exception.
- Review the pattern at line 155 and the other patterns that use `[^`]` for the same reach.

## Constraints
- Must keep reporting a genuine single-line absolute path citation that does not exist.
- Must keep the existing exit codes of the tool.
- `tools/detect_stale_references.py` is recorded at 43072 B in `tools/check_module_size_tools_baseline.txt`; the change must not grow it past that size.

## Acceptance Criteria
- The two failing shapes above give no `source_missing` and no traceback.
- A real missing absolute path on one line is still reported.
- The tool's existing tests pass; `ruff`, `mypy`, and the tools size gate pass.

## Testing Expectations
- Unit tests in `tests/tools/test_detect_stale_references.py` for the two shapes.
- `uv run python tools/run_validation_gates.py` after the change.

## Documentation Impact
Not required. Optionally one line in the tool's docstring about the single-line rule.

## Out of Scope
- Changing which constructs the detector checks (symbols, line ranges, imports).
- Other tools' backtick parsing, unless the same one-line pattern is found there (report it).

## Dependencies
N/A: none

## Unresolved Questions
- Unknown: whether other tools copy the same pattern (to be searched in the Plan step).

## AI Implementation Instruction
Reproduce first with a scratch document outside the repository tree, then change the pattern, then add the tests. Do not widen the detector.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-122354
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`
