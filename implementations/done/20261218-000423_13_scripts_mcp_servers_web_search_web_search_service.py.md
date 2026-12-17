## Goal

Rewire `web_search_service.py` — the second module spelling `web-search-mcp.log` today — to import `WEB_SEARCH_SERVER_NAME` (new) from `web_search_models.py` and build its module logger through `server_log_path`, deleting this module's hand-typed production-path literal with the resolved log file byte-identical (Plan `REQ-002`, `REQ-003`).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 2 (rewire eleven call sites). The constant is procedure 12; the helper is procedure 01; the shared filename is pinned by procedure 15's web-search row.

## Assumptions

- Anchors re-derived by token at execution HEAD (verified at `2b554fe44`: `:25` `from shared.logger import Logger`, models import block opening `:32`, logger literal `:49`): `logger = Logger(__name__, "/opt/llm/logs/`, `from mcp_servers.web_search.web_search_models import (`, `from shared.logger import Logger`.
- The service has no `server_name` class attribute and gains none: plan row 13's responsibility is the import plus the logger call only — the alias constant `SERVER_NAME` belongs to the server module (procedure 11).
- The models import block currently holds no CONSTANT_CASE name (it opens with CamelCase names and ends with `_cfg`), so the imported constant sorts first inside the block under ruff/isort's CONSTANT_CASE ordering (verified block layout at `2b554fe44`).

## Design decisions

- The service imports the constant from `web_search_models.py` directly instead of from `web_search_server.py`: the service must not import the server module — `formatters.py:18` is the only production consumer of the service, and a server-module import would drag the whole HTTP server into that chain (plan Design decision 4, Reference Files row).
- The constant is used inline in the logger call — `server_log_path(WEB_SEARCH_SERVER_NAME)` — because this module has no class-attribute consumer to alias for (plan REQ-003 names only ten `SERVER_NAME` constants).
- The edit extends the already-present `from shared.logger import Logger` line to also import `server_log_path` (new) — no new cross-package edge (plan Background import-edge verification).

## Alternatives considered

- Reusing the server module's `SERVER_NAME` (procedure 11) — rejected: it would create a service → server import edge the plan forbids (the shared leaf is models).
- Keeping the literal and only redirecting through `server_log_path("web-search-mcp")` — rejected: plan REQ-003 requires the stem constant to have one definition shared by both modules.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_service.py`

### Procedure
1. Locate the models import block by its opening line `from mcp_servers.web_search.web_search_models import (`, the module-level logger line by the token `logger = Logger(__name__, "/opt/llm/logs/`, and the `from shared.logger import Logger` line.
2. Add `WEB_SEARCH_SERVER_NAME` (new) as the first name of the models import block (CONSTANT_CASE sorts first in this block).
3. Extend the `shared.logger` import line with `server_log_path` (new), keeping the import block in ruff/isort order.
4. Replace the logger line's second argument with a call of `server_log_path` (new) on `WEB_SEARCH_SERVER_NAME` (new).

### Method
```python
logger = Logger(__name__, server_log_path(WEB_SEARCH_SERVER_NAME))
```

### Details

- `f"{_PRODUCTION_LOG_PREFIX}{WEB_SEARCH_SERVER_NAME}.log"` reproduces the deleted literal `"/opt/llm/logs/web-search-mcp.log"` byte-identically (prefix ends in `/`, verified at plan Background `logger.py:49`); `web-search-mcp.log` is unchanged — both web-search modules now write the same file built from the same constant (plan Problem bullet 1, drift 2 closed).
- No other constant, model call, or audit path in this module changes; the audit-record layer is untouched (plan Operational dependency inspection).
- The module docstring and its `tools/check_docstrings_baseline.txt` row (if present among the ten rows) survive unchanged (plan REQ-005).

## Compatibility considerations

- `formatters.py:18`'s consumer chain is unaffected: the service's public surface (`search_web` and the browser helpers) is unchanged; only the logger path construction moves into the helper (plan Reference Files row).
- This module carries no server class, so it is not a `scripts/mcp_launcher.py` scan target; the launch registry is unchanged by this swap (Plan Amendment 1, procedure 18).

## Security considerations

N/A: constant import and one function call; no auth, path-join, or config change (plan Design decision 4: no validator).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "/opt/llm/logs" scripts/mcp_servers/web_search/web_search_service.py` empty; `rg -n "WEB_SEARCH_SERVER_NAME" scripts/mcp_servers/web_search/web_search_service.py` reports the import and use lines (plan AC-1, AC-2).
- Batch gates after the final release-unit member (procedure 15): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts` (import-order gate, plan Risks bullet 6), `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken (the service → models edge already exists — the contract set stays 10 kept / 0 broken), `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`.

## Completion criteria

- The module builds its logger path from `WEB_SEARCH_SERVER_NAME` (new) via `server_log_path` (new), with no hand-typed log-path literal and no import of the server module.
- `web-search-mcp.log` remains this module's resolved log file, identical to the server module's (procedure 11) by construction (plan REQ-002).
- Static gates clean with no new suppression.

## Out of Scope

- The constant definition (procedure 12) and the server rewiring (procedure 11).
- The `server_log_path` helper (procedure 01) and the helper tests (procedure 14).
- The table test (procedure 15) — the service shares the web-search row's filename rather than adding an eleventh row (plan row 81: ten-row table).
- Any change to `formatters.py` or the audit client (plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the three swaps per Procedure/Method/Details | Completed | 20261218-071930 | 20261218-072027 | Plan step 2 Files: scripts/mcp_servers/web_search/web_search_service.py |
| 2 | Run this file's grep gates per Validation plan | Completed | — | 20261218-072027 | grep gate Pass; targeted: web_search 403 + launcher/production 32 passed; lint-imports 10 kept |
| 3 | Static gates covered by the batch run after procedure 15 | Completed | 20261218-072027 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit ruff/mypy/bandit -ll Pass; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-002` (literal removed, path byte-identical), `REQ-003` (service imports the shared stem constant instead of re-typing it)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/mcp_servers/web_search/web_search_service.py`
