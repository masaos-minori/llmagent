# Make the MCP idempotency-key gate fail closed when the side-effect set is unavailable

## Priority
Medium

## Summary
`scripts/mcp_servers/server.py` resolves `ALL_SIDE_EFFECTING_TOOLS` defensively and, when the symbol is missing or empty, lets every request through the idempotency-key gate and only logs a warning. The canonical set exists today, so nothing is bypassed now, but the fail-open path remains and a test pins it. Remove the fail-open path so that a missing or empty canonical set stops the server (or refuses side-effecting requests) instead of disabling the key requirement.

## Background
- `server.py` imports the constant through `importlib` plus `getattr(..., None)` and falls back to `None` on `ImportError` (`scripts/mcp_servers/server.py` lines 41-53). The comment says the boundary stays "wired in but inert" until the set exists; it was written for the earlier `sideeffect001` work (Explicit in code).
- The middleware returns `call_next` immediately when the set is falsy (line 183-184), and the factory logs `REQ-004 idempotency-key boundary inert` once at startup (lines 211-218) (Explicit in code).
- The canonical set is defined and non-empty: `ALL_SIDE_EFFECTING_TOOLS` is the union of the write, delete, Git, RAG, MDQ, CI/CD, and GitHub sets in `scripts/shared/tool_constants.py` (line 222). `tests/mcp_servers/test_server_idempotency_boundary.py` sweeps every tool of the real set, rejects missing and whitespace-only keys with 422, and also "locks the empty-set fast path" (Explicit in code and tests).
- The consumers of the same set (`scripts/agent/tool_policy.py`, `scripts/agent/tool_call_identity.py`, `scripts/mcp_servers/dispatch.py`) import it directly without a fallback (Explicit in code).
- No reproduced bypass exists: the constant is present, so this is a latent fail-open path, not an exploitable defect today (Derived from confirmed evidence).
- Not covered elsewhere: the earlier Issues `sideeffect001` and `mcpdd001` (archived) delivered the set and the keyless config gate; no open Issue or Plan names the fallback (`rg` over `issues/` and `plans/`).

## Problem
If the constant is renamed, removed, or emptied by a future refactor, every MCP server starts normally and accepts keyless side-effecting calls, with only a startup warning. A warning is not an equivalent control for a security boundary.

## Reason for Change
The fallback exists only for an ordering problem between two earlier Issues that no longer applies. Keeping a fail-open default on a security gate invites silent regression, and the pinned empty-set test documents it as intended behavior.

## Implementation Intent
Import the constant directly (as the other consumers do), refuse to build the app, or refuse side-effecting requests, when the set is empty, and replace the empty-set fast-path test with a test of the refusal. Keep read-only calls keyless, keep the middleware ordering (bearer auth outermost), and keep preview and dedup behavior unchanged.

## Target Files or Areas
- `scripts/mcp_servers/server.py`
- `tests/mcp_servers/test_server_idempotency_boundary.py`

## Required Changes
- Remove the `importlib`/`getattr`/`ImportError` fallback and import `ALL_SIDE_EFFECTING_TOOLS` directly.
- Fail closed when the set is empty: fail at app construction (preferred) with a clear message, or answer side-effecting requests with a refusal; do not skip the gate.
- Replace the test that pins the empty-set pass-through with a test of the new behavior; keep the real-set sweeps.
- Check the in-repo servers' startup (`rg` for `create_app` callers) so no server legitimately builds an app with an empty set.

## Constraints
- Authentication ordering, the 422 response for a missing or whitespace-only key, and keyless read-only calls stay unchanged.
- No second hardcoded tool list in `server.py`.
- Follow the approved dedup behavior; do not change dedup or retry policy.

## Acceptance Criteria
- With the set empty or the symbol absent, the app cannot be built (or refuses every side-effecting request); a keyless side-effecting call never reaches execution.
- The real-set tests (missing, whitespace, keyed, read-only) still pass.
- `uv run pytest tests/mcp_servers/test_server_idempotency_boundary.py -q` and the MCP server tests pass.

## Testing Expectations
Unit tests that monkeypatch the constant to an empty set and to a missing symbol and assert the refusal; the existing sweep tests; the standard validation sequence for `scripts/`.

## Documentation Impact
N/A: the gate's behavior in current documents is already stated as enforcing the key; confirm with `rg "X-Idempotency-Key" docs/22_mcp` during implementation.

## Out of Scope
- Changes to the membership of the side-effect set or to `dispatch.py`.
- The keyless config gate of the dedup layer (`mcpdd001`, archived).

## Dependencies
- N/A: none. No open Issue or Plan targets `scripts/mcp_servers/server.py`.

## Unresolved Questions
- Whether failing at app construction or refusing at request time is preferred (`不明`; construction failure is the recommendation because it cannot be missed in startup).
- Whether any test fixture builds an app with an empty set on purpose (`Needs confirmation`; `rg` the tests during planning).

## AI Implementation Instruction
Reproduce the missing-symbol and empty-set cases first, then remove the fallback. Keep the diff to the two target files. Do not change authentication ordering or the retry and dedup policy. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-103014
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_server_idempotency_boundary.py`
