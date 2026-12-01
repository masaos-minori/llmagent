## Goal
Import the moved names from `tools._docs_markdown` in this test module (`REQ-003`: no read through the library or a tool module; `REQ-005`: the tests themselves are unchanged).

## Scope
**Release unit**: docfile-switch

- In scope: the one file named above, as part of the release unit `docfile-switch` (Phases 2 and 3 of the Plan): the definers, the tool importers, and the test importers change together, and the unit is validated as a whole after its last member.
- Depends on seq 01 (the shared names must exist first).
- Out of scope: every test body and fixture.

## Assumptions
- Today the module has `from tools.check_docs_content_policy import DocFile, ...` (3 uses of `DocFile`, read through the tool module) and one use of the prefix-less discovery function.
- The tests already pass against the old names; after the tool and library members of the unit they fail on import until this edit.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Only the import lines change (and, where stated, a renamed reference); no assertion changes.

## Alternatives considered
N/A: a mechanical import change specified by the Plan.

## Implementation
### Target file
`tests/tools/test_check_docs_content_policy.py`

### Procedure
1. Add `from tools._docs_markdown import DocFile, discover_md_files`.
2. Keep the other names imported from the tool module; the one the prefix-less discovery function call becomes `discover_md_files`.
3. Run `ruff check --fix` to drop names no longer used and sort the imports.

### Method
- No test is added, removed, or edited apart from the import and the renamed references.

### Details
- Run the module after editing; it must collect the same number of tests as before.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
Revert the commit together with every other member of the unit `docfile-switch`.

## Validation plan
- `uv run ruff format tests/tools/test_check_docs_content_policy.py` and `uv run ruff check tests/tools/test_check_docs_content_policy.py`.
- `uv run pytest tests/tools/test_check_docs_content_policy.py -v` once the tool and library members of the unit are in (it fails on import before that, the allowed red state of the unit); confirm the collected count equals the count before the unit.
- After the last member of the unit: `uv run pytest tests/tools -q` and `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- The module imports the moved names from `tools._docs_markdown`, collects the same tests as before, and passes.
- ruff and the taxonomy gate pass.

## Out of Scope
- Any change outside the import block and the renamed references.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-145806 | import switched to tools._docs_markdown |
| 2 | Run the module's tests and the test-taxonomy gate per Validation plan | Completed | — | 20261201-165221 | tests and 18-tool characterization equal to HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261201-165221 | ruff, mypy, bandit, gates pass |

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
- **Requirement ID**: `REQ-003` (importer switched), `REQ-005` (tests unchanged apart from imports)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tests/tools/test_check_docs_content_policy.py`
