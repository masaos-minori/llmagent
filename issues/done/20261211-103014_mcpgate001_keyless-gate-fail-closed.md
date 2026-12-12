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

Verification of 2026-12-12 (master at ff3650131; labels per `skills/DESIGN.md`):
- Confirmed: the fallback, the request-time short circuit, and the startup warning are as described; the set is the non-empty union in `scripts/shared/tool_constants.py` (its definition starts at line 216, not 222). Every other consumer (`dispatch.py`, `tool_policy.py`, `tool_call_identity.py`, and `shared/http_transport.py`) imports it directly (Explicit in code).
- Correction: there is no `create_app` factory. The gate and the startup warning live in `attach_auth_middleware`, which ten server modules call at import time (`rg attach_auth_middleware scripts/mcp_servers`), so a construction failure there is an import-time failure of each server module, which is the same visibility as `require_auth_token` (Explicit in code). The warning block is at lines 206-213 and the short circuit at lines 183-184.
- Correction: two tests pin the fail-open behavior, not one: `TestInertUntilCanonicalSet` (the set patched to `None`) and `TestImportFallbackKeepsBoundaryInert` (a meta-path blocker forces the `ImportError` branch and reloads the module), plus the module docstring that mentions the empty-set fast path. All other tests patch `server_module.ALL_SIDE_EFFECTING_TOOLS` to a non-empty set, which keeps working with a direct import (Explicit in tests). No other test module patches the constant, and no document or ADR cites these test classes (`rg`).
- `importlib` is used in `server.py` only for this fallback, so the import goes with it (Explicit in code).
- Observation, out of scope: the comment above the set in `scripts/shared/tool_constants.py` says the set only detects drift against each tool's declared `side_effect_class`, while this gate enforces the key from the set; `tests/mcp_servers/test_tool_schema_contract.py` pins the agreement (Explicit in code).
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
- Check the callers of `attach_auth_middleware` (ten server modules and `tests/integration/test_production_security_regression.py`) so none legitimately builds an app with an empty set; the real set is non-empty for all of them.
- Remove the unused `importlib` import and the "inert" wording in the comment and test docstring.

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
- Decided in planning (2026-12-12): fail at construction, inside `attach_auth_middleware`, with a `RuntimeError` that names the missing set; the callers are import-time module code, so the failure cannot be missed at startup. A request-time refusal is not added.
- Resolved: no test fixture builds an app with an empty set on purpose; only the two tests named above patch the constant to `None`, and they are replaced.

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
