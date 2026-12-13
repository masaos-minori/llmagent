## Goal

Scope the policy document's Direct HTTP path claim to the servers whose route handlers actually run the
request-model registry, and record that web-search-mcp now runs it (REQ-007, AC-5).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 10-13 land as the documentation commit alongside their code rows (the Plan's commit grouping, not a declared release unit).

- One bullet in one document; the Agent preparation path bullet and the shared-check list are not
  changed.

## Assumptions

- Rows 6-7 land in the same commit as this row, so web-search-mcp's `call_tool()` calls
  `req.validate_args()` when the document is read.
- At HEAD the registry runs through `CallToolRequest.validate_args()`
  (`scripts/mcp_servers/models.py:57`), and only these route handlers call it:
  `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`,
  `scripts/mcp_servers/file/delete_server.py`, and `scripts/mcp_servers/git/git_server.py`.
  `cicd_server.py`, the `github_server*.py` handlers, `mdq_server.py`, `rag_pipeline_server.py`, and
  `shell_server.py` do not.
- The bullet to correct is `docs/91_security/security_02_high-risk-tool-common-policy.md:90-94`, which
  states the registry check as a property of the Direct HTTP path without naming the servers that
  perform it.

## Design decisions

- Name the servers that run the check and state what the others rely on, rather than softening the
  sentence into "some servers": the policy document is where a reviewer decides whether a tool's
  arguments are enforced, and an unqualified claim overstates coverage.
- Keep the bullet's dedup sentence ("validation precedes durable dedup acquisition") unchanged: it is
  the policy point the sentence exists to make.

## Alternatives considered

- Deleting the bullet and pointing at `docs/22_mcp/`: rejected, this document is the policy-level
  statement of where validation happens, and a pointer would leave the policy page without the claim it
  is cited for.

## Implementation
### Target file
`docs/91_security/security_02_high-risk-tool-common-policy.md`

### Procedure

- Rewrite the bullet at `:90-94` so it says: on `POST /v1/call_tool` the whole argument object is
  validated through the tool-name-to-request-model registry in `mcp_servers/tool_validators.py`, run by
  `CallToolRequest.validate_args()` in the route handler before the dispatch call, and name the servers
  whose handlers run it (`file-read-mcp`, `file-write-mcp`, `file-delete-mcp`, `git-mcp`, and
  web-search-mcp after this Plan's rows 6-7); state that a server whose handler does not call it leaves
  the registry check to the Agent preparation path only.
- Keep the surrounding "two entry paths that agree for File tools" framing at `:85` consistent with the
  new server list.

### Method

- One bullet rewrite; no new section and no change to the "shared checks" list at `:96`.

### Details

- `git-mcp` already ran the check at HEAD, so the only new member of the list is web-search-mcp; the
  sentence must not read as if the git server is being added by this document row alone (rows 1-5 are
  the registration, not the call site).
- The registry itself never imports per-server models
  (`scripts/mcp_servers/tool_validators.py:52-59`), which is why the check exists only where a handler
  calls `validate_args()`.

## Compatibility considerations

- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (row 11) and `docs/22_mcp/mcp_04_05_git.md`
  (row 10) state the per-server side of the same fact; all three must agree on which handlers run the
  registry.
- `docs/91_security/security_02_high-risk-tool-common-policy.md` is cited by tests in `tests/docs/`, so
  the rewrite must keep the section headings and the cited sentences the tests read.

## Security considerations

- Removes an overstatement of coverage: a reader can now see which servers enforce argument shape at the
  boundary and which rely on Agent-side validation.

## Rollback considerations

- N/A: revert the commit; `deploy/deploy.sh` syncs documents only.

## Validation plan

- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain mcp`
  (Plan Validation plan).
- `uv run pytest tests/docs -q` (Plan Validation plan).
- `grep -rn "validate_args()" scripts/mcp_servers/ --include=*server*.py` reports exactly the servers
  this bullet names.

## Completion criteria

- The Direct HTTP path bullet names the servers whose route handlers run `CallToolRequest.validate_args()`,
  including web-search-mcp, and no sentence in this document implies the registry runs in a handler that
  does not call it (AC-5).

## Out of Scope

- The code rows (1-9, 14), the git and web-search server documents (rows 10-11), and the audit table
  identity rows (row 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Direct HTTP path bullet with the server list | Completed | 20261213-233447 | 20261213-233447 | Files: `docs/91_security/security_02_high-risk-tool-common-policy.md`. Rewrote the Direct HTTP path bullet to name the five servers whose route handlers run the registry check, file-read, file-write, file-delete, git, and web-search, adding web-search now that row 7 landed. |
| 2 | Add or update tests per Validation plan | N/A | — | — | documentation-only row |
| 3 | Run the documentation checks listed in Validation plan | Completed | 20261213-233447 | 20261213-233447 | N/A, documentation-only change, replaced by `run_validation_gates.py`. `check_docs_structure.py`, `check_docs_quality.py` and `pytest tests/docs -q` green. The bullet lists the servers `grep -ln validate_args scripts/mcp_servers/` reports. |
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
- **Requirement ID**: `REQ-007` (documentation states the delivered contract), `AC-5`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `docs/91_security/security_02_high-risk-tool-common-policy.md`
