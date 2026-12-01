## Goal
Delete the library's `DocFile` and `discover_md_files` and import the shared ones for the library's own checks (`REQ-002`: no local definition remains).

## Scope
**Release unit**: docfile-switch

- In scope: the one file named above, as part of the release unit `docfile-switch` (Phases 2 and 3 of the Plan): the definers, the tool importers, and the test importers change together, and the unit is validated as a whole after its last member.
- Depends on seq 01 (the shared names must exist first).
- Out of scope: the library's checks, `Issue`, `report_and_exit`, and every other function.

## Assumptions
- The library's checks take `list[DocFile]` and one of them calls `discover_md_files(docs_dir, prefix="")` for the full directory listing; both names are still needed inside the file.
- Nine tool modules and five test modules import the two names from this library today; they switch in rows 6 to 24 of the same unit, and no re-export is left here (`rules/coding.md`; `tools/check_compat_shims.py`).
- The line-count property has no reader.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- The library imports `DocFile` and `discover_md_files` from the shared module for its own use, as any module does; it does not list them for others.

## Alternatives considered
- Keep the names in the library and re-export them: rejected, an alias or re-export is what `rules/coding.md` forbids once every caller can be updated in the same change.

## Implementation
### Target file
`tools/_docs_consistency_lib.py`

### Procedure
1. Add `from tools._docs_markdown import DocFile, discover_md_files` to the imports.
2. Delete the `DocFile` dataclass (with its line-count property) and the `discover_md_files` function.
3. Remove imports left unused (`ruff check --fix` shows them).

### Method
- Keep every check function, `Issue`, `report_and_exit`, and the patterns unchanged.

### Details
- A search of `tools/` and `tests/` for `class DocFile` and `def discover_md_files` finds only the shared module afterwards.

## Compatibility considerations
The two names leave this module's public surface on purpose; every importer switches in the same unit. Until the unit is complete the importers fail to import, which is the allowed red state of the unit.

## Security considerations
N/A: no new input, network, or subprocess use.

## Rollback considerations
Revert the commit together with every other member of the unit `docfile-switch`.

## Validation plan
- `uv run ruff format tools/_docs_consistency_lib.py`, `uv run ruff check tools/_docs_consistency_lib.py --fix`, `uv run mypy tools/_docs_consistency_lib.py`, `uv run bandit tools/_docs_consistency_lib.py`.
- `uv run pytest tests/tools/test_check_agent_docs_consistency.py tests/tools/test_check_docs_consistency_checks.py tests/tools/test_check_docs_consistency_port.py -q` after the unit's test members.
- After the last member of the unit: `uv run pytest tests/tools -q`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run python tools/check_compat_shims.py`.

## Completion criteria
- The library defines neither name and imports them from the shared module; no other function changed.
- ruff, mypy, and bandit are clean; the unit's checks pass after its last member.

## Out of Scope
- Switching any importer (other rows) and changing a check's behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-145715 | definition removed; import from tools._docs_markdown |
| 2 | Run the tool's characterization and tests per Validation plan | Completed | — | 20261201-165212 | Characterization: exit code and output hash must equal the values recorded before the first edit of the unit tests and 18-tool characterization equal to HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261201-165212 | ruff, mypy, bandit, gates pass |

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
- **Requirement ID**: `REQ-002` (one copy removed)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tools/_docs_consistency_lib.py`
