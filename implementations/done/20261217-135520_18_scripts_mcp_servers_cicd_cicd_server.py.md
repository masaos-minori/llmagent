## Goal

Re-point cicd_server.py's `ToolArgs` import from its `mcp_servers.dispatch` import block to the alias's
single home `mcp_servers.models` (mcpsrvrev004 REQ-005: consumer re-pointing to one owner).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

Commit together with all 21 other rows of this Plan (Plan `## Release units`): dropping the name
from this block while the alias home or the block-side removals land in a different commit leaves a
half-migrated import graph.

- In scope (this document): the `from mcp_servers.dispatch import (` block (`:75-81`, name at
  `:77`) and the module's `from mcp_servers.models import CallToolRequest, CallToolResponse,
  McpTool` line (`:84`) in `scripts/mcp_servers/cicd/cicd_server.py`.
- Out of this document: every other mcpsrvrev004 row; the alias declaration
  (`scripts/mcp_servers/models.py`, seq 01); the declaration/re-export removals (seq 02, seq 03,
  seq 04); this module's handlers and `ToolArgs` annotation uses, which stay byte-identical.

## Assumptions

- Anchors verified at HEAD `2d5155bf7`: the block spans `:75-81` and names `ToolArgs` at `:77`
  beside the four names DispatchResult, _to_call_tool_response, audit_client, dispatch_tool; the models line is `:84`. The file's `ToolArgs` occurrence count is 3
  (the import plus annotation/handler uses; re-verified by rg at procedure-generation
  revalidation).
- Correction context (Plan Background, revalidated 2026-12-17): this module takes the name through its `from mcp_servers.dispatch import (` block, not its `from mcp_servers.server import (` block (`:85-93`), which names no ToolArgs and must stay untouched; that server block starts four lines below the models line this row edits, and confusing the two blocks is this file's main miss-risk (Plan Risks).
- The file carries from __future__ import annotations (`:24`); a missed re-point surfaces in ruff checks rather than at import (Plan Risks mitigation)
- Earlier siblings of this Plan create the new state this import depends on: `scripts/mcp_servers/models.py` (seq 01) declares the alias (new); `scripts/mcp_servers/server.py` (seq 03) deletes the
  declaration 18 consumers import from, and `scripts/mcp_servers/dispatch.py` (seq 04) removes the
  re-export name. All 22 rows land in one commit (Plan `## Release units`), so no half-migrated
  state of this file is ever committed or runs.
- The new edge is cycle-free: `scripts/mcp_servers/models.py` imports stdlib, pydantic, `shared.*`
  and `scripts/mcp_servers/tool_validators.py` only, never `mcp_servers.server` or
  `mcp_servers.dispatch` (Plan Design decision 1). `.importlinter` carries no intra-`mcp_servers`
  contract (Plan Background), so lint-imports guards only the cross-package directions.

## Design decisions

- Append `ToolArgs` at the end of the models import line: `CallToolRequest, CallToolResponse,
  McpTool, ToolArgs` is the isort natural order (McpTool sorts before ToolArgs), and deleting the
  one `ToolArgs,` line leaves the block's remaining names sorted; placement is confirmed by
  `uv run ruff check` on the file — the name moves, never suppresses (Plan Risks mitigation,
  rules/coding.md no-suppression policy).
- Delete only the `ToolArgs,` line: the block's remaining names keep resolving from
  `mcp_servers.dispatch`; this row changes the alias source only (REQ-005).

## Alternatives considered

- N/A: one-name import re-point. The home-choice alternatives (`server.py` vs a contract module,
  and `models.py` vs `shared/`) are decided once for the Plan, in its Design section and in
  document seq 01.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`
### Procedure
1. Delete the `ToolArgs,` line (`:77`) inside the `from mcp_servers.dispatch import (` block
   (`:75-81`).
2. Change the models import line (`:84`) to `from mcp_servers.models import CallToolRequest,
   CallToolResponse, McpTool, ToolArgs`.
3. Run `uv run ruff check scripts/mcp_servers/cicd/cicd_server.py` and `uv run ruff format --check scripts/mcp_servers/cicd/cicd_server.py`; if isort reports the
   placement wrong, move the line, do not suppress.
### Method
Token-anchored edits: the `ToolArgs,` line and the models line matched by exact text (the block
bodies are near-identical across the eight consumer files); line numbers are Details for HEAD
`2d5155bf7`.
### Details

- Every other import line, every annotation, and every body line of this module stays
  byte-identical; the file's `ToolArgs` occurrence count is unchanged (3: the import moves,
  it does not multiply).

## Compatibility considerations

- Import-line edits only: no runtime behavior, config key, or deploy.sh step change (the file is
  rsynced with the rest of `scripts/`).
- No manifest, generated doc, or baseline row names this module's import line; the docstrings
  baseline row for this file records module-docstring status only.

## Security considerations

- N/A: type-annotation import re-point; auth middleware attachment and handler validation paths
  are untouched.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree: `uv run ruff check scripts/mcp_servers/cicd/cicd_server.py`,
  `uv run mypy --no-namespace-packages scripts/mcp_servers/cicd/cicd_server.py`, a `ToolArgs`-free `from mcp_servers.dispatch
  import` block in the AC-3 grep `rg -n "ToolArgs" scripts/mcp_servers/cicd/cicd_server.py` output (one `mcp_servers.models` import
  plus the unchanged annotations).
- Batch gates at end of the release unit (run once for the unit, not per file): `uv run pytest
  tests/mcp_servers -k "dedup or dispatch" -q` (532 collected at HEAD `2d5155bf7`), then `uv run
  pytest tests/mcp_servers -q` (import-cleanliness proof for every touched module; 4774 collected
  at HEAD `2d5155bf7`), then `uv run python tools/run_validation_gates.py --full`.

## Completion criteria

- The module imports `ToolArgs` from `mcp_servers.models` and from no other module (AC-3), with
  its occurrence count unchanged (3).
- ruff (including isort rules) and mypy are clean on the file with no new suppression (AC-4).
- The file's package tests pass inside `uv run pytest tests/mcp_servers -q` (tests/mcp_servers/cicd package).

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
- **Source issue**: issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`
