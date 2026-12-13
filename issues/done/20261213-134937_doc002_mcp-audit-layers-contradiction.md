# Correct the audit-layer statement in the GitHub MCP document

## Priority
Medium

## Summary
`docs/22_mcp/mcp_04_01_web-search-file-read-github.md` names `mcp_tool_exec` as a per-server application log layer, while the same document, the MCP-side writer, and the audit-boundary section state that `mcp_tool_exec` is an audit record appended through the audit client to the audit store and that an application log line is never an audit record. Bring the audit-layer statement of that document into line with the form the sibling MCP documents already use.

## Background
The finding was recorded while executing `implementations/done/20261213-014353_03_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md`, whose scope was the Audit bullet's first clause only, so the audit-layers line below it was left unchanged.

Evidence, all read at the current revision:

- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` line 130 (`Documentation only`, confidence High): the line reads Layer1 Agent/MCP shared `tool_exec`, Layer2 per-server application log `mcp_tool_exec`, Layer3 none.
- `scripts/mcp_servers/audit.py` (`Explicit in code`, confidence High): the MCP-side boundary defines no record shape and appends through the client with `event_type` default `mcp_tool_exec`; all ten MCP servers reach the record through this module.
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` "Audit Boundary And Query Delegation" (`Documentation only`, confidence High): no process writes an audit log file, an application log line is never an audit record, and a server's own application log is a different evidence class that carries the counted-failure warning line.
- `scripts/mcp_servers/github/github_server.py` (`Explicit in code`, confidence High): builds `github-mcp.log` as the application log, which is what the document's `Logs:` line states.
- Sibling documents already use the consistent form: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` lines 48 and 71, and `docs/22_mcp/mcp_04_04_mdq.md` line 48 state Layer2 as one shared audit record appended through the audit client with `service` stamped per server, and that there is no dedicated audit log.

## Problem
One document contradicts itself: the Audit bullet says the service appends records through the audit client to the single audit store, and the line immediately below it says the `mcp_tool_exec` layer is a per-server application log. The audit-layer vocabulary is also inconsistent across the chapter, since only this document describes Layer2 as a log.

## Reason for Change
An operator who follows the audit-layer line looks for GitHub audit evidence in `github-mcp.log` and finds none, because the store is the only place records exist. The chapter already states the correct model elsewhere, so this is a single remaining statement that disagrees with the rule the batch established.

## Implementation Intent
Reword the audit-layers line to the sibling form, where Layer2 is the shared audit record appended through the audit client and `service` is stamped as `github` for this server, and where the application log is named as a different evidence class that carries the counted-failure warning line. Keep the `Logs:` line as the application-log statement. Reference the owners, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` for the record shape and `docs/22_mcp/mcp_06_05_reading-audit-logs.md` for reading those records, instead of restating what they own. Keep the line as one line, matching the file's style.

## Target Files or Areas
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` (the audit-layers line, and the `Logs:` line above it)

## Required Changes
- State Layer2 as the shared audit record appended through the audit client, with `service` stamped as `github`.
- Say what the per-server application log carries instead of audit records, in one clause, without restating the runbook.
- Keep the `Logs:` line, the Audit bullet, and the health line unchanged.
- Run the retired-destination search over `docs/22_mcp` and confirm that only the `Logs:` line remains.

## Constraints
- `docs/` content is written in English, per `rules/skill-runtime.md` Output language.
- `skills/DESIGN.md` "Docs content policy — remove": no implementation-location mapping, no per-file inventories, no change history, and no restated field table.
- The audit-layer vocabulary must stay consistent with the sibling MCP documents; do not invent a new layer name.
- Keep the existing relative-link form for the owners.

## Acceptance Criteria
- The audit-layers line names the audit store as the record destination for this server and no longer calls `mcp_tool_exec` an application log layer.
- The audit-layers line matches the sibling documents' form (Layer1 `tool_exec`, Layer2 `mcp_tool_exec` appended through the audit client, Layer3 none).
- `check_docs_content_policy.py --strict`, `check_docs_quality.py`, `check_docs_consistency.py --domain mcp`, `generate_reference_table.py --check`, and `run_validation_gates.py` pass.
- A search for `github-mcp.log` over `docs/22_mcp` reports only the `Logs:` line.

## Testing Expectations
Documentation-only, so no test change and no behavior change. Verification is the documentation checkers listed in Acceptance Criteria plus the destination search. No unit test is required because no code path is affected.

## Documentation Impact
One document changes: the audit-layer statement and the clause naming what the application log carries. The record shape stays owned by `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, the reading source by `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, and the audit boundary by `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`; none of those is edited. No Known Issue or Needs Confirmation entry is added.

## Out of Scope
- The Audit bullet's write-retry policy, guard and postcondition bullets, and the three audit-failure outcomes in the same document.
- The `Logs:` line's wording as an application-log statement, which is correct.
- The audit-layer lines of `mcp_04_03` and `mcp_04_04`, which already state the store, and the health-threshold and watchdog notes of the checklist document.
- Field-name wording, which `issues/20261213-134833_doc001_mcp-request-id-normalized.md` owns.

## Dependencies
`N/A: none`. Prior work that established the rule is `plans/done/20261207-093229_auditsql003followup_recorded-follow-up-findings.md` (Completed, its verification step Pending) and `plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md` (Completed); neither covers this line, so nothing blocks this issue. Re-verify against current source after `issues/20261213-134833_doc001_mcp-request-id-normalized.md` is resolved, since that issue edits other passages of the same chapter.

## Unresolved Questions
- Whether the Layer1/Layer2/Layer3 vocabulary should remain now that no consumer writes an audit file, since the layer names originally distinguished per-server audit files from the shared record. Recommended option: keep the vocabulary, because five documents cite it, and only restate what each layer carries (`Needs confirmation` from the owner of the MCP chapter).
- Whether the application-log clause should name the counted-failure warning line at all in this document, or leave that to `mcp_06_10`. Recommended option: leave it to `mcp_06_10` and state only that the application log is not audit evidence (`Needs confirmation`).

## AI Implementation Instruction
Edit only the audit-layers line of `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, plus at most one clause of the `Logs:` line if the owner confirms the second Unresolved Question. Do not change the Audit bullet, the health line, or any other document. Re-read the file immediately before editing, since other issues edit other passages of it. Stop and report if the sibling documents' layer form differs from what this issue cites.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md`
- **Source implementation procedure**: `implementations/done/20261213-014353_03_docs_22_mcp_mcp_04_01_web-search-file-read-github.md.md` (the finding recorded in its Step 2 note)
- **Generated at**: 20261213-134937
- **Related target files**: `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
