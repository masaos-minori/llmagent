## Goal
- Give `eventbus.sqlite` one scripted pre-deploy create-and-verify owner, `deploy/init_db.sh`, by running `eventbus.db_tools ensure` and `eventbus.db_tools verify` there, and make the script comment, the tests, and the deployment guide state the same owner.

## Priority
Medium

## Scope
- **In-Scope**: one EventBus create-and-verify step in `deploy/init_db.sh` after the three-domain fingerprint gate; the corrected ownership comment of that script; tests that pin the new contract (absent, canonical, and malformed EventBus database, and the call order) in place of the test that pins the opposite.
- **Out-of-Scope**: the behavior of `eventbus.db_tools` and of `_init_schema`; the three-domain gate and `create_schema.py` (tracked by the create-schema gate issue); recovery staging; the recovery drill branch of `init_db.sh`; `deploy/deploy.sh`; any `docs/*.md` change.
- **Dependencies**: N/A: none. The create-schema gate plan changes `scripts/db/create_schema.py`, a different file; the two can land in either order.

## Background
- `docs/90_deployment/deployment_01_deployment.md:311-314` lists, under "Responsibilities of init_db.sh", that it creates `eventbus.sqlite` with `python -m eventbus.db_tools ensure` and verifies it with `eventbus.db_tools verify`, aborting on any deviation.
- `deploy/init_db.sh:36-40` says the script "no longer resolves, validates, or touches eventbus.sqlite" and that "deploy.sh delegates entirely to `eventbus.db_tools ensure` and `eventbus.db_tools verify`". `tests/deploy/test_init_db_eventbus_schema.py` repeats that premise in its docstring and pins it with `test_init_db_ignores_eventbus_database`, which provisions a malformed EventBus database and expects `init_db.sh` to exit 0.
- No script performs the call: `rg db_tools deploy` finds only those comment lines, and `deploy/deploy.sh` has no `db_tools`, `ensure`, or `verify` reference (checked in Step 3). `deploy/deploy.sh` copies `config/eventbus.toml` to the deployed configuration directory (`:177`) and never creates or opens a database.
- History (checked in Step 2): commit `add36ad68` (2026-11-10) made the EventBus the only owner of `eventbus.sqlite`, and its archived procedure for `deploy/init_db.sh` states the intended call site: add `eventbus.db_tools ensure` after the `create_schema.py` call and replace the inline shape gate with `eventbus.db_tools verify` (`implementations/done/20261110-102050_05_deploy_init_db.sh.md`). Commit `b98b5fa63` (2026-11-11) then removed the script's EventBus handling and wrote in its message "deploy.sh ensure/verify", which was never implemented. The missing call is a leftover of that cutover.
- `eventbus.db_tools.ensure` creates the database when absent through the service's own open path, fingerprint-validates a current one, and raises `RuntimeError` for any other database leaving it unchanged; `verify` adds `PRAGMA integrity_check` and a read-only fingerprint (`scripts/eventbus/db_tools.py:62-91`). Both read the path from `EVENTBUS_CONFIG_PATH` (default `/opt/llm/config/eventbus.toml`) and need no token variables (`:1-12`, `scripts/eventbus/config.py:25-27`).
- The service does not depend on the script: `open_db` runs `_init_schema`, which fingerprints the database at service start (`scripts/eventbus/schema.py:28-44`). The gap is the missing documented pre-deploy step.
- This host has `/opt/llm/pyproject.toml`, so the sandboxed `init_db.sh` tests run here (they skip on a host without it); the sandbox points `DEPLOY_SCRIPTS`, `DEPLOY_DB`, `LLMAGENT_CONFIG_DIR`, and `EVENTBUS_CONFIG_PATH` at a temporary directory.
- `deploy/deploy.sh` prints `bash deploy/init_db.sh` as the next step (`:228`) and does not copy `init_db.sh` to the installation root, so the script runs from the checkout.

## Problem
- An operator who follows the guide believes `init_db.sh` created and verified `eventbus.sqlite`; it does neither. A missing or malformed EventBus database is first noticed when `setup_services.sh` starts the service, and the file is created by the service with no scripted pre-deploy check.

## Reason for Change
- The guide is the runbook for a fail-closed deployment, so a documented gate that does not run misleads the operator exactly where the safe order matters. The service still refuses a malformed database, which is why this is Medium.

## Implementation Intent
- Wire the step the maintainer's cutover design named: `ensure` then `verify` in `init_db.sh`, after the three-domain gate and before the dedup store step. Keep create-only, no-migration, archive-then-recreate behavior, and abort with a message that names the file and the recovery steps. Replace the comment and the test that state the opposite.

## Requirements
- `REQ-001`: `deploy/init_db.sh` runs `eventbus.db_tools ensure` and then `eventbus.db_tools verify` from `/opt/llm` with `PYTHONPATH` set to the deploy scripts directory and the same `uv` flags as the other steps, after the three-domain fingerprint gate and before the dedup store step; the EventBus configuration path override of the environment is honored and no token variable is required.
- `REQ-002`: When either command fails, `init_db.sh` exits 1 with a `[FATAL]` message that names `eventbus.sqlite`, states that migration is not supported, and lists the archive (`python -m eventbus.db_tools rotate`), remove-or-rename, and re-run steps; the completion banner is not printed.
- `REQ-003`: The ownership comment of `deploy/init_db.sh` and the docstrings of `tests/deploy/test_init_db_eventbus_schema.py` state that `init_db.sh` creates and verifies the EventBus database through `eventbus.db_tools`, and no text says `deploy.sh` delegates.
- `REQ-004`: Tests pin the contract: an absent database is created at the configured path, a canonical one is accepted, a malformed one aborts with a non-zero exit and an unchanged file, and the script text orders `create_schema.py`, `ensure`, `verify`, and the dedup step.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `deploy/init_db.sh` | Add the EventBus `ensure` then `verify` step with the `[FATAL]` abort, and replace the ownership comment | The comment at `:36-40` says the script does not touch `eventbus.sqlite` and that `deploy.sh` delegates; neither script calls the tool (checked in Step 2 and Step 3) | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `deploy/init_db.sh:32-40` (create_schema call and comment), `:56-` (three-domain gate), the dedup step that follows; `rg db_tools deploy` finds only the comment (checked in Step 3) | `tests/deploy/test_init_db_eventbus_schema.py` | Verified |
| `tests/deploy/test_init_db_eventbus_schema.py` | Replace `test_init_db_ignores_eventbus_database` with sandboxed tests for an absent, a canonical, and a malformed EventBus database, add the static call-order test, and update the module and fixture docstrings | The existing test pins the opposite contract (`:155-170`) and its docstrings repeat the stale premise (`:1-12`, `:49-58`) (checked in Step 3) | REQ-003, REQ-004; AC-3, AC-4 | `tests/deploy/test_init_db_eventbus_schema.py:155-190` (the ignore test and the two `db_tools` verify tests) (checked in Step 3) | `tests/deploy/test_init_db_eventbus_schema.py` | Verified |
| `tests/deploy/test_init_db_schema_gate.py` | Replace `test_eventbus_marker_does_not_affect_init_db` with a test that the EventBus step refuses a marker-carrying EventBus database, and update the module docstring and the comments that state the old delegation | Plan amendment (fallout): the test pins the old contract that `init_db.sh` ignores the EventBus database and fails once the EventBus step runs; found when the first two procedures were executed | REQ-003, REQ-004; AC-3, AC-5 | `tests/deploy/test_init_db_schema_gate.py:408-422` (the test), `:9-10`, `:73-74`, `:409-411`, `:446-447` (stale delegation text); `uv run pytest tests/deploy` gave `1 failed, 97 passed` with the step in place (checked at execution) | itself | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/db_tools.py` | The `ensure` and `verify` commands, their exit codes, and the `rotate` command named in the abort message; MUST NOT change | REQ-001, REQ-002 |
| `scripts/eventbus/config.py` | `get_config_path` honors `EVENTBUS_CONFIG_PATH` with a default; MUST NOT change | REQ-001 |
| `deploy/deploy.sh` | Copies `config/eventbus.toml` and prints the `init_db.sh` next step; MUST NOT change | REQ-001 |
| `docs/90_deployment/deployment_01_deployment.md` | Lines 311-318 already state the contract the change makes true; no edit needed | REQ-003 |
| `implementations/done/20261110-102050_05_deploy_init_db.sh.md` | The maintainer's original call-site decision for this script | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): in the sandbox, an absent EventBus database is created at the configured `db_path` and `init_db.sh` exits 0 with the completion banner; a canonical one is accepted with exit 0.
- AC-2 (REQ-002): in the sandbox, a malformed EventBus database makes `init_db.sh` exit 1, the output names `eventbus.sqlite`, the banner is absent, and the database file is byte-identical afterwards.
- AC-3 (REQ-003): the script comment and the test docstrings name `init_db.sh` as the owner, and `rg "deploy.sh delegates" deploy tests/deploy` returns nothing.
- AC-4 (REQ-004): the static test asserts the order `create_schema.py`, `eventbus.db_tools ensure`, `eventbus.db_tools verify`, then the dedup step; the new tests fail before the change (malformed and absent cases) and pass after it; `bash -n deploy/init_db.sh` exits 0.
- AC-5 (REQ-004): in the sandbox, a marker-carrying EventBus database makes `init_db.sh` exit 1 after the three-domain gate printed its success line, the output names the unexpected marker table, the banner is absent, and the database's schema objects are unchanged.

## Tests
- REQ-001, REQ-004: sandboxed absent and canonical cases and the static order test in `tests/deploy/test_init_db_eventbus_schema.py`.
- REQ-002: the sandboxed malformed case asserting exit code, message, absent banner, and an unchanged file hash.
- REQ-003: `rg` check recorded in the validation report.
- Mutation check: remove the new step from the script and confirm the absent, malformed, and order tests fail.

## Documentation Impact
N/A: no `docs/*.md` change. `docs/90_deployment/deployment_01_deployment.md:311-314` and `:318` already describe `init_db.sh` creating and verifying `eventbus.sqlite` and the archive-then-recreate recovery; the change makes the script match them (checked in Step 3).

## Assumptions
- The owner is `init_db.sh`: it is the call site the guide names and the maintainer's cutover procedure of 2026-11-10 specified; the later removal described a `deploy.sh` step that does not exist. Putting the call in `deploy.sh` would run before the databases directory and the deployed configuration are ready, so it is rejected.
- `ensure` then `verify` run as the original design had them: `ensure` creates or validates, and `verify` adds the integrity check and a read-only fingerprint of the final file.
- The user that runs `init_db.sh` is the user that starts the service, as for the other databases `create_schema.py` creates; no ownership handling is added.
- The recovery drill branch of `init_db.sh` is left as it is; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` states that `eventbus.sqlite` is not drilled there.
- Plan amendment (fallout class, reported to the user): `tests/deploy/test_init_db_schema_gate.py` was added after execution began because its marker test pins the old contract; the Plan was already archived, so `tools/amend_plan.py` refused it and the row was added by hand with the same checks, on the user's decision.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a deployed host already holds an `eventbus.sqlite` that the new step would refuse | No check was run against the production database | The operator runs `python -m eventbus.db_tools verify` before the first run of the changed script; a refusal follows the documented archive-then-recreate steps | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `deploy/init_db.sh` | Modify | Medium: the operator's database initialization step; a new abort path | 9 | High | not applicable (not rsynced) |
| `tests/deploy/test_init_db_eventbus_schema.py` | Modify | Low | 4 | High | not applicable (rsynced) |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Findings (Step 2 and Step 3, checked by command and history): the three sources disagree; no script calls the tool; the intended owner is `init_db.sh` by the 2026-11-10 procedure; the service still validates at start; the guide already states the target behavior; the sandbox tests run on this host.
- Shape of the step: after the `OK: workflow.sqlite, rag.sqlite, session.sqlite match ...` line, an `if !` block runs, from `/opt/llm`, `python -m eventbus.db_tools ensure` and then `verify` with `PYTHONPATH` set to `DEPLOY_SCRIPTS`, `UV_SYSTEM_CERTS=true`, and `UV_PROD_FLAGS`, so `set -e` cannot skip the abort message; on success it prints an `OK:` line, and on failure the `[FATAL]` block of REQ-002 and `exit 1`. The environment's `EVENTBUS_CONFIG_PATH` passes through unchanged.
- Test shape: the sandbox helpers (`_provision_databases`, `_write_config`, `_write_init_db_driver`) are reused; the absent case provisions the three other databases only; the static test reads the script text and compares the positions of the four markers.
- Predictable fallout (checked in Step 3): no `tools/` or `scripts/` file changes, so no size gate, inventory, or generated block is affected; the shell lint gate (`bash -n`, `shellcheck` in CI) applies to the script.
- Quality baseline (Step 5): `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Wire the EventBus step**
   - [ ] Add the `ensure` then `verify` step with the `[FATAL]` abort and replace the ownership comment (REQ-001, REQ-002, REQ-003; `deploy/init_db.sh`)
2. **Phase 2: Pin the contract**
   - [ ] Replace the ignore test with the absent, canonical, and malformed sandbox tests, add the call-order test, and update the docstrings (REQ-003, REQ-004; `tests/deploy/test_init_db_eventbus_schema.py`)
   - [ ] Replace the marker test that pins the old contract with a refusal test and update the stale delegation text (REQ-003, REQ-004; `tests/deploy/test_init_db_schema_gate.py`)
3. **Phase 3: Verification**
   - [ ] Run `bash -n`, the targeted deploy tests, the mutation check, and `uv run python tools/run_validation_gates.py --full`; commit and push first; no deploy hand-off is needed because `init_db.sh` runs from the checkout (REQ-001 to REQ-004; `deploy/init_db.sh`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `deploy/init_db.sh` | Shell syntax | `bash -n deploy/init_db.sh` | exit 0 |
| `tests/deploy/test_init_db_eventbus_schema.py` | Sandboxed integration and static | `uv run pytest tests/deploy/test_init_db_eventbus_schema.py tests/deploy/test_init_db_schema_gate.py -q` | all pass; new tests included |
| `tests/deploy/test_init_db_schema_gate.py` | Sandboxed integration | `uv run pytest tests/deploy -q` | all pass; the marker-database refusal test replaces the old-contract test |
| `deploy/init_db.sh` | Mutation | remove the new step, run the new tests | the absent, malformed, and order tests fail; restore the step |
| `deploy/init_db.sh` | Text check | `rg "deploy.sh delegates" deploy tests/deploy` | no output |
| all targets | Full | `uv run python tools/run_validation_gates.py --full` | pass |

## Risks
- **Risk**: a production `eventbus.sqlite` that the service tolerates is refused by the stricter pre-deploy step → **Mitigation**: it is the same fingerprint the service applies at start (`_init_schema`), and UNK-01 has the operator run `verify` first; refusal follows the documented recovery.
- **Risk**: the new abort path runs before the dedup store step and hides its output when it fails → **Mitigation**: placement after the three-domain gate keeps the existing order of the other steps; the FATAL message states which step failed.
- **Risk**: sandbox tests are slow or skipped on a host without `/opt/llm/pyproject.toml` → **Mitigation**: the static order test does not skip, and the sandbox tests run on this host.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Wire the EventBus step in `deploy/init_db.sh` | Completed | — | 20261210-115944 |  |
| 2 | Replace and add tests in `tests/deploy/test_init_db_eventbus_schema.py` and replace the marker test in `tests/deploy/test_init_db_schema_gate.py` | Completed | — | 20261210-115944 |  |
| 3 | Verification (syntax, tests, mutation check, gates, commit, push) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-112336_01_deploy_init_db.sh.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261210-112336_02_tests_deploy_test_init_db_eventbus_schema.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-112336_03_tests_deploy_test_init_db_schema_gate.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095436_dbinit001_eventbus-db-init-owner.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-111606
- **Evidence revision**: b9efb3e8ad1cfae2b6bb7724298b78a01e9894fa
- **Related target files**: `deploy/init_db.sh`, `tests/deploy/test_init_db_eventbus_schema.py`, `tests/deploy/test_init_db_schema_gate.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; `deploy/init_db.sh:36-40`; cutover procedure of 2026-11-10 | `deploy/init_db.sh` | 1 | AC-1 | sandbox tests, order test | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (abort with a message naming the file) | `deploy/init_db.sh` | 1 | AC-2 | malformed sandbox test | Explicit in issue |
| REQ-003 | Issue Required Changes (one owner in comment, guide, test docstring) | `deploy/init_db.sh` | 1 | AC-3 | `rg` text check | Explicit in issue |
| REQ-003 | Issue Required Changes | `tests/deploy/test_init_db_eventbus_schema.py` | 2 | AC-3 | `rg` text check | Explicit in issue |
| REQ-004 | Issue Testing Expectations | `tests/deploy/test_init_db_eventbus_schema.py` | 2 | AC-1, AC-2, AC-4 | mutation check | Explicit in issue |
| REQ-003 | Plan amendment (fallout) | `tests/deploy/test_init_db_schema_gate.py` | 2 | AC-3 | `rg` text check | Confirmed by repository evidence |
| REQ-004 | Plan amendment (fallout) | `tests/deploy/test_init_db_schema_gate.py` | 2 | AC-5 | marker-database refusal test | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-112336 -->
