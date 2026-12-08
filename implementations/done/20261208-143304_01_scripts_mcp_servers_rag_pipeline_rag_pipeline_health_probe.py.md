## Goal

Add bounded, cached probes for the RAG database (read plus required tables), the sqlite-vec extension (actual load) and the LLM endpoint next to the existing embedding probe, with no path, host or token in any result (`REQ-003`, `REQ-004`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

The probe module and its new test file. The embedding probe keeps its name, signature and cache behavior (`tests/mcp_servers/cicd/test_mcp_server_health_status.py` patches it by name).

## Assumptions

- Dependency (done): the runtime-contracts Plan (ragrem001) landed the frozen `RagPipelineConfig` DTO, so `_cfg` in the server is immutable and carries `use_mqe`, `use_rerank`, `use_refiner`, `rag_db_path`, `sqlite_vec_so`, `llm_url`, `embed_url`; the posture view already derives from `_cfg.non_secret_view()`.
- Plan correction 2026-12-08: the required-table set is derived from the public RAG DDL builder (the only constant, `scripts/db/recovery.py` `_REQUIRED_TABLE_BY_DOMAIN`, is private and lists only `documents`); test rows no longer list themselves in Related Tests so the companions resolve.
- Overlap judgment (sequencing, via the Plans' `Depends on` bullets): the pipeline-outcomes and contract-drift Plans (ragrem004, ragrem010) also target this module or its tests and wait for this Plan.
- The module is 2814 B, so the planned growth stays under the 32768 B gate.
- Results are state strings only: `ok`, `unreadable`, `missing_table` (new), `load_failed` (new), `unreachable`; the server maps them into the existing `dependencies` dict, so `ready` keeps its existing derivation (empty dependencies means ready).
- Allowed import: `mcp_servers` may import `db` (`.importlinter`).

## Design decisions

- `probe_rag_db(db_path, sqlite_vec_so)` (new) opens the database read-only through `SQLiteHelper("rag", db_path=..., sqlite_vec_so=...)` in a worker thread (`asyncio.to_thread`) under `asyncio.wait_for(..., PROBE_TIMEOUT_SECONDS)`, which both reads the file and loads the extension; a failure to load maps to `load_failed` (new), an unreadable or locked file to `unreadable`.
- `REQUIRED_RAG_TABLES` (new) is derived once from `db.schema_sql.build_rag_schema_sql` by parsing `CREATE TABLE` names; a table absent from `sqlite_master` maps to `missing_table` (new).
- `probe_llm_reachable(llm_url, *, caller=None, timeout=...)` (new) reuses `_run_probe` and the TTL cache, so it is bounded and cached like the embedding probe.
- A single shared cache keyed by probe kind and target keeps the TTL behavior; `reset_cache()` clears all of it.

## Alternatives considered

N/A: the Plan's Design section records the alternatives (D1 to D5).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`

### Procedure
- Add `REQUIRED_RAG_TABLES` (new) and `probe_rag_db` (new) with the state constants.
- Add `probe_llm_reachable` (new) following `probe_embed_reachable`.
- Keep `probe_embed_reachable` unchanged; update the module docstring to list the probe set.

### Method
- Never put the path, the extension path or the URL into a returned value or a log line; log the state only.
- Catch `sqlite3.Error`, `OSError`, `TimeoutError`, `httpx.HTTPError` as in the existing probe; the functions never raise for them.

### Details
- The cache key for the database probe is the pair of presence-free hashes of path and extension path is not needed: key by the strings in memory only, never log them.
- Check `rg -n 'rag_pipeline_health_probe' scripts tests` for other consumers before editing.

### Companion test files
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py` (new)
  - Procedure: Create unit tests: embed probe (reachable, non-200, timeout, cache hit and expiry); `probe_rag_db` (new) with a real temp database built from the RAG DDL (ok), an unreadable path, a database missing a required table, and a failing extension path (with `sqlite_vec_so` unusable the result is `load_failed` (new)); `probe_llm_reachable` (new) states and bound with a hanging caller; assert no result string contains the path or URL.
  - Validation: `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`; coverage of the module reaches 90% on changed lines.

## Compatibility considerations

Additive; the embedding probe contract is unchanged.

## Security considerations

REQ-007: results are fixed state strings; no path, host or token is returned or logged.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/mcp_servers/rag_pipeline tests/mcp_servers/cicd/test_mcp_server_health_status.py`.

## Completion criteria

- Each probe is bounded, cached where network-based, and returns only state strings; the new tests pass.

## Out of Scope

- Wiring into `/health` (server procedure).
- Changing `make_health_response`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-150726 | 20261208-150726 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-150726 | 20261208-150726 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-150726 | 20261208-150726 |  |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-007` (bounded probes)
- **Source issue**: issues/20261125-093147_ragrem002_rag-startup-posture-readiness.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-195143_ragrem002_rag-startup-posture-readiness.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-143304
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_probe.py`
