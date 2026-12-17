## Goal

Bind one server identity constant in `shell_server.py`: define `SERVER_NAME` (new) with the module's existing literal value, build the module logger through `server_log_path`, replace the `server_name` class-attribute literal with the constant, and delete the module's hand-typed production-path literal with the resolved log file byte-identical (Plan `REQ-002` literal removal, `REQ-003` one constant per server module).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 2 (rewire eleven call sites). The helper is procedure 01; the table test that pins this module's name and log file is procedure 15.

## Assumptions

- Anchors re-derived by token at execution HEAD: `logger = Logger(__name__, "/opt/llm/logs/`, `server_name = "`, `from shared.logger import Logger` (plan Assumptions: the shared server modules are edited by the earlier-committed Plans 001/004/007/009/011, none of which touch this document's four edit regions).
- The constant's value is the existing `server_name` class-attribute literal copied verbatim (`shell-mcp`), so `server_name = SERVER_NAME` is value-preserving and `server_log_path` reproduces the deleted literal byte-identically (plan REQ-002: `shell-mcp.log` is an operational fact, unchanged).

## Design decisions

- `SERVER_NAME` (new) is defined at module scope immediately above the module-level `logger = Logger(...)` line, so both consumers (logger call, class attribute) read one constant (plan Implementation Intent bullet 2).
- The edit extends the already-present `from shared.logger import Logger` line to also import `server_log_path` — no new cross-package edge (plan Background import-edge verification; lint-imports gate in step 2).

## Alternatives considered

- Re-typing the log stem inside `server_log_path("...")` without a module constant — rejected: plan REQ-003 requires one constant per server module reused by both the logger call and the class attribute.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_server.py`

### Procedure
1. Locate the module-level logger line by the token `logger = Logger(__name__, "/opt/llm/logs/`, the identity literal by the token `server_name = "`, and the `from shared.logger import Logger` line.
2. Immediately above the logger line, define `SERVER_NAME` (new) with the module's existing class-attribute literal value.
3. Replace the logger line's second argument with a call of `server_log_path` (new) on `SERVER_NAME` (new).
4. Extend the `shared.logger` import line with `server_log_path` (new), keeping the import block in ruff/isort order.
5. Replace the class-attribute value so `server_name` binds to `SERVER_NAME` (new).

### Method
```python
SERVER_NAME = "shell-mcp"
logger = Logger(__name__, server_log_path(SERVER_NAME))
```

```python
server_name = SERVER_NAME
```

### Details

- `f"{_PRODUCTION_LOG_PREFIX}{name}.log"` in the helper equals the deleted literal `"/opt/llm/logs/" + <stem> + ".log"` exactly (prefix ends in `/`, verified at plan Background `logger.py:49`); `shell-mcp.log` is unchanged.
- `server_key = "shell"` (the config-key identity form, verified plan Background `:433`) is untouched — the plan forbids touching config keys (Out-of-Scope).
- The import edit keeps the module's single `shared.logger` import line, now containing both `Logger` and `server_log_path` (ruff/isort order); no other import block changes.
- Import-time behavior is unchanged: `Logger` still opens the `FileHandler` at module import, now through the helper-built path (plan Problem bullet 2).

## Compatibility considerations

- `server_name` consumers in `scripts/mcp_servers/server.py` read the attribute value, which is unchanged; HTTP tool surfaces, audit stamping, and the log filename are byte-identical (plan Operational dependency inspection).
- The `scripts/mcp_launcher.py` AST launch registry resolves the Name-valued `server_name` attribute after this swap (Plan Amendment 1, procedure 18); registry keys and `ServerMeta` values stay unchanged.

## Security considerations

N/A: constant hoisting and one function call; no auth, path-join, or config change (plan Design decision 4: no validator).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "/opt/llm/logs" scripts/mcp_servers/shell/shell_server.py` empty; `rg -n "server_name = \"" scripts/mcp_servers/shell/shell_server.py` empty; `rg -n "server_name = SERVER_NAME" scripts/mcp_servers/shell/shell_server.py` reports one line; `rg -n "server_log_path" scripts/mcp_servers/shell/shell_server.py` reports the import and use lines (plan AC-1, AC-2).
- Batch gates after the final release-unit member (procedure 15): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts` (import-order gate, plan Risks bullet 6), `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken, `uv run python tools/check_docstrings.py` (this module has no docstring-baseline row — plan Background bullet 6), `uv run python tools/check_module_size.py`, and procedure 15's shell row green.

## Completion criteria

- The module contains `SERVER_NAME` (new) used by both the module-level `Logger` call and the `server_name` class attribute, and no hand-typed log-path literal.
- `shell-mcp.log` remains the module's resolved log file, pinned by procedure 15's shell row and the plan AC-2 grep gates.
- Static gates clean with no new suppression.

## Out of Scope

- The `server_log_path` helper itself (procedure 01) and the helper's tests (procedure 14).
- The table test that pins this module (procedure 15).
- Any change to `server_key`, `own_config_file`, the `[mcp_servers.shell]` config section, or the log file name (plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the four swaps per Procedure/Method/Details | Completed | 20261218-004512 | 20261218-005329 | Plan step 2 Files: scripts/mcp_servers/shell/shell_server.py grep gates Pass (no literal, server_name = SERVER_NAME 1, server_log_path 2) |
| 2 | Run this file's grep gates per Validation plan | Completed | — | 20261218-070608 | targeted run: filtered full suite escalated (blind-input set), exit 0 green CORRECTION: the cycle run at 005329 already carried the two launcher-scan failures caused by the class-attribute swap (output truncation hid them); restored green by procedure 18 (Amendment 1); re-verified green in the 0659x escalated run 19912 passed green confirmed by the procedure-18 escalated run (19912 passed, 0 failed) |
| 3 | Static gates covered by the batch run after procedure 15 | Completed | 20261218-005329 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit gates fast, ruff/mypy/bandit Pass, lint-imports 10 kept; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-002` (literal removed, path byte-identical), `REQ-003` (one `SERVER_NAME` (new) constant reused by both uses)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
