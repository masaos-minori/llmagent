## Goal
Import the moved names from `tools._docs_markdown` instead of the library or the helpers (`REQ-003`: the importer reads the names from the shared module, with no alias or re-export).

## Scope
**Release unit**: docfile-switch

- In scope: the one file named above, as part of the release unit `docfile-switch` (Phases 2 and 3 of the Plan): the definers, the tool importers, and the test importers change together, and the unit is validated as a whole after its last member.
- Depends on seq 01 (the shared names must exist first).
- Out of scope: every other line of the file.

## Assumptions
- Today the file has one long import from `tools._docs_consistency_lib` naming `DocFile`, `discover_md_files`, and the checks (12 and 7 uses); the file is baselined at 40577 B.
- Overlap with another session's work is checked by the working-tree baseline at the start of the cycle (`code-implementation` Step 3d).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Only import lines change; no call site changes except where Procedure says so.

## Alternatives considered
N/A: a mechanical import change specified by the Plan.

## Implementation
### Target file
`tools/check_docs_consistency.py`

### Procedure
1. Replace the import: the same import without `DocFile` and `discover_md_files`; add `from tools._docs_markdown import DocFile, discover_md_files`.
2. Run `ruff check --fix` to drop names no longer used and to sort the imports.

### Method
- The file's behavior, output, and exit code are unchanged; the number of lines changes only in the import block.

### Details
- After the edit check the file size against its baseline record (`wc -c`) when it has one; the Plan's baseline row (row 27) records any growth (Plan UNK-02).

## Compatibility considerations
The tool's behavior is unchanged; only the module the names come from changes.

## Security considerations
N/A: an import change.

## Rollback considerations
Revert the commit together with every other member of the unit `docfile-switch`.

## Validation plan
- `uv run ruff format tools/check_docs_consistency.py`, `uv run ruff check tools/check_docs_consistency.py --fix`, `uv run mypy tools/check_docs_consistency.py`, `uv run bandit tools/check_docs_consistency.py`.
- Characterization (Plan `REQ-005`): run `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/check_docs_consistency.py --domain mcp`; `uv run python tools/check_docs_consistency.py --domain rag`; `uv run python tools/check_docs_consistency.py --domain deployment`; `uv run python tools/check_docs_consistency.py --domain overview`; `uv run python tools/check_docs_consistency.py --domain eventbus`; `uv run python tools/check_docs_consistency.py --domain shared`; `uv run python tools/check_docs_consistency.py --domain db` and compare each exit code and output hash with the values recorded before the unit's first edit; they must be equal.
- The tests that exercise this file: `tests/tools/test_check_agent_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`, and `tests/tools/test_check_docs_consistency_port.py` (after the unit's test members).
- After the last member of the unit: `uv run pytest tests/tools -q`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run python tools/check_compat_shims.py`.

## Completion criteria
- The file imports `DocFile` (and `discover_md_files` where it uses it) from `tools._docs_markdown`, no longer reads them through the library or the helpers, and has no alias.
- The tool's exit code and output hash on the live tree equal the recorded values; ruff, mypy, and bandit are clean.

## Out of Scope
- Any change outside the import block and the renamed call.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-145750 | import switched to tools._docs_markdown |
| 2 | Run the tool's characterization and tests per Validation plan | Completed | — | 20261201-165216 | Characterization: exit code and output hash must equal the values recorded before the first edit of the unit tests and 18-tool characterization equal to HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261201-165217 | ruff, mypy, bandit, gates pass |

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
- **Requirement ID**: `REQ-003` (importer switched)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tools/check_docs_consistency.py`
