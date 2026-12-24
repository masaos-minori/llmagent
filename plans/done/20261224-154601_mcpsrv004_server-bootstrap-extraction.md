## Goal
- Extract the 10-step ordered bootstrap of `run_http` in `scripts/mcp_servers/server.py` into a `_bootstrap_services` helper returning a small typed bundle, move `_LoopbackVerifyingServer` to module level, and reduce `run_http` to an ordered call list — with the step order, the docstring's requirement citations, the fail-fast `SystemExit` propagation, and the lazy imports all unchanged.

## Priority
Low

## Scope
- **In-Scope**:
  - Add a `_bootstrap_services` helper (and a small bundle type) in `scripts/mcp_servers/server.py` owning bootstrap steps 2-9 (config isolation through preview-capability metadata; the loopback check stays in `run_http` per `Assumptions`), with the 8 non-uvicorn lazy imports moving into it unchanged (the uvicorn import destination is settled under `Design` decision 2).
  - Move `_LoopbackVerifyingServer` (verified nested at line 442) to module level.
  - Reduce `run_http` to the ordered call list: bootstrap → uvicorn config → server run with the verifying server, keeping the `server.run()` SystemExit/KeyboardInterrupt handling and the `sys.exit(1)` follow-up verbatim.
- **Out-of-Scope**:
  - The bootstrap step order, the posture gate (`_enforce_startup_posture_gate`), the loopback policy, and each step's governing-requirement semantics.
  - `attach_auth_middleware` (94 lines) — separate concern per the Issue.
  - `scripts/eventbus/app.py`, which carries its own independent `_LoopbackVerifyingServer` copy (verified: `scripts/eventbus/app.py:277`); the integration test's docstring records that Event Bus and MCP servers are independently validated with no shared helper module — do not share or migrate it.
  - New tests: the Issue's conditional "add a direct unit test only if it is cheap" does not trigger — all three refusal paths are already pinned by direct `run_http()` calls (`Background`), so adding one is not a cheap increment but a duplicate.
  - `docs/` changes (the Issue records none).
- **Dependencies**: N/A: none — no open Issue or in-flight Frozen Plan targets `scripts/mcp_servers/server.py` (verified: the mcpsrv001 and mcpsrv002 plans of this batch target `audit.py`, the server wrappers, and `git_server.py`; the mcphealth001 plan targets one test file).

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-5 (`Confirmed by repository evidence`, `checked in Step 2`).
- AST scan: `run_http` spans lines 326-479 = 154 lines; the docstring (lines 327-355) enumerates the 10 bootstrap steps with per-step requirement citations (mcpdl003 REQ-001, ADR-004, mcpdl004, audout002 REQ-004/005, auditsql003 REQ-009, mcp001, and others) (`Confirmed by repository evidence`, `checked in Step 2`).
- 9 lazy import statements verified inside the body at lines 356 (uvicorn), 364 (shared.config_loader), 391 (shared.mcp_dedup), 393-394 (audit_reconciler, control_api), 398 (dispatch), 404 (execution_context), 411 (mcp_call_state_contract), 413 (control_api again, `configure_control`) (`Confirmed by repository evidence`, `checked in Step 2`).
- `_LoopbackVerifyingServer(uvicorn.Server)` is nested at line 442 and used once at line 468; `scripts/eventbus/app.py:277` carries a separate copy (`Corrected against repository evidence` vs the Issue's single-module framing, `checked in Step 2`).
- The fail-fast contract is documented at lines 333-336: the loopback check, config isolation, and posture gate all run before the `try` below, so a gate `SystemExit` intentionally propagates uncaught before any socket is created (`Confirmed by repository evidence`, `checked in Step 2`).
- Issue's Problem claim "Testing requires subprocess starts because the bootstrap is not separable" is wrong: every startup test calls `run_http()` directly — `tests/mcp_servers/test_posture_gate_start_path.py:72,84,110,129,157` (monkeypatched module attributes), `tests/mcp_servers/test_config_isolation_fail_closed.py:59,88,112` (direct `pytest.raises` on `run_http()`), and `tests/integration/test_production_security_regression.py:134` (direct `_WildcardBoundServer().run_http()`); no test starts a subprocess for these paths (`Corrected against repository evidence`, `checked in Step 2`).
- The three refusal paths the Issue's UQ2 asks about are therefore already directly pinned: non-loopback host — `test_production_security_regression.py:134` (`ValueError`, `match="non-loopback address"`); falsy own config — `test_config_isolation_fail_closed.py:60` (`ConfigIsolationError`, `match="Config Isolation: own_config_file is falsy"`); empty server key — `test_config_isolation_fail_closed.py:112` (`match="declares no server_key"`); plus the missing-file path at `:88` (`ConfigMissingError`) (`Confirmed by repository evidence`, `checked in Step 2`). This resolves UQ2: a new direct test would duplicate existing pins, so per the Issue's own condition it is skipped.
- `tests/mcp_servers/test_mcp_server_base.py:557-570` (`TestStartupOverride`) drives the real nested class through `run_http()` by stubbing `uvicorn.Server.run`/`main_loop`/`capture_signals` — it never imports the nested class by name, so moving it to module level breaks no code; the class docstring at `:559` and `tests/mcp_servers/lifespan_fixtures.py:5` call it "a local class inside run_http()", which becomes stale prose only (not a pin) (`Confirmed by repository evidence`, `checked in Step 2`).
- `scripts/mcp_servers/server.py` is 519 lines / 23516 B (plan-time 23518 B; commit `b1936bee2` applied the Python 3.14 `except` format at line 169, removing two parentheses — outside every cited range); the helper re-shuffles existing body lines and adds a small bundle type (~30 lines), staying far under the 32768 B module-size gate (`Confirmed by repository evidence`, `checked in Step 2`; size re-verified at the evidence-revision HEAD).
- No dataclass or NamedTuple exists in `server.py` or `health_response.py` today (verified by grep): the bundle type's shape is an open choice, resolved in `Assumptions` (resolves UQ1).

## Problem
One method carries the entire server startup sequence: 10 ordered steps, 9 lazy imports, and a nested class. The order is load-bearing (the posture gate must run before the dedup store opens; the loopback check must run before anything opens), but it is only visible as a linear 154-line body, and the startup seam is not separable for unit-level reuse or review.

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The extraction improves readability and gives the bootstrap a typed seam, per the report's recommendation to address it when the file is next touched.

## Implementation Intent
- Extract the ordered bootstrap into `_bootstrap_services(...)` returning a small bundle of the built services (store handle, control config, audit client, dispatch configuration are configured through the module-level `configure_*` seams); the exact bundle fields are settled in the implementation procedure (see `Assumptions` for the UQ1 resolution).
- Move `_LoopbackVerifyingServer` to module level unchanged (body, docstring, and the single construction site).
- Keep the lazy imports lazy: the 8 config/store-touching imports move into `_bootstrap_services` and stay lazy. The uvicorn import is the one exception, forced by AC-1: the module-level `_LoopbackVerifyingServer` resolves its `uvicorn.Server` base when its class statement executes, so `import uvicorn` moves to module level and the local import in `run_http` is removed as redundant (rationale and measurements in `Design` decision 2).
- `run_http` becomes the ordered call list documented in its docstring: check host → bootstrap → start uvicorn with the verifying server; the `server.run()` SystemExit logging-and-reraise, the `KeyboardInterrupt` path, and the `if not server.started: sys.exit(1)` follow-up stay verbatim in `run_http`.
- Keep the docstring's 10-step list and per-step requirement citations verbatim (the citations move with the steps' semantics, but the Issue's AC-2 pins the list inside `run_http`'s docstring as the operator-facing contract).

## Requirements
- `REQ-001`: Add the bootstrap helper and the bundle type in `scripts/mcp_servers/server.py`; move `_LoopbackVerifyingServer` to module level; reduce `run_http` to the ordered call list (loopback check, bootstrap, uvicorn startup).
- `REQ-002`: Behavior preservation: the 10-step order, each step's semantics, the fail-fast `SystemExit` propagation (gate exits uncaught before any socket or store opens), the error messages, the exit codes, the docstring's step list and requirement citations, and the lazy-import deferral MUST NOT change (the uvicorn import is the one recorded exception, forced by AC-1's module-level class — see `Design` decision 2); no test file is edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: add the `_bootstrap_services` helper and bundle type; move `_LoopbackVerifyingServer` (nested at line 442) to module level; reduce `run_http` (lines 326-479) to the ordered call list keeping the docstring contract and the `server.run()` exception handling verbatim | The 154-line method carries 10 ordered steps, 9 lazy imports, and a nested class; the order is load-bearing but only visible as a linear body | `REQ-001`, `REQ-002`, `AC-1`, `AC-2`, `AC-3` | AST: `run_http` 326-479 = 154 lines; 9 lazy imports at lines 356-413; nested class at 442, used once at 468; module 519 lines / 23518 B (`checked in Step 2`) | `tests/mcp_servers/test_mcp_server_base.py`; `tests/mcp_servers/test_posture_gate_start_path.py`; `tests/mcp_servers/test_posture_gate_characterization.py`; `tests/mcp_servers/test_config_isolation_fail_closed.py`; `tests/mcp_servers/test_config_isolation_import.py`; `tests/integration/test_production_security_regression.py` (wildcard pin) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Pins the own-config and server_key refusal messages through direct `run_http()` calls (lines 60, 88, 112); proves the fail-fast error contract the extraction must preserve byte-for-byte | `scripts/mcp_servers/server.py`, `REQ-002` |
| `tests/mcp_servers/test_mcp_server_base.py` | `TestStartupOverride` (lines 557-610) drives the real loopback-verifying class through `run_http()` with stubbed uvicorn internals; the module-level move must keep this driver working unmodified | `scripts/mcp_servers/server.py`, `REQ-002` |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Pins the gate `SystemExit` propagation and the store-not-opened invariant through direct `run_http()` calls (lines 72, 110); the load-bearing gate-before-store order is its subject | `scripts/mcp_servers/server.py`, `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `run_http` is shorter than 154 lines (AST-measured at implementation time) and contains no bootstrap logic beyond the ordered calls; `_LoopbackVerifyingServer` is defined at module level in `scripts/mcp_servers/server.py`.
- `AC-2` (`REQ-002`): the docstring's 10-step list and per-step requirement citations are preserved in `run_http` (steps and citations unchanged; verified by reading the diff of the docstring).
- `AC-3` (`REQ-002`): the startup test suite passes without modification — baseline: `152 passed, 1 warning in 17.10s` for the five `tests/mcp_servers/` startup files plus the wildcard pin — and `uv run python tools/run_validation_gates.py` passes; `git diff --stat tests/` is empty.

## Tests
- Behavior lock (`REQ-002`): `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/test_config_isolation_fail_closed.py tests/mcp_servers/test_config_isolation_import.py -q` passes without modification — baseline at plan time: `152 passed, 1 warning in 17.10s` at HEAD `d33c7f0b6`.
- Loopback refusal pin (`REQ-002`): `uv run pytest tests/integration/test_production_security_regression.py -q -k wildcard` passes — baseline: `1 passed, 8 deselected`.
- New tests (`REQ-002`): none — the Issue's conditional is resolved as "skip" because all three refusal paths are already directly pinned (`Background`); adding one would duplicate existing pins.
- Type and lint (`REQ-002`): `uv run mypy scripts/mcp_servers/server.py` (baseline: `Success: no issues found in 1 source file`) and `uv run ruff check scripts/mcp_servers/server.py` (baseline: `All checks passed!`) pass.
- Full gates (`REQ-002`): `uv run python tools/run_validation_gates.py` passes (Issue Testing Expectations).

## Documentation Impact
N/A: internal refactor; the Issue records no `docs/` change. The 10-step docstring stays in the code as the operator-facing contract.

## Assumptions
- Bundle shape (resolves the Issue's UQ1, which delegated it to "what the uvicorn-startup step needs"): a frozen dataclass. Rationale: the uvicorn step needs nothing mutable from the bundle — `app_module`/`http_host`/`http_port` are instance attributes and every `configure_*` call is a module-level side-effect seam — so the bundle's role is a typed seam for review and future test reuse, which argues for an immutable typed record over a plain dict; a NamedTuple adds tuple-iteration semantics no caller needs. Exact field list is settled in the implementation procedure from what the helper actually observes; a field-free bundle (recording only success) is acceptable if nothing is worth carrying.
- Stale test prose: moving the class to module level makes two test docstrings inaccurate (`tests/mcp_servers/test_mcp_server_base.py:559` "The override is a local class inside run_http()" and `tests/mcp_servers/lifespan_fixtures.py:5`); they are prose, not pins — neither test asserts on the class's scope, both keep passing unmodified, and the Issue's AC-3 forbids test edits, so the staleness is recorded rather than fixed here.
- The loopback host check (step 1) stays in `run_http` rather than inside the bootstrap helper: the Issue's Implementation Intent lists `run_http`'s shape as "check host → bootstrap → start uvicorn", and the integration test's docstring (`test_production_security_regression.py:114-119`) records the design that the host check validates `MCPServer.http_host` directly in `run_http()`; moving it into the helper would still satisfy the order but contradicts the Issue's stated end-shape. The refusal behavior is identical either way.
- Event Bus's `_LoopbackVerifyingServer` copy stays: the same integration test records that the two modules are independently validated with no shared helper; sharing the moved class across modules would be a new coupling the Issue does not ask for.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Medium — `MCPServer.run_http` is the startup path of every MCP server built on this base, but the change is order-preserving line movement; the startup sequence is locked by the 152-test suite plus the wildcard-bind integration pin, and the fail-fast contract by the posture-gate and config-isolation tests | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |

## Design
1. **Helper and bundle**: `_bootstrap_services(self, own_data_or_loader_state)` (exact signature settled in the implementation procedure) owns bootstrap steps 2-9 in order: config isolation and own-config load, server-key check, posture gate, dedup validation and store open, control-plane configuration, reconciliation-policy configuration and reconciler registration, audit-client build and binding, retry-policy metadata, preview-capability metadata. It returns the bundle (frozen dataclass per `Assumptions`). The 8 non-uvicorn lazy imports move into the helper unchanged; the `uvicorn` import destination is settled under decision 2 (it is used only for `uvicorn.Config` in `run_http`).
2. **Module-level verifying server**: `_LoopbackVerifyingServer(uvicorn.Server)` moves out verbatim (body and docstring unchanged) to module level; its single construction site at the uvicorn step stays in `run_http`. The base-class reference resolves when the module-level class statement executes, so AC-1's module-level placement forces a module-level `import uvicorn`; the recorded fallback (keeping the class nested where the base is available) contradicts AC-1 and is rejected. Measured cost: `uvicorn` is absent from `server.py`'s import graph today (`-X importtime` scan), and the measured marginal import is ~26 ms once per process — net-zero for production consumers, which import `uvicorn` at `run_http` anyway; the local `import uvicorn` in `run_http` is then removed as redundant (ruff F811 flags the redefinition). The 8 config/store-touching lazy imports keep their deferral inside the helper. Settled in the implementation procedure.
3. **run_http end-shape**: `run_http` = docstring (verbatim 10-step list) → loopback host check → `_bootstrap_services(...)` → `uvicorn.Config` → `_LoopbackVerifyingServer(config=config)` → `try: server.run()` with the existing SystemExit logging-and-reraise, KeyboardInterrupt path, and `if not server.started: sys.exit(1)` — all verbatim.
4. **Predictable fallout check** (recorded per `skills/issue-to-plan/workflow-edge.md` Step 3): module size — 23518 B plus roughly 30 lines of net additions, far under the 32768 B gate, no split row; skill size — not affected (no instruction file changes); pinned counts — no test imports the nested class by name and no AST shape pin targets `run_http` (verified in `Background`); two test docstrings go stale (recorded in `Assumptions`, not pins); tool inventory — not affected (no `tools/*.py` added or removed); generated blocks — not affected (no generated-reference domain changed).

## Implementation steps
1. **Phase 1: Extract the bootstrap**
   - [ ] Add the bundle type and `_bootstrap_services` to `scripts/mcp_servers/server.py` per `Design` decisions 1-2, moving steps 2-9 and the 8 non-uvicorn lazy imports verbatim; keep the step comments and their requirement citations intact (`REQ-001`; `scripts/mcp_servers/server.py`)
   - [ ] Move `_LoopbackVerifyingServer` to module level and reduce `run_http` to the ordered call list per `Design` decision 3, keeping the docstring's 10-step list verbatim and the `server.run()` exception handling verbatim (`REQ-001`, `REQ-002`; `scripts/mcp_servers/server.py`)
   - [ ] Run the startup lock suite, the wildcard pin, mypy, and ruff; stop and report if the extraction changes any observable startup behavior (Issue AI Implementation Instruction) (`REQ-002`; `scripts/mcp_servers/server.py`)
2. **Phase 2: Validation and gates**
   - [ ] Run `uv run python tools/run_validation_gates.py` and the diff-cover sequence from the Validation plan; verify AC-1 by AST-measuring `run_http` (< 154 lines) and locating the class at module level, AC-2 by diffing the docstring, AC-3 by confirming `git diff --stat tests/` is empty (`REQ-002`; all rows)

### Release units
N/A: no release unit — Phase 1 lands the complete single-file change with its validation; Phase 2 is validation only.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/server.py` (startup lock) | Unit | `uv run pytest tests/mcp_servers/test_mcp_server_base.py tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/test_config_isolation_fail_closed.py tests/mcp_servers/test_config_isolation_import.py -q` | 152 tests pass without modification | `152 passed, 1 warning in 17.10s` (run at plan time, HEAD `d33c7f0b6`) |
| `scripts/mcp_servers/server.py` (loopback refusal pin) | Integration | `uv run pytest tests/integration/test_production_security_regression.py -q -k wildcard` | the wildcard-bind refusal passes unmodified | `1 passed, 8 deselected in 0.30s` (run at plan time) |
| Changed `scripts/` lines (the single row) | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml -q` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ≥90% of changed `scripts/` lines covered; total `scripts/` coverage not below the CI floor (95%) | at plan time: no `scripts/` change in the working tree; the recorded diff-cover run reports `No lines with coverage information in this diff`; full-suite coverage total 97% |
| `scripts/mcp_servers/server.py` (AC-1) | Static check | AST line count of `run_http` (the `ast.AsyncFunctionDef`/`ast.FunctionDef` scan used in `Background`) and a module-level `ClassDef` scan | `run_http` shorter than 154 lines; `_LoopbackVerifyingServer` is a module-level class | `run_http` 154 lines (326-479) with the class nested at 442 (AST-measured at plan time) |
| Type and lint gates | Static check | `uv run mypy scripts/mcp_servers/server.py` and `uv run ruff check scripts/mcp_servers/server.py` | pass | `Success: no issues found in 1 source file` and `All checks passed!` (run at plan time) |
| Full gate suite (AC-3) | Validation | `uv run python tools/run_validation_gates.py` | pass | Not run on host as a standalone step at plan time: the full-suite coverage run above is its superset evidence (only the 2 known baseline failures in `tools/known_test_failures_baseline.txt` scope); hand off to the implementation phase |

## Risks
- **Risk**: moving the class to module level forces a module-level `uvicorn` import and widens import cost for every consumer of `server.py`, violating the lazy-import constraint → **Mitigation**: `Design` decision 2 records the settle-at-procedure rule and the fallback; the baseline startup tests import `server.py` transitively and would surface an import regression in Phase 1.
- **Risk**: the extraction reorders or drops a step's comment/citation (the step semantics are load-bearing) → **Mitigation**: `Design` decision 3 moves steps verbatim; the posture-gate tests pin the gate-before-store order (`test_posture_gate_start_path.py:99-129`), the config-isolation tests pin the refusal messages, and AC-2 pins the docstring list.
- **Risk**: the bundle design grows speculative fields ("what might a caller need") → **Mitigation**: `Assumptions` fixes the bundle's role as a typed seam with a field-free bundle acceptable; the implementation procedure settles fields from what the helper actually observes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the bundle and `_bootstrap_services`; move the class to module level; reduce `run_http` to the ordered call list; run the startup lock suite, wildcard pin, mypy, ruff | In Progress | — | — |  |
| 2 | Run the full validation gates and the diff-cover sequence; verify AC-1/AC-2/AC-3 | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-000158_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-141759_mcpsrv004_server-bootstrap-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-154601
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `scripts/mcp_servers/server.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes: add the bootstrap helper and the bundle type, move the nested class to module level, reduce run_http to the ordered call list | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/integration/test_production_security_regression.py` | Explicit in issue |
| REQ-002 | Issue Constraints: behavior-preserving — 10-step order, fail-fast SystemExit, lazy imports, error messages, exit codes, docstring citations unchanged | `scripts/mcp_servers/server.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/integration/test_production_security_regression.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000158 -->
