# Report the real source line number in mdq grep results

## Priority
Medium

## Summary
`grep_docs` reports a wrong `line_number` for most Markdown files. Report the line of the source file where the match starts.

## Background
`find_grep_match()` computes `start_line + 1 + k`, with `k` the line index inside the stored content. This assumes that stored content line `i` is source line `start_line + 1 + i`.

## Problem
`Explicit in code`: `parse_markdown()` removes fence lines and fenced content from a section, and `_finalize_section()` strips the joined content, which removes leading blank lines. The `<root>` section has no heading line, so its `start_line` is its first content line.

`Confirmed` by running the parser and `find_grep_match()` on a 12-line file (preamble, blank line, `## A`, blank line, text, blank line, fenced block, blank line, text):

- preamble text on line 1 is reported as line 2;
- the first text line after the heading, line 5, is reported as line 4;
- text after the fenced block, line 11, is reported as line 7.

`end_line` is derived from the same filtered line list, so it is also short for a section with a fenced block.

## Reason for Change
A blank line after a heading is the common Markdown style, so the reported location is wrong in normal use and an agent that reads the file at that line reads the wrong text.

## Implementation Intent
The parser owns the mapping between stored lines and source lines. Keep enough of it for grep to report the true line, without changing which text is indexed or searchable.

## Target Files or Areas
- `scripts/mcp_servers/mdq/parser.py`
- `scripts/mcp_servers/mdq/db_grep.py`
- `scripts/shared/mdq_schema.py` (only if the mapping is stored)
- `tests/mcp_servers/mdq/test_db_grep.py`

## Required Changes
- Make the reported line correct for leading blank lines, removed fence blocks and the `<root>` section.
- Make `end_line` the last source line of the section.
- Test through the parser, not only with hand-built rows.

## Constraints
Fenced content stays unindexed. A change to the `mdq.sqlite` shape requires archive-and-recreate (ADR-020, no migration), so prefer a solution without one if it is correct.

## Acceptance Criteria
- For a parsed file with blank lines, a fenced block and a preamble, every reported line number equals the source line of the match.
- `end_line` equals the section's last source line.

## Testing Expectations
Parser-to-grep regression tests; run `tests/mcp_servers/mdq`.

## Documentation Impact
Update the grep location semantics if the definition of the reported line changes.

## Out of Scope
Search ranking, indexing fenced content, regex flags.

## Dependencies
N/A: none

## Unresolved Questions
Whether the mapping is stored in the database or recovered without a schema change is open. The archived work `plans/done/20261127-163030_mdqmcp003_mdq-file-processing-outcomes.md` (UNK-03) chose the current formula; this issue shows its assumption does not hold.

## AI Implementation Instruction
Do not change chunk content in a way that alters search results or chunk IDs without saying so. Ask the owner before changing the schema.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-000148
- **Related target files**: `scripts/mcp_servers/mdq/parser.py`, `scripts/mcp_servers/mdq/db_grep.py`, `scripts/shared/mdq_schema.py`, `tests/mcp_servers/mdq/test_db_grep.py`
