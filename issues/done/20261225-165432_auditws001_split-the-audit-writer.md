# Split the Audit Writer connection loop and maintenance job dispatch

## Priority
Low

## Summary
Share the frame-read loop of the two socket handlers in `writer_server.py` and give each maintenance kind its own method.

## Background
`issues/done/20261224-205528_r2audit001_auditstore-code-quality.md` changed only pathlib use in this file. `writer_server.py` is the largest module in the package (about 27 KB).

## Problem
- `_handle_connection` (`writer_server.py:379`) and `_handle_maintenance_connection` (`:420`) repeat the same loop: read a frame, map `FrameTooLargeError` and `ProtocolError` to a reply, send, and close on `ConnectionError`/`OSError`.
- `_execute` (`:573`) is one chain of seven `if` branches plus a fall-through that treats any other kind as backup.

## Reason for Change
A framing or error-reply fix has to be made twice, and adding a kind grows one function.

## Implementation Intent
Extract one serve loop that takes the frame limit and a per-frame responder; extract per-kind methods selected by `request.kind`.

## Target Files or Areas
- `scripts/audit_store/writer_server.py`

## Required Changes
- Add the shared serve loop and use it from both handlers.
- Move each kind's body into its own method.

## Constraints
- The maintenance handler still refuses an unauthorized peer before reading a frame.
- The runtime handler still replies `unauthorized` only after reading a frame, and reports framing errors before authorization.
- Frame limits per socket, reply fields, log messages, and worker-thread ownership of both connections are unchanged.
- An unrecognized kind must not newly succeed.

## Acceptance Criteria
- One frame-read loop remains.
- Existing writer-server tests pass without changed assertions.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/audit_store`.

## Documentation Impact
N/A: internal structure only

## Out of Scope
Capacity sampling, queue policy, and the protocol.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Check that tests cover both unauthorized orderings before the change; add the missing one first.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165432
- **Related target files**: scripts/audit_store/writer_server.py

## Verification (adversarial, 2026-12-25)
- Confirmed: two identical frame loops and a seven-branch `_execute` whose fall-through runs backup for any other kind.
- Test gap: no test sends a bad frame from an unauthorized runtime peer, or checks that the maintenance refusal precedes a frame. Both are added first.
- Decision: kinds are looked up in an explicit mapping. An unrecognized kind, unreachable through `parse_maintenance_request`, now ends as `store_refused` instead of running a backup (stricter, allowed by the constraint).
