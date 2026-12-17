## Goal

Bind the web-search server to the shared identity constant: define `SERVER_NAME` (new, per procedure 02's pattern) as `WEB_SEARCH_SERVER_NAME` (new) imported from `web_search_models.py`, build the module logger through `server_log_path`, bind the `server_name` class attribute to the constant, and delete this module's hand-typed production-path literal with `web-search-mcp.log` byte-identical (Plan `REQ-002`, `REQ-003`).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 2 (rewire eleven call sites). The shared constant is procedure 12; the helper is procedure 01; the table test's web-search row is procedure 15.

## Assumptions

- Anchors re-derived by token at execution HEAD (verified at `2b554fe44`: `:22` import, `:51` models import block, `:68` logger literal, `:75` `WEB_SEARCH_SERVER_KEY = "web_search"`, `:434` attribute): `logger = Logger(__name__, "/opt/llm/logs/`, `server_name = "`, `from shared.logger import Logger`, `from mcp_servers.web_search.web_search_models import (`.
- The module-level logger line (`:68`) sits above `WEB_SEARCH_SERVER_KEY` (`:75`), so the new constant assignment must be inserted above the logger line (it cannot reference a constant defined later in the module), fed by the models import block at `:51` (verified layout).
- The constant's value equals this module's existing class-attribute literal `web-search-mcp` (procedure 12 defines it), so the binding is value-preserving (plan REQ-002).

## Design decisions

- `SERVER_NAME` (new) here is not a literal but an alias: `SERVER_NAME = WEB_SEARCH_SERVER_NAME` (new), because plan REQ-003 puts the web_search constant value in `web_search_models.py` and shares it with the service (Issue bullet 3) — the two modules spelling `web-search-mcp.log` today collapse to one definition.
- The assignment is placed immediately above the module-level `logger = Logger(...)` line so both consumers read one constant (plan Implementation Intent bullet 2).
- `WEB_SEARCH_SERVER_NAME` (new) is added to the existing models import block (`:51`) after `WEB_SEARCH_OWN_CONFIG_FILE` — ruff/isort orders CONSTANT_CASE names before CamelCase names within the block, so the two constants sit adjacent (verified block order at `2b554fe44`).
- The edit extends the already-present `from shared.logger import Logger` line (`:22`) to also import `server_log_path` (new) — no new cross-package edge (plan Background import-edge verification).

## Alternatives considered

- Defining `SERVER_NAME` as a fresh literal in this module like the other nine servers — rejected: plan REQ-003 names `web_search_models.py` as the constant's home because `web_search_service.py` (procedure 13) writes the same log file and already imports models.
- Deriving the stem from `WEB_SEARCH_SERVER_KEY` (`"web_search"`) — rejected: the config key is underscore-spelled while the log stem is hyphen-spelled; the plan keeps the third identity form (config keys) out of scope.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_server.py`

### Procedure
1. Locate the module-level logger line by the token `logger = Logger(__name__, "/opt/llm/logs/`, the identity literal by the token `server_name = "`, the `from shared.logger import Logger` line, and the models import block opening.
2. Add `WEB_SEARCH_SERVER_NAME` (new) to the models import block, after `WEB_SEARCH_OWN_CONFIG_FILE`.
3. Extend the `shared.logger` import line with `server_log_path` (new), keeping the import block in ruff/isort order.
4. Immediately above the logger line, define `SERVER_NAME` (new) bound to `WEB_SEARCH_SERVER_NAME` (new).
5. Replace the logger line's second argument with a call of `server_log_path` (new) on `SERVER_NAME` (new).
6. Replace the class-attribute value so `server_name` binds to `SERVER_NAME` (new).

### Method
```python
SERVER_NAME = WEB_SEARCH_SERVER_NAME
logger = Logger(__name__, server_log_path(SERVER_NAME))
```

```python
server_name = SERVER_NAME
```

### Details

- `f"{_PRODUCTION_LOG_PREFIX}{SERVER_NAME}.log"` reproduces the deleted literal `"/opt/llm/logs/web-search-mcp.log"` byte-identically (prefix ends in `/`, verified at plan Background `logger.py:49`); `web-search-mcp.log` is unchanged.
- `WEB_SEARCH_SERVER_KEY = "web_search"` and `server_key = WEB_SEARCH_SERVER_KEY` stay untouched — the config-key identity form is out of scope (plan Out-of-Scope).
- The module docstring and any `tools/check_docstrings_baseline.txt` row survive unchanged (plan REQ-005).
- Import-time behavior is unchanged: `Logger` still opens the `FileHandler` at module import, now through the helper-built path (plan Problem bullet 2).

## Compatibility considerations

- `server_name` consumers in `scripts/mcp_servers/server.py` (`:267`, `:390`, `:405`, `:429`) read the attribute value, which is unchanged; HTTP tool surfaces, audit stamping, and the log filename are byte-identical (plan Operational dependency inspection).
- The `scripts/mcp_launcher.py` AST launch registry follows the `SERVER_NAME = WEB_SEARCH_SERVER_NAME` import chain after this swap (Plan Amendment 1, procedure 18); the registry key `web-search` (removesuffix fallback) and `ServerMeta` values stay unchanged.

## Security considerations

N/A: constant aliasing and one function call; no auth, path-join, or config change (plan Design decision 4: no validator).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "/opt/llm/logs" scripts/mcp_servers/web_search/web_search_server.py` empty; `rg -n "server_name = \"" scripts/mcp_servers/web_search/web_search_server.py` empty; `rg -n "server_name = SERVER_NAME" scripts/mcp_servers/web_search/web_search_server.py` reports one line; `rg -n "WEB_SEARCH_SERVER_NAME" scripts/mcp_servers/web_search/web_search_server.py` reports the import and alias lines (plan AC-1, AC-2).
- Batch gates after the final release-unit member (procedure 15): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts` (import-order gate, plan Risks bullet 6), `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, and procedure 15's web-search row green.

## Completion criteria

- The module contains `SERVER_NAME` (new) aliased to `WEB_SEARCH_SERVER_NAME` (new), used by both the module-level `Logger` call and the `server_name` class attribute, with no hand-typed log-path literal.
- `web-search-mcp.log` remains this module's resolved log file, pinned by procedure 15's web-search row and the plan AC-2 grep gates.
- Static gates clean with no new suppression.

## Out of Scope

- The constant definition in `web_search_models.py` (procedure 12) and the service rewiring (procedure 13).
- The `server_log_path` helper (procedure 01) and the helper tests (procedure 14).
- The table test (procedure 15).
- Any change to `WEB_SEARCH_SERVER_KEY`, `server_key`, or the `[mcp_servers.web_search]` config section (plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the six swaps per Procedure/Method/Details | Completed | 20261218-071625 | 20261218-071854 | Plan step 2 Files: scripts/mcp_servers/web_search/web_search_server.py SERVER_NAME = WEB_SEARCH_SERVER_NAME import-binding swap implemented |
| 2 | Run this file's grep gates per Validation plan | Completed | — | 20261218-071854 | grep gates Pass; targeted: web_search 403 + launcher/production 32 passed |
| 3 | Static gates covered by the batch run after procedure 15 | Completed | 20261218-071854 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit ruff/mypy/bandit -ll Pass; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-002` (literal removed, path byte-identical), `REQ-003` (`SERVER_NAME` aliased to the shared `WEB_SEARCH_SERVER_NAME` (new))
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`
