# Bound grep_docs regex execution time

## Priority
Medium

## Summary
One `grep_docs` call with a backtracking pattern blocks the whole mdq server. Bound the matching time and keep the event loop responsive.

## Background
`search_docs` runs in a worker with `search_timeout_sec`; `grep_docs` has no equivalent.

## Problem
`Explicit in code`: `MdqService.grep_docs()` is `async` but calls the synchronous `db_grep.grep_docs()` on the event loop thread. The pattern is caller-supplied and only checked with `re.compile()`.

Reproduced on 2026-12-26: pattern `(a+)+$` on a single line of 27 `a` characters took 14 s, and a 10 ms timer task on the same loop ran only after 14 s. Each further character roughly doubles the time.

## Reason for Change
The pattern comes from an LLM that reads untrusted text. During the match no request, including `/health`, is served.

## Implementation Intent
Run matching where it can be stopped on a deadline. A thread is not enough, because CPython `re` holds the GIL and cannot be interrupted; use a terminable worker process or a matching engine with a time or linearity guarantee.

## Target Files or Areas
- `scripts/mcp_servers/mdq/mdq_service.py`
- `scripts/mcp_servers/mdq/db_grep.py`
- `tests/mcp_servers/mdq/`

## Required Changes
- Add a failing test with a backtracking pattern.
- Stop matching after a configured deadline and report the `timeout` code.
- Keep `/health` answering during a long match.

## Constraints
Documented regex semantics (`mcp_04_04_mdq.md`) must not change silently. A new dependency needs a justification.

## Acceptance Criteria
- A backtracking pattern returns a typed timeout within the bound.
- The event loop serves other requests during the match.

## Testing Expectations
`uv run pytest tests/mcp_servers/mdq`, ruff, mypy, `uv run lint-imports`.

## Documentation Impact
`docs/22_mcp/mcp_04_04_mdq.md`: the grep time bound and the `timeout` code, which it currently reserves for search.

## Out of Scope
`search_docs` cancellation.

## Dependencies
N/A: none

## Unresolved Questions
`Needs confirmation`: which mechanism (subprocess or RE2-style engine) is acceptable.

## AI Implementation Instruction
Do not rely on pattern blocklisting alone.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010724
- **Related target files**: `scripts/mcp_servers/mdq/mdq_service.py`, `scripts/mcp_servers/mdq/db_grep.py`, `tests/mcp_servers/mdq/`
