# Implementation Procedure: `scripts/mcp_servers/file/write_service.py`

## Goal

Repoint `scripts/mcp_servers/file/write_service.py`'s formatter import from the deleted `mcp_servers.file.write_formatter` to `mcp_servers.file.formatters` in place, keeping the isort order valid without moving the line (Plan REQ-003, REQ-007).

## Scope
**Release unit**: new module + two deletions + two import re-points + two test retargets + two baseline rows

- One import-line rename in place; the four call sites are unchanged (Plan Scope).

## Assumptions

- Execution order: after procedure 03 (the old module is already deleted, so the file does not import between 03 and this member). This member restores whole-directory importability and unlocks the suite-wide witness.
- Anchors re-verified at HEAD `fb1815a31` (post-`mcpsrvrev004`): `from mcp_servers.file.write_formatter import WriteFileFormatter` at `:34`; `from mcp_servers.file.common import (` at `:29`; `from mcp_servers.file.write_models import (` at `:35`; `from mcp_servers.models import ToolArgs` at `:47` (004 landed); call sites `:433`, `:447`, `:460`, `:474` unchanged.
- isort order after the in-place rename: `file.common` (`:29`) < `file.formatters` (`:34`) < `file.write_models` (`:35`) < `mcp_servers.models` (`:47`) — valid, no move needed (Plan Design 4).

## Design decisions

- In-place rename (no relocation): the sort position of `write_formatter` and `formatters` is identical relative to its neighbors, unlike the delete-side case in procedure 04.

## Alternatives considered

- N/A: any move would be cosmetic churn; the Plan's import-order analysis verified the in-place swap passes ruff `I`.

## Implementation
### Target file
`scripts/mcp_servers/file/write_service.py`

### Procedure

1. Replace the line `from mcp_servers.file.write_formatter import WriteFileFormatter` (`:34`) with `from mcp_servers.file.formatters import WriteFileFormatter`, same position.

### Method

- Token anchor: `from mcp_servers.file.write_formatter import WriteFileFormatter`; single-line swap.
- Do not touch: `from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome` (`:20`), the `ToolArgs` import line (`:47`, owned by `mcpsrvrev004`), and the four `WriteFileFormatter.format_*` call sites with their `formatted: str =` annotations (`:433,:447,:460,:474`).

### Details

- Net line count unchanged; the module's 18653 B stays under the 32768 B size gate.

## Compatibility considerations

- After this member every `scripts/` importer resolves; the full `tests/mcp_servers/file` run becomes possible (492 at this point — the new test lands in procedure 08).

## Security considerations

- N/A: import move only.

## Rollback considerations

- N/A: revert the single 016 commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file -q` -> 492 passed/4 skipped (whole file directory green again; AC-5 precursor count).
- `uv run ruff check scripts/mcp_servers/file/write_service.py` and `uv run mypy scripts/mcp_servers/file/write_service.py` -> clean.
- End-of-unit: AC-1 sweeps and the full-suite/gates run after procedure 09.

## Completion criteria

- The module imports `WriteFileFormatter` from `mcp_servers.file.formatters` at the same line position, contains no `write_formatter` token, and its four call sites are byte-identical.

## Out of Scope

- The new module (01), the deletions (02-03), the delete-side re-point (04), the new test (08), baseline rows (09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the import line in place per Procedure/Method/Details | Completed | 20261218-090211 | 20261218-094048 | REQ-003, REQ-007; after procedure 03 Files: import line re-point (delete: relocated after models block; write: in place) |
| 2 | Run `tests/mcp_servers/file` (492) as the whole-directory witness | Completed | 20261218-094048 | 20261218-094048 | New test lands in procedure 08 (493 end-of-unit) ruff/mypy/lint-imports clean; tests/mcp_servers/file 488 passed/4 skipped (importability restored) |
| 3 | Static gates covered by the end-of-unit run after procedure 09 | Completed | 20261218-100421 | 20261218-100421 | Batch mode: single full-suite/gates run at end of the release unit Batch mode (release unit): full-suite/gates at end of unit; end-of-unit: full suite 19919 passed/1 skipped; coverage diff-cover 100% (fail-under=90); file dir 493 collected; tests/mcp_servers 4802 collected |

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
- **Requirement ID**: REQ-003 (import repointed), REQ-007 (isort-valid statics)
- **Source issue**: `issues/20261214-174016_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-093511_mcpsrvrev016_merge-file-delete-formatter.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-090211
- **Related target files**: `scripts/mcp_servers/file/write_service.py`
