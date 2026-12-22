## Goal
- Enforce the posture gate exactly once per server process on every launch path: `__main__` blocks delegate the gate to `run_http`, and a single-execution record makes any later in-process gate call (rag_pipeline lifespan after `run_http`) a no-op.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/shared/security/startup_flow.py` (execution record + reader, `enforce_posture_gate` stays pure); `scripts/mcp_servers/server.py` (`_enforce_startup_posture_gate` checks the record and marks after a run); the ten `scripts/mcp_servers/*/*_server.py` `__main__` blocks (remove the direct `_enforce_posture_gate()` call); `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` `_lifespan` (skip when the record already has this process's run; SystemExit→RuntimeError conversion retained for first-run-in-lifespan); `tests/mcp_servers/test_posture_gate_start_path.py` (new gate-count tests per launch path); `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (confirm/one-sentence once-per-process statement).
- **Out-of-Scope**: gate validation content and fingerprint computation; the SystemExit→RuntimeError conversion itself; `mdq/__main__.py` (already gate-less, validates once through `run_http`); Agent-side readiness gating (`check_readiness`/`check_service`); direct-call pins in per-server health modules (`tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`) — they call the pure wrapper and stay green without edit.
- **Dependencies**: `issues/done/20261107-132004_mcpstartup001_python-m-double-execution.md` (landed) — its `sys.modules.setdefault` single-copy mechanism stays; `plans/done/20261026-222848_mcp001_systemexit-not-caught-by-run_http.md` (landed) — the SystemExit propagation contract to preserve.

## Background
Verified at current source (Step 2):
- All ten server modules have a `def _enforce_posture_gate()` + a direct call in `if __name__ == "__main__":` (cicd `:507`, file/delete `:332`, file/read `:223`, file/write `:331`, git `:628`, github `:391`, mdq `:610`, rag_pipeline `:371`, shell `:464`, web_search `:465`). `MCPServer.run_http` calls `self._enforce_startup_posture_gate()` (`scripts/mcp_servers/server.py:435`), which resolves the gate from the module copy (`:293-323`, `sys.modules.setdefault` at `:322`) and calls `gate()` — the second execution. The Issue is correct.
- `mdq/__main__.py` has no direct call (gate runs once via `run_http`) — correct. rag_pipeline `_lifespan` calls the gate at `:117` and converts `SystemExit` to startup `RuntimeError` — correct.
- Adversarial correction (Problem overstatement): the per-server wrapper is pure (shell `:454-460` calls `shared.security.startup_flow.enforce_posture_gate`, which only reads `posture.validated` and raises `SystemExit(1)`; no check or fingerprint computation, `startup_flow.py:241-256`). So "startup validation and posture fingerprint computation run twice per process" is inaccurate — the duplication is two calls of a pure predicate per launch path. Cost is trivial; the real defect is the invariant and the divergent failure surfaces.
- Adversarial correction (route feasibility): process-level memoization inside `enforce_posture_gate` would break existing pins that call the same module's gate multiple times in one pytest process — `tests/mcp_servers/git/test_git_health_posture.py:128` then `:149`, `tests/mcp_servers/cicd/test_cicd_health_posture.py:258` then `:308`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py:177` then `:215` — none of which are in the Issue's two test targets. Therefore the execution record must live outside the pure rule and be consulted only by the launch-path mechanisms (`_enforce_startup_posture_gate` and the rag lifespan), as decided below.
- Adversarial correction (test target size): the Issue's Target Files list names the ten `__main__` blocks as one line, but each is a separate changed file (11 `scripts/` files total with `server.py`); Path B row count reflects that.
- Failure-surface consequence the Issue implies via Required Change 2: under delegation, the rag_pipeline served process takes its failure surface from `run_http` (`SystemExit`, the landed mcp001 decision) because the gate runs there first; the lifespan conversion applies only when the gate actually runs in the lifespan (TestClient/direct-app route). The rag served route's shape changes from `RuntimeError` to `SystemExit` — recorded as an outcome, not a regression, because it aligns that route with the mcp001 contract.
- Existing pins that must stay green without edit: `tests/mcp_servers/test_posture_gate_start_path.py` (mdq entry module through real `run_http` reaches uvicorn with a validated posture, `:100-104`; fail-closed for gate-less modules `:69` `:84`), `tests/mcp_servers/test_posture_gate_characterization.py` (helper pins call `enforce_posture_gate` directly `:123` `:140` `:163`), `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py:146-159` (failed posture refuses the lifespan on the TestClient route with `RuntimeError` caused by `SystemExit` — unaffected because no `run_http` runs in that process).
- Documentation: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124` states the posture check runs in the common start path so no route skips it; it does not yet state once-per-process. The Issue asks to confirm one sentence states it after the fix → the docs row carries that one-sentence addition.
- Path B: 14 target rows (11 `scripts/` + 1 test + 1 docs + the docs/test counted separately).
- Operational check (Path B): no MCP server process holds sockets on this dev host at plan time (`pgrep -f mcp_servers` found none); no DB files or locks are involved. Import contract: `.importlinter` allows `mcp_servers → shared` (contract at `.importlinter:16`); `startup_flow` imports nothing from `mcp_servers` (no cycle); `scripts/mcp_servers/server.py` gains a new import edge `mcp_servers.server → shared.security.startup_flow`, permitted. `lint-imports` reports 10 contracts KEPT at HEAD.

## Problem
Every launch path validates the posture twice per process (module gate call plus `run_http` resolution; rag served path also at lifespan), and failure surfaces differ by route, so operators see different boot-failure shapes for the same violation.

## Reason for Change
`_enforce_startup_posture_gate` was built to guarantee the gate runs without double module execution (mcpstartup001); the remaining duplication is the call itself, and the docs already imply a once-per-process rule.

## Implementation Intent
Recorded decisions (owner-approved this run for the Issue's Unresolved Question; owner may override):
- Delegation route: remove the direct `_enforce_posture_gate()` call from the ten `__main__` blocks; `run_http` owns the gate for every server launch path. The Issue's preferred no-op-inside-`_enforce_startup_posture_gate` is adopted in record-based form, scoped to launch-path mechanisms only, because memoizing inside `enforce_posture_gate` breaks the pure-rule pins (Background).
- Execution record: module-level record in `scripts/shared/security/startup_flow.py` (keyed by the gate's module name), with `mark_posture_gate_run(module_name)` and `posture_gate_has_run(module_name)`. `_enforce_startup_posture_gate` returns early when the record is set for its `app_module` module and marks after executing the gate; rag `_lifespan` checks the record before its gate call and skips when already run. `enforce_posture_gate` itself stays pure.
- rag_pipeline lifespan: retained for TestClient/direct-app launches (the route where no `run_http` runs), per the owner decision; the SystemExit→RuntimeError conversion stays for first-run-in-lifespan.
- New counting tests in `tests/mcp_servers/test_posture_gate_start_path.py`: exactly one `enforce_posture_gate` call per launch path — `python -m` (runpy as `__main__`), `python -m mcp_servers.mdq` (entry module), launcher `<Cls>().run_http()` — plus the rag served path (run_http run, lifespan skip). Record state is isolated per test by clearing the record (test-time clear of the module-level record; no production reset API).

## Requirements
- `REQ-001`: Exactly one gate execution per process on each launch path: `python -m`, `python -m mcp_servers.mdq`, the launcher, and the rag served path; asserted by counting tests.
- `REQ-002`: `enforce_posture_gate` remains pure; direct-call pins (characterization helper, per-server health posture tests) stay green without edit.
- `REQ-003`: Per-route failure surfaces: `SystemExit` propagates uncaught from `run_http` (mcp001 preserved, no conversion); the rag lifespan conversion applies only when the gate runs in the lifespan; the rag served route takes `run_http`'s `SystemExit`.
- `REQ-004`: The `sys.modules.setdefault` single-copy mechanism (mcpstartup001) and gate-less-module fail-closed behavior stay.
- `REQ-005`: `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` states the once-per-process rule in one sentence; static checks stay clean.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/security/startup_flow.py` | Modify: add the per-process execution record and `mark_posture_gate_run` / `posture_gate_has_run`; `enforce_posture_gate` stays pure | REQ-001; the record must live outside the pure rule to keep direct-call pins green | REQ-001; REQ-002 | `scripts/shared/security/startup_flow.py:241-256` (pure rule, `validated` read only) (checked in Step 2) | `tests/shared/test_security_startup_flow.py` | Verified |
| `scripts/mcp_servers/server.py` | Modify: `_enforce_startup_posture_gate` checks the record, marks after a gate run; new import edge to `shared.security.startup_flow` | REQ-001; REQ-004; the second call site of the pair | REQ-001; REQ-003 | `scripts/mcp_servers/server.py:293-323` (`:322` `setdefault`, gate call `:323`), call site `:435` (checked in Step 2) | `tests/mcp_servers/test_posture_gate_start_path.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: remove the `__main__` direct gate call (`:371`); `_lifespan` (`:117`) checks the record before its gate call (skip when already run) | REQ-001; REQ-003; lifespan-first routes still gate | REQ-001; REQ-003 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:117` `:371` (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py:146-159` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/shell/shell_server.py:464` (checked in Step 2) | `tests/mcp_servers/test_posture_gate_start_path.py`, `:36-59` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/file/read_server.py:223` (checked in Step 2) | none (path equality by construction) | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/file/write_server.py:331` (checked in Step 2) | none | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/file/delete_server.py:332` (checked in Step 2) | none | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/git/git_server.py:628` (checked in Step 2) | none | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/github/github_server.py:391` (checked in Step 2) | none | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: remove the `__main__` direct gate call (`mdq/__main__.py` already omits it) | REQ-001 | REQ-001 | `scripts/mcp_servers/mdq/mdq_server.py:610` (checked in Step 2) | `tests/mcp_servers/test_posture_gate_start_path.py`, `:87-104` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/cicd/cicd_server.py:507` (checked in Step 2) | none | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify: remove the `__main__` direct gate call | REQ-001 | REQ-001 | `scripts/mcp_servers/web_search/web_search_server.py:465` (checked in Step 2) | none | Verified |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify: add the gate-count tests for all three launch paths plus the rag served path | REQ-001; the AC names the counting test | REQ-001 | existing counts cover `run_http` calls (`:97`), not gate calls (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify: one sentence stating the once-per-process rule at `:124` | REQ-005 | REQ-005 | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124` (checked in Step 2) | none pins the wording (checked in Step 2) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | Read for the mcpstartup001 mechanism preserved (`sys.modules.setdefault`, `app_module` resolution) | REQ-004 |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Helper pins call the pure rule directly (`:123` `:140` `:163`); must stay green without edit | REQ-002 |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` | Lifespan-route pin `:146-159` (TestClient: record empty → first run → conversion pinned); must stay green | REQ-003 |
| `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Same-process repeated direct wrapper calls pin the pure behavior; they force the record outside `enforce_posture_gate` | REQ-002; Background |
| `scripts/mcp_servers/mdq/__main__.py` | Entry-point shape already correct (no direct call); unchanged | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): counting tests record exactly one `enforce_posture_gate` call per launch path (`python -m`, `python -m mcp_servers.mdq`, launcher, rag served path with lifespan skip).
- AC-2 (REQ-002): characterization and per-server health pins pass without edit.
- AC-3 (REQ-003): `run_http` gate failure remains `SystemExit` uncaught (start-path pin `tests/mcp_servers/test_posture_gate_start_path.py:36-47` green); rag lifespan conversion pin `test_rag_pipeline_lifespan.py:146-159` green.
- AC-4 (REQ-004): `sys.modules.setdefault` call and the gate-less `RuntimeError` pins (`:63` `:69` `:84`) green without edit.
- AC-5 (REQ-005): docs `mcp_02_02` `:124` sentence states once per process; ruff clean.

## Tests
- REQ-001: targeted pytest on `tests/mcp_servers/test_posture_gate_start_path.py` (new counting tests) plus `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py` (unchanged pins, confirm green). No full-suite run.
- REQ-005: fast validation gates for the changed files.
- diff-cover: `scripts/` rows change, so changed lines must reach `--fail-under=90` per `rules/toolchain.md` section 7; the counting tests cover the record helpers and the check/mark branches in `server.py` and the rag lifespan. The removed `__main__` lines are not measured (deletions add no changed lines to cover).

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` `:124` gains one sentence stating the once-per-process rule (the Issue's Documentation Impact asks to confirm such a sentence exists after the fix). No other docs page states the duplication; no test pins the wording.

## Assumptions
- Owner decision recorded this run (the Issue's Unresolved Question): the rag lifespan gate stays for lifespan-only routes and skips when the record shows a prior run; the counting test isolates record state per test (record cleared in the fixture; no production reset API).
- The record is keyed by module name (the key `_enforce_startup_posture_gate` already resolves), not by the display label, so no wrapper signature changes.
- `python -m` entry modules whose `__main__` blocks call `run_http` directly are covered by delegation; tests that run entry modules through real `run_http` stay green because the gate still executes there.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the ten `__main__` blocks should keep a first-run gate call for readability even though `run_http` owns the gate (shapes preserved but requires the wrapper itself to be record-aware, which breaks same-process repeated direct pins listed in Background) | No recorded preference; the Issue's AI Instruction prefers no-op-on-second-call "if it keeps all entry-point shapes intact", which the pure-wrapper pins contradict | Owner decision. Recommended: deletion route (this Plan's choice) plus record-aware launch-path mechanisms; override: record-aware wrappers plus test resets, which expands test targets beyond the Issue's two files | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/security/startup_flow.py` | Modify | Medium: pure gate rule consumed by all ten server wrappers plus mdq_security_validation | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/server.py` | Modify | Medium: shared start path for all server processes | 14 | High (98% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Medium: served-path lifespan skip changes that route's failure shape | 11 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low: `__main__` entry block only | 15 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_server.py` | Modify | Low: `__main__` entry block only | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | Low: `__main__` entry block only | 10 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low: `__main__` entry block only | 11 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_server.py` | Modify | Low: `__main__` entry block only | 14 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Low: `__main__` entry block only | 13 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low: `__main__` entry block only | 12 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low: `__main__` entry block only | 12 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Low: `__main__` entry block only | 10 | High (97% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify | Low: new counting tests, existing pins unchanged | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Modify | Low: one sentence | 11 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (14 rows): one additive helper pair in the shared gate-rule module, one launch-path check/mark pair in `server.py`, one read in the rag lifespan, ten one-line deletions. No public API change beyond the new helpers; `enforce_posture_gate` signature unchanged.
- Import graph: new edge `mcp_servers.server → shared.security.startup_flow` (permitted, `.importlinter` `mcp_servers → shared` at `:16`); `startup_flow` imports nothing from `mcp_servers` so no cycle. Rag lifespan already imports the module. No contract changes; `lint-imports` reports 10 contracts KEPT at HEAD.
- Dependency graph (`rg "from shared.security.startup_flow import" scripts/`): consumers are the ten wrappers plus `mdq_security_validation.py`; only the launch-path consumers change behavior, wrapper consumers are unaffected.
- Historical analysis: churn and bus factor filled by `tools/fill_affected_areas.py`; `server.py` and `startup_flow.py` are the riskier targets (shared start path).
- Operational dependency: no MCP server process holds sockets at plan time (`pgrep -f mcp_servers` empty result confirmed against a real pattern); no DB files or locks involved; no `ss` findings needed.
- Consumer scan: `mark_posture_gate_run` / `posture_gate_has_run` have no consumers before this plan; `sys.modules.setdefault` and gate resolution unchanged. No symbol renamed or removed.
- Predictable fallout: no docs pins; characterization and health-pin modules run without edit; the rag served-path shape change (SystemExit from `run_http` first) is the only observable behavior change and is stated in Problem/Intent.

## Implementation steps
1. **Phase 1: Record helpers**
   - [ ] Add the per-process record, `mark_posture_gate_run(module_name)`, `posture_gate_has_run(module_name)` to `scripts/shared/security/startup_flow.py` (REQ-001; REQ-002).
2. **Phase 2: Launch-path delegation**
   - [ ] Edit `_enforce_startup_posture_gate` in `scripts/mcp_servers/server.py`: early return when the record already has the `app_module` module; mark after the gate run (REQ-001; REQ-004).
   - [ ] Edit the rag `_lifespan` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`: skip the gate call when the record already has this module; conversion retained for first-run-in-lifespan (REQ-001; REQ-003).
   - [ ] Remove the direct `_enforce_posture_gate()` call from the `__main__` blocks of the ten target modules `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, and the rag module (REQ-001; the ten module target rows).
3. **Phase 3: Tests and docs**
   - [ ] Add the gate-count tests for `python -m`, `python -m mcp_servers.mdq`, the launcher, and the rag served path, with per-test record isolation (REQ-001; `tests/mcp_servers/test_posture_gate_start_path.py`).
   - [ ] Reword the posture paragraph at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` line 124 with the one-sentence once-per-process statement (REQ-005).
4. **Phase 4: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files (REQ-002; REQ-003; REQ-005; all target rows).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/security/startup_flow.py` | Unit (record helpers + unchanged pure rule) | `uv run pytest tests/shared/test_security_startup_flow.py` | Existing pins green; counting fixtures clear the record |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Unit (new counting tests, existing pins) | `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` | Exactly one gate call per launch path; start-path pins green |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Unit (helper pins, unchanged) | `uv run pytest tests/mcp_servers/test_posture_gate_characterization.py` | Green without edit |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py` + `test_rag_pipeline_health_posture.py` | Unit (lifespan-first and direct-call pins, unchanged) | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Conversion pin green; repeated direct pins green |
| `scripts/mcp_servers/server.py` + ten module rows | Static checks + graph | `uv run python tools/run_validation_gates.py` and `uv run lint-imports` | ruff clean; no new contract violation; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the record is process-global, so a production or test process that imports the app and runs `run_http` after a lifespan-first route would skip the second gate run — the intended no-op, but a test that expects a gate call after a prior run in the same process will see zero calls → **Mitigation**: counting tests clear the record per test (fixture); the plan explicitly forbids production reset APIs.
- **Risk**: the rag served-path failure shape changes from `RuntimeError` to `SystemExit` (gate runs in `run_http` first) — operators scripting on rag boot-failure exit behavior could see a different shape → **Mitigation**: recorded in Problem/Intent; aligns with the landed mcp001 SystemExit contract; lifespan conversion still applies for lifespan-only routes, pinned by `test_rag_pipeline_lifespan.py:146-159`.
- **Risk**: `run_http` may be called twice programmatically in one process (launcher retry), and the second call would be a record no-op — if the posture was invalidated between calls, the second run would not re-enforce → **Mitigation**: `run_http` resolves gate state per process by design; re-arming after invalidation is out of scope (Postures are startup-time snapshots per `mcp_02_02:126`); recorded, no test exists for cross-call invalidation.
- **Risk**: record keyed by module name means `python -m` runpy instances registered as `__main__` map through the same `app_module` name used by `_enforce_startup_posture_gate`; a mismatch between `__main__` and `app_module` keys could double-run the gate in a hybrid route → **Mitigation**: key on the resolved `module_name` (the value `setdefault` registers), verified at `server.py:322`; the `python -m` counting test is the check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record helpers in `startup_flow.py` | Completed | — | 20261222-121926 | Batch close 20261222: end-of-batch run pytest Pass (filtered full suite, -n logical, --cov=scripts, plus mdq rag-boundary run); diff-cover Pass (100% of 9 changed lines). See archived procedure Notes in implementations/done/. |
| 2 | `run_http` delegation, rag lifespan skip, ten `__main__` deletions | Completed | — | 20261222-121926 | Batch close 20261222: end-of-batch run pytest Pass (filtered full suite, -n logical, --cov=scripts, plus mdq rag-boundary run); diff-cover Pass (100% of 9 changed lines). See archived procedure Notes in implementations/done/. |
| 3 | Counting tests + docs sentence | Completed | — | 20261222-121926 | Batch close 20261222: end-of-batch run pytest Pass (filtered full suite, -n logical, --cov=scripts, plus mdq rag-boundary run); diff-cover Pass (100% of 9 changed lines). See archived procedure Notes in implementations/done/. |
| 4 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-101000_01_scripts_shared_security_startup_flow.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-101000_02_scripts_mcp_servers_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_03_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_04_scripts_mcp_servers_shell_shell_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_05_scripts_mcp_servers_file_read_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_06_scripts_mcp_servers_file_write_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_07_scripts_mcp_servers_file_delete_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_08_scripts_mcp_servers_git_git_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_09_scripts_mcp_servers_github_github_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_10_scripts_mcp_servers_mdq_mdq_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_11_scripts_mcp_servers_cicd_cicd_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_12_scripts_mcp_servers_web_search_web_search_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-101000_13_tests_mcp_servers_test_posture_gate_start_path.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-101000_14_docs_22_mcp_mcp_02_02_startup-modes-and-health.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-133553
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/shared/security/startup_flow.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, the ten `scripts/mcp_servers/*/*_server.py` module rows, `tests/mcp_servers/test_posture_gate_start_path.py`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; ten `__main__` call sites verified in Step 2; `run_http` gate call verified at `scripts/mcp_servers/server.py:435`; rag lifespan verified at `rag_pipeline_server.py:117` | `scripts/shared/security/startup_flow.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, ten module rows | Phase 1, Phase 2 | AC-1 | Validation plan rows 1 and 2 | Confirmed by repository evidence |
| REQ-002 | Constraints (fail-closed stays) + Background pins verified at `tests/mcp_servers/git/test_git_health_posture.py:128` `:149`, `tests/mcp_servers/cicd/test_cicd_health_posture.py:258` `:308`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py:177` `:215` (adversarial correction beyond the Issue's test target list) | `scripts/shared/security/startup_flow.py` (record kept outside the pure rule) | Phase 1 | AC-2 | Validation plan rows 3 and 4 | Confirmed by repository evidence |
| REQ-003 | Required Changes + Constraints (mcp001 SystemExit, landed `plans/done/20261026-222848_mcp001_systemexit-not-caught-by-run_http.md`); start-path pin verified at `tests/mcp_servers/test_posture_gate_start_path.py:36-47`, lifespan conversion pin at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py:146-159` | `scripts/mcp_servers/server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Phase 2 | AC-3 | Validation plan rows 2 and 4 | Confirmed by repository evidence |
| REQ-004 | Constraints (mcpstartup001 `sys.modules.setdefault` stays) verified at `scripts/mcp_servers/server.py:322`; gate-less pins `tests/mcp_servers/test_posture_gate_start_path.py:69` `:84` | `scripts/mcp_servers/server.py` | Phase 2 | AC-4 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Documentation Impact verified at `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:124` (no once-per-process sentence today) | `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` | Phase 3 | AC-5 | Validation plan row 5 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-101000 -->
