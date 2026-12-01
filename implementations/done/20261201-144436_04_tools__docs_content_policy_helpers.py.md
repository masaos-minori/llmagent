## Goal
Delete `DocFile` and the prefix-less discovery function from the helpers module and keep the guard-comment predicates (`REQ-002`: no local definition remains).

## Scope
**Release unit**: docfile-switch

- In scope: the one file named above, as part of the release unit `docfile-switch` (Phases 2 and 3 of the Plan): the definers, the tool importers, and the test importers change together, and the unit is validated as a whole after its last member.
- Depends on seq 01 (the shared names must exist first).
- Out of scope: `_is_guard_start` and `_is_guard_end`, which stay.

## Assumptions
- The file is 1772 B and holds `DocFile`, the prefix-less discovery function (the same recursive scan without a prefix), and the two guard predicates that `tools/check_docs_content_policy.py` imports.
- `tools/check_docs_content_policy.py` is the only importer; it switches in row 13.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Nothing replaces the deleted function here; the importer calls the shared `discover_md_files(docs_dir)`, whose default prefix is empty.

## Alternatives considered
- Keep the prefix-less discovery function as a wrapper of the shared function: rejected, a wrapper is an alias the policy forbids.

## Implementation
### Target file
`tools/_docs_content_policy_helpers.py`

### Procedure
1. Delete the `DocFile` dataclass and the prefix-less discovery function.
2. Remove imports left unused (`dataclass`, `field`, `Path` as `ruff check --fix` reports).

### Method
- Keep the guard predicates and their module docstring accurate: the docstring must no longer mention the record or the discovery function.

### Details
- The module docstring is updated in the same edit.

## Compatibility considerations
The two names leave this module on purpose; its only importer switches in row 13 of the same unit.

## Security considerations
N/A: code removal.

## Rollback considerations
Revert the commit together with every other member of the unit `docfile-switch`.

## Validation plan
- `uv run ruff format tools/_docs_content_policy_helpers.py`, `uv run ruff check tools/_docs_content_policy_helpers.py --fix`, `uv run mypy tools/_docs_content_policy_helpers.py`, `uv run bandit tools/_docs_content_policy_helpers.py`.
- `uv run pytest tests/tools/test_check_docs_content_policy.py -q` after the unit's test members.
- After the last member of the unit: `uv run pytest tests/tools -q`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run python tools/check_compat_shims.py`.

## Completion criteria
- The module defines neither name, keeps both predicates, and has an accurate docstring.
- ruff, mypy, and bandit are clean.

## Out of Scope
- Switching `tools/check_docs_content_policy.py` (row 13) and changing a predicate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-145715 | definition removed; import from tools._docs_markdown |
| 2 | Run the tool's characterization and tests per Validation plan | Completed | — | 20261201-165212 | No characterization of its own: the helpers module has no CLI; `tools/check_docs_content_policy.py` is characterized at row 13 tests and 18-tool characterization equal to HEAD |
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
- **Related target files**: `tools/_docs_content_policy_helpers.py`
