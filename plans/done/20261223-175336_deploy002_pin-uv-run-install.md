## Goal
- Every `uv run` step of the deploy scripts runs in the environment of the intended root, whatever the caller's working directory is.

## Priority
High

## Scope
- **In-Scope**: `uv run` pinning in the five deploy files, the root and path handling it needs, the `start_agent.sh` header, `tests/deploy/`, and one deployment-doc paragraph.
- **Out-of-Scope**: the Audit Writer mechanism behind the `unavailable` state, health-gate semantics, `scripts/`, the compiled binaries, the binary-freshness warning, and `deploy/build_binaries.sh`.
- **Dependencies**: N/A: none. The recovery-procedure working-directory issue (dbref014) shares the theme only.

## Background
Found during the 2026-12-23 production deploy (commit `80182bc53`): an agent start from the repository checkout ran the Audit Writer with the checkout's `.venv`, and startup failed with `shell.execution not proven`.

## Problem
The deploy files call `uv run` without a pin (`init_db.sh` pins with `cd`), so the interpreter comes from the caller's directory while paths come from the production root.

## Reason for Change
Production startup failed once and every later start from the checkout repeats the exposure.

## Implementation Intent
One mechanism: `uv run --directory <root>`. It fixes the project, the venv, the working directory, and `sys.path`. Startup order, the readiness gate, traps, the binary launch, and `--frozen --no-dev` stay unchanged.

## Requirements
- `REQ-001`: every executed `uv run` call in the five deploy files uses `--directory` with the intended root.
- `REQ-002`: steps that run deployed code (`setup_services.sh`, `load_env.sh`) use the production root when `/opt/llm/pyproject.toml` exists, else the checkout; `DEPLOY_ROOT` overrides it.
- `REQ-003`: a relative path override handed to a Python step keeps resolving against the caller's directory.
- `REQ-004`: `init_db.sh` uses the same flag form, with `DEPLOY_ROOT` defaulting to `/opt/llm`.
- `REQ-005`: the `start_agent.sh` header no longer states a launch-directory precondition.
- `REQ-006`: behavior tests prove the pinning from a foreign working directory.
- `REQ-007`: the deployment doc states the guarantee.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `deploy/start_agent.sh` | Modify the three `uv run` calls and the header comment. | Add `--directory "${REPO_ROOT}"`, absolutize `DEPLOY_RUN` and `AUDIT_WRITER_CONFIG_PATH` overrides, and drop the launch-directory precondition. | REQ-001, REQ-003, REQ-005; AC-1, AC-3 | `deploy/start_agent.sh` `aw_check`, writer start, workflow validate; header comment (checked in Step 3) | `tests/deploy/test_uv_run_root_pinning.py` | Verified |
| `deploy/setup_services.sh` | Modify every `uv run` call and add `DEPLOY_ROOT`. | Pin to the runtime root (production when present) and absolutize path overrides. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `deploy/setup_services.sh` `REPO_ROOT` assignment, `read_llm_base`, fingerprint gate, `eventbus.app` start, readiness predicate (checked in Step 3) | `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py` | Verified |
| `deploy/load_env.sh` | Modify the `uv run` call in `preflight_eventbus_tokens`. | Pin to the caller's `DEPLOY_ROOT`. | REQ-001, REQ-002; AC-1 | `deploy/load_env.sh` `preflight_eventbus_tokens` (checked in Step 3) | `tests/deploy/test_load_env_gate.py`, `tests/deploy/test_uv_run_root_pinning.py` | Verified |
| `deploy/init_db.sh` | Modify every `cd /opt/llm && ... uv run` subshell to the flag form. | Use the one mechanism; `DEPLOY_ROOT` defaults to `/opt/llm`. | REQ-001, REQ-004; AC-1, AC-4 | `deploy/init_db.sh` seven `uv run` calls, all inside `cd /opt/llm` subshells (checked in Step 3) | `tests/deploy/test_uv_run_root_pinning.py` | Verified |
| `deploy/deploy.sh` | Modify the two `uv run` calls. | Add `--directory "${REPO_ROOT}"` (source checkout). | REQ-001; AC-1 | `deploy/deploy.sh` `agent.workflow.validate` calls (checked in Step 3) | `tests/deploy/test_uv_run_root_pinning.py` | Verified |
| `tests/deploy/test_uv_run_root_pinning.py` | Create new behavior tests. | Prove pinning from a foreign working directory. | REQ-006; AC-5 | Driver style in `tests/deploy/test_setup_services_audit_writer.py` `_run_section` (checked in Step 3) | itself | Verified |
| `tests/deploy/test_setup_services_eventbus.py` | Modify the sandbox environment. | Set `DEPLOY_ROOT` to the checkout so the sandbox never binds `/opt/llm/.venv`. | REQ-002; AC-4 | `tests/deploy/test_setup_services_eventbus.py` `_run_setup` env (checked in Step 3) | itself | Verified |
| `tests/deploy/test_setup_services_llm_gate.py` | Modify the sandbox environment. | Set `DEPLOY_ROOT` to the checkout. | REQ-002; AC-4 | `tests/deploy/test_setup_services_llm_gate.py` env block with `DEPLOY_SCRIPTS` (checked in Step 3) | itself | Verified |
| `tests/deploy/test_load_env_gate.py` | Modify the two preflight drivers. | Set `DEPLOY_ROOT` in drivers that call `preflight_eventbus_tokens` under `set -u`. | REQ-002; AC-4 | `tests/deploy/test_load_env_gate.py` `_write_preflight_driver` and the presence-gate preflight driver (checked in Step 3) | itself | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Modify the `uv run` paragraph. | State the working-directory independence guarantee. | REQ-007; AC-6 | `docs/90_deployment/deployment_01_deployment.md` paragraph starting `The deployment scripts do not run` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/deploy/test_setup_services_audit_writer.py` | `uv` stub matches `$*` for `--check`; an added `--directory` keeps it valid. | `deploy/start_agent.sh` |
| `tests/deploy/test_start_agent_preflight.py` | Static order checks on the script text must stay green. | `deploy/start_agent.sh` |
| `tests/deploy/test_init_db_schema_gate.py` | Runs the real `init_db.sh`; skipped without `/opt/llm`. | `deploy/init_db.sh` |
| `tests/deploy/test_init_db_eventbus_schema.py` | Runs the real `init_db.sh`. | `deploy/init_db.sh` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): every executed `uv run` line in the five files carries `--directory`; `echo` hint lines are excluded.
- `AC-2` (`REQ-002`): with `DEPLOY_ROOT` unset and `/opt/llm/pyproject.toml` present, `setup_services.sh` resolves `/opt/llm`.
- `AC-3` (`REQ-003`, `REQ-005`): a relative `AUDIT_WRITER_CONFIG_PATH` reaches the writer as an absolute path under the caller's directory; the header states no launch directory.
- `AC-4` (`REQ-002`, `REQ-004`): all existing `tests/deploy/` tests pass.
- `AC-5` (`REQ-006`): the new tests fail on the unfixed scripts and pass after the fix.
- `AC-6` (`REQ-007`): `uv run python tools/run_validation_gates.py` passes with the updated paragraph.

## Tests
In `tests/deploy/test_uv_run_root_pinning.py`:
- `REQ-001`: scan the five files for executed `uv run` lines without `--directory`.
- `REQ-001`: run the extracted audit-writer section from a foreign directory with a `uv` stub that records its arguments; assert `--directory <REPO_ROOT>`.
- `REQ-002`: run `preflight_eventbus_tokens` with a recording stub and `DEPLOY_ROOT` set; assert the recorded root.
- `REQ-002`: evaluate the `DEPLOY_ROOT` default block of `setup_services.sh` with the variable unset and set.
- `REQ-003`: run the section with a relative config override and assert the absolute argument.

## Documentation Impact
Update `docs/90_deployment/deployment_01_deployment.md`: each step runs with `uv run --directory`, so the caller's working directory selects neither the environment nor the modules. No command list or file inventory.

## Assumptions
- `--directory` behaves the same in uv 0.13.8 as in the probed 0.11.19; both list the option.
- An operator does not export `UV_PROJECT` or `UV_PROJECT_ENVIRONMENT`; either would redirect the environment by explicit choice.
- Production verification (writer interpreter path after a start from the checkout) is a post-push hand-off to the deploy skill, not a Plan step.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Why the dev-venv writer passed the script check while clients saw it unavailable. | No writer traceback. | Re-check during the post-deploy verification; file an issue if it recurs. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `deploy/start_agent.sh` | Modify | Medium | 3 | High (100% single author) | not applicable (not rsynced) |
| `deploy/setup_services.sh` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `deploy/load_env.sh` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `deploy/init_db.sh` | Modify | Medium | 6 | High (100% single author) | not applicable (not rsynced) |
| `deploy/deploy.sh` | Modify | Low | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/deploy/test_uv_run_root_pinning.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/deploy/test_setup_services_eventbus.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/deploy/test_setup_services_llm_gate.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/deploy/test_load_env_gate.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- Mechanism: `--directory`, not `--project` or `cd`. A probe with two projects showed `--project` keeps the caller's directory on `sys.path`, where a same-named module shadows the deployed one.
- Root: `start_agent.sh` and `deploy.sh` use `REPO_ROOT` (`deploy.sh` validates source files). `setup_services.sh` and `load_env.sh` run `/opt/llm/scripts`, and their `REPO_ROOT` is the checkout, so they use `DEPLOY_ROOT`. `init_db.sh` keeps `/opt/llm`.
- `DEPLOY_ROOT="${DEPLOY_ROOT:-...}"` follows the existing `DEPLOY_SCRIPTS` override pattern, so sandbox tests never bind the production venv.
- Because `--directory` changes the working directory, overrides (`DEPLOY_SCRIPTS`, `DEPLOY_DB`, `DEPLOY_RUN`, `WORKFLOW_JSON`, `EVENTBUS_CONFIG_PATH`, `LLMAGENT_CONFIG_DIR`, `AUDIT_WRITER_CONFIG_PATH`, `DEPLOY_ROOT`) pass through `realpath -m` in the script that reads them. In `init_db.sh` they already resolve under `/opt/llm`; leave that behavior.
- `echo` hint lines that already `cd /opt/llm` stay unchanged.

## Implementation steps
1. **Phase 1: Pin the start and service scripts**
   - [ ] Add `--directory` and override handling; rewrite the header (REQ-001, REQ-003, REQ-005; `deploy/start_agent.sh`)
   - [ ] Add `DEPLOY_ROOT` and pin every call (REQ-001, REQ-002, REQ-003; `deploy/setup_services.sh`)
   - [ ] Update the preflight call (REQ-002; `deploy/load_env.sh`)
2. **Phase 2: Pin the initialization and deploy scripts**
   - [ ] Replace the `cd` subshells (REQ-004; `deploy/init_db.sh`)
   - [ ] Update the two validation calls (REQ-001; `deploy/deploy.sh`)
3. **Phase 3: Tests, documentation, verification**
   - [ ] Add the behavior tests (REQ-006; `tests/deploy/test_uv_run_root_pinning.py`)
   - [ ] Set `DEPLOY_ROOT` in the sandbox drivers (REQ-002; `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_load_env_gate.py`)
   - [ ] Update the paragraph (REQ-007; `docs/90_deployment/deployment_01_deployment.md`)
   - [ ] Run `tests/deploy/` and the validation gates, including the deploy script checks (REQ-006; `tests/deploy/test_uv_run_root_pinning.py`)

### Release units
**Unit**: pinning | **Phases**: 1, 3 | **Reason**: Phase 1 introduces `DEPLOY_ROOT`, which the existing sandbox tests set only in Phase 3.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/deploy/` | Integration | `uv run pytest tests/deploy -n 0` | all pass | 61 passed |
| deploy scripts | Static | `shellcheck` on the five files | no new findings | Not run on host: recorded at implementation |
| `docs/` | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: changing the working directory moves a relative value defined in `.env` or a config file. → **Mitigation**: likelihood low; shipped configs use absolute `/opt/llm` paths, and script overrides are absolutized.
- **Risk**: `--directory` makes the writer's `$!` differ in signal behavior. → **Mitigation**: likelihood low; `uv` stays the parent process as today, and the stop-on-exit test covers the trap.
- **Risk**: a sandbox test binds the production venv. → **Mitigation**: likelihood medium without the override; every sandbox driver sets `DEPLOY_ROOT`.
- **Risk**: production modes differ from development. → **Mitigation**: likelihood low; `DEPLOY_ROOT` falls back to the checkout when `/opt/llm/pyproject.toml` is absent, and `--frozen --no-dev` is unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin start and service scripts | Completed | — | 20261223-190022 |  |
| 2 | Pin initialization and deploy scripts | Completed | — | 20261223-190022 |  |
| 3 | Tests, documentation, verification | Completed | — | 20261223-190022 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185610_01_deploy_start_agent.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185610_02_deploy_setup_services.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185610_03_deploy_load_env.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185610_04_deploy_init_db.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185610_05_deploy_deploy.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185610_06_tests_deploy_test_uv_run_root_pinning.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-185610_10_docs_90_deployment_deployment_01_deployment.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-170030_deploy002_pin-uv-run-install.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-175336
- **Evidence revision**: bdd5046d35d5daf88bbc58640880439adec1f0c0
- **Related target files**: `deploy/start_agent.sh`, `deploy/setup_services.sh`, `deploy/load_env.sh`, `deploy/init_db.sh`, `deploy/deploy.sh`, `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_load_env_gate.py`, `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `deploy/start_agent.sh` | 1 | AC-1, AC-3 | `tests/deploy/test_uv_run_root_pinning.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent | `deploy/start_agent.sh` | 1 | AC-1, AC-3 | `tests/deploy/test_uv_run_root_pinning.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes | `deploy/start_agent.sh` | 1 | AC-1, AC-3 | `tests/deploy/test_uv_run_root_pinning.py` | Explicit in issue |
| REQ-001 | Required Changes | `deploy/setup_services.sh` | 1 | AC-1, AC-2, AC-3 | `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py` | Confirmed by repository evidence |
| REQ-002 | Problem; verified REPO_ROOT derivation | `deploy/setup_services.sh` | 1 | AC-1, AC-2, AC-3 | `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent | `deploy/setup_services.sh` | 1 | AC-1, AC-2, AC-3 | `tests/deploy/test_uv_run_root_pinning.py`, `tests/deploy/test_setup_services_eventbus.py`, `tests/deploy/test_setup_services_llm_gate.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `deploy/load_env.sh` | 1 | AC-1 | `tests/deploy/test_load_env_gate.py`, `tests/deploy/test_uv_run_root_pinning.py` | Confirmed by repository evidence |
| REQ-002 | Problem; verified REPO_ROOT derivation | `deploy/load_env.sh` | 1 | AC-1 | `tests/deploy/test_load_env_gate.py`, `tests/deploy/test_uv_run_root_pinning.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `deploy/init_db.sh` | 2 | AC-1, AC-4 | `tests/deploy/test_uv_run_root_pinning.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent | `deploy/init_db.sh` | 2 | AC-1, AC-4 | `tests/deploy/test_uv_run_root_pinning.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `deploy/deploy.sh` | 2 | AC-1 | `tests/deploy/test_uv_run_root_pinning.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations | `tests/deploy/test_uv_run_root_pinning.py` | 3 | AC-5 | `tests/deploy/test_uv_run_root_pinning.py` | Explicit in issue |
| REQ-002 | Problem; verified REPO_ROOT derivation | `tests/deploy/test_setup_services_eventbus.py` | 3 | AC-4 | `tests/deploy/test_setup_services_eventbus.py` | Confirmed by repository evidence |
| REQ-002 | Problem; verified REPO_ROOT derivation | `tests/deploy/test_setup_services_llm_gate.py` | 3 | AC-4 | `tests/deploy/test_setup_services_llm_gate.py` | Confirmed by repository evidence |
| REQ-002 | Problem; verified REPO_ROOT derivation | `tests/deploy/test_load_env_gate.py` | 3 | AC-4 | `tests/deploy/test_load_env_gate.py` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-6 | validation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185610 -->
