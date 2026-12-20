## Goal
- Remove the fail-open path of the MCP idempotency-key gate: import the canonical side-effect set directly and refuse to attach the gate (a startup failure) when the set is empty, so a renamed, removed, or emptied constant can no longer disable the key requirement.

## Priority
Medium

## Scope
- **In-Scope**: the import of `ALL_SIDE_EFFECTING_TOOLS` in `scripts/mcp_servers/server.py`, the removal of the `importlib` fallback, the request-time short circuit, and the startup "inert" warning, a construction-time refusal in `attach_auth_middleware` when the set is empty, and the replacement of the tests that pin the fail-open behavior.
- **Out-of-Scope**: the membership of the side-effect set and `scripts/mcp_servers/dispatch.py`; the keyless config gate of the dedup layer; authentication ordering, the 422 response, and keyless read-only calls; dedup and retry policy; any documentation change.
- **Dependencies**: None required. The audit-backed reconciler Plan (audout002) also edits `scripts/mcp_servers/server.py`, in the server bootstrap and not in the gate; the two need no order.

## Background
- `scripts/mcp_servers/server.py` resolves the set through `importlib.import_module` and `getattr(..., None)` with an `ImportError` fallback to `None` (lines 40-53). The middleware returns `call_next` when the set is falsy (lines 183-184), and `attach_auth_middleware` logs "idempotency-key boundary inert" when it is (lines 206-213) (Explicit in code).
- The set is the non-empty union in `scripts/shared/tool_constants.py` (definition at line 216). `dispatch.py`, `scripts/agent/tool_policy.py`, `scripts/agent/tool_call_identity.py`, and `scripts/shared/http_transport.py` import it directly with no fallback (Explicit in code).
- There is no `create_app` factory: ten server modules call `attach_auth_middleware` at import time, so a construction failure is an import-time failure of the server module, the same visibility as `require_auth_token` (Explicit in code).
- Two tests pin the fail-open behavior: `TestInertUntilCanonicalSet` (the set patched to `None`) and `TestImportFallbackKeepsBoundaryInert` (a meta-path blocker forces the `ImportError` branch and reloads the module), and the module docstring mentions the empty-set fast path. Every other test patches the module attribute to a non-empty set, which works with a direct import. No other test module patches the constant; no document or ADR cites these test classes (Explicit in tests, `rg`).
- `importlib` is used in `server.py` only for this fallback (Explicit in code).
- No bypass is reproduced today: the constant exists, so the path is latent, not exploitable (Derived from confirmed evidence).

## Problem
If the constant is renamed, removed, or emptied by a later refactor, every MCP server starts normally and accepts keyless side-effecting calls, with only a startup warning, and a test documents that as intended behavior.

## Reason for Change
The fallback exists only for an ordering problem between two earlier Issues that no longer applies. A fail-open default on a security gate invites silent regression.

## Implementation Intent
Import the set like every other consumer. Refuse to attach the gate when the set is empty, raising a `RuntimeError` that names the set, the way `require_auth_token` refuses an empty token. Drop the request-time short circuit and the warning block. Keep everything else in the middleware unchanged, and replace the two pinning tests with tests of the refusal.

## Requirements
- `REQ-001`: `scripts/mcp_servers/server.py` MUST import `ALL_SIDE_EFFECTING_TOOLS` from `shared.tool_constants` directly, with no `importlib`, `getattr`, or `ImportError` fallback and no second hardcoded list.
- `REQ-002`: `attach_auth_middleware` MUST raise a `RuntimeError` that names the set when it is empty or not a set, before registering any middleware, and the middleware MUST NOT skip the gate when the set is empty.
- `REQ-003`: The tests MUST replace the two fail-open pins with tests that assert the refusal for an empty set and for a missing value, keep the real-set sweeps, and keep the keyless read-only, whitespace-key, and authentication-first behavior unchanged.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Import the set directly, refuse an empty set at attach time, remove the short circuit, the warning, and the `importlib` import | The fallback, the short circuit, and the warning keep the gate open when the set is absent | REQ-001, REQ-002; AC-1, AC-2 | Fallback lines 40-53, short circuit lines 183-184, warning lines 206-213, `importlib` import line 17 and its only other use at line 48 (checked in Step 3) | `tests/mcp_servers/test_server_idempotency_boundary.py` | Verified |
| `tests/mcp_servers/test_server_idempotency_boundary.py` | Replace `TestInertUntilCanonicalSet` and `TestImportFallbackKeepsBoundaryInert` with refusal tests and update the module docstring | Both classes assert the fail-open behavior | REQ-003; AC-1, AC-2, AC-3 | The two classes at lines 176-190 and 244-270, the docstring at lines 1-12 (checked in Step 3) | `tests/mcp_servers/test_server_idempotency_boundary.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_constants.py` | Defines the non-empty set the server imports | REQ-001 |
| `scripts/mcp_servers/dispatch.py` | A consumer that imports the set directly; shows the pattern | REQ-001 |
| `tests/integration/test_production_security_regression.py` | Builds an app through the real `attach_auth_middleware` in a subprocess; must still pass | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-002, REQ-003): With the set empty or missing, `attach_auth_middleware` raises a `RuntimeError` that names the set and registers no middleware.
- `AC-2` (REQ-001, REQ-002): `server.py` has no `importlib` fallback, no empty-set short circuit, and no "inert" warning.
- `AC-3` (REQ-003): The real-set sweeps, the keyed, keyless read-only, and whitespace-key tests, and the authentication-first tests still pass: `uv run pytest tests/mcp_servers/test_server_idempotency_boundary.py -q`, the MCP server tests, and `tests/integration/test_production_security_regression.py`.

## Tests
- `REQ-001`, `REQ-002`: tests that patch the module attribute to an empty frozenset and to `None` and assert the `RuntimeError` on `attach_auth_middleware` and that no middleware is registered.
- `REQ-003`: the existing real-set sweeps and the keyed, read-only, whitespace, and auth-first tests unchanged.

## Documentation Impact
N/A: `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` already states that the shared boundary rejects a keyless side-effecting call; no document describes the fallback or the "inert" state (`rg`, checked in Step 3).

## Assumptions
- All ten servers that call `attach_auth_middleware` already see the non-empty real set, so none fails at import after the change (Explicit in code: the set is a union of non-empty constants; confirmed by the existing real-app sweep and the integration regression test, which the Validation plan reruns).
- The failure is raised at attach time rather than at request time because the callers are import-time module code (the decision recorded in the Issue); a request-time refusal is not added.
- Overlap judgment (Step 8b), compatible: the audit-backed reconciler Plan (audout002) also targets `scripts/mcp_servers/server.py`, in the server bootstrap inside `MCPServer.run_http`; this Plan changes the module top and `attach_auth_middleware`. The two edits are written against the file as it is at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any other module builds an app through `attach_auth_middleware` with a patched empty set | Only this test module patches the constant (`rg`); other callers are the real servers | The Validation plan reruns the MCP server tests and the integration regression test | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | High: every MCP server attaches this gate at import | 11 | High (98% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_server_idempotency_boundary.py` | Modify | Low: test module | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- **Failure point.** Alternatives: fail at attach time (chosen: import-time failure of the server module, visible at startup, the same pattern as `require_auth_token`), or answer side-effecting requests with a refusal (rejected: it keeps a server running with a broken gate). Compatibility: the real set is non-empty, so the ten servers are unaffected.
- **Predictable fallout check**: module size gate — `server.py` is 24355 B and shrinks: not affected. Pinned counts: the sweeps parametrize over the real set and have no fixed count: not affected. Skill sizes, tool inventory, and generated blocks: not affected. The removed `importlib` import must not leave an unused import (ruff).
- **Validation quality baseline** (Step 5, Path A, `scripts/mcp_servers/server.py`): `radon cc -s -n C` reports `MCPServer.run_http` (C, 11) only; `vulture --min-confidence 80` reports only protocol-parameter findings (`middleware_type`, `name`, `context`); `bandit` reports no finding. None is introduced here. The diff-cover baseline is `N/A: no changed lines before implementation`; the implementation diff must reach the 90% threshold of `rules/toolchain.md` section 7.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Make the gate fail closed**
   - [ ] Import the set directly, add the attach-time refusal, and remove the short circuit, the warning, and the `importlib` import in `scripts/mcp_servers/server.py` (REQ-001, REQ-002)
   - [ ] Replace the two fail-open test classes with refusal tests and update the docstring in `tests/mcp_servers/test_server_idempotency_boundary.py` (REQ-003)
2. **Phase 2: Deployment and verification**
   - [ ] Run the validation sequence, the MCP server tests, and `tools/run_validation_gates.py`; hand off to `skills/deploy/SKILL.md` once the change is committed and pushed (deploying is the user's decision) (REQ-001 to REQ-003; both rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/server.py` | Unit | `uv run pytest tests/mcp_servers/test_server_idempotency_boundary.py -q` | Refusal tests and real-set sweeps pass |
| MCP servers | Unit and integration | `uv run pytest tests/mcp_servers tests/integration/test_production_security_regression.py -q` | Every real server app still builds and rejects a keyless call |
| Changed Python files | Static | `uv run ruff format --check <files>`, `uv run ruff check <files>`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit -r scripts/ -c pyproject.toml -ll` | No new finding |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Gates pass; diff-cover above 90% on changed lines |

## Risks
- **Risk**: A server module fails to import after the change if the set were ever empty → **Mitigation**: that is the intended refusal; the real set is non-empty and the real-app sweep plus the integration regression test run in the Validation plan.
- **Risk**: A test that reloads `mcp_servers.server` leaves the module in a changed state → **Mitigation**: the reload-based test is removed; the replacement tests patch the attribute with `monkeypatch`, which restores it.
- **Risk**: The gate depends on a set whose own comment calls it a drift detector → **Mitigation**: out of scope; `tests/mcp_servers/test_tool_schema_contract.py` pins the agreement between declared side effects and the set.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the gate fail closed (`scripts/mcp_servers/server.py`, `tests/mcp_servers/test_server_idempotency_boundary.py`) | Completed | — | 20261213-120727 | procedure documents generated |
| 2 | Deployment hand-off and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-012122_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-012122_02_tests_mcp_servers_test_server_idempotency_boundary.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-103014_mcpgate001_keyless-gate-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-182237
- **Evidence revision**: ff365013181b75e8f958d3f8d9fb21706ecf6a28
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_server_idempotency_boundary.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; scripts/mcp_servers/server.py lines 40-53 (Step 3) | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_server_idempotency_boundary.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Acceptance Criteria; server.py lines 183-184 and 206-213 (Step 3) | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_server_idempotency_boundary.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes; tests/mcp_servers/test_server_idempotency_boundary.py lines 176-270 (Step 3) | `tests/mcp_servers/test_server_idempotency_boundary.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/test_server_idempotency_boundary.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-012122 -->
