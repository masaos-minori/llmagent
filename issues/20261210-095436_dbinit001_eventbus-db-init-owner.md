# Give eventbus.sqlite one scripted pre-deploy create-and-verify owner and make the guide, scripts, and tests agree

## Priority
Medium

## Summary
Three repository sources disagree on who creates and verifies `eventbus.sqlite` before deployment, and no deploy script runs the EventBus-owned tool at all. The deployment guide says `init_db.sh` runs `eventbus.db_tools ensure` and `verify`; `init_db.sh` says it no longer touches the file and that `deploy.sh` delegates to those commands; `deploy.sh` and `init_db.sh` contain no call to them. Decide the owner once, wire the call, and correct the text and tests so the operator's runbook matches what runs.

## Background
- `docs/90_deployment/deployment_01_deployment.md:311-314` lists, under "Responsibilities of init_db.sh", that it creates `eventbus.sqlite` with `python -m eventbus.db_tools ensure` and verifies it with `eventbus.db_tools verify`, aborting on any deviation (Explicit in docs).
- `deploy/init_db.sh:36-40` says `init_db.sh` "no longer resolves, validates, or touches eventbus.sqlite; deploy.sh delegates entirely to `eventbus.db_tools ensure` and `eventbus.db_tools verify`" (Explicit in code). `tests/deploy/test_init_db_eventbus_schema.py` repeats that premise in its docstring and pins that `init_db.sh` ignores a malformed EventBus database (`test_init_db_ignores_eventbus_database`) (Explicit in tests).
- No script performs the call: the only `db_tools` hits under `deploy/` are the two comments in `init_db.sh`, and `deploy/deploy.sh` has no `db_tools`, `ensure`, or `verify` reference (Operationally observed, `rg db_tools deploy`). Outside tests and docs the module is referenced by `scripts/db/rotation.py`, `scripts/db/recovery_drill.py`, and the manifest only.
- The service does not depend on the script: `eventbus.db_conn.open_db` runs `_init_schema`, which fingerprints the database with `assert_matches` (`scripts/eventbus/schema.py:28-44`), so a malformed database is refused when the EventBus starts (Explicit in code). The gap is that the documented pre-deploy step does not exist and a failure appears only at service start.
- `eventbus.db_tools` is documented as the deploy and operator entry point and runs without the EventBus token variables so that `init_db.sh` can use it (`scripts/eventbus/db_tools.py:1-12`) (Explicit in code).
- The implementation that moved EventBus creation out of `create_schema` was archived with `init_db.sh` as the intended caller (`implementations/done/20261110-102050_05_deploy_init_db.sh.md`), so the missing call is a leftover of that cutover (git history, Derived from confirmed evidence).

## Problem
An operator who follows the guide believes `init_db.sh` created and verified `eventbus.sqlite`. It did neither. A missing or malformed EventBus database is first noticed when `setup_services.sh` starts the service, and the file is created by the service itself with no scripted pre-deploy check.

## Reason for Change
The guide is the runbook for a fail-closed deployment, so a documented gate that does not run misleads the operator at the point where the safe order matters. The service still refuses a malformed database, which is why this is Medium and not High.

## Implementation Intent
Decide one owner for the EventBus pre-deploy create-and-verify step and make every statement follow it. Two paths are acceptable: wire `eventbus.db_tools ensure` and `verify` into the script the guide names (`init_db.sh`), or keep the current scripts and rewrite the guide and comments to say the EventBus creates and verifies its own database at start. Prefer the first, because `db_tools` was written for it and already runs without token variables. Keep create-only, no-migration, archive-then-recreate behavior.

## Target Files or Areas
- `deploy/init_db.sh`
- `docs/90_deployment/deployment_01_deployment.md`
- `tests/deploy/test_init_db_eventbus_schema.py`

## Required Changes
- Record the chosen owner and apply it to the script comment, the guide section, and the test docstring.
- If the call is wired: run `ensure` then `verify` against the configured `db_path`, abort on failure with a message naming the file, and keep the other three databases' gate unchanged.
- Update or replace the test that pins "init_db ignores the EventBus database" so it states the new contract, and keep the `verify` accept and refuse cases.
- Re-check the doc statements at `deployment_01_deployment.md:311-318` against the final behavior, including the archive-first instruction.

## Constraints
- No migration and no silent repair: a malformed existing database is refused, archived by the operator, then recreated.
- Do not touch `/opt/llm/db`; tests use the sandbox override already in the test module.
- `init_db.sh` runs without the EventBus token variables; the call must not require them.
- `docs/` text is English and follows `skills/DESIGN.md` Docs content policy; no function or key inventory is added.
- The Japanese echo messages of the scripts are kept in their language.

## Acceptance Criteria
- Exactly one script runs `eventbus.db_tools ensure` and `verify`, or the documentation states that the service owns creation, and no source claims the opposite.
- A malformed `eventbus.sqlite` is refused by the pre-deploy step before the service is started, or the text states that the refusal happens at service start.
- The three sources (script comment, guide, test docstring) describe the same owner.
- `uv run pytest tests/deploy/test_init_db_eventbus_schema.py -q` and the docs gates pass.

## Testing Expectations
- Sandboxed script test following `tests/deploy/test_init_db_eventbus_schema.py`: canonical database accepted, malformed database refused with a non-zero exit, absent database created.
- `bash -n deploy/init_db.sh` and the shell-lint gate used by the repository.
- `uv run python tools/run_validation_gates.py --full`.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` states the owner and order of EventBus database creation and verification, the create-only rule, and the archive-then-recreate recovery, as boundaries and operator steps only.

## Out of Scope
- The behavior of `eventbus.db_tools` and of `_init_schema`.
- The other three databases' fingerprint gate and `create_schema` behavior (tracked separately for the missing-primary-table case).
- Recovery staging.
- Changing where `eventbus.sqlite` lives or its schema.

## Dependencies
- N/A: none. No open issue or plan targets `deploy/init_db.sh`; re-verify the line numbers before editing.
- Order against `issues/20261210-095507_dbinit002_schema-gate-no-primary.md` is free; both concern pre-deploy database checks but touch different files.

## Unresolved Questions
- Which owner the maintainer wants, `init_db.sh` or service start (`不明`; the guide says the script, the script comment says `deploy.sh`).
- Whether `deploy.sh` was ever meant to call the tool: it runs before the databases exist and is documented as copying files (`Needs confirmation`).
- Whether a pre-existing `eventbus.sqlite` on the production host differs from the canonical shape (`不明`; no check was run against the live host).

## AI Implementation Instruction
Decide the owner first and state it in the issue's report. Keep the diff to the target files. Do not change `eventbus.db_tools`, the schema, or any live database. Do not add migration or repair behavior. Run the sandboxed tests and report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095436
- **Related target files**: `deploy/init_db.sh`, `docs/90_deployment/deployment_01_deployment.md`, `tests/deploy/test_init_db_eventbus_schema.py`
