# Correct the stale audit-destination statements in the MCP documents and trim the audit field restatements

## Priority
Low

## Summary
Three MCP documents still describe audit records as JSON-lines entries or as written to a per-server log, while every audit record is appended through the audit client to `audit.sqlite`. Correct those statements, check the neighboring MCP chapters for the same wording, and review whether the field table in the audit chapter restates the contract that `db_10_audit_store.md` owns. Remove only what is wrong or duplicated; keep operator commands, trust boundaries, and approved decisions.

## Background
- The destination is the `audit.sqlite` store for every consumer, reached through the audit client; no consumer writes an audit file (`docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` Destination row; `scripts/agent/tool_audit.py` and `scripts/mcp_servers/audit.py` append through the client) (Explicit in docs and code).
- Stale statements found by `rg` on 2026-12-11:
  - `docs/22_mcp/mcp_03_03_transport-and-health.md:118`: "`audit_tool_exec()` writes a `tool_exec` JSON-lines entry carrying `mcp_request_id`" (Operationally observed).
  - `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md:36`: an example shows "audit log (JSON-lines): {"event":"tool_exec", ... "ts":...}" with retired field names (Operationally observed).
  - `docs/22_mcp/mcp_04_01_web-search-file-read-github.md:122`: GitHub "writes one `mcp_tool_exec` record (to `github-mcp.log`) per dispatched call"; that log is the server's application log, not the audit destination (`scripts/mcp_servers/github/github_server.py` line 92) (Operationally observed).
- The field table in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` lists the consumer-supplied fields of an `mcp_tool_exec` event; part of it restates the contract fields owned by `db_10_audit_store.md` (the contract has 29 fields). Which rows are consumer-specific values and which are restatements was not decided (`不明`).
Verification of 2026-12-12 (master at ff3650131; labels per `skills/DESIGN.md`):
- Confirmed: all three statements are as quoted and stale. `audit_tool_exec()` exists in `scripts/agent/tool_audit.py` and appends a `tool_exec` event through the audit client; the retired names `event`, `ts`, and `mcp_request_id` map to `event_type`, `occurred_at`, and `request_id` in the normalization map of `docs/41_db/db_10_audit_store.md`; `scripts/mcp_servers/github/github_server.py` builds `github-mcp.log` as the application log (Explicit in docs and code).
- Added: one more stale statement of the same kind, outside the four listed documents: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md:28`, "Audit log path is configured and writable". The per-server `audit_log_path` keys are removed (`reject_removed_keys` in the git, github, and shell config models), and no audit path is configured per server (Explicit in code). It falls under the acceptance criterion and the search in the Required Changes, so it is in scope.
- Wider search of `docs/22_mcp/` (one pass): fixed hits are the four above. Intentionally kept: the application-log lines `Logs: <log_dir>/<server>-mcp.log` (they are logs, not audit), `mcp_04_01:83` (file-read-mcp emits no audit record; confirmed by `scripts/mcp_servers/file/read_server.py`), `mcp_06_05:47` (`jsonl` is an export file format of the `export` command), `mcp_06_05:16` and `mcp_06_10:280` (they state the current destination), and the generic phrase "audit log" in `mcp_02_01`, `mcp_00_document-guide`, and `mcp_06_07` (it names the audit store, not a file).
- Field table classification (against the event contract table in `db_10_audit_store.md`): rows that restate a contract meaning are `details_json`, `write_outcome`, and the stamping clause of `service`; every other row states a consumer-specific source or value (`session_id`, `request_id`, `tool_name`, `target_type`, `target_id`, `outcome`, `error_code`, `idempotency_key_hash`, and the git-only `details_json` entries) and stays. The table columns stay.
- Not covered elsewhere: the Git MCP documentation Plan (gitreview007) targets the Git chapter and the Git audit policy; the audout001 Plan edits one row of the write-outcome table in `mcp_02_03` and a pointer in `db_09`; neither touches these three lines. All documentation gates pass today (`check_docs_content_policy.py --strict`, `check_docs_quality.py` exit 0), so the stale statements are not detected by any gate (Operationally observed).

## Problem
A reader of the tracing and transport chapters concludes that an audit record is a JSON-lines entry in a log file, and a reader of the GitHub catalog looks for audit evidence in `github-mcp.log`. Both are wrong, and no checker detects it.

## Reason for Change
Current-spec documents must state the current destination. The statements mislead understanding but break nothing, so the priority is Low.

## Implementation Intent
Rewrite each stale statement to the current behavior and cite `db_10_audit_store.md` and `mcp_06_05_reading-audit-logs.md` instead of restating the destination. Search `docs/22_mcp/` once for the same wording and list each hit as fixed or intentionally kept. For the field table, keep the rows that state a consumer-specific value and replace restated contract descriptions with a reference to the contract owner; do not remove correlation, privacy, or recovery constraints.

## Target Files or Areas
- `docs/22_mcp/mcp_03_03_transport-and-health.md`
- `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
- `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
- `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`

## Required Changes
- Correct the three stale statements listed above and the checklist line `mcp_06_13:28`.
- Run one search of `docs/22_mcp/` for "JSON-lines", an audit record "to" a log file, and a per-server audit path; record each hit as fixed or intentionally kept.
- Apply the field table classification above: reference the contract for the `details_json` and `write_outcome` rows and the `service` stamping clause only, keeping each row's consumer-specific content and the columns.

## Constraints
- English text; follow `skills/DESIGN.md` Docs content policy (intent, boundaries, failure behavior; no code or config inventories, no change history).
- Do not remove operator commands, security gates, approved invariants, pending decisions, or active limitations.
- `mcp_02_03` is also a target of the gitreview003, gitreview005, and audout001 Plans: edit only the field-table rows, re-read the file first, and keep the edits to different passages.
- Never hand-edit a generated block.

## Acceptance Criteria
- No document under `docs/22_mcp/` describes an audit record as a JSON-lines entry or as written to a per-server log.
- The three listed statements name the audit store and cite its owner.
- `uv run python tools/run_validation_gates.py`, `check_docs_content_policy.py --strict`, and `check_docs_consistency.py --domain mcp` pass.

## Testing Expectations
Documentation consistency checks only (no behavior change), with commands and exit codes recorded, plus the one search above.

## Documentation Impact
The five documents above are the only documents changed.

## Out of Scope
- The Git chapter and the Git audit-failure policy (gitreview005 and gitreview007 Plans).
- The write-outcome table row and the `db_09` pointer (audout001 Plan).
- Behavior of any audit writer; a broader cleanup of function, config, and test inventories in the MCP chapters (to be filed separately if the maintainer wants it, with a measured list).

## Dependencies
- Coordination only: the audout001 and audout002 Plans edit other passages of `mcp_02_03` (the write-outcome table and one sentence about `not_reconcilable`); the gitreview Plans are closed. Re-read the file before editing.

## Unresolved Questions
- Resolved by verification: the classification is recorded in the Background above.
- Whether the wider MCP chapters contain removable duplicate inventories or malformed adjacent Markdown (`Needs confirmation`; out of scope here and to be filed separately with a measured list).

## AI Implementation Instruction
Edit only the five documents and only the statements named above. Verify each statement against `docs/41_db/db_10_audit_store.md`, `scripts/agent/tool_audit.py`, and `scripts/mcp_servers/audit.py` before writing. Run the documentation gates and report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-103016
- **Related target files**: `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
