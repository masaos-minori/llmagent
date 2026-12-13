## Goal

Correct the two audit-table rows that describe the git-mcp target identity as a resolved repository path,
so the table records the identifier the server actually stores (REQ-008, AC-5).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 10-13 land as the documentation commit alongside their code rows (the Plan's commit grouping, not a declared release unit).

- Two cells of one table; the derivation-rule text and the other servers' identity rows are not changed.

## Assumptions

- `git_server.py::call_tool` sets `target = path_identifier(resolved, _cfg.allowed_repo_paths)`
  (`scripts/mcp_servers/git/git_server.py:474`) and puts the same value in `details["canonical_target"]`
  (`scripts/mcp_servers/git/git_server.py:480`); it never stores the resolved absolute path.
- `path_identifier()` returns a root-relative identifier inside an authorized root and otherwise the same
  16 hex characters a hash produces (`scripts/mcp_servers/audit.py:127-143`).
- The two stale cells are `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:50`, which lists git-mcp
  under "repository slug", and `:58`, which describes `canonical_target` as the "Resolved canonical
  repository path".

## Design decisions

- Move git-mcp into the `path_identifier()` group in the `target_id` row instead of adding a separate
  git-mcp clause, so one sentence describes the one mechanism the file servers, mdq-mcp, and git-mcp
  share.
- Describe `canonical_target` as the identity value the server already computed, keeping the row's
  "emitted by git-mcp only" qualifier, which is still true.

## Alternatives considered

- Storing the resolved path so the document becomes true: rejected, the event contract refuses a raw
  absolute path in audit fields, which is why `path_identifier()` exists.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure

- `:50` (`target_id` row): change the leading "repository slug" so git-mcp is named in the
  `path_identifier()` group — a root-relative identifier inside an authorized repository root, otherwise
  the same 16 hex characters — alongside the file servers and mdq-mcp.
- `:58` (`canonical_target` row): change "Resolved canonical repository path as a `details_json` entry"
  to the `path_identifier()` identity of the resolved repository path, emitted by git-mcp only.

### Method

- Two table-cell edits; keep each row's `required` and default columns unchanged.

### Details

- `:57` (`requested_target`) stays as it is: git-mcp does emit the redacted caller-supplied value
  (`scripts/mcp_servers/git/git_server.py:429`, `:479`).
- `docs/22_mcp/mcp_04_05_git.md:156` states the git-side audit path (one record per authenticated call,
  including an argument-validation rejection) and must not be contradicted by the corrected identity
  rows; row 10 restates the validation contract in that same document.

## Compatibility considerations

- `tools/check_docs_consistency.py --domain mcp` compares these identity claims with the audit code, and
  `.github/run_cited_adr_tests.py` exercises the ADR-cited audit contract statements this table is the
  reference for (Plan Validation plan).
- No code changes are implied by this row: the document moves to what `git_server.py` already does.

## Security considerations

- The table no longer claims an absolute repository path is persisted, which is the claim a reader would
  use to judge what the audit store exposes.

## Rollback considerations

- N/A: revert the commit; `deploy/deploy.sh` syncs documents only.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python .github/run_cited_adr_tests.py`
  (Plan Validation plan).
- `uv run python tools/check_docs_quality.py`.
- `uv run python tools/detect_stale_references.py` on this procedure document before landing.

## Completion criteria

- The `target_id` row names `path_identifier()` as the git-mcp identity and the `canonical_target` row
  describes the same identity rather than a resolved path, matching `scripts/mcp_servers/git/git_server.py:474,480`
  (AC-5).

## Out of Scope

- The code rows (1-9, 14), the git-mcp validation sentences (row 10), the web-search document (row 11),
  and the policy document (row 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the `target_id` and `canonical_target` cells | Completed | 20261213-233447 | 20261213-233447 | Files: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. Corrected the `target_id` row to name git-mcp in the `path_identifier()` group and restated the `canonical_target` row as the same `path_identifier()` value `target_id` carries. |
| 2 | Add or update tests per Validation plan | N/A | — | — | documentation-only row |
| 3 | Run the documentation checks listed in Validation plan | Completed | 20261213-233447 | 20261213-233447 | N/A, documentation-only change, replaced by `run_validation_gates.py`. `check_docs_structure.py`, `check_docs_consistency.py --domain mcp`, `check_docs_quality.py` and `pytest tests/docs -q` green. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this row is the documentation |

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
- **Requirement ID**: `REQ-008` (the audit identity claims match the stored identity), `AC-5`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
