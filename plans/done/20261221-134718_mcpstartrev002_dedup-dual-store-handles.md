## Goal
Give each MCP server process one dedup store handle: `run_http` injects the dispatcher's handle into `configure_control` instead of letting the control plane open a second connection to the same store file, and the single-handle rule is stated in `control_api`'s docstrings and pinned by a handle-count test.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/mcp_servers/control_api.py` (`configure_control` takes the store handle instead of `DedupStoreConfig`; module docstring and `created_epoch_for` docstring state the single-handle rule; unused `open_dedup_store` / `DedupStoreConfig` imports removed); `scripts/mcp_servers/server.py` (`run_http` passes the handle from the existing read-only accessor `dispatch.dedup_store_and_config()`); `tests/mcp_servers/test_call_state_api.py` (`_setup` passes the injected handle, new handle-count and no-handle tests); `tests/integration/conftest.py` (`_CONTROL_API_CHILD_SCRIPT` opens the handle and injects it, consumer scan finding beyond the Issue's target list).
- **Out-of-Scope**: no shutdown/atexit close hook (the Issue's alternative shape; see Unknowns); `DedupStore` classification and lease semantics; `config/*_mcp_server.toml` `db_path` values; cross-process lease contention; bootstrap ordering relative to the posture gate (`issues/done/20261221-035104_mcpstartrev003_store-init-before-gate.md` — no reorder here); `scripts/mcp_servers/dispatch.py` (no change, see Background); `tests/integration/test_call_state_matrix_across_processes.py` (its children call `open_dedup_store` directly, not through `configure_control`).
- **Dependencies**: `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` (landed) — the eager bootstrap that introduced the second handle and the dedicated control token; `issues/done/20261107-132027_mcpstartup002_dedup-init-fail-open.md` (landed) — the fail-closed `configure_dedup` start-state propagation preserved by this plan.

## Background
Verified at current source (Step 2):
- `run_http` calls `configure_dedup(dedup_cfg)` (`scripts/mcp_servers/server.py:384`) then `configure_control(control_token, dedup_cfg, self.server_name)` (`:405`). `configure_dedup` opens `scripts/shared/mcp_dedup.py` store (`scripts/mcp_servers/dispatch.py:208`); `configure_control` opens a second one (`scripts/mcp_servers/control_api.py:87`). The Issue is correct.
- No close hook exists: `DedupStore.close()` (`scripts/shared/mcp_dedup.py:357`) is called by tests only; `rg "atexit" scripts/` returns nothing. Correct.
- Adversarial correction (Problem overstatement): "cross-connection visibility between the control plane and the dispatcher inside the same process" is a consequence, not a defect — committed writes are visible across connections under WAL; the observable difference is that reads currently run on a second connection while the dispatcher writes on the first. Sharing one handle makes control reads run on the dispatcher's connection, which is already `check_same_thread=False` and guarded by `threading.Lock` (`scripts/shared/mcp_dedup.py:157`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84`), so sharing is safe; the change is that control reads can now serialize behind a dispatcher `BEGIN IMMEDIATE` write on the same lock.
- Adversarial correction (target-file size): `scripts/mcp_servers/dispatch.py` needs no change. The injection route uses the existing read-only accessor `dedup_store_and_config()` (`scripts/mcp_servers/dispatch.py:255-262`), which never mutates or logs, unlike `_dedup_context()` (`:235-253`) that records the `not_configured` audit start state. `scripts/shared/mcp_dedup.py` is reference-only (`close`, the "no cache" docstring); the Issue lists both as reference, so neither is a target row.
- Adversarial correction (missing target): `tests/integration/conftest.py:298-329` embeds the control-API child script that calls `configure_control(token, config, server_name)` in a fresh interpreter with no dispatcher in that process, so the child must open the handle itself after the signature change. No test depends on `configure_control` being the place where the store open refusal surfaces: `test_call_state_matrix_across_processes.py:480-506` (X15, `identity_mismatch`) uses its own child script that calls `open_dedup_store` directly, and `:519` requests `config_json="none"`, which keeps the closed-handle path. `_wait_for_control_api` (`conftest.py:332-341`) still sees 503 for the no-handle case.
- The fail-closed shape is preserved by construction: when `own_data` is `None` (`server.py:386-392`) `configure_dedup` is not called, so `dedup_store_and_config()` returns `(None, None)` and `configure_control` keeps closing the control paths with one warning naming the server. The warning wording changes from "no dedup config" to naming the missing handle; no test or doc pins the current wording (`rg` for `control api not configured` in `tests/` and `docs/` found no pin, `tests/mcp_servers/test_call_state_api.py` has no caplog assertion).
- `scripts/mcp_servers/control_api.py:9-10` module docstring currently states "This module opens its own store handle from the validated `[dedup]` config"; `created_epoch_for` (`:120-126`) says it reads through "the store handle this module already opens" and "never opens a second store handle". Both sentences change; the import boundary (`never imports mcp_servers.server or mcp_servers.dispatch`) stays true because the handle arrives as a parameter, so `control_api` gains no `dispatch` import edge.
- No docs page states the dedup store's process footprint: `docs/22_mcp` has no per-process connection statement (`docs/22_mcp/mcp_03_03_transport-and-health.md:53` describes the store, not its handle count); `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84` describes one connection per `DedupStore` instance, which stays true. The Issue's Documentation Impact is conditional, so there is no docs target row; the rule is stated in the `control_api` docstrings.
- Operational check (Path B): the production store file `/opt/llm/db/mcp_dedup.sqlite` is held by the running server processes; this plan changes only connection count, not the file, its schema, or its lock discipline, and no server process is running on this dev host at plan time (`pgrep -f mcp_servers` empty). Import contract: `mcp_servers.server → mcp_servers.dispatch` already exists (`server.py:376-380`); no new edge, no contract change; `lint-imports` reports 10 contracts KEPT at HEAD.
- Path B: 4 target rows (2 `scripts/` + 2 test).

## Problem
Two write-capable SQLite connections per server process on one shared store file, with no recorded isolation benefit, and no explicit close, so WAL checkpointing is left to interpreter finalization.

## Reason for Change
mcpdl003/mcpdl004 established the eager dedup bootstrap and the dedicated control token but never recorded a second store connection as an intended boundary; single-connection-per-process is the default posture elsewhere in the repository (`docs/21_rag/rag_03_04_query_pipeline-search-stages.md:40`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:63`).

## Implementation Intent
Recorded decisions (the Issue's Unresolved Question is routed to Unknowns; recommendations adopted, owner may override):
- Injection route (the Issue's AI Implementation Instruction default, smaller blast radius): `configure_control(token, store, server_name)` takes the `DedupStore | None` handle; `run_http` passes `dispatch.dedup_store_and_config()[0]` after `configure_dedup`. `control_api` no longer opens any handle.
- Single-handle rule statement: `control_api` module docstring and `created_epoch_for`'s docstring state that the module reads through the handle injected by `run_http` and never opens a store handle.
- Shutdown close: not part of the chosen shape (UNK-02). Recommended: leave the single handle to interpreter finalization; the plan adds no `atexit` hook, because `scripts/` has no existing shutdown-hook pattern and `atexit` ordering against other bootstrap-registered state is unverified. Owner override: register a close hook in `run_http` for the single handle.
- Test route: handle-count test in `tests/mcp_servers/test_call_state_api.py` asserting the production bootstrap order creates exactly one handle and that `control_api` reads through the injected object; plus a no-handle test covering the closed control paths (503), which is the changed branch.

## Requirements
- `REQ-001`: One store handle per server process on the production bootstrap path; `control_api` opens none.
- `REQ-002`: The single-handle rule is stated in `control_api`'s module docstring and `created_epoch_for`'s docstring.
- `REQ-003`: Control-plane semantics unchanged: dedicated control token, empty-token fail-closed (401), no-handle path (503 `store_unavailable`), endpoint behavior and response shape unchanged.
- `REQ-004`: A test asserts the chosen invariant (single handle); the no-handle branch is covered.
- `REQ-005`: `control_api` keeps its import boundary (`never imports mcp_servers.server or mcp_servers.dispatch`); no new import edge; static checks stay clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/control_api.py` | Modify: `configure_control` takes `DedupStore \| None` instead of `DedupStoreConfig \| None`; drop the now-unused `open_dedup_store` / `DedupStoreConfig` imports; state the single-handle rule in the module docstring and `created_epoch_for` | REQ-001; REQ-002; REQ-003 | REQ-001; REQ-002 | `scripts/mcp_servers/control_api.py:87` (second `open_dedup_store`), `:9-10` and `:120-126` docstrings (checked in Step 2) | `tests/mcp_servers/test_call_state_api.py:68` `:164` | Verified |
| `scripts/mcp_servers/server.py` | Modify: pass the dispatcher handle from `dispatch.dedup_store_and_config()` to `configure_control` | REQ-001; REQ-003; the bootstrap pair | REQ-001 | `scripts/mcp_servers/server.py:384` `:405`; accessor at `scripts/mcp_servers/dispatch.py:255-262` (checked in Step 2) | `tests/mcp_servers/test_call_state_api.py` (new counting test) | Verified |
| `tests/mcp_servers/test_call_state_api.py` | Modify: `_setup` injects the fixture handle; add the handle-count test and the no-handle 503 test | REQ-004; the AC names the assertion | REQ-004 | `tests/mcp_servers/test_call_state_api.py:61-70` (`_setup` opens its own store), `:161-170` (empty-token pin) (checked in Step 2) | itself | Verified |
| `tests/integration/conftest.py` | Modify: `_CONTROL_API_CHILD_SCRIPT` opens the handle and injects it (no dispatcher in the child process) | REQ-001; REQ-004; consumer scan finding outside the Issue's target list | REQ-001; REQ-004 | `tests/integration/conftest.py:298-329` call site `:326`; `_wait_for_control_api` 503 expectation `:332-341` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dispatch.py` | `dedup_store_and_config()` is the read-only seam used by `run_http`; `_dedup_context()` must not be used because it records the audit start state and warns | REQ-001; Background |
| `scripts/shared/mcp_dedup.py` | `DedupStore` thread-safety (`check_same_thread=False`, `threading.Lock`) makes one shared handle safe; `close()` stays unused in production | REQ-001; REQ-005 |
| `tests/integration/test_call_state_matrix_across_processes.py` | X15/X16 pins that reach the store through their own scripts, not `configure_control`; must stay green | REQ-003; Background |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Connection-discipline sentence describes one connection per store instance, which stays true | REQ-003; Documentation Impact |

## Acceptance Criteria
- AC-1 (REQ-001): the handle-count test shows exactly one `open_dedup_store` call for the production bootstrap order and `control_api`'s store is the injected object.
- AC-2 (REQ-002): `control_api` module docstring and `created_epoch_for` state that the module never opens a store handle.
- AC-3 (REQ-003): existing pins stay green without edit (`test_call_state_api.py:141-170` auth pins, `:390-399` created-epoch pin, X16 `test_call_state_matrix_across_processes.py:519` 503).
- AC-4 (REQ-004): the new no-handle test asserts 503 `store_unavailable` with a configured token; the counting test asserts one handle.
- AC-5 (REQ-005): `lint-imports` reports no new edge for `control_api`; ruff clean with the unused imports removed.

## Tests
- REQ-001/REQ-004: targeted pytest on `tests/mcp_servers/test_call_state_api.py` (new counting and no-handle tests plus existing pins) and `tests/integration/test_call_state_matrix_across_processes.py` (child-script change). No full-suite run.
- REQ-002/REQ-005: fast validation gates for the changed files.
- diff-cover: `scripts/` rows change, so changed lines must reach `--fail-under=90` per `rules/toolchain.md` section 7; the counting test covers the injected-handle path and the no-handle test covers the closed-control-path branch in `configure_control`.

## Documentation Impact
No docs change: no `docs/22_mcp` page states the dedup store's process footprint, so the Issue's conditional Documentation Impact resolves to "no sentence to confirm" (checked in Step 2). The single-handle rule is recorded in `scripts/mcp_servers/control_api.py`'s module docstring and in `created_epoch_for`, and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84` remains accurate. No test pins the wording.

## Assumptions
- Owner decision routed from the Issue's Unresolved Question: the second handle was not an intended tool-plane/control-plane isolation boundary, because `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` specifies the dedicated control token and no second connection; the injection route is adopted per the Issue's default instruction. Owner override recorded in Unknowns.
- No `atexit`/shutdown close hook is added; the single handle is closed by interpreter finalization (Problem's third bullet is reduced to one handle, not eliminated). Recorded as an unknown with the owner override.
- `configure_control`'s warning keeps naming only the server; the message text changes from "no dedup config" to naming the missing handle because the parameter is now a handle.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the second handle was an intended tool-plane/control-plane isolation boundary (the Issue's Unresolved Question, `Needs confirmation`) | No recorded preference; mcpdl003 records the dedicated control token but no second connection | Owner decision. Recommended: not intended, so the injection route stands (this Plan's choice); override: record isolation as intended and switch to the shutdown-hook shape (both handles closed), which moves the test assertion from handle count to close calls | False |
| UNK-02 | Whether the single remaining handle should be closed by an explicit shutdown hook registered in `run_http` | No existing `atexit` or shutdown-hook pattern in `scripts/`; `atexit` ordering against other bootstrap-registered state is unverified | Owner decision. Recommended: no hook in this Plan (interpreter finalization closes the handle); override: add `atexit.register(store.close)` in `run_http` and assert close-on-shutdown | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/control_api.py` | Modify | Medium: public `configure_control` signature change, consumers are `run_http` and three test call sites | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | Medium: shared start path for all server processes | 14 | High (98% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_call_state_api.py` | Modify | Low: fixture and new tests, existing pins unchanged | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/conftest.py` | Modify | Medium: embedded control-API child script shared by the integration control-path fixtures | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (4 rows): one parameter substitution in the control-plane configuration seam, one call-site change in `run_http`, one child-script adjustment, one counting test. No new abstraction: the existing read-only accessor `dispatch.dedup_store_and_config()` is used instead of `_dedup_context()` so no audit start state or warning is recorded by the new path.
- Import graph: no new edge. `control_api` keeps its declared boundary (`never imports mcp_servers.server or mcp_servers.dispatch`, `control_api.py:9-10`) because the handle arrives as a parameter; `server.py → dispatch` already exists. `control_api` loses the `open_dedup_store` use and the `DedupStoreConfig` typing import. No contract change; `lint-imports` reports 10 contracts KEPT at HEAD.
- Dependency graph: `configure_control` consumers are `server.py:405`, `tests/integration/conftest.py:326`, `tests/mcp_servers/test_call_state_api.py:68` `:164` — all four are covered by the target rows. `created_epoch_for` consumers (`server.py:406-412` reconciler registration) read the same handle, unchanged.
- Concurrency design: one handle shared by the dispatcher write path and the control read path is safe under `check_same_thread=False` plus the store's `threading.Lock`; control reads now serialize behind dispatcher `BEGIN IMMEDIATE` writes on the same lock instead of running on a separate connection.
- Historical analysis: churn and bus factor filled by `tools/fill_affected_areas.py`; `server.py` and `control_api.py` are the riskier targets (shared start path, public seam).
- Operational dependency: the production store file and its WAL/lock discipline are unchanged; no server process holds sockets on this dev host at plan time (`pgrep -f mcp_servers` empty); no DB file, lock, or schema change.
- Consumer scan: no symbol is renamed or removed; the only public contract change is `configure_control`'s parameter type, and its four call sites are all in the target rows.
- Predictable fallout: no docs pins; `test_call_state_matrix_across_processes.py` and `test_call_state_crash_injection_across_processes.py` run without edit; the observable behavior change is that control reads share the dispatcher connection (serialization), recorded in Design and Risks.
- Post-freeze overlap judgment (Step 8b): `scripts/mcp_servers/server.py` is also targeted by `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md` — **compatible**. That Plan changes only `_enforce_startup_posture_gate` (`:293-323`, record check and mark) and the ten `__main__` blocks; this Plan changes only the `configure_control` call at `:405` inside `run_http` and adds one name to the existing `mcp_servers.dispatch` import block. Different functions in the same file, no shared symbol. Both Plans keep the bootstrap order as it is (this Plan's Constraints defer ordering to mcpstartrev003, and mcpstartrev001 does not move the gate call inside `run_http`), so neither changes when the gate or the store handle is established; no ordering dependency is required.

## Implementation steps
1. **Phase 1: Control-plane seam**
   - [ ] Change `configure_control` in `scripts/mcp_servers/control_api.py` to take the `DedupStore | None` handle, remove the handle-opening line and the unused imports, and state the single-handle rule in the module docstring and `created_epoch_for` (REQ-001; REQ-002; REQ-005).
2. **Phase 2: Bootstrap call site**
   - [ ] Edit `run_http` in `scripts/mcp_servers/server.py`: pass `dispatch.dedup_store_and_config()[0]` to `configure_control` after `configure_dedup`, keeping the existing order and the fail-closed `None` case (REQ-001; REQ-003).
3. **Phase 3: Tests**
   - [ ] Edit `tests/mcp_servers/test_call_state_api.py`: `_setup` injects the fixture handle; add the handle-count test for the production bootstrap order and the no-handle 503 test (REQ-004).
   - [ ] Edit `tests/integration/conftest.py`: the embedded child script opens the handle and injects it (REQ-001; REQ-004).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files (REQ-002; REQ-005; all target rows).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/control_api.py` | Unit (injected handle, no-handle branch) | `uv run pytest tests/mcp_servers/test_call_state_api.py` | Exactly one handle created; control reads use the injected object; existing auth and shape pins green without edit |
| `scripts/mcp_servers/server.py` | Static checks + graph | `uv run python tools/run_validation_gates.py` and `uv run lint-imports` | ruff clean with unused imports removed; no new edge for `control_api`; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |
| `tests/integration/conftest.py` | Integration (control-API child process) | `uv run pytest tests/integration/test_call_state_matrix_across_processes.py` | Child opens and injects one handle; X16 no-handle 503 green |

## Risks
- **Risk**: sharing one handle makes control reads serialize behind dispatcher `BEGIN IMMEDIATE` writes on the store's `threading.Lock` inside the same process, so a long write can delay a control read that previously ran on its own connection → **Mitigation**: the store's lock is held only for the transaction, and cross-process writers already rely on `busy_timeout` (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84-86`); recorded as the intended consequence of the chosen shape, no new contention beyond lock ordering.
- **Risk**: `run_http` now depends on `dispatch`'s module state at the moment `configure_control` is called; a future reorder of the bootstrap (mcpstartrev003) could pass a `None` handle even when the store is openable → **Mitigation**: the order is not changed by this plan (`Constraints`), the no-handle case stays fail-closed and is pinned by the new 503 test and X16.
- **Risk**: `atexit`-based finalization is the only close path, so WAL checkpointing still happens at interpreter exit for the single handle → **Mitigation**: recorded in Assumptions/UNK-02; the doubling is removed, and the owner override adds an explicit hook if shutdown-time checkpointing is required.
- **Risk**: the child-script change in `tests/integration/conftest.py` moves the store-open failure from `configure_control` to the child script, so a test that expected the refusal inside the control plane would see a different location → **Mitigation**: no test asserts that location (X15 uses its own script, X16 uses the no-config case, checked in Step 2); the X16 run is the check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `configure_control` seam and docstrings | Completed | — | 20261222-152527 | deviation from the plan commit-order note: a phase-only commit for step 1 failed the pre-commit mypy hook at the documented red window (call sites still passed config in that snapshot), so the four target files landed as one green commit e002c07b9; procedure 01 Compatibility red window confirmed as uncommitted, not committable |
| 2 | `run_http` call site | Completed | — | 20261222-152527 |  |
| 3 | Tests (counting, no-handle, child script) | Completed | — | 20261222-152527 |  |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | targeted verification done in batch: integration matrix 14/14 green incl X15/X16 and X16 config_json=none 503; deploy not executed, awaiting owner approval (same hand-off state as Batch 7 Phase 5) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-104835_01_scripts_mcp_servers_control_api.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-104835_02_scripts_mcp_servers_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-104835_03_tests_mcp_servers_test_call_state_api.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-104835_04_tests_integration_conftest.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-134718
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_call_state_api.py`, `tests/integration/conftest.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary and Required Changes; `scripts/mcp_servers/server.py:384` `:405`, `scripts/mcp_servers/control_api.py:87`, accessor `scripts/mcp_servers/dispatch.py:255-262` verified in Step 2 | `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/server.py` | Phase 1, Phase 2 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes (state the rule in `created_epoch_for`'s docstring); verified at `scripts/mcp_servers/control_api.py:9-10` `:120-126` | `scripts/mcp_servers/control_api.py` | Phase 1 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Constraints (control token and endpoint behavior unchanged); 503 branch verified at `scripts/mcp_servers/control_api.py:168-170`, pins at `tests/mcp_servers/test_call_state_api.py:141-170` and `tests/integration/test_call_state_matrix_across_processes.py:519` | `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/server.py` | Phase 1, Phase 2 | AC-3 | Validation plan rows 1 and 3 | Confirmed by repository evidence |
| REQ-004 | Required Changes ("a test asserts the chosen invariant") + Testing Expectations (handle-count test) | `tests/mcp_servers/test_call_state_api.py`, `tests/integration/conftest.py` | Phase 3 | AC-4 | Validation plan rows 1 and 3 | Confirmed by repository evidence |
| REQ-005 | Constraints (control plane semantics unchanged) plus the module boundary verified at `scripts/mcp_servers/control_api.py:9-10` and `.importlinter` contracts | `scripts/mcp_servers/control_api.py` | Phase 1 | AC-5 | Validation plan row 2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-104835 -->
