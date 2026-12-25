# Canonicalize workflow in get_workflow_runs to close the repo allowlist bypass

## Priority
High

## Summary
`get_workflow_runs` puts the caller's `workflow` string into the GitHub URL without validation or encoding, so `../` segments redirect the request to a repository outside `repo_allowlist`. Validate and encode the value.

## Background
`handle_trigger_workflow` canonicalizes `workflow` with `canonical_workflow_id()` (rejects path separators and percent-encoding), and `_search_runs` uses `quote(workflow, safe="")`. `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` states that each handler canonicalizes request values at entry.

## Problem
`handle_get_workflow_runs` (`cicd_service_business.py`) passes `req.workflow` unchanged and `GitHubActionsBackend.get_workflow_runs` (`cicd_service_github_actions.py`) interpolates it into the path. Reproduced on 20261225 with an `httpx.MockTransport`: `repo="allowed/repo"`, `workflow="../../../../victim/private/actions/runs?x="` sent `GET https://api.github.com/repos/victim/private/actions/runs?per_page=10`.

## Reason for Change
A tool argument chosen by a model or by injected content reaches any repository the server token can read, against the fail-closed repository boundary.

## Implementation Intent
Apply the trigger path's rejection rules in the handler and encode the value as one path segment in the backend.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_service_business.py`
- `scripts/mcp_servers/cicd/cicd_service_github_actions.py`
- `tests/mcp_servers/cicd`

## Required Changes
- Validate `req.workflow` in `handle_get_workflow_runs` with the `canonical_workflow_id` rules through `_canonical_or_denied`, and also reject `.` and `..`.
- Encode the segment with `quote(..., safe="")` in `get_workflow_runs`.
- Add regression tests for traversal, `?`, `#` and `..` values.

## Constraints
Never widen the accepted input. `canonical_workflow_id` lowercases; keep the caller's letter case in the URL unless a case change is confirmed harmless, because workflow file names may be case-sensitive.

## Acceptance Criteria
- A `workflow` containing `/`, `\`, `%`, `*`, `.` or `..` alone raises the authorization denial and no HTTP request is sent.
- A valid file name or numeric ID sends the same URL as before.
- The regression tests fail on the current code.

## Testing Expectations
`uv run pytest tests/mcp_servers/cicd`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Confirm the statement in `mcp_04_03_rag-pipeline-and-cicd.md` is true after the fix; state that the read path rejects the same forms.

## Out of Scope
The repository allowlist rules and whether reads should also be gated by `workflow_allowlist`.

## Dependencies
N/A: none. `repocicd001` edits the same handler module; do this one first.

## Unresolved Questions
N/A: none

## Verification (20261225)
- Confirmed in current code. Correction: the dot-segment rejection belongs in `canonical_workflow_id`, because the trigger path also accepts `..` (the dispatch URL then collapses to `.../actions/dispatches`, inside the repository).
- `scripts/mcp_servers/cicd/cicd_models.py` and the doc are therefore also targets.
- Sibling flaw outside this scope: github-mcp paths and branch names (`ghpath001`).

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. This is a security fix; fail closed.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210818
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_business.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, `tests/mcp_servers/cicd`
