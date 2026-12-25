# Refuse dot segments in GitHub paths and branch names

## Priority
High

## Summary
A `..` segment in a github-mcp `path` or branch name redirects the REST request to a repository outside `allowed_repos`. Refuse `.` and `..` segments.

## Background
`GitHubSecurityGuards._get_repo` checks `owner`/`repo` against `allowed_repos`. Found while checking sibling call paths of the CI/CD bypass `cicdpath001`.

## Problem
PyGithub builds `.../repos/{owner}/{repo}/contents/{quote(path)}` with `/` and `.` left as they are, and the HTTP stack removes dot segments before sending. Reproduced on 20261225 offline (patched `requests` adapter): `get_contents`, `create_file`, and `delete_file` with `path="../../../../victim/private/contents/secret"` sent GET, PUT, and DELETE to `https://api.github.com/victim/private/contents/secret`; `get_branch` behaves the same, and `get_git_ref` builds its URL the same way.

## Reason for Change
A tool argument chosen by a model or by injected content reads, writes, or deletes files in any repository the server token can access. It also steps around `path_denylist` through forms such as `docs/../.env`.

## Implementation Intent
One guard in `github_service_security.py` refuses a `.` or `..` segment; apply it to file paths and to branch names that reach a URL.

## Target Files or Areas
- `scripts/mcp_servers/github/github_service_security.py`
- `scripts/mcp_servers/github/github_service_repository.py`
- `tests/mcp_servers/github/test_service_security.py`
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

## Required Changes
- Refuse dot segments in `_assert_allowed_path` and `_assert_allowed_branch`.
- Check `from_branch` in `create_branch` before `get_branch`.
- Add regression tests, including that no API call is made.

## Constraints
Only refuse more. Git itself allows no `.` or `..` component in a tree path or a branch name, so no existing file or branch becomes unreachable.

## Acceptance Criteria
- A path or branch with a `.` or `..` segment raises `GitHubAuthorizationError` and calls no API.
- Names such as `.github/ci.yml`, `a..b`, and `...` still work.

## Testing Expectations
`uv run pytest tests/mcp_servers/github`.

## Documentation Impact
State the refusal in the GitHub section of `mcp_04_01`.

## Out of Scope
The `ref` query parameter and `get_commit` (the value stays inside the repository URL); cross-fork `head` values in `create_pull_request`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Fail closed. Write the failing test first.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211650
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/github/github_service_repository.py`, `tests/mcp_servers/github/test_service_security.py`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
