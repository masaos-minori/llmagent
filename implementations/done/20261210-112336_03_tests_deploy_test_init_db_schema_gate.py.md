## Goal

- `REQ-004` (pin the contract): replace the marker test that pins the old contract (the init script ignores the EventBus database) with a test that the EventBus step of `deploy/init_db.sh` refuses a marker-carrying EventBus database after the three-domain gate succeeded.
- `REQ-003` (one owner in the text): the module docstring and the comments of `tests/deploy/test_init_db_schema_gate.py` state that `init_db.sh` verifies the EventBus database through `eventbus.db_tools`, and none says the database is outside its scope or delegated.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: the module docstring paragraph about `eventbus.sqlite`, the comment above the live-file tuple, one test, one helper, and one comment of the recovery drill test in `tests/deploy/test_init_db_schema_gate.py`.
- This file was added to the Plan after execution began (fallout): its marker test fails once the EventBus step of the procedure for `deploy/init_db.sh` (`seq` 01) runs. It is executed after `seq` 01 and `seq` 02.

## Assumptions

- The marker test fails today only because the new step refuses the marker-carrying EventBus database; the exact refusal message (an unexpected `schema_migrations` table) is confirmed when the test is written, so the assertion names the real reason and not an unrelated failure such as an import error.
- The other tests of the module keep passing with the step in place: they provision a canonical EventBus database, and opening a canonical database through the tool leaves its bytes unchanged (the drill test compares the hashes of all live files).
- "Unchanged" for the refused database is judged by the `sqlite_master` rows, because opening a database can rewrite header state.

## Design decisions

- Keep the test name's subject (the marker-carrying EventBus database) and reverse its expectation, so the history of the contract stays readable: exit code 1, the three-domain success line present, the banner absent, the output naming the file and the unexpected table, and the schema objects unchanged.
- Do not widen the live-file hash tuple's meaning: the comment states that a canonical EventBus database stays byte-identical because the step only validates it.

## Alternatives considered

N/A: test update following the module's existing driver pattern.

## Implementation

### Target file
`tests/deploy/test_init_db_schema_gate.py`

### Procedure

1. Rewrite the sentence in the module docstring that says `eventbus.sqlite` is outside the script's scope and a marker-carrying EventBus database must not affect the run: it now states that the script's EventBus step creates and verifies it through `eventbus.db_tools` and refuses a deviating one.
2. Rewrite the comment above the tuple of live files so it no longer says the script neither touches nor validates the EventBus database.
3. Add a small helper `_schema_objects` (new) next to the existing database helpers: it returns the sorted `(type, name)` rows of a database file's `sqlite_master`.
4. Replace the former marker test (test_eventbus_marker_does_not_affect_init_db) with `test_eventbus_marker_is_refused_by_the_eventbus_step` (new).
5. Rewrite the comment in the recovery drill test that says the EventBus database is no longer verified by the script.

### Method

- The new test provisions all databases canonical, seeds the legacy marker table into the EventBus database with the existing seeding helper, records its schema rows, runs the driver, and asserts: exit code 1; the three-domain success line (`_FINGERPRINT_OK`) is in the output, so the failure comes from the EventBus step and not from the other gate; `eventbus.sqlite` and the unexpected marker table `schema_migrations` appear in the combined output; the banner is absent; the schema rows are unchanged.
- The drill-test comment becomes: the drill covers the three Agent-side domains only, and the EventBus database is verified by the EventBus step of the script, not drilled.

### Details

- Reuse the module's driver, stub scripts, provisioning helpers, and the `_run` function; do not change any other test or helper.
- Confirm the refusal message by running the test once with output shown before fixing the final assertion text, as the Assumptions say.
- Do not edit `deploy/init_db.sh` or any production file.

## Compatibility considerations

N/A: tests only; the new expectation matches the behavior added by the procedure for `deploy/init_db.sh`.

## Security considerations

N/A: scratch databases only; no credentials or live data.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format tests/deploy/test_init_db_schema_gate.py` and `uv run ruff check tests/deploy/test_init_db_schema_gate.py --fix`, then confirm clean.
- `uv run pytest tests/deploy -q` passes with the new test and every other test unchanged.
- Mutation check: comment out the EventBus step of `deploy/init_db.sh`, run the new test and confirm it fails, then restore the step.
- `rg "delegat" tests/deploy` shows no statement that the EventBus database is outside the script's scope.
- `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The new test passes with the EventBus step in place and fails without it.
- No test, helper, or assertion of the module other than the replaced test and the named comments changed.
- The module text no longer says the EventBus database is outside the script's scope or delegated.

## Out of Scope

- `deploy/init_db.sh` and any production module.
- The other test modules of `tests/deploy`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the docstring and comments, add the helper, and replace the marker test (Implementation > Procedure/Method/Details) | Completed | 20261210-115035 | 20261210-115214 | Run after the procedures for `deploy/init_db.sh` and its own test module Step 2 stale check clean; freshness unchanged Files: tests/deploy/test_init_db_schema_gate.py; refusal reason confirmed in the output (unexpected schema_migrations); mutation check: the marker test failed with the EventBus step disabled, passed after restore; Step 5: N/A: tests only |
| 2 | Run the validation sequence and the mutation check (`rules/toolchain.md`) | Completed | 20261210-115936 | 20261210-115936 | deploy tests 55 passed; awaiting end-of-batch run |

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
- **Requirement ID**: `REQ-004` (pin the contract), with `REQ-003` (one owner in the text) as the text it also corrects
- **Source issue**: issues/20261210-095436_dbinit001_eventbus-db-init-owner.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-111606_dbinit001_eventbus-db-init-owner.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-112336
- **Related target files**: `tests/deploy/test_init_db_schema_gate.py`
