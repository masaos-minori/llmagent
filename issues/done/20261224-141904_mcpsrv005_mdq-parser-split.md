# Decompose parse_markdown's fence-and-section state machine into focused helpers

## Priority
Low

## Summary
`scripts/mcp_servers/mdq/parser.py`'s `parse_markdown` is a 140-line function whose single scan loop carries the fence state, the heading stack, the section accumulator, and the ordinal counter as mutable locals, plus one redundant flag. Extract the fence scan into a generator and the section accumulation into a small accumulator, and drop the redundant `heading_match` flag. Keep the `async def` signature (the caller awaits it) and the returned tuple shape unchanged.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-6.
- AST scan of `scripts/mcp_servers/mdq/parser.py`: `parse_markdown` spans lines 54-193, 140 lines, `async def` with 0 `await` expressions (`Explicit in code`).
- The scan loop's mutable state spans `in_fence`, `fence_char`, `heading_info`, `heading_match`, `current_section`, `heading_path`, `ordinal_key`, and `parent_heading` (AST assignment analysis of the function body lists 17 assigned names including loop variables) (`Explicit in code`).
- `heading_match` is redundant: line 130 sets it `True` exactly when `heading_info is not None`, line 134 sets it `False` otherwise, and line 137 tests `if not heading_match` — equivalent to testing `heading_info is None` (`Explicit in code`, `scripts/mcp_servers/mdq/parser.py:127-137`).
- The file read is blocking: `path.read_text(encoding="utf-8")` at line 78, inside the `async def` (`Explicit in code`).
- Callers: `scripts/mcp_servers/mdq/index_decision.py` (awaits it) and four test modules under `tests/mcp_servers/mdq/` (`grep -rln parse_markdown scripts/mcp_servers/mdq/ tests/mcp_servers/mdq/`) (`Explicit in code`).

## Problem
One function mixes four concerns — frontmatter handling, fence scanning, heading-stack tracking, and section accumulation — through shared mutable locals, so a change to one concern requires re-reading all of them. The redundant flag adds a second source of truth for "was this line a heading".

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The parser is stable and its tests pin the output; the extraction improves readability when the file is next touched, per the report's recommendation.

## Implementation Intent
- Extract the fence scan into a generator (e.g. `_iter_content_lines(...)`) that yields logical lines with their fence state resolved, so the main loop no longer tracks `in_fence`/`fence_char`.
- Extract the section accumulation into a small accumulator object (or a helper function) owning `current_section`, `heading_path`, `ordinal_key`, and `parent_heading`.
- Delete `heading_match`; test `heading_info is None` directly at line 137's position.
- Keep the `async def` signature and the `(sections, tags, frontmatter_warning)` return tuple unchanged — the caller awaits the function, and the tool contract depends on the shape.
- Do not convert the blocking `path.read_text` to an async read in this issue (see Unresolved Questions).

## Target Files or Areas
- `scripts/mcp_servers/mdq/parser.py`
- `tests/mcp_servers/mdq/test_parser.py` and the other mdq test modules that call `parse_markdown` (behavior lock)

## Required Changes
- Add the fence-scan generator and the section accumulator; move the corresponding state into them.
- Remove `heading_match` and replace its test with the direct `heading_info` check.
- Keep frontmatter handling and the public signature/return shape untouched.

## Constraints
- The parsed output (sections list content, tag list, warning record) MUST be identical for every input the existing tests cover.
- The `async def` signature stays (the caller `scripts/mcp_servers/mdq/index_decision.py` awaits it).
- The returned section dict keys (`heading`, `heading_level`, `heading_path`, `content`, `start_line`, `end_line`, `ordinal`, `parent_heading`) and the `frontmatter_warning` record shape stay unchanged (docstring contract at `scripts/mcp_servers/mdq/parser.py:57-70`).

## Acceptance Criteria
- `parse_markdown` is shorter than 140 lines and no longer tracks `in_fence`, `fence_char`, or `heading_match` in its body.
- The section accumulation state lives in one place (the accumulator/helper), not spread across the scan loop.
- `uv run pytest tests/mcp_servers/mdq/ -q` passes without modification; `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- `tests/mcp_servers/mdq/test_parser.py` and the other mdq modules that call `parse_markdown` pass without modification (behavior lock).
- If the existing tests do not cover a fence or heading-stack edge case that the extraction touches (e.g. nested fences, indented code blocks), add a unit test for it.
- `uv run mypy scripts/mcp_servers/mdq/parser.py`, ruff, and `uv run python tools/run_validation_gates.py` pass.

## Documentation Impact
- None required: internal refactor. The docstring contract (return shape, warning codes) stays in the code.

## Out of Scope
- Converting `parse_markdown` or `path.read_text` to async I/O.
- Changing the frontmatter parsing, the tag normalization, or the section dict schema.
- The indexer, search, or any mdq tool contract.

## Dependencies
N/A: none — sibling check on 2026-12-24 found no open issue or in-flight plan touching `scripts/mcp_servers/mdq/parser.py`.

## Unresolved Questions
- Whether the blocking `path.read_text` (line 78) should eventually move to an async read: the `async def` with 0 awaits suggests it never did, and the tool contract may not require it — out of scope here, flag for a future issue if the owner wants it (`Needs confirmation`).
- Generator vs iterator class for the fence scan: pick by which keeps the line-number bookkeeping (`start_line`/`end_line`) simplest (`Needs confirmation`).

## AI Implementation Instruction
- Behavior-preserving refactor of `scripts/mcp_servers/mdq/parser.py` only; parsed output MUST be identical.
- Keep the `async def` signature and the return tuple shape; do not change frontmatter or tag handling.
- Do not convert to async I/O in this issue.
- Run `uv run pytest tests/mcp_servers/mdq/ -q` after each extraction step; stop and report if an edge case (nested fences, indented blocks) changes behavior.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-141904
- **Related target files**: `scripts/mcp_servers/mdq/parser.py`; `tests/mcp_servers/mdq/test_parser.py`; other mdq test modules calling `parse_markdown`