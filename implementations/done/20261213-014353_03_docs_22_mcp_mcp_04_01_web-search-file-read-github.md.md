## Goal
- Correct the GitHub Audit bullet so the `mcp_tool_exec` record's destination is the audit store reached through the
  audit client, and keep the application-log line (REQ-003, REQ-006; AC-3, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Audit bullet at line 122 of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, specifically its
  first clause.
- Out of scope: the `Logs:` line at line 129, the write retry policy, the guard and postcondition bullets, and the
  audit-failure outcome sentences in the same bullet.

## Assumptions
- `github-mcp.log` is the application log built in `scripts/mcp_servers/github/github_server.py` line 92, so naming it
  as an audit destination is wrong while the log itself is still correct to state.
- The bullet already states that the service appends intent and completion records through the audit client to the
  single audit store; only its first clause is stale, so the rewrite removes the contradiction inside the bullet rather
  than adding new behavior.
- The record's identifier fields and the never-logging-payload-text constraint stay as they are.

## Design decisions
- State the destination once, as the audit store reached through the audit client, and keep the audit-failure outcome
  sentences untouched, since they are this server's policy and not a contract restatement.

## Alternatives considered
- Moving the audit destination to a shared reference and deleting the bullet: rejected, the plan keeps this chapter's
  per-server audit behavior, and the disabled-tool ordering is a server-specific fact.

## Implementation
### Target file
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md`

### Procedure
- Rewrite the first clause of the Audit bullet (line 122) as: `call_tool` appends one `mcp_tool_exec` record through
  the audit client to the audit store per dispatched call, with `server_key` `github` and the canonical target key as
  it is stated today.
- Remove the parenthetical that names `github-mcp.log` as the record's destination.
- Keep the rest of the bullet unchanged, including the disabled-tool ordering, the two records per write, the
  identifier fields, and the three audit-failure outcomes.
- Do not change the `Logs:` line (line 129).

### Method
- No new claim about the record shape; the shape is read from the contract owner cited elsewhere in the chapter.

### Details
- Document size 19950 B and shrinking by the removed parenthetical.

## Compatibility considerations
- AC-6's search for `github-mcp.log` still reports the `Logs:` line, which is the intentionally kept hit.
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md` already separates the audit store from an application log, so the
  rewrite agrees with it and that document is not edited.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the commit; a revert reintroduces the wrong destination and fails AC-6.

## Validation plan
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_docs_consistency.py --domain mcp`
- `rg -n -i "json-lines|github-mcp\.log|audit log path" docs/22_mcp` reports only the intentionally kept hits
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The Audit bullet names the audit client and the store, does not name `github-mcp.log` as the record's destination,
  and the application-log line is unchanged.

## Out of Scope
- The file-read statement that file-read-mcp emits no audit record (line 83), which is current behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the first clause of the Audit bullet | Completed | — | 20261213-133223 | Files: docs/22_mcp/mcp_04_01_web-search-file-read-github.md; structure and stale checks clean; freshness: docs/22_mcp/mcp_06_05 changed since the plan revision, scripts/mcp_servers/audit.py unrecorded at plan time; claims re-verified (github_server.py builds github-mcp.log as the application log, audit.py appends mcp_tool_exec through the client). First clause rewritten to the audit client and the store, the destination parenthetical removed, rest of the bullet and the Logs line unchanged; kept the bullet as one line, matching the file's style (Step 3b note) |
| 2 | Run the documentation checkers and the AC-6 search | Completed | — | 20261213-133223 | checkers pass; the AC-6 search reports only the intentionally kept Logs line for this document. Finding (out of scope, not edited): line 130 still names mcp_tool_exec as the per-server application log layer, which contradicts the corrected bullet and the plan Background that no consumer writes an audit file; recommend a follow-up Issue |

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
- **Requirement ID**: `REQ-003` (the GitHub audit destination), `REQ-006` (no per-server log statement remains)
- **Source issue**: issues/20261211-103016_mcpdocs001_stale-mcp-audit-statements.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-014353
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
