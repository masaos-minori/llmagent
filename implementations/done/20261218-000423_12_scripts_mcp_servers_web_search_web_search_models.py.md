## Goal

Give `web_search_models.py` the shared web-search server identity constant `WEB_SEARCH_SERVER_NAME` (new), the single definition of the `web-search-mcp` stem that both log-writing modules (procedures 11/13) will import, replacing their two independent spellings (Plan `REQ-003`; Issue Implementation Intent bullet 3).

## Scope
**Release unit**: helper + fifteen production edits + three tests + two docs

- Plan steps cited: 2 (rewire eleven call sites). The consumers are procedures 11 (server) and 13 (service); the table test pins the value through procedure 15's web-search row.

## Assumptions

- The constant value is copied verbatim from the two existing literals (`web_search_server.py:68` stem and `:434` attribute value, both `web-search-mcp`, verified at `2b554fe44`), so both consumers stay value-preserving (plan REQ-002).
- The module already owns the server's config-file constant `WEB_SEARCH_OWN_CONFIG_FILE` (verified `:90`) — it is the established home of web-search module constants and the only leaf both log-writing modules import (plan row evidence: service import block `:32-46`, server import `:51`).
- The module gains no import: a plain annotated module constant needs only what the module already imports (`from __future__ import annotations` present at `:8`).

## Design decisions

- Placement directly below `WEB_SEARCH_OWN_CONFIG_FILE` in the module-constants area — the two `WEB_SEARCH_*` constants read as one block (plan row 12 responsibility: "add `WEB_SEARCH_SERVER_NAME: str = \"web-search-mcp\"`"; annotated form mirrors the existing constant's `: str` style).
- Annotated `str` form (like the neighboring constant) rather than bare assignment, so consumers get a typed constant for mypy's name-to-path flow (plan Validation quality analysis).

## Alternatives considered

- Defining the constant in `web_search_server.py` and importing it into the service — rejected by the plan (Design decision: the service must not import the server module; `formatters.py:18` consumes the service and would drag the server module in; models is the shared leaf both already import).
- Reusing `WEB_SEARCH_SERVER_KEY` (`web_search_server.py:75`, value `"web_search"`) — rejected: underscore config-key form vs hyphen log-stem form are different identity forms; the plan keeps config keys out of scope.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_models.py`

### Procedure
1. Locate the module constant `WEB_SEARCH_OWN_CONFIG_FILE` (verified `:90`).
2. Immediately below it, define `WEB_SEARCH_SERVER_NAME` (new) as the annotated constant with value `web-search-mcp`.
3. Change nothing else in the module (no import, no model, no exception class is touched).

### Method
```python
WEB_SEARCH_SERVER_NAME: str = "web-search-mcp"
```

### Details

- The value equals today's literals in both consumers byte-for-byte; this document deletes no literal (the consumers do, procedures 11/13) (plan REQ-002).
- The module docstring and any `tools/check_docstrings_baseline.txt` row survive unchanged (plan REQ-005).
- The constant is data-only: the module keeps its dependency direction (no `shared.logger` import is added here) (plan Background import-edge verification).

## Compatibility considerations

- No runtime behavior changes in this module: adding a constant adds no import-time effect; consumers adopt it in procedures 11/13 (plan Release units Reason).
- The constant also becomes the resolution target of the `scripts/mcp_launcher.py` scan's import-binding follow for `web_search_server.py` (Plan Amendment 1, procedure 18).

## Security considerations

N/A: one module constant; no auth, path-join, or config change (plan Design decision 4: no validator).

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- After the edit (this file): `rg -n "WEB_SEARCH_SERVER_NAME" scripts/mcp_servers/web_search/web_search_models.py` reports one definition line with value `"web-search-mcp"` (plan AC-1).
- Batch gates after the final release-unit member (procedure 15): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports` 10 kept / 0 broken, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, and procedure 15's web-search row green (its `SERVER_NAME` assertion pins this constant's value end-to-end).

## Completion criteria

- The module defines `WEB_SEARCH_SERVER_NAME` (new) once, annotated, with value `web-search-mcp`, next to `WEB_SEARCH_OWN_CONFIG_FILE`.
- Both log-writing modules import this constant (procedures 11/13) and no module under `scripts/mcp_servers` types the log directory anymore (plan AC-1).
- Static gates clean with no new suppression.

## Out of Scope

- The consumer rewires (procedures 11/13) and the `server_log_path` helper (procedure 01).
- The table test (procedure 15).
- Any change to `WEB_SEARCH_OWN_CONFIG_FILE`, config sections, or the `WEB_SEARCH_SERVER_KEY` constant in the server module (plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constant per Procedure/Method/Details | Completed | 20261218-071535 | 20261218-071614 | Plan step 2 Files: scripts/mcp_servers/web_search/web_search_models.py; executed before seq 11 (11 imports this constant) |
| 2 | Run this file's grep gate per Validation plan | Completed | — | 20261218-071614 | grep gate Pass; targeted: web_search 403 + launcher/production 32 passed |
| 3 | Static gates covered by the batch run after procedure 15 | Completed | 20261218-071614 | 20261218-075436 | Batch mode: single full-suite run at end of the release unit ruff/mypy/bandit -ll Pass; closes at end-of-unit run end-of-unit: full suite 19915 passed / 1 skipped / 0 failed; coverage xml + diff-cover 92% >= 90 Pass; run_validation_gates.py --full all Pass (mypy 720 files, ruff, lint-imports 10 kept, bandit -ll, taxonomy, pre-commit, reference-drift, cited-adr-tests); 3 baseline diffs empty |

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
- **Requirement ID**: `REQ-003` (the web_search constant value lives in `web_search_models.py` as `WEB_SEARCH_SERVER_NAME`)
- **Source issue**: `issues/20261214-174015_mcpsrvrev015_centralize-server-log-paths.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-091541_mcpsrvrev015_centralize-server-log-paths.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-000423
- **Related target files**: `scripts/mcp_servers/web_search/web_search_models.py`
