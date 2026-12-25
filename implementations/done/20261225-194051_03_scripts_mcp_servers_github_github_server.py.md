## Goal
Delete the obsolete `# noqa: F821` marker at `scripts/mcp_servers/github/github_server.py:65` (REQ-003, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `GitHubConfig` is imported at `:30-32`, so F821 cannot fire; the Plan's Step 2 measured `uv run ruff check` and `uv run mypy --no-namespace-packages` clean on the file without the marker.
- The file has high churn (16 commits in 30 days); re-read the file just before editing and make no other change.
- Overlap judgment (`tools/check_plan_target_overlaps.py`): the only overlap is `rules/coding.md` with the Plan testmypy001; it does not touch this file.
- Order: rows 01 to 03 are implemented before row 04, so no allowlist entry is removed before its file is clean.
- This is a `scripts/` file: it reaches the running service only after `skills/deploy/SKILL.md`; implementing does not deploy.

## Design decisions
- One-line comment deletion; nothing else in the file is touched.

## Alternatives considered
N/A: a marker that suppresses nothing is deleted, not justified.

## Implementation
### Target file
`scripts/mcp_servers/github/github_server.py`
### Procedure
Remove the trailing `  # noqa: F821` from `_cfg = GitHubConfig.load()` (`:65`).
### Method
Edit in place; no formatting change expected.
### Details
- Before: `_cfg = GitHubConfig.load()  # noqa: F821`; after: `_cfg = GitHubConfig.load()`.

## Compatibility considerations
No behavior change; a comment is removed.

## Security considerations
N/A: a comment and import-position change in a deployed module; no input, trust boundary or credential is touched.

## Rollback considerations
N/A: revert the commit (and rebuild the GitHub MCP server binary if it was deployed).

## Validation plan
- `uv run pytest tests/mcp_servers/github -q -n logical` (all tests must pass; the Plan's baseline count is 647).
- `uv run python tools/check_suppression_justification.py --allowlist <empty file>` reports no finding for this file.
- `uv run ruff check <file>`, `uv run ruff format --check <file>` and `uv run mypy --no-namespace-packages <file>` are clean.

## Completion criteria
- `rg -n 'noqa' scripts/mcp_servers/github/github_server.py` reports nothing for `F821`.
- The validation plan passes; the diff is the one line.

## Out of Scope
Any other line of the file, deploying or rebuilding the binary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-200650 | 20261225-200650 | Files: scripts/mcp_servers/github/github_server.py; docs: N/A (no docs/00_index.md task-scope row) |
| 2 | Add or update tests per Validation plan | Completed | 20261225-200651 | 20261225-200651 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-200651 | 20261225-200651 |  |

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
- **Requirement ID**: REQ-003, REQ-006
- **Source issue**: issues/20261225-164932_allowhold001_held-allowlist-entries-stale.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-174059_allowhold001_held-allowlist-entries-stale.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194051
- **Related target files**: `scripts/mcp_servers/github/github_server.py`
