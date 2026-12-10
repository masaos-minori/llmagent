## Goal

- `REQ-004` (pin the contract): replace the test that pins the opposite contract with sandboxed tests for an absent, a canonical, and a malformed EventBus database, and add a static test of the call order, so the tests fail without the EventBus step of the procedure for `deploy/init_db.sh`.
- `REQ-003` (one owner in the text): the module and fixture docstrings state that `init_db.sh` creates and verifies the EventBus database through `eventbus.db_tools`, and none says `deploy.sh` delegates.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: the module docstring, the fixture helper `_provision_databases`, the test that ignores the EventBus database, and new tests in `tests/deploy/test_init_db_eventbus_schema.py`.
- Executed after the procedure for `deploy/init_db.sh` (`seq` 01), whose behavior the tests assert.

## Assumptions

- The sandbox helpers (`_write_config`, `_write_init_db_driver`, `_run`) and the `isolated_subprocess_env` fixture are reused as they are; the sandbox points `EVENTBUS_CONFIG_PATH` at the rewritten copy of `eventbus.toml`, so the tool's `db_path` lands in the sandbox directory.
- The module currently skips as a whole when `/opt/llm/pyproject.toml` is absent, which would also skip a test that only reads the script text; the skip condition therefore moves from the module-wide marker to the three sandbox tests, so the static order test and the two `db_tools` tests run on every host (they need no uv project).
- Opening a database may rewrite header state, so "left unchanged" is judged by the `sqlite_master` rows, not by bytes.

## Design decisions

- Add one keyword to the fixture helper (named with_eventbus, default true) instead of a new helper, so the absent case reuses the same provisioning of the other three databases and the existing callers are unaffected.
- The static test removes comment lines before it looks for the command strings, so the ownership comment cannot satisfy it.

## Alternatives considered

N/A: test change following the module's existing sandbox pattern.

## Implementation

### Target file
`tests/deploy/test_init_db_eventbus_schema.py`

### Procedure

1. Rewrite the module docstring and the docstring of `_provision_databases` to state the new owner and drop the claim that the script ignores the EventBus database.
2. Add the keyword `with_eventbus` (new) to `_provision_databases`; when false, the EventBus database is not created.
3. Replace the module-wide skip marker with a reusable marker `_REQUIRES_UV_PROJECT` (new) built from the same condition and reason, and apply it as a decorator to the three sandbox tests only.
4. Replace the former ignore test (test_init_db_ignores_eventbus_database) with the three sandbox tests below.
5. Add the static order test, which carries no skip marker.

### Method

- `test_init_db_accepts_canonical_eventbus_database` (new): provision all four databases canonical, run the sandboxed script, assert exit 0 and the completion banner.
- `test_init_db_creates_missing_eventbus_database` (new): provision the other three only, run the script, assert exit 0 and the banner, the file exists at the sandbox `db_path`, and the tool's verify accepts it.
- `test_init_db_refuses_malformed_eventbus_database` (new): provision the EventBus database malformed, record its `sqlite_master` rows, run the script, assert exit code 1, `eventbus.sqlite` appears in the combined output, the banner is absent, and the rows are unchanged.
- `test_init_db_runs_eventbus_ensure_then_verify_after_create_schema` (new): read `deploy/init_db.sh`, drop lines that start with a comment marker, and assert the positions increase for the create_schema call, the `eventbus.db_tools ensure` command, the `eventbus.db_tools verify` command, and the dedup store heading.

### Details

- Reuse `_BANNER`, `_REPO_ROOT`, `_INIT_DB`, and the driver helpers; do not touch the two `db_tools` verify tests at the end of the module.
- The malformed fixture keeps adding a column to the `events` table, which `db_tools` refuses with `columns differ`.
- Keep the sandbox environment contract of the module: nothing under `/opt/llm/db` is written.

## Compatibility considerations

N/A: tests only; no production behavior changes beyond the procedure for the script.

## Security considerations

N/A: scratch databases only; no credentials or live data.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format tests/deploy/test_init_db_eventbus_schema.py` and `uv run ruff check tests/deploy/test_init_db_eventbus_schema.py --fix`, then confirm clean.
- `uv run pytest tests/deploy/test_init_db_eventbus_schema.py tests/deploy/test_init_db_schema_gate.py -q` passes with the new tests and the two untouched `db_tools` tests.
- Mutation check: comment out the new step in the script, run the new tests and confirm the absent, malformed, and order tests fail, then restore the step.
- `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The four new tests pass with the EventBus step in place; the absent, malformed, and order tests fail without it.
- No existing test other than the replaced one changes, and the module text no longer says `deploy.sh` delegates.
- Every file the tests write is inside a scratch directory.

## Out of Scope

- Changes to `deploy/init_db.sh` and to any production module.
- Tests of the three-domain gate and of `db_tools` itself, which exist already.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the docstrings and the helper, replace the ignore test, and add the three sandbox tests and the order test (Implementation > Procedure/Method/Details) | Completed | 20261210-113716 | 20261210-115214 | Run after the procedure for `deploy/init_db.sh` Step 2 stale check clean; freshness unchanged Blocked: file outside procedure scope: tests/deploy/test_init_db_schema_gate.py (test_eventbus_marker_does_not_affect_init_db pins the old contract that init_db.sh ignores the EventBus database; the new step refuses its marker-carrying database). Changes were reverted per Rollback on Failure; the diff is kept outside the repository. Needs a Plan amendment and a procedure for that file first. Resumed after the Plan amendment; saved change re-applied Resumed after the Plan amendment; saved change re-applied; mutation check with the EventBus step disabled: the creation, malformed, and order tests failed, passed after restore; Step 5: N/A: tests only |
| 2 | Run the validation sequence and the mutation check (`rules/toolchain.md`) | Completed | 20261210-115936 | 20261210-115936 | awaiting the mutation check and end-of-batch run |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | File outside procedure scope: tests/deploy/test_init_db_schema_gate.py pins the old contract (init_db.sh ignores the EventBus database), so the new EventBus step makes test_eventbus_marker_does_not_affect_init_db fail; changes reverted | Yes: the Plan was amended with the file as a third target and a third procedure was generated | 20261210-115955 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (pin the contract), with `REQ-003` (one owner in the text) as the text it also corrects
- **Source issue**: issues/20261210-095436_dbinit001_eventbus-db-init-owner.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-111606_dbinit001_eventbus-db-init-owner.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-112336
- **Related target files**: `tests/deploy/test_init_db_eventbus_schema.py`
