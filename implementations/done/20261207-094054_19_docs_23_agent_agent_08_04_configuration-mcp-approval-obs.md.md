## Goal
Remove the audit log path from the list of settings configured in the agent configuration file, which has no such key (REQ-001). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One sentence of one document.

## Assumptions
- `config/agent.toml` contains no audit setting (a search for `audit` in it returns no match), and the client reaches the Writer without a store path key (ADR-018 INV-02), so the statement is wrong rather than merely dated.
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.

## Design decisions
- State that audit has no setting in the file instead of removing the topic, so a reader looking for it learns where audit emission is described.

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
### Procedure
1. In the sentence that says OpenTelemetry, the audit log path (JSON-lines) and structured logging are configured in `config/agent.toml`, remove the audit log path and the JSON-lines note.
2. Add one clause that audit emission has no setting there and is described in `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`; keep the sentence about the console span exporter for an empty OpenTelemetry endpoint.

### Method
One sentence edit.

### Details
- The pointer target exists and owns the Agent audit description (`docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`).
- Finding, not changed (outside this row): the MCP server config bullet still lists "audit paths" among the settings in `config/*_mcp_server.toml`. That is not the retired model: `audit_log_path` is a live key in the per-server files for github and shell, and both parse it (`scripts/mcp_servers/github/github_models_config.py`), so the bullet stays.
- Correction: the pointer is written as an internal link to the owner document rather than a plain path, consistent with the links already used in this document.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`.
- `rg -n -i -e "audit log path" -e "json-lines" docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` returns no match for the audit path.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The document no longer says an audit log path is configured in the agent configuration (REQ-001).
- Only that sentence changed and the docs checkers pass (REQ-001).

## Out of Scope
- Any change to `config/agent.toml` or to the Agent audit document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-105426 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing: no audit key in config/agent.toml, and the client reaches the Writer without a store path key. Both procedure steps applied; findings recorded in Details (the MCP server config bullet lists audit paths, which is a live key for github and shell, so it stays). |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | 20261207-105426 | check_docs_quality: no findings; check_docs_content_policy: no issues; check_docs_consistency --domain agent: no issues; check_docs_structure: all checks passed. rg for audit log path and json-lines: no match. git diff shows only the one sentence. Gates pass except generate_reference_table_check pending drift (Plan row 20). |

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
- **Requirement ID**: REQ-001 (remove the audit log path from the agent configuration description)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
