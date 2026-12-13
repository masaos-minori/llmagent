## Goal
- Replace the two tests that pin the fail-open behavior with tests of the attach-time refusal, and update the module
  docstring so it no longer describes an inert boundary (REQ-003; AC-1, AC-2, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `TestInertUntilCanonicalSet` (lines 176-190), `TestImportFallbackKeepsBoundaryInert` (lines 244-270), the
  `importlib` import at line 16, the docstring at lines 1-12, and two new test classes in
  `tests/mcp_servers/test_server_idempotency_boundary.py`.
- Out of scope: the real-set sweep, the keyed, keyless read-only, whitespace-key, authentication-first, and
  per-app registration tests.

## Assumptions
- The two classes are the only places the fail-open behavior is asserted, and no document or ADR cites them by name
  (`rg`, Plan Background), so removing them breaks no citation.
- The refusal happens before registration, so the test asserts the exception and that the app's middleware list is
  empty rather than a response status.
- Step 3b correction (adversarial verification, 20261213): `importlib` is not used in this module only for the
  reload-based test. The top-level import (line 17, not 16) is also used by `TestBoundaryRegisteredOnEveryApp` at
  lines 306 and 316, so it stays; only the class-local `import importlib as _real_importlib` inside the removed class
  goes away. The two classes are at lines 178-188 and 238-266 at execution time.

## Design decisions
- Keep the replacement tests patching the module attribute with `monkeypatch` rather than reloading the module, so no
  test leaves `shared.tool_constants` or the server module in a changed state (Plan Risks mitigation).
- Assert both shapes of the failure: an empty set and a missing value, since the requirement names both.

## Alternatives considered
- Keeping the fallback test and asserting the raise inside it: rejected, the fallback no longer exists, so the test
  would be testing a path the module no longer has.

## Implementation
### Target file
`tests/mcp_servers/test_server_idempotency_boundary.py`

### Procedure
- Remove `TestInertUntilCanonicalSet` (lines 176-190) and `TestImportFallbackKeepsBoundaryInert` (lines 244-270), and
  remove the `importlib` import at line 16 with them.
- Add `TestRefusalWhenSetIsEmptyOrMissing` (new):
  - `test_empty_set_is_refused_at_attach_time` (new): patch the module attribute to `frozenset()`, assert
    `pytest.raises(RuntimeError)` whose message names `ALL_SIDE_EFFECTING_TOOLS`, and assert the app built through
    `server_module.attach_auth_middleware` registers no middleware;
  - `test_missing_value_is_refused_at_attach_time` (new): patch the module attribute to `None` and assert the same
    refusal.
- Add `test_gate_still_rejects_when_the_set_is_provided` (new) in the same class: patch the attribute to the
  controlled `_SIDE_EFFECTING` set and assert a keyless side-effecting call is still rejected with 422, which is the
  assertion that the removed short circuit does not open the gate.
- Reword the docstring (lines 1-12): remove the sentence about the test that locks the empty-set fast path, and state
  that the boundary refuses to attach when the canonical set is empty.

### Method
- Reuse the module's `_build_app` and `_client` helpers; the no-middleware assertion reads
  `app.user_middleware` rather than a private structure.
- Step 3b correction: `_build_app` calls `attach_auth_middleware` inside itself, so it cannot build an app for a
  refusal test — the raise happens inside the helper. The refusal tests build a bare `FastAPI()` app, call
  `server_module.attach_auth_middleware` inside `pytest.raises`, and then read `app.user_middleware` on that same app.

### Details
- Do not change the real-set sweep, which reads the unpatched constant and is the check that the direct import
  resolves the same object.

## Compatibility considerations
- Row 1 must land in the same commit; with the fallback in place the new tests fail.
- `tests/integration/test_production_security_regression.py` builds an app through the real
  `attach_auth_middleware` and must still pass.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_server_idempotency_boundary.py -q`
- `uv run pytest tests/mcp_servers tests/integration/test_production_security_regression.py -q`
- `uv run ruff format --check tests/mcp_servers/test_server_idempotency_boundary.py`,
  `uv run ruff check tests/mcp_servers/test_server_idempotency_boundary.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`

## Completion criteria
- The two fail-open classes are gone; the refusal tests pass for an empty set and a missing value; the real-set sweep,
  the keyed, keyless read-only, whitespace-key, and authentication-first tests still pass.

## Out of Scope
- A test for the set's membership, which `tests/mcp_servers/test_tool_schema_contract.py` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the two fail-open classes and the `importlib` import | Completed | — | 20261213-115851 | Files: tests/mcp_servers/test_server_idempotency_boundary.py; stale check clean before execution; the two fail-open classes removed (178-188, 238-266). The top-level importlib import stays: it is used by TestBoundaryRegisteredOnEveryApp (lines 306, 316), so only the class-local import went with the deleted class |
| 2 | Add the refusal tests and reword the docstring | Completed | — | 20261213-115851 | TestRefusalWhenSetIsEmptyOrMissing added in place of the first removed class: empty frozenset, missing value, and the provided-set 422 assertion; docstring reworded. The refusal tests build a bare FastAPI app because _build_app calls attach inside itself |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-115851 | 20261213-120520 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, legacy memory fence enumerations, unrelated to this batch), 19631 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (the fail-open pins replaced by refusal tests)
- **Source issue**: issues/20261211-103014_mcpgate001_keyless-gate-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182237_mcpgate001_keyless-gate-fail-closed.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012122
- **Related target files**: `tests/mcp_servers/test_server_idempotency_boundary.py`
