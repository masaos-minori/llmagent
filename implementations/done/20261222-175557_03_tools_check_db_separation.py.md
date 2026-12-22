## Goal
- Add check 7 to `tools/check_db_separation.py`: every `sqlite3.connect` call site in `scripts/` must be in a store's connection-owner module set or in a recorded exception with a reason; resolve imports and aliases through the AST; pass on the current tree (REQ-003, REQ-004, REQ-005; AC-3 to AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Work order: executed after seq 01 and 02. The `db_08` `Connection owner` lines written by seq 01 are read by the `db_08` consistency test in this document; if they are absent, stop and run seq 01 first.
- Evidence revision `becd373bf579`. Call sites at that revision (`rg -n "sqlite3\.connect" scripts`): owner modules `scripts/db/helper.py` (2), `scripts/eventbus/db_conn.py`, `scripts/audit_store/store.py`, `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/maintenance_backup.py`, `scripts/shared/mcp_dedup.py` (3 calls and a docstring mention), `scripts/mcp_servers/mdq/mdq_service.py` (2), `scripts/mcp_servers/mdq/health_check.py` (2); exception modules `scripts/db/rotation.py`, `scripts/db/recovery_drill.py`, `scripts/eventbus/db_tools.py`, `scripts/shared/schema_fingerprint.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`. `scripts/eventbus/schema.py` and `scripts/shared/schema_fingerprint.py` also contain `from sqlite3 import Connection`, which is not a connect call. Stop and report a call site outside this list instead of allowing it (Plan Assumptions).
- The decision is module-based: a module in an owner set or in an exception record may contain any `sqlite3.connect` call. The check therefore catches a new or moved call site, not a wrong store inside an owner module. This limit is stated in the check's docstring.
- `tools/` must not import `tests/`; the resolver is reimplemented here in the minimal shape of `tests/mcp_servers/mdq/_boundary_ast.py` (`call_sites`, bindings from `import` and `from ... import`). The boundary test file is not modified and must keep passing.
- The module is 21,317 B against the 32,768 B tools gate; the addition is budgeted at about 3 KB. Re-measure with `wc -c` after the edit; if it exceeds the gate, stop and report instead of trimming existing checks.
- The existing `run_checks()` output shape (a flat `list[str]` of `[tag] path:line: message`) is kept.

## Design decisions
- D1: the check lives in this tool (CI `lint` job and pre-deploy check) with its own minimal resolver; policy constants (`CONNECTION_OWNERS` (new), `CONNECTION_EXCEPTIONS` (new), `CONNECT_CALLS` (new)) sit at the top beside the other inventories, and the parser only resolves what a call refers to.
- D3: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` is a recorded `read-only` exception; its reason is the module docstring's: the helper logs the extension path on a load failure and the probe must not log the database or extension path.
- D4: only R1 (where a connection is opened) is checked; PRAGMA placement stays a written rule.
- An exception record is `(module, category, reason)`; a record with an empty reason or a category outside `in-memory`, `backup-copy`, `read-only` is reported as a violation (AC-6). Two records for one module are allowed (`scripts/eventbus/db_tools.py` has a read-only check and a backup copy).

## Alternatives considered
- Widening `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` instead: rejected in the Plan (D1): a test cannot be a CI-consumed tool-registry check, and `tools/` cannot import it.
- Checking the connect target store (path resolution): rejected, `:memory:` and runtime paths are not statically resolvable; module membership is the stated rule shape.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure
1. Re-run `rg -n "sqlite3\.connect" scripts`; compare with Assumptions; stop and report any difference. Confirm seq 01 is applied (`rg -n "Connection owner" docs/41_db/db_08_active_databases.md`).
2. Add the constants, the dataclass, the resolver, and `check_connection_owners` (new) to the tool (Details).
3. Call it from `run_checks()` and extend the module docstring (check 7 and the Rule line).
4. Add the companion tests, run `uv run pytest tests/tools/test_check_db_separation.py`, then the full Validation plan.
5. If the live-tree test reports a violation, do not widen an allowlist silently: report the call site (Plan Assumptions).

### Method
- Edit tool; new code is appended after `check_table_name_overlaps` and before `run_checks`; constants go after `LOAD_VEC_SANCTIONED` (line 141). No existing check function changes.
- Use `dataclasses.dataclass(frozen=True)` (already imported) and full type hints; `from __future__ import annotations` is already present.

### Details
Constants (after `LOAD_VEC_SANCTIONED`):

```python
CONNECT_CALLS: frozenset[str] = frozenset({"sqlite3.connect"})
CONNECTION_EXCEPTION_CATEGORIES: frozenset[str] = frozenset(
    {"in-memory", "backup-copy", "read-only"}
)
CONNECTION_OWNERS: dict[str, frozenset[str]] = {
    "rag": frozenset({"scripts/db/helper.py"}),
    "session": frozenset({"scripts/db/helper.py"}),
    "workflow": frozenset({"scripts/db/helper.py"}),
    "eventbus": frozenset({"scripts/eventbus/db_conn.py"}),
    "audit": frozenset({
        "scripts/audit_store/store.py",
        "scripts/audit_store/maintenance_store.py",
        "scripts/audit_store/maintenance_backup.py",
    }),
    "mdq": frozenset({
        "scripts/mcp_servers/mdq/mdq_service.py",
        "scripts/mcp_servers/mdq/health_check.py",
    }),
    "mcp_dedup": frozenset({"scripts/shared/mcp_dedup.py"}),
}
```

`ConnectionException` (new): frozen dataclass with `module: str`, `category: str`, `reason: str`. `CONNECTION_EXCEPTIONS: tuple[ConnectionException, ...]` (new) holds one record per row, each reason one short English sentence:

| module | category | reason |
|---|---|---|
| `scripts/db/rotation.py` | backup-copy | SQLite backup-API copy of a store file |
| `scripts/db/recovery_drill.py` | read-only | read-only diagnostic of an isolated restored copy |
| `scripts/eventbus/db_tools.py` | read-only | read-only integrity check of the Event Bus store |
| `scripts/eventbus/db_tools.py` | backup-copy | SQLite backup-API copy of the Event Bus store |
| `scripts/shared/schema_fingerprint.py` | in-memory | opens only in-memory scratch databases |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | read-only | the helper logs the extension path on a load failure and the probe must not log the database or extension path |

Functions (all new, below `check_table_name_overlaps`):
- `_connect_call_lines(tree: ast.AST) -> list[int]`: build a binding map from every `ast.Import` (`alias.asname or alias.name` -> `alias.name`) and `ast.ImportFrom` (`asname or name` -> `module.name`, skip relative imports), then for each `ast.Call` resolve the callee: an `ast.Attribute` whose root is an `ast.Name` in the map gives `binding + "." + attr` (join a deeper attribute chain), an `ast.Name` in the map gives its binding. Return the `lineno` of calls whose resolved name is in `CONNECT_CALLS` (new). Comments and docstrings are never `ast.Call` nodes, so they are ignored by construction (AC-5).
- `_exception_record_problems(exceptions) -> list[str]`: for each record with an empty `reason` return `[connection-owner] exception record for {module} has no reason`; for a category outside `CONNECTION_EXCEPTION_CATEGORIES` (new) return `[connection-owner] exception record for {module} has unknown category {category!r}`.
- `check_connection_owners(root: Path = REPO_ROOT, owners=CONNECTION_OWNERS, exceptions=CONNECTION_EXCEPTIONS) -> list[str]`: start with `_exception_record_problems` (new); allowed = union of `owners.values()` and the exception modules; for each `*.py` under `root / "scripts"` (sorted, `SyntaxError` skipped as the other checks do) with `rel = py.relative_to(root).as_posix()` not in allowed, report each line as `[connection-owner] {rel}:{line}: sqlite3.connect outside the connection-owner module set (see db_08 "Connection owner")`.
- `run_checks()`: append `+ check_connection_owners()` after `check_table_name_overlaps(ddl)`.
- Module docstring: add item `7. Connection owner: every `sqlite3.connect` call site in `scripts/` is in the owning store's module set or a recorded exception with a reason (module-based; PRAGMA placement is a written rule, not checked).` and mention the `db_08` rule beside ADR-008.

New names created by this document: `check_connection_owners` (new), `ConnectionException` (new), `CONNECTION_OWNERS` (new), `CONNECTION_EXCEPTIONS` (new), `CONNECT_CALLS` (new), `CONNECTION_EXCEPTION_CATEGORIES` (new).

### Companion test files
- `tests/tools/test_check_db_separation.py`
  - Procedure: append tests that call `mod.check_connection_owners(root=tmp_path, owners=..., exceptions=...)` on fixture trees (`tmp_path / "scripts" / ...`), using small custom owner and exception sets: (1) an owner module with a connect call passes; (2) a non-owner module fails and the message carries `scripts/<path>:<line>`; (3) `import sqlite3 as sq; sq.connect(...)` and (4) `from sqlite3 import connect` / `connect as c` are both flagged; (5) a `connect` of another module (`socket.connect`, a local `connect`) and the words `sqlite3.connect()` in a comment and a docstring are not flagged; (6) an exception module passes; (7) an exception record with an empty reason, and one with an unknown category, each fail. Add `test_live_connection_owner_check_is_clean` (new) (`@pytest.mark.repo_scan`, asserts `mod.check_connection_owners() == []`). Add `test_checker_allowlist_covers_boundary_exception_modules` (new) (imports `CONNECTION_RULE` and `EXCEPTIONS` from `tests.mcp_servers.mdq.test_mdq_rag_boundary`; every record with `rule == CONNECTION_RULE` has its module in the owner union or the exception modules). Add `test_checker_modules_appear_in_db08` (new) (reads `docs/41_db/db_08_active_databases.md`; each owner module appears in its own `## <store>.sqlite` section; each exception module appears in the file).
  - Validation: `uv run pytest tests/tools/test_check_db_separation.py` passes, then `-m repo_scan`; existing test functions keep passing.

## Compatibility considerations
- Existing checks, their function names, and the `list[str]` output shape do not change; `tests/tools/test_check_db_separation.py` and the ADR citation rows (`test_live_repository_has_no_violations`) keep their names.
- The checker runs in the CI `lint` job and the pre-deploy check: a false positive blocks deployment, so AC-3 (passes on the current tree) is a hard gate.
- No `scripts/` runtime file changes.

## Security considerations
N/A: static read-only analysis of repository files; no input from outside the repository, no network or database access.

## Rollback considerations
- Revert the commit; the check is additive and no persisted state is involved.

## Validation plan
- `uv run pytest tests/tools/test_check_db_separation.py tests/mcp_servers/mdq/` (new and existing tests; the boundary test unchanged).
- `uv run pytest tests/tools/test_check_db_separation.py -m repo_scan` (local run required because the tool changes, `rules/toolchain.md`).
- `uv run python tools/check_db_separation.py` exits 0 on the current tree.
- `uv run ruff format --check tools tests/tools`, `uv run ruff check tools tests/tools`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `wc -c tools/check_db_separation.py` stays under 32768; `uv run python tools/detect_stale_references.py` on this document before executing.

## Completion criteria
- The check fails on a fixture module that connects outside the allowed set, including through an alias and a `from sqlite3 import connect` binding (AC-4); it ignores comment and docstring text (AC-5).
- The probe exception is recorded with its reason and a record without a reason fails (AC-6).
- The check passes on the current tree (AC-3) and all companion tests pass.
- Format, lint, and type gates pass; the module is under the size gate.

## Out of Scope
- A static check of PRAGMA placement (R2), call-graph analysis, per-store path resolution, moving any connection into `SQLiteHelper`, changing PRAGMA values, and any change to `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` or `_boundary_ast.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement check 7 per Implementation > Details | Completed | 20261222-180539 | 20261222-1812 | Files: tools/check_db_separation.py, tests/tools/test_check_db_separation.py |
| 2 | Add the companion tests in `tests/tools/test_check_db_separation.py` per Companion test files | Completed | — | 20261222-1812 | |
| 3 | Run the validation sequence (`rules/toolchain.md`) per Validation plan | Completed | — | 20261222-1812 | |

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
- **Requirement ID**: REQ-003, REQ-004, REQ-005
- **Source issue**: issues/20261222-092952_dbaccess002_sqlite-connection-owner-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-170208_dbaccess002_sqlite-connection-owner-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-175557
- **Related target files**: `tools/check_db_separation.py`, `tests/tools/test_check_db_separation.py`
