
## Goal

Delete `server.py`'s local `ToolArgs` copy and make the module consume the alias from
`scripts/mcp_servers/models.py`, so `mcp_servers` has one declaration (mcpsrvrev004 REQ-003: the
second declaration is removed).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

Commit together with all 21 other rows of this Plan (Plan `## Release units`): a server-only
commit would delete the alias 18 consumers still import from `mcp_servers.server`.

- In scope (this document): the comment + declaration block (`:44-46`) and the models import line
  (`:33`) in `scripts/mcp_servers/server.py`.
- Out of this document: the new home (`scripts/mcp_servers/models.py`, seq 01); the `dedup_gate.py`
  deletion (seq 02); the `dispatch.py` re-export removal (seq 04); every consumer re-point (seq
  05, 06-22).

## Assumptions

- Anchors verified at HEAD `2d5155bf7`: comment `:44-45` + `ToolArgs = dict[str, Any]` `:46`
  (blank separators `:43` and `:47`; `logger` line `:41`; the `# Schema version advertised ...`
  comment starts `:48`); the models import `from mcp_servers.models import McpTool` is `:33`; the
  abstract `dispatch()` parameter annotation `args: ToolArgs` is `:286`.
- The typing import `from typing import Any, Protocol` (`:21`) stays untouched: `Any` remains used
  at `:163`, `:447`, `:486`, `:501`, `:503` (verified at HEAD), so this row orphans no import
  name (unlike seq 02).
- The module already imports `mcp_servers.models` (`:33`) and `mcp_servers.dispatch` (`:28`): the
  new import direction for consumers (service -> models) is cycle-free because `models.py` imports
  neither `server` nor `dispatch` (Plan Design decision 1).

## Design decisions

- Consume, do not re-export: `server.py` becomes a consumer of the models alias like every other
  importer; it exposes no `ToolArgs`-related API of its own beyond what its classes use (REQ-003).
- The comment is not rewritten here: it moves verbatim to the new home (document seq 01 Details);
  this row only deletes.

## Alternatives considered

- Keeping a `server.py` re-export line for compatibility: rejected — the Issue forbids a second
  name surface (Issue Required Changes bullet 1: exactly one declaration), and all consumers are
  re-pointed in the same commit (Plan Release units).

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Procedure
1. Change the models import at `:33` to `from mcp_servers.models import McpTool, ToolArgs`.
2. Delete the comment lines `:44-45` and the declaration `:46` together with one adjacent blank
   separator line, leaving a single blank line between the `logger` block (`:41`) and the `#
   Schema version advertised ...` comment.
3. Run `uv run ruff check scripts/mcp_servers/server.py` and `uv run ruff format --check` on the
   file.
### Method
Token-anchored edits: the models import line, the two comment lines, and the assignment matched by
exact text; line numbers are Details for HEAD `2d5155bf7`.
### Details

- The deleted three lines are byte-identical to what seq 01 inserts into `models.py`; the
  MCP_TOOL_SCHEMA_VERSION block below (`:48` onward) and the abstract `dispatch()` signature
  (`:286` region) stay byte-identical.
- `ToolArgs` uses remaining in the file after the edit: the import line (`:33`) and the `:286`
  annotation only.

## Compatibility considerations

- Zero runtime behavior change: the abstract signature keeps the same annotation text; the alias
  value is the same object definition moved to `models.py`. deploy.sh: rsync of a modified
  existing file.
- `docs/22_mcp/mcp_01_system_overview.md` and the schema-policy docs describe this module's
  behavior, not its import lines; mcpsrvrev004 Documentation Impact is none (Plan
  Documentation Impact), and the Plan's 22-row target table names no docs file.

## Security considerations

- N/A: type-alias import re-point and dead declaration deletion only; the request-boundary check
  (`REQ-004` comment block, `:35-38`) is untouched.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree: `uv run ruff check
  scripts/mcp_servers/server.py`, `uv run mypy --no-namespace-packages
  scripts/mcp_servers/server.py`, and `rg -n "ToolArgs" scripts/mcp_servers/server.py` showing
  exactly the models import line plus the `:286` annotation.
- Batch gates at end of the release unit (run once for the unit, not per file): `uv run pytest
  tests/mcp_servers -k "dedup or dispatch" -q` (532 collected at HEAD `2d5155bf7`), `uv run pytest
  tests/agent/services/test_mcp_tool_discovery.py -q` (109 tests — `server.py` is the discovery
  surface), then `uv run pytest tests/mcp_servers -q` (4774 collected), then `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- The file contains no `ToolArgs` declaration; its only declaration-free uses are the models
  import and the unchanged `:286` annotation (AC-1, AC-3).
- `git diff` shows exactly the import-line change and the three-line (+ blank) deletion (AC-2).
- ruff and mypy are clean with no new suppression (AC-4); discovery tests pass unchanged.

## Out of Scope

- `scripts/mcp_servers/models.py` (seq 01), `scripts/mcp_servers/dedup_gate.py` (seq 02),
  `scripts/mcp_servers/dispatch.py` (seq 04), and the 18 consumer re-points (seq 05, 06-22).
- The schema-version constant block and the `/v1/*` request handling of this module.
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
- **Requirement ID**: REQ-003, REQ-006
- **Source issue**: issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/server.py`
