# Name the destination of the EventBus audit output in its docstrings and reference table

## Priority
Medium

## Summary
Three rows of `docs/24_eventbus/eventbus_08_reference_api.md` describe the EventBus audit helper as emitting a "JSON-lines audit record", while the code writes a JSON line to the application log through the module logger. Because the table is generated from the docstrings, the wording must be corrected in `scripts/eventbus/audit.py` and the table regenerated.

## Background
A prior plan looked at these functions and deliberately excluded them from its scope, reporting the finding for the legacy cutover inventory: `plans/done/20261207-093229_auditsql003followup_recorded-follow-up-findings.md` (Completed, its verification step Pending) states that the EventBus audit functions log JSON records through the standard logger, are a separate surface that the migrated model does not cover, and are not targets. No issue names them, so this issue is that reported finding.

Evidence, all read at the current revision:

- `scripts/eventbus/audit.py` (`Explicit in code`, confidence High): `logger = logging.getLogger(__name__)`, and each function builds a record and writes it with `logger.warning(orjson.dumps(record, option=orjson.OPT_SORT_KEYS).decode())`. No module under `scripts/eventbus/` imports the audit client or `audit_store`.
- `docs/24_eventbus/eventbus_08_reference_api.md` lines 58-60 (`Documentation only`, confidence High): the three summary cells read "Emit one JSON-lines audit record for …", generated from the function docstrings through `registry/manifests/eventbus_api.yaml`.
- The audit-record term is defined by the store contract: `docs/41_db/db_10_audit_store.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` state that audit records are appended through the audit client, that no process writes an audit log file, and that an application log line is never an audit record.
- The EventBus documents already call this output an operational log, not an audit-store record: `docs/24_eventbus/eventbus_00_document-guide.md` line 77, `eventbus_01_system-overview.md` line 38, `eventbus_06_persistence_schema_and_replay.md` line 56, `eventbus_09_publish_durability.md` line 21, and `eventbus_07_configuration-and-operations.md` line 196, which states that the destination is defined by the deployment.

## Problem
The reference table says the helper emits an audit record, and in this repository that term means a record in the audit store. A reader who follows that row searches the store for EventBus authorization failures or privileged actions and finds nothing, because the output is an application log line. The same wording sits in the source docstrings, so a manual edit to the document is overwritten by the next regeneration and then reported as drift.

## Reason for Change
The fix cannot be made in the document alone: the table is generated from the docstrings, so the source and the generated rows must change in the same commit. The rest of the EventBus chapter already states the correct model, so this is one stale wording in a generated surface that a check enforces.

## Implementation Intent
Reword the three function docstrings so they name what the code does: build a structured record and write it as one JSON line to the application log through the module logger, and state that this line is not an audit-store record. Then regenerate the reference table rows from the manifest instead of editing them. Keep the error-type vocabulary section, the detail-field semantics, the emitted level, and the symbol names unchanged, and keep the chapter's operational-log statements as the place the destination is described rather than restating them in the reference table.

## Target Files or Areas
- `scripts/eventbus/audit.py` (the three emission function docstrings; the `AuditRecord` and `AuthzChangeRecord` class docstrings only if the owner confirms the third Unresolved Question)
- `docs/24_eventbus/eventbus_08_reference_api.md` (the three generated rows, through regeneration)
- `registry/manifests/eventbus_api.yaml` only if the manifest carries summary text rather than reading it from the docstrings

## Required Changes
- Reword the three emission docstrings to name the application log through the module logger as the destination, and to say the output is not an audit-store record.
- Regenerate the reference table with `uv run python tools/generate_reference_table.py --manifests` so the rows match the corrected docstrings.
- Confirm no other document repeats the "JSON-lines audit record" phrasing for this module.

## Constraints
- The generated block must not be hand-edited between its guard comments; the correction is the docstring plus a regeneration.
- `docs/` content is written in English, per `rules/skill-runtime.md` Output language.
- No behavior change: the record fields, the sort option, the log level, and the function signatures stay as they are.
- `skills/DESIGN.md` "Docs content policy — remove": the reference table row is the tool's own summary, so keep it one sentence and do not add a destination narrative to the document.
- The word choice must stay consistent with the EventBus chapter, which calls this output an operational log.

## Acceptance Criteria
- Each emission docstring names the destination as one JSON line written to the application log through the module logger and does not call it an audit-store record.
- `generate_reference_table.py --check` reports no drift, and the three rows match the corrected docstrings.
- A search for "JSON-lines audit record" over `docs/` reports no hit.
- No emitted value, log level, field name, or signature changes.
- `uv run ruff format` and `ruff check` on the file, `uv run mypy scripts/eventbus/audit.py`, `uv run bandit -r scripts/eventbus/ -c pyproject.toml -ll`, `check_docstrings`, and `run_validation_gates.py` pass.

## Testing Expectations
No new behavior, so no new test is required. Run the existing tests that import `scripts/eventbus/audit.py` as an impact-based regression check, plus the documentation consistency check and the generated-table drift check. If no test covers this module today, record that as the coverage state rather than adding a test for a docstring.

## Documentation Impact
One generated document changes, and only through regeneration. The affected information is the destination of the EventBus audit output. `docs/24_eventbus/eventbus_00_document-guide.md`, `eventbus_01`, `eventbus_06`, `eventbus_07`, and `eventbus_09` already state that this output is an operational log, and they are not edited. No Known Issue or Needs Confirmation entry is added, and no change history is recorded.

## Out of Scope
- The payload field names, which are former names in the normalization map (`event`, `ts`, `error_type`, `detail`). Renaming them is a separate decision, not part of this issue.
- Any change that would route EventBus audit output into the audit store.
- The log level, the record fields, the sort option, and the module's error-type vocabulary.
- The MCP chapter's audit wording, owned by `issues/20261213-134833_doc001_mcp-request-id-normalized.md` and `issues/20261213-134937_doc002_mcp-audit-layers-contradiction.md`.

## Dependencies
`N/A: none`. Prior context only: `plans/done/20261207-093229_auditsql003followup_recorded-follow-up-findings.md` excluded these functions from the migrated model and reported the finding, and `plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md` is the search that located it. Re-verify against current source if either plan's pending verification step changes the EventBus documents.

## Unresolved Questions
- Whether EventBus audit output should reach the audit store at all. Assumption: no, because ADR-006 and the EventBus chapter treat it as an operational log outside the store, so this issue changes wording only. `Needs confirmation` from the owner of the EventBus chapter.
- Whether the payload field names should be migrated to the contract names listed in `docs/41_db/db_10_audit_store.md`'s normalization map. Recommended option: keep them, since the map governs store records and this output is not one. `Needs confirmation`.
- Whether the two payload class docstrings should also stop using "audit record". Recommended option: yes, word them as the payload for one EventBus audit line, keeping the symbol names. `Needs confirmation`.
- Whether the manifest stores its own summary text or reads it from the docstrings. Assumption: it reads the docstrings, since the generated block says the table is generated from them. `Needs confirmation`.

## AI Implementation Instruction
Change only the docstrings named in Target Files, and regenerate the table rather than editing the generated rows. Keep the wording one sentence per function, name the destination, and do not restate the operational-log rule that the chapter owns. Do not rename symbols or fields, do not change the log level, and stop and report if the manifest turns out to carry its own summary text instead of reading the docstrings.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261212-183213_mcpdocs001_stale-mcp-audit-statements.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure (the finding came from the plan's `UNK-01` search run during the batch)
- **Generated at**: 20261213-134937
- **Related target files**: `scripts/eventbus/audit.py`, `docs/24_eventbus/eventbus_08_reference_api.md`
