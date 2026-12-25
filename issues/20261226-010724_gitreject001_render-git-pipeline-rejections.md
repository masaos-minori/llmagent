# Render git pipeline rejections as code and detail

## Priority
Medium

## Summary
A git write rejected by a pipeline guard is returned as a Python repr with the code `validation_error` instead of `<code>: <detail>`.

## Background
`mcp_04_05_git.md` (Condition codes) states that a rejection is rendered as `<code>: <detail>` and that the response and the audit `error_code` come from the same typed rejection.

## Problem
`Explicit in code`: `GitService._run_tool()` raises `ValueError(pipeline_result.rejection_message)`, where the message is a `Rejection` object. `dispatch_tool()` renders it as `Validation error: Rejection(code=..., detail=...)` with `error_type="validation_error"`, and `git_server.call_tool()` sets no `error_code` for an error result, so the audit record has an empty one.

Reproduced on 2026-12-26: `git_add` and `git_commit` on a protected branch raise `ValueError` whose text is `Rejection(code='protected_branch_denied', detail="'main' is a protected branch")`. The same path serves `dirty_worktree_denied` and `detached_head_denied`. The denial itself works.

The existing tests accept this form because they extract code tokens from anywhere in the text.

## Reason for Change
Clients and audit readers cannot tell a policy denial from an argument error by its code.

## Implementation Intent
Raise the typed `GitPolicyError` for a `Rejection` from the pipeline, as `require_ok()` does.

## Target Files or Areas
- `scripts/mcp_servers/git/git_service.py`
- `tests/mcp_servers/git/`

## Required Changes
- Add a failing test that asserts the exact response text and audit `error_code`.
- Raise `GitPolicyError(code, detail)` for a `Rejection`; keep string messages as they are.

## Constraints
Every rejection stays a refusal. The durable dedup row for a rejected call must still be finalized.

## Acceptance Criteria
- The response is `<code>: <detail>` with `is_error` true.
- The audit record carries the same code.

## Testing Expectations
`uv run pytest tests/mcp_servers/git`, ruff, mypy.

## Documentation Impact
N/A: the documentation already states the intended form.

## Out of Scope
Which operations are protected.

## Dependencies
N/A: none

## Unresolved Questions
`Needs confirmation`: the form for the Stage 5b plain-string rejection (`[DENIED] ...`).

## AI Implementation Instruction
Do not parse message text to recover a code.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010724
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `tests/mcp_servers/git/`
