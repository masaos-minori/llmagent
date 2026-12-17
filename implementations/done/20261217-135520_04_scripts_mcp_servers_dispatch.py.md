
## Goal

Stop `dispatch.py` from re-exporting `ToolArgs` through the `dedup_gate` import block, give the
dispatcher its own import of the models alias, and reword the machinery comment so it no longer
lists `ToolArgs` as re-exported gate machinery (mcpsrvrev004 REQ-004: the misleading re-export
surface is removed).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

Commit together with all 21 other rows of this Plan (Plan `## Release units`): removing the
re-export here while `formatters.py` or `cicd_server.py` still imports the name through this
module would break their imports mid-unit.

- In scope (this document): the `dedup_gate` re-export block (`:55-65`, name at `:58`), the models
  import (`:67`), and the machinery comment (`:96-101`) in `scripts/mcp_servers/dispatch.py`.
- Out of this document: the new home (`scripts/mcp_servers/models.py`, seq 01); the declaration
  deletions (seq 02, seq 03); the two re-export consumers' re-points (seq 05, seq 18); the other
  consumer rows (seq 06-22); this module's dedup dispatch logic.

## Assumptions

- Anchors verified at HEAD `2d5155bf7`: the `from mcp_servers.dedup_gate import (` block is
  `:55-65` and names `ToolArgs` at `:58`; the models import `from mcp_servers.models import
  CallToolResponse` is `:67`; the machinery comment `# The durable-dedup decision machinery
  (DispatchResult, ToolArgs, the overlay ...` is `:96-101`; the module's own `ToolArgs`
  annotations are `:108`, `:323-324`, `:517-519` (five uses) and stay byte-identical.
- After this row, `dispatch.py` keeps its module docstring and comment claim for the remaining
  re-exports (`DispatchResult`, the overlay cache, the owner nonce, ...) — only the `ToolArgs, `
  entry leaves the `:96` list; the `_duplicate_cache` identity claim (`:100-101`) is unchanged.
- The two consumers of the re-exported name (`web_search/formatters.py:16`,
  `cicd/cicd_server.py:77`) are re-pointed by seq 05 and seq 18 in the same commit; the AC grep
  `rg -n "from mcp_servers.dispatch import" scripts | rg ToolArgs` is expected empty at end of
  unit.

## Design decisions

- The dispatcher imports the alias from `mcp_servers.models` for its own annotations: it already
  imports the module (`:67`), so the addition is same-line (REQ-004; Plan Design decision 1 — the
  models home is leafward for `dispatch` too).
- Comment reword, not comment delete: the sentence remains true for every other re-exported name;
  only the false `ToolArgs` entry is dropped (Plan row: "reword `:96` comment").

## Alternatives considered

- Keeping the re-export as a deprecated compatibility surface: rejected — the Issue's Required
  Changes bullet 2 and the Plan census show exactly two consumers of the re-exported name, both
  in this Plan's scope; a kept re-export would preserve the misleading surface the Issue exists to
  remove.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
1. Delete the `ToolArgs,` line (`:58`) from the `from mcp_servers.dedup_gate import (` block
   (`:55-65`); the remaining nine names stay in place and sorted.
2. Change the models import (`:67`) to `from mcp_servers.models import CallToolResponse, ToolArgs`.
3. In the machinery comment, drop the `ToolArgs, ` entry from the `:96` list (the sentence
   continues to describe the remaining re-exported machinery).
4. Run `uv run ruff check scripts/mcp_servers/dispatch.py` and `uv run ruff format --check` on the
   file.
### Method
Token-anchored edits on the three cited lines; the file is 28750 B at HEAD (under the 32768 B
gate) and this row only shrinks it.
### Details

- The five `ToolArgs` annotation uses (`:108`, `:323-324`, `:517-519`) stay byte-identical and now
  resolve through `mcp_servers.models` (`:67`).
- No behavior, size, or contract change: the module keeps importing `mcp_servers.dedup_gate` for
  the remaining names and `shared.*` (lint-imports contracts unaffected; Plan Background).

## Compatibility considerations

- Zero runtime behavior change: re-export removal only affects modules that imported the name from
  here, and both are re-pointed in the same commit. deploy.sh: rsync of a modified existing file.
- No manifest, generated doc, or baseline row names this re-export.

## Security considerations

- N/A: import-surface cleanup only; the dedup decision logic is untouched.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree: `uv run ruff check
  scripts/mcp_servers/dispatch.py`, `uv run mypy --no-namespace-packages
  scripts/mcp_servers/dispatch.py`, `rg -n "ToolArgs" scripts/mcp_servers/dispatch.py` showing the
  models import plus exactly the five annotations, and `rg -n "from mcp_servers.dispatch import"
  scripts | rg ToolArgs` empty (AC grep).
- Batch gates at end of the release unit (run once for the unit, not per file): `uv run pytest
  tests/mcp_servers -k "dedup or dispatch" -q` (532 collected at HEAD `2d5155bf7`), then `uv run
  pytest tests/mcp_servers -q` (4774 collected), then `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- `dispatch.py` imports `ToolArgs` from `mcp_servers.models` and no module imports `ToolArgs` from
  `mcp_servers.dispatch` (AC-3, REQ-004).
- `git diff` shows exactly the three edits (one line deleted, one import line changed, one comment
  line changed); the five annotations are byte-identical (AC-2).
- The dispatch-region tests (532 collected) pass unchanged (AC-5).

## Out of Scope

- `scripts/mcp_servers/models.py` (seq 01), `scripts/mcp_servers/dedup_gate.py` (seq 02),
  `scripts/mcp_servers/server.py` (seq 03), and the 18 consumer rows (seq 05, 06-22).
- The remaining dedup re-exports and all dispatcher decision logic.
- All docs files: mcpsrvrev004 Documentation Impact is none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-143335 | 20261217-143335 | Implemented per Procedure at 2026-12-17; ruff and ruff format clean on the file |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (REQ-007); the existing region tests are the import regression proof |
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
- **Requirement ID**: REQ-004, REQ-006
- **Source issue**: issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/dispatch.py`
