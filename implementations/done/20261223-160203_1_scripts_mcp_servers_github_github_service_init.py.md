## Goal
The credential is resolved by one public function and passed to `build_service` (REQ-001, REQ-002).

## Scope
**Release unit**: token-resolution
- In scope: `scripts/mcp_servers/github/github_service_init.py`.
- Out of scope: Authentication to the GitHub API and the no-retry client construction.

## Assumptions
- The token source stays the `GITHUB_TOKEN` environment variable only (owner-level choice (a) of the Plan, adopted under the owner's standing instruction; not an individually given approval).
- The server module keeps the variable name `_GITHUB_TOKEN`, so the server tests' patches of the server's own variable stay valid and only the factory test changes.

## Design decisions
- One public resolution function; the token is a function argument, never a `GitHubConfig` field, so it never enters a config view or repr.

## Alternatives considered
N/A: the Plan Design recorded options (b) and (c) and why (a) was chosen.

## Implementation
### Target file
`scripts/mcp_servers/github/github_service_init.py`

### Procedure
Replace the `_GITHUB_TOKEN` global with the public function `resolve_github_token` (new), type `build_service`, and update the module docstring.

### Method
Edit the file.

### Details
- `def resolve_github_token() -> str: return os.environ.get("GITHUB_TOKEN", "")` with a docstring stating the environment variable is the only source.
- `def build_service(cfg: GitHubConfig, token: str) -> GitHubService`: build the client with `build_client(token, cfg.connect_timeout_sec, cfg.read_timeout_sec)`; import `GitHubConfig` under `TYPE_CHECKING` (and `GitHubService` for the annotation) so the factory module keeps its lazy dispatch import.
- Delete the `_GITHUB_TOKEN` assignment and its comment; docstring: `build_service(cfg, token) → GitHubService` and the `resolve_github_token()` line; the import example names `build_service`.

### Companion test files
- `tests/mcp_servers/github/test_service_init.py`
  - Procedure: Replace `test_github_token_is_read_from_the_environment_at_import` by two tests of `resolve_github_token` (new) (environment value returned; empty string when unset, using `monkeypatch`), drop the now unused `importlib` import, and change `TestBuildService` to call `service_init.build_service(cfg, "sentinel-token")` and assert `result._gh.requester.auth` is an `Auth.Token`.
  - Validation: `uv run pytest tests/mcp_servers/github/test_service_init.py -q -p no:randomly`: pass.

## Compatibility considerations
`build_service(cfg)` callers must pass a token; the only production caller is `github_server.py` (row 2).

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github tests/mcp_servers/test_write_dangerous_audit.py -q -p no:randomly -n logical`: pass.
- `uv run mypy scripts/mcp_servers/github/github_service_init.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-2`, `AC-4`: `build_service` is annotated and uses the passed token, no token global remains.

## Out of Scope
- Authentication to the GitHub API and the no-retry client construction.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-160345 | 20261223-160345 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-160345 | 20261223-160345 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-160345 | 20261223-160345 | Implemented; tests pass |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-004348_srvref003_github-token-import-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024539_srvref003_github-token-import-read.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160203
- **Related target files**: `scripts/mcp_servers/github/github_service_init.py`, `tests/mcp_servers/github/test_service_init.py`
