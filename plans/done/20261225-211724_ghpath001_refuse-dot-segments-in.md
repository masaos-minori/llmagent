## Goal
- No path or branch argument can redirect a github-mcp request outside the allowlisted repository.

## Priority
High

## Scope
- **In-Scope**: Dot-segment refusal for paths and URL-bound branch names, tests, doc.
- **Out-of-Scope**: `ref` query parameter, `get_commit`, cross-fork `head`.
- **Dependencies**: N/A: none

## Background
`GitHubSecurityGuards._get_repo` checks `owner`/`repo` against `allowed_repos`. Found while checking sibling call paths of the CI/CD bypass `cicdpath001`.

## Problem
PyGithub builds `.../repos/{owner}/{repo}/contents/{quote(path)}` with `/` and `.` left as they are, and the HTTP stack removes dot segments before sending. Reproduced on 20261225 offline (patched `requests` adapter): `get_contents`, `create_file`, and `delete_file` with `path="../../../../victim/private/contents/secret"` sent GET, PUT, and DELETE to `https://api.github.com/victim/private/contents/secret`; `get_branch` behaves the same, and `get_git_ref` builds its URL the same way.

## Reason for Change
A tool argument chosen by a model or by injected content reads, writes, or deletes files in any repository the server token can access. It also steps around `path_denylist` through forms such as `docs/../.env`.

## Implementation Intent
One static guard refuses `.`/`..` segments; path and branch guards call it, and `create_branch` checks its source branch.

## Requirements
- `REQ-001`: File paths with a `.` or `..` segment are refused before any API call.
- `REQ-002`: Branch names with such a segment are refused before any API call that puts them in a URL.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Modify `_assert_allowed_path` and `_assert_allowed_branch`; add `_assert_no_dot_segments`. | PyGithub leaves dot segments in URLs. | REQ-001 / AC-1 | `github_service_security.py` `_assert_allowed_path` only matches the denylist (checked in Step 3) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `scripts/mcp_servers/github/github_service_repository.py` | Modify `create_branch` to check `from_branch`. | `get_branch` puts it in the URL. | REQ-002 / AC-1 | `github_service_repository.py` `repo.get_branch(source_name)` (checked in Step 3) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `tests/mcp_servers/github/test_service_security.py` | Modify: add regression tests. | No traversal test exists. | REQ-001 / AC-1 | `tests/mcp_servers/github/test_service_security.py` holds guard tests (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify the GitHub security bullets. | The refusal is a boundary rule. | REQ-001 / AC-1 | `mcp_04_01_web-search-file-read-github.md` `path_denylist` bullet (checked in Step 3) | none | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/github/github_service_file.py` | Every path operation calls `_assert_allowed_path` | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Traversal paths and branches raise `GitHubAuthorizationError` and call no API.
- `AC-2` (`REQ-002`): `.github/ci.yml`, `a..b`, `...` are accepted.

## Tests
- Parametrized guard and service tests (REQ-001, REQ-002).

## Documentation Impact
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (REQ-001).

## Assumptions
- Git forbids `.`/`..` components in tree paths and ref names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Low | N/A | N/A | None |
| `scripts/mcp_servers/github/github_service_repository.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/github/test_service_security.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | Modify | Low | N/A | N/A | None |

## Design
- Split on `/` and refuse a segment equal to `.` or `..`; percent forms are re-encoded by `quote`, so they cannot act as dot segments.

## Implementation steps
1. **Phase 1: Tests and fix**
   - [ ] Add the failing tests to `tests/mcp_servers/github/test_service_security.py` (REQ-001).
   - [ ] Update `scripts/mcp_servers/github/github_service_security.py` (REQ-001, REQ-002).
   - [ ] Update `scripts/mcp_servers/github/github_service_repository.py` (REQ-002).
2. **Phase 2: Docs**
   - [ ] Update `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (REQ-001).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/github/test_service_security.py` | Unit | `uv run pytest tests/mcp_servers/github -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: A caller relying on `a/./b` normalization is now refused. → **Mitigation**: Such a path is not a Git path; the error names it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests and fix | Completed | — | 20261225-212037 |  |
| 2 | Docs | Completed | — | 20261225-212037 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-211808_01_scripts_mcp_servers_github_github_service_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211808_02_scripts_mcp_servers_github_github_service_repository.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211808_03_tests_mcp_servers_github_test_service_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-211808_04_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211650_ghpath001_refuse-dot-segments-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-211724
- **Evidence revision**: db643740fea6bf8d58896fb8da39d9e3943e7fe4
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/github/github_service_repository.py`, `tests/mcp_servers/github/test_service_security.py`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/github/github_service_repository.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/github/test_service_security.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-211808 -->
