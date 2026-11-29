## Goal
- Give the stub's marker commit its own git identity so the two near-success tests do not depend on the host (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/git/test_git_service_dispatch.py` only.

## Assumptions
- Cause (verified in Step 3a on this host, git 2.47.3, no global identity): the marker commit fails with `fatal: empty ident name`, so `touch applied` never runs.
- The values contain no spaces or quotes, so the shell line stays valid.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 7 unchanged, 0 changed); the Plan's citation of the conflict test was corrected in Step 3a to `:1160-1190`.
- Overlap judgment (Step 2): `check_plan_target_overlaps.py` lists no overlap for this Plan.

## Design decisions
- Pass the identity inline with `git -c`, so no repository or global configuration is written.

## Alternatives considered
Set `GIT_AUTHOR_*` and `GIT_COMMITTER_*` in the stub script's environment, rejected: the `-c` form is local to the one command and needs no cleanup.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_service_dispatch.py`

### Procedure
Edit `_stub_git` (`:845-897`), the `apply_line` f-string at `:874-879`.

### Method
Use Edit; only the `git commit` words of `apply_line` change.

### Details
In `apply_line` change `commit -m marker --allow-empty` to `-c user.name=Test -c user.email=test@example.invalid commit -m marker --allow-empty`, so the line reads `"{real_git}" -C "{repo_dir}" -c user.name=Test -c user.email=test@example.invalid commit -m marker --allow-empty && touch {applied}`. (`git -C <dir> -c k=v commit` is valid: both are global options.) Add one comment line above `apply_line` naming the reason: a host without a global identity makes the commit fail.

## Compatibility considerations
N/A: test helper only; the production code is unchanged.

## Security considerations
N/A: test code only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py::TestWriteOffloadAndTimeout -q` and with `-p no:randomly`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on the file.

## Completion criteria
The two near-success tests pass on this host without a global identity; the other tests of the class still pass.

## Out of Scope
- Any change under `scripts/`; the `apply_marker=False` path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the inline identity and the comment to `apply_line` | Completed | 20261129-110500 | 20261129-110500 | Changed tests/mcp_servers/git/test_git_service_dispatch.py (inline identity on the marker commit); stale check clean |
| 2 | Run the class alone and with `-p no:randomly`; ruff, mypy, bandit | Completed | 20261129-110500 | 20261129-110500 | N/A: the existing tests are the check |
| 3 | N/A: no test to add (the existing tests are the check) | Completed | 20261129-110500 | 20261129-110500 | ruff pass; mypy reports only 7 pre-existing errors at unchanged lines (tests/mcp_servers is outside the mypy scope); the 14 tests of TestWriteOffloadAndTimeout and TestPerOperationPostconditions pass alone and with -p no:randomly; full suite 16502 passed, 0 failed |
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
- **Requirement ID**: `REQ-001` (stub marker commit identity), `REQ-004` (cause stated)
- **Source issue**: issues/20261127-120103_flowopt005_git-mcp-failing-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-104915_flowopt005_git-mcp-failing-tests.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-105302
- **Related target files**: `tests/mcp_servers/git/test_git_service_dispatch.py`
