
## Goal

Declare the new alias `ToolArgs` (new), value `dict[str, Any]`, in `scripts/mcp_servers/models.py`
as the single home of the MCP tool-args type alias for the whole `mcp_servers` package, carrying
the explanatory comment moved from `server.py` (mcpsrvrev004 REQ-001: the alias gets one owner).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

Commit together with all 21 other rows of this Plan (Plan `## Release units`): a models-only
commit would leave the two live duplicate declarations and 19 importers pointing at them.

- In scope (this document): the new comment + alias declaration inserted between the import group
  and the first model class of `scripts/mcp_servers/models.py`.
- Out of this document: the two declaration deletions (`scripts/mcp_servers/server.py` seq 03,
  `scripts/mcp_servers/dedup_gate.py` seq 02); the re-export removal (`dispatch.py` seq 04); every
  consumer re-point (seq 05, 06-22); the existing models in this file.

## Assumptions

- Anchors verified at HEAD `2d5155bf7`: the typing import `from typing import Any, Literal,
  Required, TypedDict` is `:9`, and `Any` stays used after this change (`args: dict[str, Any]`
  field `:36`, `inputSchema: Required[dict[str, Any]]` `:262`), so no import change is needed
  (Plan row Evidence `:9`). The `mcp_servers` import group ends at
  `from mcp_servers.tool_validators import validate_tool_args` (`:29`); the first class
  `CallToolRequest` starts at `:32`.
- `models.py` imports only stdlib, pydantic, `shared.*`, and `mcp_servers.tool_validators` (the
  `:29` leafward edge), never `mcp_servers.server` or `mcp_servers.dispatch`, so making it the
  alias home keeps the package cycle-free (Plan Design decision 1).
- No `__all__` in the file (verified at HEAD): the module-level name is importable by every
  consumer without export bookkeeping.

## Design decisions

- Home is `models.py`, not `server.py`: `server.py` `:28` imports `mcp_servers.dispatch`, so a
  `server`-side home forces a cycle for every consumer of the alias (Plan Background cycle proof;
  the Issue's Implementation Intent bullet 1, adjusted by that finding).
- The comment travels with the alias: the two comment lines move verbatim from `server.py:44-45`
  to the new home; seq 03 documents the removal side.

## Alternatives considered

- A new `shared/` module as the home: rejected — the alias names the MCP tool-args boundary, and
  `shared` carries no `mcp_servers` vocabulary (`.importlinter` layer direction; Plan Design).
- Keeping `dedup_gate.py`'s copy as the home: rejected — `dedup_gate`'s docstring rule (`:7-11`)
  keeps it import-only-shared/stdlib, and its copy reaches consumers only through the misleading
  `dispatch` re-export this Plan removes (seq 02, seq 04).

## Implementation
### Target file
`scripts/mcp_servers/models.py`
### Procedure
1. Insert this block between the import group (`from mcp_servers.tool_validators import
   validate_tool_args`, `:29`) and `class CallToolRequest` (`:32`), separated from both by blank
   lines:

   ```
   # Type alias for MCP tool argument dictionaries.
   # Pydantic models in each server validate the actual structure at runtime.
   ToolArgs = dict[str, Any]
   ```

2. Run `uv run ruff check scripts/mcp_servers/models.py` and `uv run ruff format --check` on the
   file (no import change is expected; `Any` is already imported and still used).
### Method
Token-anchored insertion after the `validate_tool_args` import line; line numbers are Details for
HEAD `2d5155bf7`.
### Details

- The inserted three lines are byte-identical to `server.py` `:44-46`, so this insertion and seq
  03's deletion cancel exactly (Plan Design decision 2: the comment moves, it is not rewritten).
- Every existing import, model, and docstring line in the file stays byte-identical; the file
  grows by the inserted block only, well inside the 32768 B module-size gate.

## Compatibility considerations

- Zero runtime behavior change: the alias is a module-level type-alias object created at import;
  no service reads config or deploy state differently. deploy.sh: rsync of a modified existing
  file.
- No manifest, generated doc, or baseline row names this new symbol
  (`tools/check_docstrings_baseline.txt` carries only the module-docstring row for this file, and
  the docstring is unchanged); `generate_reference_table.py --manifests` regeneration is expected
  empty-diff.

## Security considerations

- N/A: type-alias declaration only; the validation flow (`CallToolRequest.validate_args` ->
  `validate_tool_args`) is untouched.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree: `uv run ruff check
  scripts/mcp_servers/models.py`, `uv run mypy --no-namespace-packages
  scripts/mcp_servers/models.py`, and the AC-1 grep `rg -n "ToolArgs = " scripts -g
  '!__pycache__'` reporting exactly the one `models.py` line.
- Batch gates at end of the release unit (run once for the unit, not per file): `uv run pytest
  tests/mcp_servers -k "dedup or dispatch" -q` (532 collected at HEAD `2d5155bf7`), then `uv run
  pytest tests/mcp_servers -q` (4774 collected at HEAD `2d5155bf7`), then `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- The file declares `ToolArgs` (new) once, and after the whole unit it is the only ToolArgs
  declaration under `scripts/` (AC-1).
- `git diff` for this file shows only the inserted comment + assignment block; every existing
  model is byte-identical (AC-2/AC-4).
- `tests/mcp_servers/test_models.py` (12 tests) passes unchanged as the import-shape proof.

## Out of Scope

- The declaration deletions in `scripts/mcp_servers/server.py` (seq 03) and
  `scripts/mcp_servers/dedup_gate.py` (seq 02); the re-export removal in
  `scripts/mcp_servers/dispatch.py` (seq 04); the 18 consumer re-points (seq 05, 06-22).
- Every existing model, type alias, and docstring in this file.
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
- **Requirement ID**: REQ-001, REQ-006
- **Source issue**: issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/models.py`
