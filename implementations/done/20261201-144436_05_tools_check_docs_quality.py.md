## Goal
Delete the quality checker's `DocFile` and `discover_md_files` and import the shared ones (`REQ-002`: no local definition remains).

## Scope
**Release unit**: docfile-switch

- In scope: the one file named above, as part of the release unit `docfile-switch` (Phases 2 and 3 of the Plan): the definers, the tool importers, and the test importers change together, and the unit is validated as a whole after its last member.
- Depends on seq 01 (the shared names must exist first).
- Out of scope: every check, `Issue`, `_extract_sections` (it stays, see the Plan Design), and the registry.

## Assumptions
- The file defines the same frozen `DocFile` and a prefix-less `discover_md_files(docs_dir)` and uses them in 17 references; it is baselined at 34685 B in `tools/check_module_size_tools_baseline.txt`, so replacing the definitions by an import must not make it larger than its record (Plan UNK-02).
- Its tests read the name as `cdq.DocFile`; they switch in row 21.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Call sites keep their form: `discover_md_files(docs_dir)` with the default prefix.

## Alternatives considered
- Keep `_extract_sections` here: it is fence-aware like the shared scan but differs in the heading pattern and returns dictionaries with body text (Plan Design).

## Implementation
### Target file
`tools/check_docs_quality.py`

### Procedure
1. Add `from tools._docs_markdown import DocFile, discover_md_files` to the imports.
2. Delete the local `DocFile` and `discover_md_files`.
3. Remove imports left unused.

### Method
- Do not touch the check registry, the check functions, or `main`.

### Details
- Compare the file size with its baseline record afterwards (`wc -c`).

## Compatibility considerations
The checker's behavior is unchanged; only where the two names come from changes.

## Security considerations
N/A: code removal and an import.

## Rollback considerations
Revert the commit together with every other member of the unit `docfile-switch`.

## Validation plan
- `uv run ruff format tools/check_docs_quality.py`, `uv run ruff check tools/check_docs_quality.py --fix`, `uv run mypy tools/check_docs_quality.py`, `uv run bandit tools/check_docs_quality.py`.
- Characterization (Plan `REQ-005`): run `uv run python tools/check_docs_quality.py` and compare each exit code and output hash with the values recorded before the unit's first edit; they must be equal.
- `uv run pytest tests/tools/test_check_docs_quality.py -q` after the unit's test members.
- After the last member of the unit: `uv run pytest tests/tools -q`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run python tools/check_compat_shims.py`.

## Completion criteria
- The module defines neither name and imports both from the shared module; its output and exit code on the live tree equal the recorded values; the file is not larger than its baseline record.
- ruff, mypy, and bandit are clean.

## Out of Scope
- Changing a check, `_extract_sections`, or the output format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-145716 | definition removed; import from tools._docs_markdown |
| 2 | Run the tool's characterization and tests per Validation plan | Completed | — | 20261201-165213 | Characterization: exit code and output hash must equal the values recorded before the first edit of the unit tests and 18-tool characterization equal to HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261201-165213 | ruff, mypy, bandit, gates pass |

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
- **Related target files**: `tools/check_docs_quality.py`
