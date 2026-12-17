## Goal

- Delete the 33-line re-export aggregator `scripts/mcp_servers/cicd/cicd_service.py` whose entire content is other modules' names, paired in the same commit with the deletion of its `tools/check_docstrings_baseline.txt` row.

## Scope
**Release unit**: N/A: not part of a release unit

- Delete `scripts/mcp_servers/cicd/cicd_service.py` (re-exports of 8 names at `:13-22`, `__all__` at `:24-33`; line numbers are documentation — select by file existence).
- No replacement module: consumers are retargeted by rows 02-07.

## Assumptions

- No out-of-tree consumer imports `mcp_servers.cicd.cicd_service` (UNK-01, non-blocking): the package is internal to this deployment (`deploy.sh` rsyncs `scripts/`); the launcher reaches `cicd_server` via the `__init__.py` alias only.
- The deletion route (over the Issue's two-name-facade alternative) is the frozen owner decision (Plan Assumptions).

## Design decisions

- One owner per name: `CiCdService` lives in `cicd_service_business.py`, `build_service` in `cicd_service_init.py`, `GitHubActionsBackend` in `cicd_service_github_actions.py`; consumers import each name from its owner (`scripts/eventbus/README.md:21`, `scripts/shared/security/__init__.py:4-5`).
- 5 of the 8 re-exports have zero consumers through the aggregator; every real consumer imports `cicd_service_defs.py` directly.

## Alternatives considered

- Keep a reduced two-name facade: rejected — production bypasses the aggregator for every name except the two it could import directly, no document or registry entry names it, and `tools/check_compat_shims.py:47` treats re-export stubs as a pattern to catch.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_service.py`

### Procedure
1. Delete the file (single-file delete; no confirmation required per `AGENTS.md` Execution policy).
2. In the same commit, delete the `mcp_servers/cicd/cicd_service.py	empty description` tab-row from `tools/check_docstrings_baseline.txt` (HEAD `:113`; re-derive by token if earlier commits shifted the file).

### Method
- `git rm scripts/mcp_servers/cicd/cicd_service.py` (or file delete + stage), paired with the baseline-row edit (row 08).

### Details

- Deleting the module without the row makes `check_docstrings.py` report a stale baseline entry; deleting the row without the module reports a new violation (REQ-005).
- `scripts/mcp_servers/cicd/__init__.py` stays untouched: `_ALIASES` contains no `cicd_service` alias and the package import runs no server code.
- The constants' privacy is unchanged: nothing becomes public because the aggregator disappears; `build_auth_headers` was never re-exported.

## Compatibility considerations

- The three real consumers (`cicd_server.py`, `test_cicd_mcp_service.py`, `test_tool_server_layer_consistency.py`) are retargeted in rows 02, 06, 07 before or in the same commit; the deletion must not land while any consumer still imports the module.
- `rg -n "cicd_service import" scripts tests -g '!__pycache__'` must report no match after the change (REQ-001).

## Security considerations

- No behavior change; the `build_auth_headers` Bearer-token security note at `cicd_service_defs.py:75` is untouched (REQ-006).

## Rollback considerations

- One commit contains module + baseline row; revert the commit restores both. No data or config migration is involved.

## Validation plan

- File-existence check + `rg -n "cicd_service import" scripts tests -g '!__pycache__'` → 0 matches (REQ-001).
- `PYTHONPATH=scripts uv run python -c "import mcp_servers.cicd"` → package import runs no server code.
- `uv run python tools/check_docstrings.py` → exit 0 (no new, no stale) (REQ-005).
- `uv run pytest tests/mcp_servers/cicd -q` → 375 green (REQ-006).

## Completion criteria

- Module absent, baseline row absent, checker exit 0, cicd package tests green, no consumer import broken (REQ-001, REQ-005, REQ-006).

## Out of Scope

- Hoisting function-local imports in sibling modules; merging `cicd_service_init.py` / `cicd_credential.py` / `__init__.py`; renaming any `cicd_*` module; any `docs/` change (no doc names the aggregator: `rg "cicd_service\.py" docs registry` is empty at HEAD).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-103912 | 20261217-105511 | delete paired with baseline row (row 08) |
| 2 | Add or update tests per Validation plan | Completed | — | 20261217-105511 | no new tests |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261217-111152 | batch gates: pair 133, cicd 375, check_docstrings 251 grandfathered, lint-imports 10 kept, ruff/mypy/size clean, full suite 19840 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation Impact: N/A |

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
- **Requirement ID**: REQ-001, REQ-005, REQ-006
- **Source issue**: `issues/20261214-174017_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-100327_mcpsrvrev017_drop-cicd-aggregation-shim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102517
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service.py`
