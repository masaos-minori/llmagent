
## Goal

Split `web_search/formatters.py`'s dispatch import so `ToolArgs` comes from its single home
`mcp_servers.models` while `DispatchResult` and `dispatch_tool` keep coming from
`mcp_servers.dispatch` (mcpsrvrev004 REQ-005: re-export consumers import directly from the alias
home).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

Commit together with all 21 other rows of this Plan (Plan `## Release units`): this file breaks
the moment seq 04 removes the `ToolArgs` re-export, so it cannot land in a different commit.

- In scope (this document): the single import line at `:16` in
  `scripts/mcp_servers/web_search/formatters.py`.
- Out of this document: the new home (`scripts/mcp_servers/models.py`, seq 01); the re-export
  removal it depends on (`scripts/mcp_servers/dispatch.py`, seq 04); the other consumer rows (seq
  03, 06-22); this module's formatter functions.

## Assumptions

- Anchor verified at HEAD `2d5155bf7`: `from mcp_servers.dispatch import DispatchResult, ToolArgs,
  dispatch_tool` is `:16`, between the `shared.formatters` import (`:14`) and
  `from mcp_servers.execution_context import ExecutionContext` (`:17`).
- This module's `ToolArgs` uses are `:29`, `:58`, `:64`, `:71` (four, verified at HEAD) and stay
  byte-identical; `DispatchResult` (`:85` region handler types) and `dispatch_tool` uses are
  untouched.
- `scripts/mcp_servers/dispatch.py` keeps `DispatchResult` and `dispatch_tool` after seq 04 — this
  row changes only where `ToolArgs` is imported from, never which dispatcher names are used.

## Design decisions

- Place the new models import between the `mcp_servers.execution_context` (`:17`) and
  `mcp_servers.web_search` (`:18`) lines: `models` sorts after `execution_context` and before
  `web_search` in the module's `from mcp_servers.` group (isort natural order; Plan Phase-3 step),
  confirmed by `uv run ruff check` — moved, never suppressed.

## Alternatives considered

- Importing `ToolArgs` from `mcp_servers.dispatch` as before: rejected — the re-export disappears
  with seq 04 (REQ-004), and the Issue's Question 3 answer is to import from the alias home.

## Implementation
### Target file
`scripts/mcp_servers/web_search/formatters.py`
### Procedure
1. Rewrite `:16` as `from mcp_servers.dispatch import DispatchResult, dispatch_tool`.
2. Add `from mcp_servers.models import ToolArgs` (new) between the `mcp_servers.execution_context`
   line (`:17`) and the `mcp_servers.web_search` line (`:18`).
3. Run `uv run ruff check scripts/mcp_servers/web_search/formatters.py` and `uv run ruff format
   --check` on the file; if isort reports the placement wrong, move the line, do not suppress.
### Method
Token-anchored edit on the single `ToolArgs`-carrying import line; line numbers are Details for
HEAD `2d5155bf7`.
### Details

- Every formatter function, handler-table entry, and docstring stays byte-identical; the file's
  `ToolArgs` occurrence count (`rg -c ToolArgs`) is unchanged (import line plus four annotation
  uses).
- The file carries `from __future__ import annotations` (`:10`), and the module also has runtime
  call sites through `_WEB_DISPATCH`; the import edit is the only change either way.

## Compatibility considerations

- Import-line edit only: no runtime behavior, config key, or deploy.sh step change (rsynced with
  the rest of `scripts/`).
- No manifest, generated doc, or baseline row names this module's import line.

## Security considerations

- N/A: type-annotation import re-point; the web_search call-tool validation path is untouched.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree: `uv run ruff check
  scripts/mcp_servers/web_search/formatters.py`, `uv run mypy --no-namespace-packages
  scripts/mcp_servers/web_search/formatters.py`, `rg -n "ToolArgs"
  scripts/mcp_servers/web_search/formatters.py` showing one `mcp_servers.models` import plus the
  four annotations, and the AC grep `rg -n "from mcp_servers.dispatch import"
  scripts/mcp_servers/web_search/formatters.py` listing a `ToolArgs`-free line.
- Batch gates at end of the release unit (run once for the unit, not per file): `uv run pytest
  tests/mcp_servers -k "dedup or dispatch" -q` (532 collected at HEAD `2d5155bf7`), then `uv run
  pytest tests/mcp_servers -q` (4774 collected; the web_search call-tool validation tests live
  there), then `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The module imports `ToolArgs` from `mcp_servers.models` only, and `DispatchResult`/
  `dispatch_tool` from `mcp_servers.dispatch` (AC-3).
- Annotation count unchanged; ruff (incl. isort) and mypy clean with no new suppression (AC-4).
- The web_search package tests pass inside `uv run pytest tests/mcp_servers -q`.

## Out of Scope

- `scripts/mcp_servers/models.py` (seq 01), `scripts/mcp_servers/server.py` (seq 03),
  `scripts/mcp_servers/dispatch.py` (seq 04), `scripts/mcp_servers/dedup_gate.py` (seq 02), and
  the remaining consumer rows (seq 06-22).
- The formatter functions and `_WEB_DISPATCH` table content.
- All docs files: mcpsrvrev004 Documentation Impact is none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-143335 | 20261217-143335 | Implemented per Procedure at 2026-12-17; ruff and ruff format clean on the file |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (REQ-007); the existing package tests are the import regression proof |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-143335 | 20261217-143335 | Scoped ruff/mypy/rg checks and end-of-unit gates passed 2026-12-17: tests/mcp_servers 4770 passed + 4 skipped; run_validation_gates.py --full all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: Documentation Impact is none |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/web_search/formatters.py`
