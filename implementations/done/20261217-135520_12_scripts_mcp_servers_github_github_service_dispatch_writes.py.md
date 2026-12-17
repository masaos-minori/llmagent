## Goal

Re-point github_service_dispatch_writes.py's one `ToolArgs` import to the alias's single home, so the module resolves the
type from `mcp_servers.models` instead of `mcp_servers.server` (mcpsrvrev004 REQ-005: consumer
re-pointing to one owner).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

- In scope (this document): the single `from mcp_servers.server import ToolArgs` line in
  `scripts/mcp_servers/github/github_service_dispatch_writes.py`.
- Out of this document: every other mcpsrvrev004 row; the alias declaration itself
  (`scripts/mcp_servers/models.py`, document seq 01); the declaration's deletion from
  `scripts/mcp_servers/server.py` (document seq 03); this module's `ToolArgs` annotation uses,
  which stay byte-identical.

## Assumptions

- Anchors are the Plan row's Repository Evidence cell, re-derived from the current file state:
  the one import line carrying `ToolArgs`, plus every remaining `ToolArgs` occurrence in the
  file (annotation uses such as `args: ToolArgs` and, where present, handler-table value types).
- Two earlier siblings of this Plan create the new state this import depends on: `scripts/mcp_servers/models.py`
  (seq 01) declares `ToolArgs` (new); `scripts/mcp_servers/server.py` (seq 03) deletes the copy.
  All 22 rows land in one commit (Plan `## Release units`), so no half-migrated state of this
  file is ever committed or runs.
- The new edge is cycle-free: `scripts/mcp_servers/models.py` imports stdlib, pydantic,
  `shared.*` and `scripts/mcp_servers/tool_validators.py` only, never `mcp_servers.server` or
  `mcp_servers.dispatch`, so a service module importing `mcp_servers.models` closes no cycle
  (Plan Design decision 1). `.importlinter` carries no intra-`mcp_servers` contract (Plan
  Background), so lint-imports guards only the cross-package directions.

## Design decisions

- Change the module token only: the alias value `dict[str, Any]` and every annotation use stay
  identical, so the module's behavior is unchanged by construction (REQ-005).
- Write the new line at the position isort requires (within the `from mcp_servers.` group
  `mcp_servers.models` sorts before `mcp_servers.server`), confirmed by `uv run ruff check` on
  the file; the line is moved, never suppressed (Plan Risks mitigation, `rules/coding.md`
  no-suppression policy).

## Alternatives considered

- N/A: one-token import re-point. The home-choice alternatives (`server.py` vs a contract module,
  and `models.py` vs `shared/`) are decided once for the Plan, in its Design section and in
  document seq 01.

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_dispatch_writes.py`
### Procedure
1. Delete the module's `from mcp_servers.server import ToolArgs` line.
2. Add `from mcp_servers.models import ToolArgs` (new) at the isort-correct position in the same
   `from mcp_servers.` import group (after any `mcp_servers.dispatch` line, before any
   `mcp_servers.server` line).
3. Run `uv run ruff check scripts/mcp_servers/github/github_service_dispatch_writes.py` and `uv run ruff format --check scripts/mcp_servers/github/github_service_dispatch_writes.py`; if isort reports the
   placement wrong, move the line, do not suppress.
### Method
Token-anchored edit: the file has exactly one line importing `ToolArgs`; anchor the edit on its
exact text rather than a line number.
### Details

- Every other import line, every annotation, and every body line of this module stays
  byte-identical; the file's `ToolArgs` occurrence count (`rg -c ToolArgs scripts/mcp_servers/github/github_service_dispatch_writes.py`) is unchanged by
  the re-point.
- If this module also imports other names from `mcp_servers.server`, they are untouched: only the
  `ToolArgs` line is rewritten (this module's Plan row cites a single-line import, so no name
  besides `ToolArgs` is involved).

## Compatibility considerations

- Import-line edit only: no runtime behavior, config key, or deploy.sh step change (the file is
  rsynced with the rest of `scripts/`).
- No manifest, generated doc, or baseline row names this module's import line; the docstrings
  baseline row for this file records module-docstring status only.

## Security considerations

- N/A: type-annotation import re-point, no change to validation or authorization paths.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree:
  `uv run ruff check scripts/mcp_servers/github/github_service_dispatch_writes.py`, `uv run mypy --no-namespace-packages scripts/mcp_servers/github/github_service_dispatch_writes.py`,
  `rg -n "from mcp_servers.server import ToolArgs" scripts/mcp_servers/github/github_service_dispatch_writes.py` empty, and
  `rg -n "ToolArgs" scripts/mcp_servers/github/github_service_dispatch_writes.py` showing one `mcp_servers.models` import plus the unchanged annotations.
- Batch gates at end of the release unit (run once for the unit, not per file):
  `uv run pytest tests/mcp_servers -k "dedup or dispatch" -q` (532 collected), then
  `uv run pytest tests/mcp_servers -q` (import-cleanliness proof for every touched module;
  4774 collected at HEAD `2d5155bf7`), then `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The module imports `ToolArgs` from `mcp_servers.models` and from no other module (AC-3), with
  its annotation count unchanged.
- ruff (including isort rules) and mypy are clean on the file with no new suppression (AC-4).
- The file's package tests pass inside `uv run pytest tests/mcp_servers -q`.

## Out of Scope

- `scripts/mcp_servers/models.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_servers/dispatch.py`,
  `scripts/mcp_servers/dedup_gate.py` (Plan rows 1-4, documents seq 01-04).
- The other service and server consumer modules (Plan rows 5-22), and any annotation, handler, or
  body change in this module.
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
- **Source issue**: `issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/github/github_service_dispatch_writes.py`
