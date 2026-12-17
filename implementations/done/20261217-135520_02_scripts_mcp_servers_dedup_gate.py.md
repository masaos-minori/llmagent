
## Goal

Delete the duplicate `ToolArgs = dict[str, Any]` declaration from
`scripts/mcp_servers/dedup_gate.py` and drop the `Any` name it orphans from the typing import, so
the alias has a single home (mcpsrvrev004 REQ-002: the second declaration is removed).

## Scope
**Release unit**: alias collapse across the dispatcher core and importers

Commit together with all 21 other rows of this Plan (Plan `## Release units`): a dedup_gate-only
commit would delete a name that `dispatch.py` still re-exports at `:58` and consumers still
import.

- In scope (this document): the alias declaration (`:30`) and the typing-import name `Any`
  (`:23`) in `scripts/mcp_servers/dedup_gate.py`.
- Out of this document: the new home (`scripts/mcp_servers/models.py`, seq 01); the `dispatch.py`
  re-export removal (seq 04); the `server.py` declaration deletion (seq 03); every consumer
  re-point (seq 05, 06-22); this module's dedup machinery.

## Assumptions

- Anchors verified at HEAD `2d5155bf7`: the declaration `ToolArgs = dict[str, Any]` is `:30`
  (no attached comment; blank separators `:29` and `:31`, `logger` line `:28`); the typing import
  `from typing import Any, Literal, cast, get_args` is `:23`.
- Use census re-verified at HEAD: `rg -n "\bAny\b" scripts/mcp_servers/dedup_gate.py` = `:23` and
  `:30` only; `rg -n "ToolArgs" scripts/mcp_servers/dedup_gate.py` = the declaration only (zero
  internal uses — Plan row Evidence). After the deletion the name `Any` is unused in the file, and
  ruff F401 is the post-edit proof (Plan Design decision 3).
- The module docstring rule (`:7-11`: "imports only shared/ and the standard library and never
  imports mcp_servers.dispatch") stays true: this row deletes, adds no import.

## Design decisions

- Delete rather than re-point internally: the gate module has zero `ToolArgs` uses, so a
  self-import would be dead code; consumers take the alias from `mcp_servers.models` directly
  (REQ-005), not through this module or the `dispatch` re-export (REQ-004).
- Drop exactly one import name (`Any`), keeping `Literal`, `cast`, `get_args` — they stay used by
  the gate machinery (REQ-002).

## Alternatives considered

- N/A: zero-use declaration deletion. The home-choice alternatives are decided once for the Plan
  (its Design section, document seq 01).

## Implementation
### Target file
`scripts/mcp_servers/dedup_gate.py`
### Procedure
1. Delete the declaration line `ToolArgs = dict[str, Any]` (`:30`) together with one adjacent
   blank separator line, leaving a single blank line between the `logger` block (`:28`) and the
   text that follows.
2. Edit the typing import (`:23`) to `from typing import Literal, cast, get_args`.
3. Run `uv run ruff check scripts/mcp_servers/dedup_gate.py` (F401 must clear in both
   directions) and `uv run ruff format --check` on the file.
### Method
Token-anchored edits: the two cited lines matched by exact text; line numbers are Details for
HEAD `2d5155bf7`.
### Details

- Every other import, helper, cache, and docstring line in the module stays byte-identical; the
  module shrinks by two lines (well inside the size gate it was split for).
- `scripts/mcp_servers/dispatch.py`'s re-export block naming `ToolArgs` (`:58`) is removed in the
  same commit by seq 04, and the only re-export consumers (`web_search/formatters.py` seq 05,
  `cicd/cicd_server.py` seq 18) are re-pointed in the same commit — no half-migrated state of
  this module is ever committed or runs.

## Compatibility considerations

- Zero runtime behavior change: the deleted name was never used in this module. deploy.sh: rsync
  of a modified existing file.
- No manifest, generated doc, or baseline row names the deleted symbol; the docstrings baseline
  carries only the module-docstring row for this file, which is unchanged.

## Security considerations

- N/A: dead type-alias deletion only; the dedup lease/owner machinery is untouched.

## Rollback considerations

- N/A: revert the single 004 commit (the whole release unit rolls back together).

## Validation plan

- Scoped, after the release unit's edits are all in the working tree: `uv run ruff check
  scripts/mcp_servers/dedup_gate.py`, `uv run mypy --no-namespace-packages
  scripts/mcp_servers/dedup_gate.py`, `rg -n "ToolArgs" scripts/mcp_servers/dedup_gate.py` empty,
  and `rg -n "\bAny\b" scripts/mcp_servers/dedup_gate.py` empty.
- Batch gates at end of the release unit (run once for the unit, not per file): `uv run pytest
  tests/mcp_servers -k "dedup or dispatch" -q` (532 collected at HEAD `2d5155bf7`; the
  dispatch-concurrency and dedup regression suites live in this selection), then `uv run pytest
  tests/mcp_servers -q` (4774 collected), then `uv run python tools/run_validation_gates.py
  --full`.

## Completion criteria

- The file contains no `ToolArgs` and no `Any` (AC-1 grep empty, AC-2 diff is exactly the two
  deletions plus the import-line edit).
- ruff (no F401 in either direction) and mypy are clean with no new suppression (AC-4).
- The `-k "dedup or dispatch"` region tests pass unchanged (532 collected).

## Out of Scope

- `scripts/mcp_servers/models.py` (seq 01), `scripts/mcp_servers/server.py` (seq 03),
  `scripts/mcp_servers/dispatch.py` (seq 04), and the 18 consumer re-points (seq 05, 06-22).
- The gate module's lease, cache, and refusal machinery.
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
- **Requirement ID**: REQ-002, REQ-006
- **Source issue**: issues/20261214-174004_mcpsrvrev004_single-toolargs-alias.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073955_mcpsrvrev004_single-toolargs-alias.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-135520
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`
