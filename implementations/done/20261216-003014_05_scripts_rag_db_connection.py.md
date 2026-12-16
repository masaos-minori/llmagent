## Goal
- Make `RagDatabaseConnection` state what it actually requires: delete the three rag-side literals at `scripts/rag/db_connection.py:25-27`, make the three connection knobs keyword-only with a `None` default meaning "not supplied", and raise one named-key `ValueError` inside the `rag_db_path` branch when a path is supplied without all three knobs (REQ-006).

## Scope
**Release unit**: rag-side connection contract

## Assumptions
- Verified at HEAD 146f02001: the `__init__` signature spans `:22-30` with `rag_db_path: str | None = None` at `:24`, `sqlite_vec_so: str = "/opt/llm/sqlite-vec/vec0.so"` at `:25`, `sqlite_timeout: int = 5` at `:26`, `sqlite_busy_timeout_ms: int = 5000` at `:27`, the `*` marker at `:28`, and `db_config: DbConfig | None = None` at `:29`; the docstring spans `:31-38`; the assignment block is `:39-44`; `__enter__` spans `:46-67` with the path check and its `ValueError` at `:48-52`, the `SQLiteHelper(db_path=..., sqlite_vec_so=..., sqlite_timeout=..., sqlite_busy_timeout_ms=...).open(row_factory=True)` call at `:55-60`, the `db_config` branch at `:61-64`, and the `RuntimeError(f"DB open failed (RAG unavailable): {e}")` wrap at `:65-66`. Matches the Plan's recorded evidence.
- HEAD probe: `inspect.signature(RagDatabaseConnection.__init__)` reports defaults `('/opt/llm/sqlite-vec/vec0.so', 5, 5000)` plus `rag_db_path=None` and `db_config=None`; `rg -n "RagDatabaseConnection\(" scripts tests` returns 21 matches, 1 at `scripts/rag/pipeline.py:219-223` supplying all four values and 20 in `tests/rag/test_db_connection.py`.
- Baselines recorded before any edit (REQ-001): `rg -n "vec0\.so" scripts tools` returns 2 matches, one of them `:25`; `rg -n "^\s+sqlite_timeout: int = |^\s+sqlite_busy_timeout_ms: int = " scripts/rag` returns exactly `:26-27`; both scans must reach 0 and the second must stay 0 (AC-1).
- The `db_config` branch is not validated here because `DbConfig.__post_init__` (`scripts/db/config.py:56-67`) and `build_db_config` (`:222-228`) already reject an empty vec path and a `sqlite_timeout` below 1 (REQ-006, Design decision 5).

## Design decisions
- The three knobs become keyword-only with `None` defaults instead of keeping rag-side literals: `None` means "not supplied", so the class can require them explicitly rather than silently substituting numbers no configuration path produces (REQ-006, Design decision 4).
- The new error is raised inside `__enter__` after the existing path check and before the `SQLiteHelper` call, not in `__init__`: `tests/rag/test_db_connection.py:136`, `:162`, and `:171` construct a connection object without entering it, and `__init__`-time validation would turn those lifecycle cases into errors (REQ-006, row Repository Evidence).
- `rag_db_path` stays positional-or-keyword and optional, and `:48-52` stays byte-for-byte including the "this class reads no configuration file" wording, because `:55-57` (`db_config=MIN_DB_CONFIG`) and `:63` (the neither-nor `ValueError`) are the existing contracts the Issue's own arithmetic requires to survive (REQ-006; Issue verification finding 7).
- The message names every offending knob in one raise, in the `scripts/rag/config_resolution.py:181-184` style, so one run reports the whole missing set (REQ-006, REQ-005 consistency).

## Alternatives considered
- Make `rag_db_path` required: rejected - it turns `tests/rag/test_db_connection.py:55` and `:63` into `TypeError`, which the Issue's "11 construction sites" arithmetic and "none deleted" instruction cannot satisfy (Issue verification finding 7).
- Keep positional defaults for the knobs: rejected - positional defaults hide all 18 omitting sites and keep the rag-side literals AC-1 must remove (REQ-006, AC-1).
- Validate the `db_config` branch too: rejected - `DbConfig.__post_init__` and `build_db_config` already validate it, and a second implementation of the same rule is the duplicate-range-check pattern `issues/done/20260825_config_validators_duplicate_range_checks_issue.md` records against this repository (Design decision 5).
- Fall back to the `db.config` constants when a knob is `None`: rejected - the Plan's UNK-06 fallback form would reintroduce an inherited default in a class whose own contract is "the owning process supplies all four values" (REQ-006, UNK-06).

## Implementation
### Target file
`scripts/rag/db_connection.py`

### Procedure
1. In the Commit 3 commit, rewrite the signature to `def __init__(self, rag_db_path: str | None = None, *, sqlite_vec_so: str | None = None, sqlite_timeout: int | None = None, sqlite_busy_timeout_ms: int | None = None, db_config: DbConfig | None = None) -> None`, deleting the three literals and keeping the existing parameter order and the `db_config` keyword-only position (REQ-006).
2. Update the docstring so it states that the owning process supplies all four values on the path branch and that `db_config` is the alternative route, keeping the "this class reads no configuration file" sentence (REQ-006).
3. Keep the assignment block (`:39-44`) unchanged in shape: it stores the supplied values, now possibly `None` (REQ-006).
4. Keep `:48-52` byte-for-byte, and insert after it, before the `try` block, the knob check that builds the list of offending names - each knob that is `None`, plus `sqlite_vec_so` when it is an empty string - and raises one `ValueError` naming every offending knob in one message when `rag_db_path` is truthy (REQ-006).
5. Keep the `SQLiteHelper(...).open(row_factory=True)` call shape at `:55-60`, the `db_config` branch at `:61-64`, the `except (sqlite3.OperationalError, sqlite3.DatabaseError)` clause, and the `RuntimeError` wrap byte-identical (REQ-006).
6. Run `uv run pytest tests/rag/test_db_connection.py -q` and `uv run mypy scripts`; expect the 17 omitting sites in `tests/rag/test_db_connection.py` to fail until seq 10's explicit four-value form lands, so seq 05 and seq 10 ship in the same commit (Plan Phase 4, Validation plan).

### Method
- Signature change plus one guard block in `__enter__`; the executable proof is the `inspect.signature` guard case plus the named-knob and empty-vec cases in seq 10, because mypy cannot prove omission on `None`-defaulted parameters (Issue verification finding 8).

### Details
- The knobs are keyword-only after `*`, so the existing `SQLiteHelper(...)` keyword call at `:55-60` and the production call at `scripts/rag/pipeline.py:219-223` need no edit - the latter already supplies all four values by name (row Repository Evidence).
- `sqlite_vec_so=""` is rejected on the path branch even though `scripts/db/helper.py:94` and `scripts/db/config.py:45` use `""` as the "skip the extension" sentinel: the rag query path must not silently disable `sqlite-vec`, which is the same startup rule seq 04 adds to the resolver (REQ-005, REQ-006).
- mypy reports `int | None` for the stored attributes, so if a type error appears in the `SQLiteHelper(...)` call it means the guard flow is not narrowing correctly; the fix is to structure the check so the raise precedes the call, not to add a cast (Plan Risks).

## Compatibility considerations
- This is the only database entry point of the query pipeline, and its parameter contract changes for every construction site (Affected areas). The single production caller (`scripts/rag/pipeline.py:219-223`) is unaffected; 18 of the 20 test sites omit the knobs and are rewritten in seq 10 in the same commit (REQ-009).
- Out-of-repo callers are unknown (UNK-06): the adopted form raises a named-key error rather than inheriting values, and the recorded fallback is to name the knobs only when all three are absent, which keeps every acceptance criterion green (UNK-06).
- `scripts/rag/pipeline.py:122-125` keeps storing the resolved cfg values, and the rag-side values now come from the db-layer constants through seq 04, so the pipeline's effective timeouts move from `5`/`5000` to `30`/`30000` without a pipeline edit (Affected areas, AC-1).

## Security considerations
- A supplied path with missing knobs now fails with an explicit message instead of opening a connection with silently chosen rag-side values, and an empty vec path can no longer reach `SQLiteHelper`'s "skip the extension" branch on the query path (AC-1, AC-6).
- The error message names only parameter names, not paths or configuration values (REQ-006).

## Rollback considerations
- Commit 3 reverts this file and `tests/rag/test_db_connection.py` together: reverting only the source restores the literals and makes seq 10's no-knob-default guard case fail, which is the intended coupling (Plan Implementation Intent).
- The revert is independent of Commit 1 and Commit 2: the class imports no new name, so no cross-commit dependency exists in either direction (Plan Phases).

## Validation plan
- `uv run pytest tests/rag/test_db_connection.py -q` collects 18 to 21 and is green, with `:55-57` and `:63` behavior unchanged (REQ-009, Validation plan).
- Omitting the knobs on a supplied path raises one `ValueError` naming `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms`; `sqlite_vec_so=""` raises naming `sqlite_vec_so` (AC-6).
- `inspect.signature(RagDatabaseConnection.__init__).parameters["sqlite_vec_so"].default is None` and the same for both timeouts, and `rg -n "vec0\.so" scripts tools` returns no match once seq 04 lands (AC-1, REQ-014).
- `uv run mypy scripts` stays green over 513 source files; `uv run pytest tests/rag -q` green, including `tests/rag/test_pipeline_db_error.py` and the stage suites that open real connections (AC-8).

## Completion criteria
- The signature carries the three `None`-defaulted keyword-only knobs with no literal default, `:48-52` and the `SQLiteHelper` and `RuntimeError` blocks are byte-identical, the new guard names every missing knob in one message, the docstring states the supplying contract, and the module collects 21 green cases with mypy clean (REQ-006; AC-1, AC-6).

## Out of Scope
- The 17 test-site rewrites and the three new cases (seq 10); the resolver default edits (seq 04); `scripts/rag/pipeline.py:219-223` and `:122-125`, which need no edit; the other `RagDatabaseConnection(` sites under `tests/rag/` outside this module, which supply the values their fixtures already build; `scripts/db/helper.py`'s own `sqlite_vec_so: str = ""` sentinel (seq 02 boundary); `scripts/eventbus/schema.py:19`.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the REQ-001 scans (`vec0.so` count 2, anchored rag-side default count 2 at `:26-27`) and the `inspect.signature` probe before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, AC-1 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |
| 2 | Rewrite the signature, docstring, and `__enter__` guard in the Commit 3 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-006, AC-6 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |
| 3 | Land seq 10's 17 site rewrites and three new cases in the same commit | Completed | 2026-12-16 | 2026-12-16 | REQ-009 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |
| 4 | Run the module suite (18 to 21 collected), the rag regression set, and mypy | Completed | 2026-12-16 | 2026-12-16 | AC-6, AC-8 ; executed in Commit 3 cdd759d8f; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `scripts/rag/db_connection.py`

## Adversarial Verification (2026-12-16)
- Confirmed at HEAD 1237e6660: the `__init__` signature `:22-30` carries the three literals at `:25-27`, `:48-52` (neither-nor raise), the `SQLiteHelper(...)` call `:55-60`, the `db_config` branch `:61-64`, and the `RuntimeError` wrap `:65-66` are byte-identical to the record. REQ-001 re-measured after Commit 2: `rg -n "vec0\.so" scripts tools` is now 1 match (only `:25`; the resolver match left in Commit 2) and the anchored rag-side default scan is exactly `:26-27`; both must reach 0 in this commit.
- Real-helper site constraint (measured): `test_exit_sets_db_to_none_after_close` (`:136`) does not patch `SQLiteHelper` - `__enter__` opens a real connection - so its rewritten form must supply a vec path that exists at test time rather than the mock-shaped `/custom/vec0.so`; the recorded values stay test-owned.
- mypy narrowing: the guard must be a compound `is None` check on the stored attributes followed by the name-building block and the raise, so the post-guard `SQLiteHelper(...)` call sees narrowed non-`None` attribute types; the comprehension-only shape would not narrow and a cast is forbidden by the row's Details.

## Execution Result (2026-12-16)
- Guard placement correction (measured): a guard written as `if self._rag_db_path and (knob checks)` before the `try`, and even a nested guard before the `try`, lose mypy's attribute narrowing at the state join with the `db_config`-route path - mypy reported the three `arg-type` errors on the unchanged `SQLiteHelper(` call. The row's Details prescribe the fix ("structure the check so the raise precedes the call"): the guard now sits inside the `try: if self._rag_db_path:` branch immediately before the call, which narrows correctly; the call, the `:48-52` neither-nor `ValueError`, the `db_config` branch, the `except` clause, and the `RuntimeError` wrap are byte-identical, and the `ValueError` passes unwrapped because the `except` catches only sqlite errors.
- Stale citation: `tests/rag/test_pipeline_db_error.py` named in the Validation plan does not exist at HEAD; the real-connection coverage is `tests/rag/test_db_connection.py` plus the stage suites under the full `tests/rag` run.
