## Goal
Run the startup posture gate before the dedup store bootstrap in `run_http`, so a refused posture creates no store file, marker, or WAL state, and record that ordering decision in `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/mcp_servers/server.py` (`run_http`: the gate call moves ahead of the dedup and control bootstrap, placed after config isolation and the own-config load; the inline comment and the `run_http` docstring updated to the final order); `tests/mcp_servers/test_posture_gate_start_path.py` (gate-refusal test asserting no store file or marker is created, plus the paired eager-bootstrap test); `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (one sentence stating the ordering rule).
- **Out-of-Scope**: store classification and lease semantics (`scripts/shared/mcp_dedup.py`, reference only); control token behavior; what uvicorn does after the gate; `resolve_store` and the operator runbook; the `config/*_mcp_server.toml` `db_path` values; the `__main__` delegation and gate-count work owned by `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`; handle sharing owned by `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`.
- **Dependencies**: `issues/done/20261107-132027_mcpstartup002_dedup-init-fail-open.md` (landed) — eager bootstrap preserved; `plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md` (landed) — REQ-006 typed config errors fail fast before any store opens; `issues/done/20261219-215125_mcpstartrev001_config-error-semantics.md` (landed) — config isolation before the gate, refuse-vs-warn asymmetry; `plans/done/20261026-222848_mcp001_systemexit-not-caught-by-run_http.md` (landed) — gate `SystemExit` propagates uncaught from `run_http`; `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md` (Frozen) — sequencing note in Design.

## Background
Verified at current source (Step 2):
- `run_http` order is: loopback check → config isolation (`ConfigLoader.restrict_to`, `ConfigLoader().load`, `ConfigMissingError` → `own_data = None` warn-and-continue) → `load_dedup_section` + `configure_dedup` (`scripts/mcp_servers/server.py:383-384`) → `configure_control` (`:405`) → reconciliation policies and reconcilers (`:412-413`) → audit client (`:423`) → retry and preview policies (`:432-433`) → `self._enforce_startup_posture_gate()` (`:435`) → uvicorn. The Issue's stated order is correct, and the inline comment at `:378-382` records the bootstrap as running "before the posture gate and before any socket exists".
- `DedupStore.__init__` (`scripts/shared/mcp_dedup.py:149-172`) does `Path(self._db_path).parent.mkdir(...)`, `sqlite3.connect(...)` (creates the file when absent), `_classify_or_create()` (first initialization can stamp the installation marker), then `PRAGMA journal_mode = WAL`; the code comment at `:151-153` states that existence must be sampled before `connect()` because connect creates an empty file — the first-initialization signal is consumed by the open itself. The Issue is correct that a gate refusal follows these side effects.
- Adversarial correction (Problem overstatement): the `lost` consequence is not produced by the gate ordering. `lost` requires the store file to be absent while the marker remains (`scripts/shared/mcp_dedup.py:180-188`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:108`, pinned by `test_db_only_deletion_classifies_lost`), i.e. operator archive-and-recreate or DB-only deletion. A gate-refused process that already initialized the store leaves both the file and the marker, which classifies as `healthy` on the next open, or as `identity_mismatch` only if the `[dedup]` values drift (`docs/41_db/db_09:100` `:107`). The real consequence is the consumed first-initialization signal and a store identity established by a refused process, not a `lost` read; recorded in Problem accordingly.
- Adversarial correction (test-scope consequence): the gate-refusal tests already exercise the side effect. `tests/mcp_servers/test_posture_gate_start_path.py:36-48` calls the real `run_http` with `restrict_to` patched, so the real config load runs; `tests/conftest.py:66-81` copies `config/` into the isolation root and rewrites state paths, so `load_dedup_section` passes and `configure_dedup` opens the store in the isolation root before the gate refuses. Under the chosen ordering these tests no longer open a store at all. The new test injects an explicit `tmp_path` dedup config so the assertion does not depend on the ambient config copy.
- Placement boundary (Constraints): config isolation and the own-config load must stay before the gate, because the landed config-error semantics depend on them — the falsy `own_config_file` branch raises `ConfigIsolationError` (`scripts/mcp_servers/server.py:353-357`), and the missing-file branch warns and continues (`:349-351`), which is what keeps `test_module_without_a_gate_fails_closed` (`tests/mcp_servers/test_posture_gate_start_path.py:69-84`) reaching the gate. Config parse errors must also still fail fast before any store opens (mcpdl003 REQ-006), which holds when the gate sits between the load and `load_dedup_section`.
- Failure-surface shape preserved: the gate call stays outside the `try` block (`scripts/mcp_servers/server.py:435` region), so `SystemExit(1)` still propagates uncaught out of `run_http` (mcp001). No test pins the audit client, reconciler, or retry/preview policy being configured before the gate (`rg build_audit_client tests/` finds only direct-call tests, `tests/integration/test_audit_writer_roundtrip.py:227` `:239`; no order pin). Moving the gate earlier means a refused startup no longer builds the audit client or registers reconcilers — recorded as the intended reduction of side effects.
- Gate wording pins that must stay green without edit: `tests/mcp_servers/test_posture_gate_characterization.py:35` (`_GATE_MARK = "refusing to bind"`) and the per-server health-posture pins (`tests/mcp_servers/git/test_git_health_posture.py:154`, `tests/mcp_servers/cicd/test_cicd_health_posture.py:313`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py:220`, `tests/mcp_servers/github/test_github_health_posture.py:270`, `tests/mcp_servers/web_search/test_web_search_health_posture.py:194`).
- Documentation: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:73` states the gate body, the wrapper, and that a gate-less module is refused fail-closed before any socket is created; it does not state the gate's position relative to the store bootstrap, and no other docs page states it (`docs/22_mcp/mcp_06_01_configuration-file-inventory.md:27` covers config isolation only). The docs row adds one sentence for the ordering decision.
- Operational check: no MCP server process holds the store or sockets on this dev host at plan time (`pgrep -f mcp_servers` empty). `/opt/llm/db/mcp_dedup.sqlite` and its marker exist (production store, live), and the plan changes no path, schema, or lock discipline — only when the open happens. Import contract: no new edge; `mcp_servers.server → shared` already exists (`scripts/mcp_servers/server.py:25` `shared.tool_constants`, config and dedup-config imports inside `run_http`); `lint-imports` reports 10 contracts KEPT at HEAD.
- Path A: 3 target rows (1 `scripts/` + 1 test + 1 docs); no architectural change beyond the intra-function order of one call.

## Problem
A refused startup mutates shared store state — the store file, the installation marker, and the WAL header setting, plus the consumed first-initialization signal — because the gate runs after the store open; startup diagnostics do not tell the operator that the store was already touched. The `lost` classification is a consequence of DB-only deletion, not of this ordering (adversarial correction above).

## Reason for Change
Fail-fast startup should not leave side effects behind unless the ordering is a recorded decision; the eager-bootstrap decision (mcpstartup002) weighed lazy fail-open, never the store side effect against a later gate refusal.

## Implementation Intent
Recorded decision (the Issue's Unresolved Question, `Needs confirmation`, resolved here; owner may override):
- Chosen route: gate-first. `_enforce_startup_posture_gate()` is called in `run_http` immediately after config isolation and the own-config load and before `load_dedup_section` / `configure_dedup`, so a refused posture performs no store side effect. Eager initialization itself is unchanged (mcpstartup002 preserved), typed config errors still fail fast before any store opens (mcpdl003 REQ-006), and the `SystemExit` propagation out of `run_http` is unchanged (mcp001).
- The inline comment in `run_http` and the `run_http` docstring are rewritten to state the final order (the Issue's AI Instruction: keep inline comments truthful to the final order).
- The docs page gains one sentence stating the ordering rule, so the decision is recorded outside the code.
- Owner override recorded in Unknowns: the docs-record route (keep the current order, state that a gate refusal can already have initialized the store).
- Sequencing with the sibling Plans on the same `run_http` block: implement in memo order — mcpstartrev001 (gate delegation and the single-execution record), mcpstartrev002 (single handle passed to `configure_control`), then this ordering move. The move shifts only the position of the gate call inside `run_http`; the record check and the handle passing are position-independent, so the three changes compose without conflict (see Design).

## Requirements
- `REQ-001`: The posture gate runs before the dedup store bootstrap in `run_http`; a refused posture creates no store file, marker, or WAL state.
- `REQ-002`: Eager bootstrap stays (mcpstartup002): with a validated posture the store is still opened at bootstrap, not lazily, and `configure_dedup` still propagates start-state refusals.
- `REQ-003`: Config isolation and the own-config load remain before the gate; config parse errors still fail fast before any store opens; `SystemExit(1)` still propagates uncaught from `run_http`.
- `REQ-004`: A test asserts no store state is created on gate refusal, and the paired test asserts the store is still created eagerly when the posture validates.
- `REQ-005`: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` records the ordering decision in one sentence; the inline comment and `run_http` docstring match the final order; static checks stay clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify: move the `self._enforce_startup_posture_gate()` call to immediately after the config-isolation/load block and before `load_dedup_section`/`configure_dedup`; rewrite the bootstrap comment and the `run_http` docstring order statement | REQ-001; REQ-003; REQ-005 | REQ-001; REQ-003; REQ-005 | `scripts/mcp_servers/server.py:353-357` (config isolation), `:378-382` (comment), `:383-384` `:405` `:412-413` `:423` `:432-433` `:435` (gate call position) (checked in Step 2) | `tests/mcp_servers/test_posture_gate_start_path.py:36-48` `:69-84` | Verified |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify: add the gate-refusal test asserting no store file or marker is created (explicit `tmp_path` dedup config), and the paired eager-bootstrap test | REQ-004; the AC names the assertion | REQ-004 | existing gate-refusal pins `tests/mcp_servers/test_posture_gate_start_path.py:36-48` (store open currently happens before the refusal, `tests/conftest.py:66-81` config copy) (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify: one sentence stating that the gate runs before the store bootstrap, so a refused posture leaves no store state | REQ-005 | REQ-005 | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:73` (no ordering statement today) (checked in Step 2) | none pins the wording (checked in Step 2) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup.py` | `__init__` side effects (`mkdir`, `connect`, `_classify_or_create`, WAL) and the pre-connect existence sample; `_classify_or_create`'s `lost` branch is reference only, not changed | REQ-001; Background |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Classification table and the `lost` definition (`:108`) plus `test_db_only_deletion_classifies_lost` (`:119`); confirms the Issue's `lost` claim is a deletion consequence, not an ordering consequence | Background |
| `tests/conftest.py` | Isolation root and config-copy behavior that decides where the store file appears during the gate-refusal tests (`:66-81`, `:146-171`, `:201`) | REQ-004 |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Pure-rule and gate-marker pins (`:35`) that must stay green without edit | REQ-003; AC-3 |
| `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`, `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` | Frozen Plans sharing `run_http`; the sequencing decision in Design | Constraints; Design |

## Acceptance Criteria
- AC-1 (REQ-001): the new test shows no store file and no installation marker after a gate refusal; the existing gate-refusal pins (`:36-48`, `:69-84`) stay green.
- AC-2 (REQ-002): the paired test shows the store file created at bootstrap when the posture validates, proving eager initialization is preserved.
- AC-3 (REQ-003): `SystemExit` still propagates uncaught from `run_http`; config-isolation pins green without edit; no store opens before config validation errors.
- AC-4 (REQ-004): both new tests are in `tests/mcp_servers/test_posture_gate_start_path.py` and named against REQ-001.
- AC-5 (REQ-005): `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` carries the ordering sentence; the inline comment and docstring match the final order; ruff clean.

## Tests
- REQ-001/REQ-004: targeted pytest on `tests/mcp_servers/test_posture_gate_start_path.py` (new tests plus existing pins), plus `tests/mcp_servers/test_posture_gate_characterization.py` and one per-server health-posture module (`tests/mcp_servers/git/test_git_health_posture.py`) to confirm the gate wording pins stay green. No full-suite run.
- REQ-005: fast validation gates for the changed files.
- diff-cover: `scripts/mcp_servers/server.py` changes, so changed lines must reach `--fail-under=90` per `rules/toolchain.md` section 7; the gate-refusal test covers the moved call and the paired test covers the bootstrap branch after the gate. Comment-only and docstring lines are not measured.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` gains one sentence recording the ordering decision (the gate runs before the store bootstrap, so a refused posture leaves no store file, marker, or WAL state). No other docs page states the bootstrap order; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:84-110` stays accurate because classification semantics are unchanged. No test pins the wording. The decision itself is recorded in this Plan's Implementation Intent; no new ADR is created (ADR-004 remains the normative authority for posture handling).

## Assumptions
- Owner decision recorded this run for the Issue's Unresolved Question: the eager-before-gate order was never reviewed for store side effects, and gate-first is adopted; the docs-record route remains available as an override.
- Gate placement is after the own-config load, not before it, because the landed config-error asymmetry (refuse for falsy `own_config_file`, warn-and-continue for a missing file) must keep running before the gate.
- The gate refusal for a server that would also fail store classification now surfaces the posture refusal first; both are startup refusals and no test pins the combination, so this is accepted.
- The new tests inject an explicit `tmp_path` dedup config rather than relying on the isolation-root config copy, so the file-absence assertion is deterministic under pytest-xdist.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the eager-before-gate ordering was ever reviewed for store side effects (the Issue's Unresolved Question, `Needs confirmation`) | No issue, plan, or docs record weighing the store side effect against a gate refusal | Owner decision. Recommended: gate-first as recorded in Implementation Intent (this Plan's choice); override: keep the current order and record the accepted side effect plus its marker consequence in `docs/22_mcp/mcp_02_02` only, which moves the docs row to the sole change and drops the new file-absence test | False |
| UNK-02 | Whether startup diagnostics should state that the store was already touched when the chosen route is the docs-record override | No existing diagnostic in `run_http` reports store state at refusal | Owner decision (only under the UNK-01 override). Recommended: no new diagnostic; the ordering itself removes the case | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/server.py` | Modify | Medium: shared start path for all ten server processes; ordering move inside `run_http` only | 14 | High (98% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify | Low: two new tests, existing pins unchanged | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify | Low: one sentence | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (3 rows): one call-site move inside one function, two wording updates, two tests, one docs sentence. No new abstraction, no public API change, no symbol renamed or removed.
- Import graph: no new edge (`mcp_servers.server → shared` and `mcp_servers.server → mcp_servers.{dispatch,control_api,audit_reconciler}` already exist through the deferred imports inside `run_http`). `lint-imports` reports 10 contracts KEPT at HEAD.
- Post-freeze overlap judgment (Step 8b): `scripts/mcp_servers/server.py` is also targeted by `plans/done/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md` (gate record check/mark in `_enforce_startup_posture_gate`, `:293-323`) and `plans/done/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` (the `configure_control` call at `:405`) — **compatible**, with a deliberate sequence in memo order: 001 establishes the single-execution record, 002 passes the single handle, then this Plan moves the gate call earlier inside `run_http`. None of the three changes contradicts another: 001's record semantics are position-independent, 002's call-site stays in the same block, and this Plan does not change gate content, record semantics, or handle count. `docs/22_mcp/mcp_02_02` is also targeted by 001 (the once-per-process sentence at `:124`) — compatible, different sentences in the same page. `tests/mcp_servers/test_posture_gate_start_path.py` is also targeted by 001 (the gate-count tests) — **compatible**: 001 adds count assertions, this Plan adds the gate-refusal and eager-bootstrap tests, and no test in either Plan asserts the other's behavior. One coordination point: 001's record is process-global and its tests clear it per test, so the new tests here must use that same per-test record-clearing fixture (or run a module whose record is unset) so the eager-bootstrap test cannot observe a prior run of the same module in the same pytest process.
- Dependency graph: the consumers of the moved call are the ten `run_http` launches; the per-server wrappers and `shared.security.startup_flow.enforce_posture_gate` are untouched, so the pure-rule pins stay green.
- Historical analysis: churn and bus factor filled by `tools/fill_affected_areas.py`; `scripts/mcp_servers/server.py` is the only risky target.
- Operational dependency: the production store file and marker already exist (`/opt/llm/db/mcp_dedup.sqlite`, `.mcp_dedup_installed`); the change alters only when a process opens the store, never the file, schema, or lock discipline. No server process is running on this dev host at plan time (`pgrep -f mcp_servers` empty).
- Consumer scan: no test asserts the audit client, reconcilers, or retry/preview policies are configured before the gate; no test asserts the store is opened before the gate (`rg` for order pins found none), so the move breaks no pin other than the new test's own expectations.
- Predictable fallout: for a refused posture the process now exits before building the audit client, registering reconcilers, and opening the store; the gate-refusal tests no longer touch the store file. Recorded as the intended effect.

## Implementation steps
1. **Phase 1: Ordering move**
   - [ ] Move `self._enforce_startup_posture_gate()` in `scripts/mcp_servers/server.py` to immediately after the config-isolation/load block, before `load_dedup_section` and `configure_dedup`, keeping it outside the `try` block (REQ-001; REQ-003).
   - [ ] Rewrite in `scripts/mcp_servers/server.py` the bootstrap comment and the `run_http` docstring order statement to the final order (REQ-005).
2. **Phase 2: Tests**
   - [ ] Add the gate-refusal test in `tests/mcp_servers/test_posture_gate_start_path.py` (explicit `tmp_path` dedup config, forced failed posture) asserting no store file and no installation marker exists after the refusal (REQ-001; REQ-004).
   - [ ] Add the paired eager-bootstrap test in `tests/mcp_servers/test_posture_gate_start_path.py` asserting the store is opened at bootstrap when the posture validates (REQ-002; REQ-004).
3. **Phase 3: Documentation**
   - [ ] Add one sentence in `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` stating the ordering rule (REQ-005).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files (REQ-004; REQ-005; all target rows).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/server.py` | Unit (ordering) + static checks | `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` and `uv run python tools/run_validation_gates.py` | Gate refusal leaves no store file or marker; eager bootstrap still opens the store when validated; `SystemExit(1)` propagates uncaught; ruff clean; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Unit (new tests, existing pins) | `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` | New tests green; existing gate pins green without edit |
| Gate wording pins | Unit (unchanged pins) | `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/git/test_git_health_posture.py` | `refusing to bind` pins green without edit |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Documentation gate | `git add -N docs/22_mcp/mcp_02_02_startup-modes-and-health.md && uv run python tools/run_validation_gates.py` | Static docs checks clean |

## Risks
- **Risk**: with the gate first, a server that has both a failed posture and a drifted `[dedup]` config now reports the posture refusal instead of the store identity refusal, so an operator diagnosing a store drift sees a different first error → **Mitigation**: both are startup refusals that stop the process before any store open; recorded in Assumptions; no test pins the combination.
- **Risk**: a refused startup no longer builds the audit client or registers reconcilers, so any tooling that expected those to exist after a failed boot loses them → **Mitigation**: the process exits at the gate, so nothing can consume them; the fail-fast contract (mcp001) already means no handler runs after a gate refusal.
- **Risk**: `run_http`'s docstring and inline comment carry recorded intent that mcpdl003 wrote; rewriting them changes the record of intent that other readers rely on → **Mitigation**: the Issue's AI Instruction requires the comments be truthful to the final order; the decision is recorded in this Plan and in `docs/22_mcp/mcp_02_02`.
- **Risk**: the new file-absence test depends on the pytest isolation root and on `tmp_path` injection; a future change to the isolation fixture could make the assertion environment-dependent → **Mitigation**: the test injects its own `tmp_path` dedup config and asserts on that path only, not on the ambient store.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `run_http` ordering move and comment rewrite | Completed | — | 20261222-162747 |  |
| 2 | Gate-refusal and eager-bootstrap tests | Completed | — | 20261222-162747 |  |
| 3 | Docs ordering sentence | Completed | — | 20261222-162747 |  |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-105859_01_scripts_mcp_servers_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-105859_02_tests_mcp_servers_test_posture_gate_start_path.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-105859_03_docs_22_mcp_mcp_02_02_startup-modes-and-health.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-035104_mcpstartrev003_store-init-before-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-135607
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary and Required Changes; `scripts/mcp_servers/server.py:435` (gate after the bootstrap), `scripts/shared/mcp_dedup.py:149-172` side effects verified in Step 2 | `scripts/mcp_servers/server.py` | Phase 1 | AC-1 | Validation plan rows 1 and 2 | Confirmed by repository evidence |
| REQ-002 | Constraints (eager bootstrap stays, mcpstartup002); `scripts/mcp_servers/dispatch.py:201-211` fail-closed `configure_dedup` verified in Step 2 | `scripts/mcp_servers/server.py` | Phase 1, Phase 2 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Constraints (config isolation before the gate, landed `issues/done/20261219-215125_mcpstartrev001_config-error-semantics.md`); `scripts/mcp_servers/server.py:349-357`; mcpdl003 REQ-006 (`plans/done/20261121-172154_mcpdl003_dedup-config-isolation.md:51`); mcp001 SystemExit | `scripts/mcp_servers/server.py` | Phase 1 | AC-3 | Validation plan rows 1 and 3 | Confirmed by repository evidence |
| REQ-004 | Required Changes and Testing Expectations (gate-refusal scenario asserting store-file state) | `tests/mcp_servers/test_posture_gate_start_path.py` | Phase 2 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Required Changes (recorded decision) and Documentation Impact; `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:73` verified in Step 2 | `scripts/mcp_servers/server.py`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Phase 1, Phase 3 | AC-5 | Validation plan rows 1 and 4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-105859 -->
