## Goal
- Set a repository-local identity before the conflict is created in `test_pull_postcondition_fails_on_unresolved_conflict`, with its assertions unchanged (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/git/test_repository_state.py` only.

## Assumptions
- Cause (verified in Step 3a): `git merge --no-commit` aborts with `empty ident name` before writing the conflict, so `unmerged_blobs()` is empty and the postcondition correctly reports success; with an identity the scratch merge leaves 3 unmerged entries.
- The neighboring `test_commit_postcondition_fails_when_the_author_is_not_the_configured_one` sets its own `user.name` in the repository configuration; this edit touches only the conflict test.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 7 unchanged, 0 changed); the Plan's citation of the conflict test was corrected in Step 3a to `:1160-1190`.
- Overlap judgment (Step 2): `check_plan_target_overlaps.py` lists no overlap for this Plan.

## Design decisions
- Use `repo.config_writer("repository")` as the neighboring test does, so the identity lives in the test's temporary repository only.

## Alternatives considered
Set `GIT_AUTHOR_*` and `GIT_COMMITTER_*` through `monkeypatch.setenv`, rejected: an environment identity would override the `--author` and configured-author logic of other tests if reused.

## Implementation
### Target file
`tests/mcp_servers/git/test_repository_state.py`

### Procedure
Edit `test_pull_postcondition_fails_on_unresolved_conflict` (`:1160-1190`), at its start.

### Method
Use Edit; keep every assertion.

### Details
After `repo = git.Repo(working_repo)` add: `with repo.config_writer("repository") as writer:` then `writer.set_value("user", "name", "Test")` and `writer.set_value("user", "email", "test@example.invalid")`, with a one-line comment: a host without a global identity makes `git merge` abort before it writes the conflict.

## Compatibility considerations
N/A: test code only; the pull postcondition in `scripts/mcp_servers/git/` is unchanged.

## Security considerations
N/A: test code only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_repository_state.py::TestPerOperationPostconditions -q` and with `-p no:randomly`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on the file.

## Completion criteria
The conflict test passes with its assertions unchanged, and the other tests of `TestPerOperationPostconditions` still pass.

## Out of Scope
- The author-not-configured test; any change under `scripts/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the repository-local identity to the conflict test | Completed | 20261129-110500 | 20261129-110500 | Changed tests/mcp_servers/git/test_repository_state.py (repository-local identity before the conflict setup); stale check clean |
| 2 | Run the class alone and with `-p no:randomly`; ruff, mypy, bandit | Completed | 20261129-110500 | 20261129-110500 | N/A: the existing test is the check |
| 3 | N/A: no test to add | Completed | 20261129-110500 | 20261129-110500 | ruff pass; tests pass alone and with -p no:randomly; full suite 16502 passed, 0 failed |
| 4 | N/A: no documentation | Completed | 20261129-110500 | 20261129-110500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-002` (conflict test identity), `REQ-004` (cause stated)
- **Source issue**: issues/20261127-120103_flowopt005_git-mcp-failing-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-104915_flowopt005_git-mcp-failing-tests.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-105302
- **Related target files**: `tests/mcp_servers/git/test_repository_state.py`
