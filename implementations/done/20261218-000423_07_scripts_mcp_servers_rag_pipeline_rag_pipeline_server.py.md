## Goal

Make the `rag-mcp.log` naming exception explicit in `rag_pipeline_server.py`: define `SERVER_NAME` (new) with the module's existing class-attribute value and `SERVER_LOG_STEM` (new) with the historical log stem plus an exception comment, build the module logger through `server_log_path` on the stem, and bind the class attribute to the constant, with `rag-mcp.log` byte-identical (Plan `REQ-002`, `REQ-003`, `REQ-004`; no rename).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 2 (rewire eleven call sites). The helper is procedure 01; the table test's rag row is procedure 15; the docs alignment is procedures 16/17.

## Assumptions

- Anchors re-derived by token at execution HEAD (verified at `2b554fe44`: `:24` import, `:59` logger literal `rag-mcp.log`, `:338` `server_name = "rag-pipeline-mcp"`): `logger = Logger(__name__, "/opt/llm/logs/`, `server_name = "`, `from shared.logger import Logger`.
- The rename option is closed: the Issue's AI instruction forbids renaming any existing log file, and `rag-mcp.log` is a named operational fact (plan Design decision 4); this document records the drift, it does not resolve it.
- `SERVER_NAME`'s value is copied verbatim from the `:338` attribute literal (`rag-pipeline-mcp`), so binding the attribute to the constant is value-preserving (plan REQ-003).

## Design decisions

- Two constants instead of one: `SERVER_NAME` (new) keeps the server identity and `SERVER_LOG_STEM` (new) keeps the log filename, with a comment recording the historical name — the only module where the stem is deliberately not `<server_name>` (plan Implementation Intent bullet 3, Design decision 4).
- `SERVER_NAME` (new) and `SERVER_LOG_STEM` (new) are defined at module scope immediately above the module-level `logger = Logger(...)` line (`:59`), so both consumers read the constants (plan REQ-003 placement rule).
- The edit extends the already-present `from shared.logger import Logger` line (`:24`) to also import `server_log_path` (new) — no new cross-package edge (plan Background import-edge verification).

## Alternatives considered

- Renaming the log file to `rag-pipeline-mcp.log` and using one constant — rejected by the plan (Design decision 4: rename forbidden; operators, docs, and `skills/python-debug-root-cause` references name `rag-mcp.log`).
- Passing the literal stem inline to `server_log_path` (new) without `SERVER_LOG_STEM` (new) — rejected: the Issue's Required Changes bullet 2 demands the exception be explicit as a named constant with a comment.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
1. Locate the module-level logger line by the token `logger = Logger(__name__, "/opt/llm/logs/`, the identity literal by the token `server_name = "`, and the `from shared.logger import Logger` line.
2. Immediately above the logger line, define `SERVER_NAME` (new) with the module's existing class-attribute literal value (`rag-pipeline-mcp`).
3. Directly below it, define `SERVER_LOG_STEM` (new) as `rag-mcp` with a comment recording that this server's log filename is the historical exception to the `<server_name>.log` rule.
4. Replace the logger line's second argument with a call of `server_log_path` (new) on `SERVER_LOG_STEM` (new).
5. Extend the `shared.logger` import line with `server_log_path` (new), keeping the import block in ruff/isort order.
6. Replace the class-attribute value so `server_name` binds to `SERVER_NAME` (new).

### Method
```python
SERVER_NAME = "rag-pipeline-mcp"
# Exception to the <server_name>.log rule: this server has always logged to
# rag-mcp.log; the stem stays for operational continuity (docs mcp_04_03, mcp_06_05).
SERVER_LOG_STEM = "rag-mcp"
logger = Logger(__name__, server_log_path(SERVER_LOG_STEM))
```

```python
server_name = SERVER_NAME
```

### Details

- `f"{_PRODUCTION_LOG_PREFIX}{SERVER_LOG_STEM}.log"` reproduces the deleted literal `"/opt/llm/logs/rag-mcp.log"` byte-identically (prefix ends in `/`, verified at plan Background `logger.py:49`); `rag-mcp.log` is unchanged.
- The module docstring and its `tools/check_docstrings_baseline.txt` row survive unchanged — no docstring is edited (plan REQ-005).
- `server_key` and the `[mcp_servers.rag_pipeline]` config section are untouched (plan Out-of-Scope).
- The `rag` drift pair is now machine-checked: procedure 15's rag row asserts `SERVER_NAME == "rag-pipeline-mcp"`, `SERVER_LOG_STEM == "rag-mcp"`, and the handler file `rag-mcp.log`.

## Compatibility considerations

- `server_name` consumers in `scripts/mcp_servers/server.py` read the attribute value, which is unchanged; audit stamping (`service` as `rag_pipeline`) and the log filename are byte-identical (plan Operational dependency inspection).
- The `scripts/mcp_launcher.py` AST launch registry resolves the Name-valued `server_name` attribute after this swap (Plan Amendment 1, procedure 18); the registry key `rag-pipeline` (removesuffix fallback) and `ServerMeta` values stay unchanged.

## Security considerations

N/A: constant hoisting and one function call; no auth, path-join, or config change (plan Design decision 4: no validator).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "/opt/llm/logs" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` empty; `rg -n "server_name = \"" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` empty; `rg -n "server_name = SERVER_NAME" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` reports one line; `rg -n "SERVER_LOG_STEM" scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` reports the definition and use lines (plan AC-1, AC-2).
- Batch gates after the final release-unit member (procedure 15): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, and procedure 15's rag row green.

## Completion criteria

- The module contains `SERVER_NAME` (new), `SERVER_LOG_STEM` (new) with the exception comment, a helper-built logger path, and `server_name` bound to the constant, with no hand-typed log-path literal.
- `rag-mcp.log` remains this module's resolved log file, pinned by procedure 15's rag row (plan AC-2).
- Static gates clean with no new suppression (plan AC-4).

## Out of Scope

- The `server_log_path` helper (procedure 01) and the helper tests (procedure 14).
- The table test and its rag row (procedure 15).
- The docs exception clause and placeholder edits (procedures 16/17).
- Renaming `rag-mcp.log` or editing config keys (plan Out-of-Scope, Design decision 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the six swaps per Procedure/Method/Details | Completed | 20261218-071100 | 20261218-071149 | Plan step 2 Files: scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py SERVER_NAME + SERVER_LOG_STEM with exception comment implemented |
| 2 | Run this file's grep gates per Validation plan | Completed | — | 20261218-071149 | grep gates Pass (no literal, stem+use lines); targeted subset 32 passed; mcp -k regression 530 passed |
| 3 | Static gates covered by the batch run after procedure 15 | Completed | 20261218-071149 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit ruff/mypy/bandit -ll Pass; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-002` (literal removed, path byte-identical), `REQ-003` (constants reused by both uses), `REQ-004` (exception explicit in code with comment)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
