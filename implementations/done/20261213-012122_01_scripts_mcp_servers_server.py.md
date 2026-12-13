## Goal
- Make the idempotency-key gate fail closed: import the canonical side-effect set directly, refuse to attach the
  gate when it is empty or not a set, and remove the request-time short circuit, the startup warning, and the
  `importlib` import (REQ-001, REQ-002; AC-1, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the import block (line 17), the `importlib` resolution block (lines 40-53), the empty-set short circuit
  (lines 183-184), and the warning block (lines 206-213) in `scripts/mcp_servers/server.py`.
- Out of scope: the membership of the set, authentication ordering, the 422 response, keyless read-only calls, dedup
  and retry policy, and the server bootstrap, which the audit-backed reconciler Plan changes.

## Assumptions
- The set is a non-empty `frozenset` union at `scripts/shared/tool_constants.py` line 216, so no real server fails at
  import after the change; the real-app sweep and `tests/integration/test_production_security_regression.py` confirm it.
- `importlib` is used in this module only for the fallback, so removing the fallback removes the import (ruff would
  otherwise report an unused import). Verified at execution: only line 17 and the fallback's line 48 use it.
- Step 3b correction (adversarial verification, 20261213): the middleware docstring says "the empty-set
  short-circuit below is only a fast path", which becomes false when the short circuit is removed, so that sentence
  is replaced by the attach-time wording; "keep every other line unchanged" does not extend to a sentence the change
  makes untrue.
- Step 3b correction: `server.py` has no top-level `shared` import — its `shared` imports are function-level — so the
  direct import goes in the top-level first-party group after the `mcp_servers` imports, where ruff isort places it.
- Cross-plan overlap (`scripts/mcp_servers/server.py`, `plans/20261212-142431_audout002_audit-backed-reconciler.md`):
  that Plan edits `MCPServer.run_http`, not the module top or `attach_auth_middleware`. Compatible; no line is written
  twice, only line numbers move.
- The refusal is raised at attach time because every caller runs `attach_auth_middleware` at import time; no
  request-time refusal is added (Plan Assumptions, the decision recorded in the Issue).

## Design decisions
- Raise `RuntimeError` naming the set, matching `require_auth_token`, which refuses an empty token at the same point.
- Keep the gate's request path unchanged apart from removing the falsy-set short circuit, so the 422 behavior stays
  the characterization tests recorded it.

## Alternatives considered
- Refusing a keyless side-effecting request at request time: rejected, it leaves a server running with a broken gate.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
- Replace the `try`/`importlib` block at lines 40-53 with a direct import of `ALL_SIDE_EFFECTING_TOOLS` from
  `shared.tool_constants`, in the same import group as the other `shared` imports, and remove `import` of `importlib`
  at line 17.
- Replace the comment block above the fallback (lines 40-47) with the reason the import is direct: the set is the
  single authority for side-effecting tools, and the module must not hold a second hardcoded list. Keep the reference
  to `shared.tool_constants`.
- Remove the short circuit at lines 183-184 from the middleware, and replace the docstring sentence that calls it a
  fast path with the statement that the set is checked when the gate is attached.
- Remove the warning block at lines 206-213 and add the refusal at the top of `attach_auth_middleware`, before
  `@app.middleware` registers anything:

  ```python
  if not isinstance(ALL_SIDE_EFFECTING_TOOLS, (set, frozenset)) or not ALL_SIDE_EFFECTING_TOOLS:
      raise RuntimeError(
          "ALL_SIDE_EFFECTING_TOOLS in shared.tool_constants is empty: the "
          "idempotency-key boundary cannot be attached"
      )
  ```

  Step 3b correction: the check accepts any set, not only a `frozenset`. REQ-002 says "empty or not a set", and the
  test module injects a plain `set` (`_SIDE_EFFECTING`) through `monkeypatch`; a strict `frozenset` check refused the
  app for every test that patches the attribute, including the tests this procedure keeps. See the Blocker Log.

- Keep every other line of the middleware and of `attach_auth_middleware` unchanged.

### Method
- The module has no factory, so the raise is an import-time failure of the server module, which is the intended
  visibility; no handler catches it.

### Details
- Module size 24355 B and shrinking: no size-gate risk.
- `MCPServer.run_http` stays at complexity C (11); no branch is added to the middleware.

## Compatibility considerations
- `tests/mcp_servers/test_server_idempotency_boundary.py` (row 2) pins the removed behavior and lands in the same
  commit.
- Every other test module patches the module attribute to a non-empty set, which works with a direct import.
- `vulture` findings for the middleware parameters are unaffected.

## Security considerations
- This is the security change: the gate no longer has a fail-open default. No new boundary is introduced; the same
  middleware decides the refusal.

## Rollback considerations
- Revert the commit restores the fallback. Record the reason in the commit message so the revert is not read as
  reintroducing the fail-open path.

## Validation plan
- `uv run pytest tests/mcp_servers/test_server_idempotency_boundary.py -q` with the tests from row 2
- `uv run pytest tests/mcp_servers tests/integration/test_production_security_regression.py -q`
- `uv run ruff format --check scripts/mcp_servers/server.py`, `uv run ruff check scripts/mcp_servers/server.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/mcp_servers/server.py` (`run_http` unchanged)
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `server.py` imports the set directly with no `importlib`, `getattr`, or `ImportError` fallback; an empty or
  non-set value raises a `RuntimeError` naming the set and registers no middleware; the keyless side-effecting
  rejection, the keyless read-only case, the whitespace-key case, and the authentication-first order are unchanged.

## Out of Scope
- The membership of the side-effect set and the dedup layer's keyless config gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Direct import, the attach-time refusal, and removal of the short circuit, warning, and `importlib` import | Completed | — | 20261213-115713 | Files: scripts/mcp_servers/server.py; stale check clean; direct import (ruff isort placed it in the import group with the other shared imports), attach-time refusal accepting any set, short circuit and warning block removed, middleware docstring sentence replaced |
| 2 | Add or update tests per Validation plan (row 2 owns the replacements) | Completed | 20261213-115713 | 20261213-120520 | replacements landed in cycle 02; 114 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-115713 | 20261213-120520 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, legacy memory fence enumerations, unrelated to this batch), 19631 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The code block's `isinstance(..., frozenset)` contradicts REQ-002 ("empty or not a set") and the test module, which injects a plain `set`: 21 existing tests patch the module attribute to `_SIDE_EFFECTING` (a plain set) and failed at attach time with the strict check. Needs owner confirmation; recommendation: accept any set, `(set, frozenset)`, which satisfies REQ-002 and keeps the injected-set tests working. Applied | Yes | 20261213-115702 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the direct import), `REQ-002` (the attach-time refusal, no short circuit)
- **Source issue**: issues/20261211-103014_mcpgate001_keyless-gate-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182237_mcpgate001_keyless-gate-fail-closed.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012122
- **Related target files**: `scripts/mcp_servers/server.py`
