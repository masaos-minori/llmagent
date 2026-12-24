# Extract a shared rejection helper for the repeated branches in the git server call_tool handler

## Priority
Medium

## Summary
The `call_tool` handler in `scripts/mcp_servers/git/git_server.py` repeats the same rejection shape — assign `outcome, error_code = "rejected", <code>`, log, and return `CallToolResponse(result=_rejection_text(...), is_error=True)` — in six branches. Extract one local `_reject` helper that owns the audit-variable assignment and the response assembly, keeping the existing single-`finally` emission structure unchanged.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-2.
- `scripts/mcp_servers/git/git_server.py`'s `call_tool` spans lines 368-549, 182 lines (AST scan of the module, `Explicit in code`).
- `grep -n 'outcome, error_code = "rejected"' scripts/mcp_servers/git/git_server.py` shows six same-shape assignments inside `call_tool` (lines 406, 413, 421, 434, 447, 459: `tool_disabled`, two `validation_error`, two typed `reason.code`, one `deny.code`), each followed by a log call and a `return CallToolResponse(result=_rejection_text(...), is_error=True)` (`Explicit in code`).
- A seventh `_rejection_text` return at line 524 assembles the pending-write rejection on the applied path (`Explicit in code`).
- `_rejection_text(code, detail)` is already the shared response-text builder (`scripts/mcp_servers/git/git_server.py:198`); the duplication is the audit-variable assignment plus log plus response assembly around it, not the text itself.
- The handler's docstring states the design: one guard built at entry, every path emits through that guard from the single `finally`, so exactly-once is the guard's rule, not a property of the branch shape (`Explicit in code`).

## Problem
Each rejection branch re-implements the same three-step shape, so a change to the rejection contract (log format, response assembly, error-code vocabulary) must be edited in six places inside one function. The repetition also inflates an already 182-line handler.

## Reason for Change
Maintainability only: no wrong behavior observed today (`N/A: no observed defect`). The branch shape is stable, so the extraction is a low-risk, quick win (~50 lines, per the report's estimate).

## Implementation Intent
- Add one local helper in `scripts/mcp_servers/git/git_server.py` (e.g. `_reject(code, detail, *, details=None)`) that assigns the audit outcome/error_code, logs, and returns the `CallToolResponse`; the six branches call it.
- Keep the single-`finally` emission structure and the `AuditEmission`/guard design exactly as they are — this issue changes the branch assembly, not the emission ownership.
- Do not redesign the error-code vocabulary or the response text; `_rejection_text` stays the text source.
- This is a behavior-preserving refactor within one file; the existing tests under `tests/mcp_servers/git/` are the behavior lock.

## Target Files or Areas
- `scripts/mcp_servers/git/git_server.py`
- `tests/mcp_servers/git/` (behavior lock)

## Required Changes
- Add the local rejection helper and migrate the six `outcome, error_code = "rejected"` branches (lines 406-459 region) onto it.
- Evaluate whether the line-524 pending-write rejection fits the same helper; keep it separate if its audit context differs.
- Remove the now-duplicated assignment/log/return lines from the migrated branches.

## Constraints
- Behavior-preserving: response text, `is_error` flag, audit outcome/error_code values, log content, and HTTP status MUST NOT change.
- The exactly-once emission design (one guard, single `finally`) MUST NOT be altered — that ownership belongs to the mcpsrv001 helper.
- Single-file change; do not touch other servers or the dispatch layer.

## Acceptance Criteria
- Each of the six entry-rejection branches is a single helper call; the assignment/log/return triple no longer appears scattered through the handler (verifiable by reading `call_tool`; the exact `grep` counts depend on the post-mcpsrv001 shape — see Unresolved Questions).
- `scripts/mcp_servers/git/git_server.py`'s `call_tool` is shorter than 182 lines and each rejection branch is a single helper call.
- `uv run pytest tests/mcp_servers/git/ -q` passes without modification, and `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Existing tests under `tests/mcp_servers/git/` pass without modification (they pin the rejection responses and audit records).
- `uv run mypy scripts/mcp_servers/git/git_server.py` and ruff pass; `uv run python tools/run_validation_gates.py` passes.

## Documentation Impact
- None: internal refactor of one module; no `docs/*.md` change required.

## Out of Scope
- The audit emission skeleton itself (owned by the mcpsrv001 issue of this batch).
- Other servers' `call_tool` handlers.
- Error-code vocabulary or response-text changes.
- The dispatch layer and write-protection pipeline.

## Dependencies
- `issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md` (depends on; apply after it lands, because both restructure the same `call_tool` function and mcpsrv001 moves the audit-variable assignment into the shared helper).

## Unresolved Questions
- Shape of `call_tool` after mcpsrv001 lands: if the shared emission helper already absorbs the rejection assembly, re-scope this issue to whatever duplication remains (`Needs confirmation` — re-verify against source after mcpsrv001).
- Whether the line-524 pending-write rejection shares the same audit context as the six entry rejections, or stays separate (`Needs confirmation`).

## AI Implementation Instruction
- Behavior-preserving refactor in `scripts/mcp_servers/git/git_server.py` only; do not change response text, audit values, log content, or emission ownership.
- Apply only after `issues/20261224-141003_mcpsrv001_audit-skeleton-unification.md` has landed; re-read the current `call_tool` shape first.
- Do not touch other servers, the dispatch layer, or `docs/`.
- Run `uv run pytest tests/mcp_servers/git/ -q` after the change; stop and report if a branch does not fit the helper without a behavior change.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-141510
- **Related target files**: `scripts/mcp_servers/git/git_server.py`; `tests/mcp_servers/git/`