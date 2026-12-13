# State the audit correlation fields by their contract names in the MCP documents

## Priority
Medium

## Summary
Replace the former names that the MCP documents still present as current record fields with the contract field names, and point to the owner of the normalization map instead of restating it. Intended outcome: a reader of the MCP chapter queries field names the contract actually holds.

## Background
The executed batch (`plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md`) corrected the audit-destination statements but scoped the retired-name occurrences out; its Unknown `UNK-01` asked for one search over `docs/` at implementation time and for any hit to be reported as a follow-up Issue rather than edited. That search found the occurrences listed under Problem.

Evidence, all read at the current revision:

- `docs/41_db/db_10_audit_store.md` "Normalization map" (`Documentation only`, confidence High): legacy names are not carried alongside the contract names; the contract holds only the normalized name. The map lists `event` to `event_type`, `ts` to `occurred_at`, `error_type` to `error_code`, `mcp_request_id` to `request_id`, `task_linkage` to `task_id`.
- `scripts/agent/tool_audit.py` `audit_tool_exec()` docstring (`Explicit in code`, confidence High): the call carries the correlation value as `request_id` and the reported code as `error_code`, so the Agent-side writer already uses the contract names.
- The contract table in `docs/41_db/db_10_audit_store.md` "Event contract" (`Documentation only`, confidence High) holds `tool_name` and `idempotency_key_hash`, not `tool` or a raw `idempotency_key`.

## Problem
Current specifications state retired names as the fields a record carries:

- `docs/22_mcp/mcp_03_03_transport-and-health.md` line 110: "The Agent audit record stores the server request id as `mcp_request_id`." The same document's step 5 of the example success path now names `request_id`, so the document contradicts itself.
- `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` line 54: the error-shape table's field column names `mcp_request_id`.
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` line 45: "join on `mcp_request_id`", and line 93: a worked example line that uses `event`, `tool`, `is_error`, `error_type`, `mcp_request_id`, `idempotency_key`, and `ts`. Line 17 of the same document states the rename in a parenthetical, which is change-history wording that the current specification should not carry.
- Outside `docs/22_mcp`: `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` line 85 names `mcp_request_id` as the missing call identity that triggers the fail-closed refusal.

The consequence for a reader is a query against a field the store does not have.

## Reason for Change
The MCP chapter is now internally inconsistent: some passages name the contract field and others name the former name. The normalization map states that former names are not carried alongside contract names, so a current specification that names them is stale. The change is small and the documents were already touched by the batch that established this rule, so leaving it splits one rule across two states.

## Implementation Intent
Name each field by its contract name in prose, table cells, and the worked example, and reference the owner rather than restating the map: `docs/41_db/db_10_audit_store.md` owns the normalization map, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` owns the record shape as used by the MCP documents. Keep the existing relative-link form those documents already use for the owners. Do not name function parameters, since `skills/DESIGN.md` "Docs content policy — remove" forbids implementation-location mapping in `docs/*.md`. Keep one line per sentence and one line per example, matching each file's current style.

## Target Files or Areas
- `docs/22_mcp/mcp_03_03_transport-and-health.md` (the correlation-keys paragraph above "Example Success Path")
- `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (the error-shape table)
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` (the join sentence, the rename parenthetical, the worked example line)
- `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` (the fail-closed identity sentence)

## Required Changes
- Reword each occurrence to the contract field name (`request_id`, `event_type`, `occurred_at`, `error_code`, `tool_name`).
- Remove the rename parenthetical in `mcp_06_06` and state the contract name directly.
- Rebuild the worked example line in `mcp_06_06` from the contract field names, keeping the example's values and its purpose (a replayed completed-hit served from the durable store).
- Add one reference to the map's owner where a document names a field that only the map explains, and do not copy the map's rows into the MCP documents.

## Constraints
- `docs/` content is written in English, per `rules/skill-runtime.md` Output language.
- `skills/DESIGN.md` "Avoid implementation-reference duplication": no restated field tables, no per-file inventories, no implementation-location mapping.
- Generated documents are not hand-edited: `docs/23_agent/agent_13_reference-api-generated.md` shows the code signature with the parameter name `mcp_request_id` and stays as generated.
- The contract field names are the reader-facing names; code parameter names are not documentation content here.

## Acceptance Criteria
- No former name appears as a current record field in the four target documents; a search for `mcp_request_id`, `error_type`, and `ts` over `docs/` reports hits only in the normalization-map document (`docs/41_db/db_10_audit_store.md`) and in generated reference tables.
- `mcp_03_03` names the same field in its correlation paragraph and in step 5 of the example.
- The `mcp_06_06` example line uses contract names only.
- Each changed document references the owner instead of restating the map.
- `check_docs_content_policy.py --strict`, `check_docs_quality.py`, `check_docs_consistency.py --domain mcp`, `generate_reference_table.py --check`, and `run_validation_gates.py` pass.

## Testing Expectations
Documentation-only, so no test change and no behavior change. Verification is the documentation checkers listed in Acceptance Criteria plus the retired-name search over `docs/`. `check_docs_consistency.py --domain mcp` must report no new finding, which is the guard against a generated table drifting from its source docstring.

## Documentation Impact
The four documents named in Target Files change; the kind of information affected is the field name a reader identifies a record by, plus the ownership reference. `docs/41_db/db_10_audit_store.md` remains the owner of the normalization map and is not edited. No Known Issue or Needs Confirmation entry is added, and no change history is recorded.

## Out of Scope
- Code parameter names in `scripts/agent/tool_audit.py` and any other module.
- Generated reference tables, including `docs/23_agent/agent_13_reference-api-generated.md` and the reference tables in `docs/24_eventbus/`.
- The normalization map itself and the field tables owned by `docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`.
- The audit-layer wording in `docs/22_mcp/mcp_04_01_web-search-file-read-github.md`, which `issues/20261213-134937_doc002_mcp-audit-layers-contradiction.md` owns.
- The EventBus audit helper's destination wording, which `issues/20261213-134937_doc003_eventbus-audit-record-wording.md` owns.

## Dependencies
`N/A: none`. The two sibling issues named in Out of Scope touch different passages of the same chapter and can be completed in either order; run the retired-name search after them so a hit that belongs to another issue is not edited twice.

## Unresolved Questions
- Whether `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md` line 85 means the stored field or the runtime parameter name in the fail-closed rule. The recommended reading is the stored field, because the sentence lists it among the record's identifiers; confirm with the owner of that document before rewording (`Needs confirmation`).
- Whether `is_error`, `dedup_state`, and `execution_snapshot_json` in the `mcp_06_06` example are contract fields or `details_json` keys, since the contract table lists neither as a top-level field. Verify against `scripts/audit_store/events.py` before rebuilding the example (`Needs confirmation`).
- Whether a retired name may be stated anywhere in a current specification for readers of historical records. Assumption: no, because the map states legacy names are not carried alongside contract names.

## AI Implementation Instruction
Edit only the four documents listed in Target Files, and only the named passages. Use the contract field names, keep each document's existing line-per-sentence style, and replace any map restatement with a reference to `docs/41_db/db_10_audit_store.md#normalization-map` or to `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. Do not rename code symbols, do not edit generated files, do not add change-history wording, and stop and report if a target document changed since this issue was filed.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md`
- **Source implementation procedure**: `implementations/done/20261213-014353_01_docs_22_mcp_mcp_03_03_transport-and-health.md.md` (the finding recorded in its Step 2 note)
- **Generated at**: 20261213-134833
- **Related target files**: `docs/22_mcp/mcp_03_03_transport-and-health.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `docs/23_agent/agent_10_02_operations-and-observability-audit-and-otel.md`
