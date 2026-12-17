## Goal

Rewrite the final clause of the Error-mapping paragraph in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
so the document no longer claims HTTP 400 responses from "the domain routers" — routers that this
Plan deletes and that never served any route (mcpsrvrev007 REQ-003).

## Scope
**Release unit**: four stubs + consumer block + four baseline rows + docs clause + test docstring

Commit together with the seven other Scope paths of this Plan (Plan `## Release units`): the
removed sentence describes the deleted routers, and the paragraph's two-error-path description is
true only after the clause is dropped in the same commit as the deletion.

- In scope (this document): the final clause of `mcp_04_01:126` — "and the domain routers answer
  the same domain error type with HTTP 400" — and nothing else in the file.
- Out of this document: the four stub deletions (documents seq 01-04), the `github_server.py`
  block deletion (seq 05), the four baseline row removals (seq 06), and the
  `test_github_server_endpoints.py` docstring fix (seq 08).

## Assumptions

- The clause is verbatim at HEAD `1065c92a8` (`mcp_04_01:126`, reverified in Step 3a of this
  conversion): the paragraph reads "Local argument rejection is a separate outcome from that
  upstream mapping: `/v1/call_tool` answers it with an error result (`is_error: true`, HTTP 200)
  whose text names the request model and the offending fields without echoing the values, and the
  domain routers answer the same domain error type with HTTP 400." — the final "and ..." clause
  is the phantom half (Issue claim reverified).
- The two paths that actually exist are the upstream exception mapping (statuses 404/403/409/400/422/502,
  500 audit, 504 outcome-unknown, registered in `exception_handlers.py`) and the `/v1/call_tool`
  `is_error: true` / HTTP 200 error result (`github_server.py:349`,
  `test_github_server_endpoints.py:848`); both stay byte-identical (REQ-003).
- `rg -n "domain router" docs` matches only this line today (Plan verification sweep), so the
  rewrite is complete once this clause is gone.

## Design decisions

- Clause deletion, not paragraph rewrite: only the "and the domain routers ..." clause is
  dropped; the exception-mapping branch and the `/v1/call_tool` branch keep their exact wording
  and HTTP status claims (REQ-003; docs-quality gates must see a minimal diff).

## Alternatives considered

- Keeping the clause and implementing per-domain HTTP 400 routes: rejected — the Issue's own
  constraint forbids changing `/v1/call_tool` behavior, no manifest or ADR requests a per-domain
  HTTP surface, and the clause is documentation drift, not an unimplemented requirement (Plan
  Reason for Change; UNK-01 disposition).

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
### Procedure
1. In the Error-mapping paragraph at `:126`, delete the exact trailing clause " and the domain
   routers answer the same domain error type with HTTP 400" so the paragraph ends "...without
   echoing the values." (full stop), leaving the preceding two sentences byte-identical.
2. Run `rg -n "domain router" docs` (must be empty) and the three docs gate commands on the
   edited document (`check_docs_quality.py`, `check_docs_structure.py`,
   `check_docs_content_policy.py`).
### Method
Single-clause deletion inside one existing paragraph; no heading, list, or table edits; the file's
structure (checked by `check_docs_structure.py`) is untouched.
### Details

- After the edit the paragraph describes exactly two local-rejection outcomes: the
  `/v1/call_tool` `is_error: true` / HTTP 200 error result, and nothing else — matching the
  behavior the 62-collected acceptance suite pins.
- The earlier sentences of the same line (PyGithub status mapping, `GitHubAuditError` 500,
  `GitHubOutcomeUnknownError` 504, `exception_handlers.py` registration) stay byte-identical
  (REQ-003 diff-scope proof: `git diff` shows only the removed clause).

## Compatibility considerations

- Docs only: no runtime, config, or API contract change; `docs/` is not rsynced to the deployed
  service (Plan Background).
- Per `docs/00_index.md` task-scope mapping, this Plan's Documentation Impact is exactly this one
  file (Plan Documentation Impact section); no other docs file may change.

## Security considerations

- N/A: documentation accuracy fix; no security behavior is described differently — the posture
  gate and audit paragraphs elsewhere in the document stay untouched.

## Rollback considerations

- N/A: revert the single 007 commit; a partial revert (clause kept, routers deleted) leaves the
  document naming deleted modules by design (Plan Release units).

## Validation plan

- Scoped, after all eight release-unit edits are in the working tree: `rg -n "domain router" docs`
  empty; `rg -n "is_error: true" docs/22_mcp/mcp_04_01_web-search-file-read-github.md` and the
  status-text tokens (404/403/409/422/502, 500, 504) on `:126` still present (AC-3).
- Batch gates at end of the release unit (run once for the unit): the three docs gate commands
  `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv
  run python tools/check_docs_content_policy.py` (Plan row 7 test column), plus `uv run pytest
  tests/mcp_servers -q`, the full marker-filtered suite, and `uv run python
  tools/run_validation_gates.py --full`.

## Completion criteria

- `mcp_04_01:126` contains no "domain routers" claim while the exception-mapping branch and the
  `is_error: true` / HTTP 200 branch survive byte-identically (AC-3).
- `git diff` on this file shows exactly one clause removal (AC-3 diff scope: the commit touches
  exactly the eight Scope paths).
- The three docs gate commands pass.

## Out of Scope

- The sibling Scope files (four stubs, `github_server.py`, baseline rows, test docstring —
  documents seq 01-06 and 08).
- Every other line and paragraph of `mcp_04_01`, including the exception-mapping status text and
  the `/v1/call_tool` error-result sentence on the same line.
- Every other docs file (`rg -n "domain router" docs` is empty after this edit, so none needs a
  change).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-170546 | 20261217-170546 | Final router clause removed from the Error-mapping paragraph at 2026-12-17; rg domain router over docs empty; status sentences intact |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (Plan Tests section); the docs gates are the validators |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-170546 | 20261217-170546 | Scoped checks + end-of-unit gates passed 2026-12-17: acceptance run 62 passed; docs gates clean; tests/mcp_servers 4787 passed + 4 skipped; full suite 19991 passed + 10 skipped; run_validation_gates.py --full all Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the docs edit IS this row's implementation (Plan row 7); no other docs file changes |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261214-174007_mcpsrvrev007_delete-empty-github-routers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-075815_mcpsrvrev007_delete-empty-github-routers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-163220
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
