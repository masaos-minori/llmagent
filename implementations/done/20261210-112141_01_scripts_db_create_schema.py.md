## Goal

- `REQ-001` (any existing object marks an existing database): the validate-first gate in `scripts/db/create_schema.py` treats a database holding any schema object whose name does not start with `sqlite_` as existing and fingerprints it before any DDL, so a file with other tables but not the domain's primary table is refused instead of receiving the schema.
- `REQ-002` (fresh files stay fresh): an empty file and a missing path are initialized as before, and a database equal to the canonical shape is accepted and stays idempotent.
- `REQ-003` (nothing else changes): the fingerprint logic, the canonical DDL, the refusal message shape, and the three public `create_*` signatures are unchanged; the helper's unused `domain` argument and the primary-table map are removed.

## Scope

**Release unit**: N/A: not part of a release unit

- In scope: the existing-database helper, its constant, its three call sites, and its docstring in `scripts/db/create_schema.py`.
- The tests belong to the procedure for `tests/db/test_create_schema.py` (`seq` 02).

## Assumptions

- The helper and its primary-table map have no user outside this module (checked by `rg`), and the three `create_*` functions are called only from the module's own entry point (run by `deploy/init_db.sh`) and from tests.
- The primary table is the first statement of each canonical DDL, so a DDL that fails part-way always leaves the primary table behind; the new rule therefore cannot misclassify a half-created file.
- The fingerprint raises for an empty database as well, so the fresh case MUST be decided before it is called.
- Opening a database in write mode rewrites header state (the journal mode) before any DDL, so "unchanged" means no schema object is added, not identical bytes.

## Design decisions

- Classify by content: a file is existing when `sqlite_master` holds any row whose name does not start with `sqlite_`. This covers tables, views, indexes, and triggers with one query and needs no per-domain knowledge, so the `domain` argument and the map are removed rather than kept unused.
- Write the name filter with an explicit escape for the underscore: an unescaped `LIKE` treats `_` as a single-character wildcard and would skip real objects such as one named sqlitex_data.

## Alternatives considered

- Keep the primary-table lookup and add a second check for foreign tables: rejected because it keeps two signals for one decision and still needs a rule for views and triggers.
- Count only tables: rejected because a file with only a view or trigger would still be treated as fresh and receive the schema.
- Refuse every non-empty file regardless of shape: rejected because a canonical existing database must stay accepted and idempotent.

## Implementation

### Target file
`scripts/db/create_schema.py`

### Procedure

1. Remove the primary-table map and the comment above it.
2. Change the helper `_refuse_existing_drift` to take `(db, canonical_ddl, label)`: it asks `sqlite_master` for any row whose name does not start with `sqlite_`, returns when there is none, and otherwise runs the fingerprint comparison as today.
3. Update the three call sites (`create_rag_schema`, `create_session_schema`, `create_workflow_schema`) to the new argument list.
4. Rewrite the helper docstring to state the content-based rule.

### Method

- Query: one statement selecting the constant 1 from `sqlite_master` where the name is not like `sqlite\_%` with the backslash declared as the escape character, limited to one row (inside a Python string the backslash is doubled).
- The connection check, the `assert_matches` call, its label, and the raised error type stay exactly as they are.
- Docstring (English): a file holding any schema object other than SQLite's internal ones is an existing database whose shape must equal the canonical DDL or this raises `RuntimeError` before any write; a file with none is fresh and returns without a check.

### Details

- The change is limited to the region that starts with the map constant and ends with the helper, and the three one-line call sites in `create_rag_schema`, `create_session_schema`, and `create_workflow_schema`.
- Do not change the module docstring, `_execute_schema_ddl`, `create_schema`, the entry point, the imports other than what the removal makes unused, or any other module.
- `tools/check_docstrings_baseline.txt` lists this module's module docstring; leave that docstring untouched so the baseline entry stays valid.

## Compatibility considerations

- Public signatures of the three `create_*` functions are unchanged. The only behavior change is a new refusal, before any DDL, for a non-empty file that does not match the canonical shape and lacks the primary table; such a file was previously initialized and refused later by the init script's fingerprint gate.
- `deploy/init_db.sh` runs this module first and stops at the refusal, with the archive-then-recreate recovery the guide documents; no configuration or other caller is affected.

## Security considerations

- The change makes a validate-first gate stricter and adds no input handling; the query is a fixed literal, so there is no string building to review (`rules/coding.md` B608 note).
- No data is deleted or repaired; a refused file is left for the operator.

## Rollback considerations

- Revert the commit; there is no persisted state, and a reverted change restores the previous gate.

## Validation plan

- `uv run ruff format scripts/db/create_schema.py` and `uv run ruff check scripts/db/create_schema.py --fix`, then confirm clean.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (CI invocation).
- `uv run bandit scripts/db/create_schema.py -c pyproject.toml` (no medium or high finding) and `uv run vulture scripts/db/create_schema.py --min-confidence 80` (no unused name left by the removal).
- `PYTHONPATH=scripts uv run lint-imports`.
- `uv run pytest tests/db/test_create_schema.py tests/deploy -q`, including the new tests of the companion procedure, and the mutation check described there.
- `uv run python tools/check_module_size.py`, `uv run python tools/check_docstrings.py`, and `uv run python tools/run_validation_gates.py --full`.
- Diff-scoped coverage per `rules/toolchain.md` section 7: `uv run diff-cover` reaches the threshold on the changed lines.

## Completion criteria

- A file holding only an unrelated table, or only a view, makes each of the three create functions raise `RuntimeError` before any DDL, and no schema object is added to the file.
- An empty file and a missing path are initialized as before; a canonical existing database is accepted and stays idempotent.
- The primary-table map no longer exists, and the helper takes no `domain` argument.
- The validation commands above pass and the new tests fail when the primary-table lookup is restored.

## Out of Scope

- The fingerprint algorithm and its shadow-table prefix limitation, the canonical DDL, and the module docstring.
- The EventBus creation path, `mdq.sqlite`, the audit store, and recovery staging.
- Any `docs/*.md` change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the primary-table lookup, remove the map and the `domain` argument, update the call sites and the docstring (Implementation > Procedure/Method/Details) | Completed | 20261210-112931 | 20261210-113006 | Step 2 stale check clean; freshness unchanged Files: scripts/db/create_schema.py; Step 5: N/A: matched DB spec doc (db_03) already states the contract |
| 2 | Run the existing and the new tests of the companion test procedure against this change | Completed | 20261210-113607 | 20261210-113607 | New tests are written by the procedure for the test module |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the mutation check | Completed | 20261210-113607 | 20261210-113607 | 3e passed (ruff, mypy, bandit, vulture, lint-imports); existing tests 80 passed; awaiting end-of-batch run End-of-batch: full suite 18970 passed, 1 failed that is not caused by this change (the audit_store maintenance_cli test, which does not import any changed file); diff-cover: no lines with coverage information, because scripts/db/create_schema.py is omitted from coverage by pyproject.toml (covered by 13 new and 80 existing direct tests and a mutation check) |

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
- **Requirement ID**: `REQ-001` (any existing object marks an existing database), `REQ-002` (fresh files stay fresh), `REQ-003` (nothing else changes)
- **Source issue**: issues/20261210-095507_dbinit002_schema-gate-no-primary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-111353_dbinit002_schema-gate-no-primary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-112141
- **Related target files**: `scripts/db/create_schema.py`
