## Goal
Update the three places that quote the mypy scope to the extended invocation (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Rows 04 to 07 (the gate) are implemented first so the text never describes a scope the gate does not have.
- Overlap judgment: no other open Plan targets this file.
- `rules/` and `skills/` files are not deployed.

## Design decisions
- Change only the scope wording and the commands that quote it.

## Alternatives considered
N/A: documentation-only wording change.

## Implementation
### Target file
`skills/python-lint-typecheck/workflow.md`
### Procedure
1. `:38` change `(mypy also covers `tests/eventbus` and `tools`)` to name the extended set.
2. `:43` change the sentence about `mypy`'s configured `files` to name the extended set.
3. `:55` and `:173` replace the command with the extended one.
### Method
Edit in place with exact-string replacement; re-read the file just before editing.
### Details
- Commands become `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py` (the `:173` line keeps `--show-error-codes` and its comment).
- Prose: `mypy also covers tests/eventbus, tools and the clean test paths listed in pyproject.toml files`; do not duplicate the list here beyond the command.

## Compatibility considerations
N/A: text only; no code reads it.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (docs and skills checkers: `check_skills_references`, `check_skill_size`, docs quality) passes.
- `rg -n 'scripts/ tests/eventbus tools' <file>` reports no remaining old invocation.

## Completion criteria
- All four mentions agree with `pyproject.toml` `files`.

## Out of Scope
Any code; other sections of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-202821 | 20261225-202821 | Files: skills/python-lint-typecheck/workflow.md; docs: N/A (no docs/00_index.md task-scope row) |
| 2 | Run the documentation checkers named in the Validation plan | Completed | 20261225-202823 | 20261225-202823 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-164932_testmypy001_test-files-outside-mypy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174506_testmypy001_test-files-outside-mypy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-201311
- **Related target files**: `skills/python-lint-typecheck/workflow.md`
