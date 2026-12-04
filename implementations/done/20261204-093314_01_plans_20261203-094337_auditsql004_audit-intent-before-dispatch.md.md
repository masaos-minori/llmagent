## Goal
- Record the owner decisions of 2026-12-04 on Plan `auditsql004` and bring its dependent text in line with them: `REQ-001` (spelling), `REQ-002` (no new outcomes), `REQ-003` (refused dispatch reuses `failed`, no schema change), `REQ-004` (outcome only in the audit event), `REQ-005` (dependent rows, phase notes, Execution Status). Record only; no code, test, or product-doc file changes.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one file `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`, edited in place without reordering or removing any row of its `Implementation Target Files` table.
- Source plan: `plans/20261204-091340_auditedec001_write-outcome-vocabulary-decision.md` (`REQ-001` to `REQ-005`).

## Assumptions
- The 2026-12-04 session statement of the repository owner is the maintainer statement that `rules/coding.md` Explicit sign-off gates requires (decider: repository owner; reference: session statement of 2026-12-04). The refused-dispatch state `failed` was confirmed by the owner the same day.
- Step 3a of the source plan found one stale claim: the row `scripts/mcp_servers/dispatch.py` of the target says `CallToolResponse` has no write-outcome field and waits for the open transport issue, but the field exists (`scripts/mcp_servers/models.py` line 85, set at `scripts/mcp_servers/dispatch.py` lines 257, 476, 562; commit `491371c1b`). Its correction needs no owner decision.
- Line numbers of the target were measured 2026-12-04 at HEAD `4db99c48d`: `UNK-01` to `UNK-04` at lines 322-325, the Freeze status note at lines 163-166, `Needs confirmation` rows at lines 175, 177, 178, 184, 186, 202, phase checklist lines 474, 478, 491, Execution Status rows at lines 566-573, Blocker Log rows at lines 577-581. Re-run `rg -n "Needs confirmation|UNK-0[1-4]" <target>` before editing; shifted lines are not a defect.
- No overlap with the Frozen plan `plans/20261204-091542_auditedec002_file-write-audit-policy.md` (it edits `plans/20261203-092459_auditsql003_audit-emission-migration.md`); `tools/check_plan_target_overlaps.py` reports no finding.

## Design decisions
- Decision record location is the Plan entry itself (`rules/coding.md` Explicit sign-off gates, preferred channel); no governance ledger entry is added, because the ledger records ADR approvals and resolved Needs-Confirmation items are removed.
- Rows that the decisions empty of work (`scripts/db/schema_sql.py`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`) stay as rows, narrowed to "verify no change", because the target table is canonical order and is not edited by deleting rows.

## Alternatives considered
N/A: the decisions are given; the only open choice (`failed` versus `reconciliation_required`) was settled by the owner.

## Implementation
### Target file
`plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`

### Procedure
1. Unknowns (`REQ-001` to `REQ-004`): rewrite the four `Blocking? = True` rows `UNK-01` to `UNK-04` as `Closed 2026-12-04` with `Blocking? = False`, each citing decider and reference, in this order:
   - `UNK-01`: spelling `confirmed_not_applied` (new) (underscore everywhere); sites that change: the definition in `scripts/shared/write_outcome.py` (value and `WriteOutcome` literal), the pinned assertion in `tests/shared/test_write_outcome.py` (line 25), the quote in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (line 118), and the quotes in `docs/22_mcp/mcp_04_05_git.md` (lines 127 and 131).
   - `UNK-02`: no new write outcome; the labels rejected, denied, partially_applied, applied_postcondition_failed, and termination_unconfirmed are all out; `NO_AUTO_RETRY_OUTCOMES` stays `{outcome_unknown, applied_audit_failed}`, so applied_postcondition_failed is not a member.
   - `UNK-03`: `aborted` not added, no persisted CHECK member, `rules/persisted-schema-change.md` does not apply; a refused dispatch reuses the existing terminal state `failed` (owner confirmed 2026-12-04; evidence: `scripts/agent/tool_runner.py` line 121, replay directives only from `interrupted` rows in `scripts/agent/workflow/workflow_engine.py` lines 193 and 223, `reconciliation_required` vocabulary-only).
   - `UNK-04`: the write outcome is recorded only in the audit event; `tool_call_state` gets no state and no field; no outcome-to-state mapping.
2. Freeze status note (`REQ-005`): replace the "remain `True`" sentence with a statement that `UNK-01` to `UNK-04` are closed by the 2026-12-04 approval and that the status stays `Draft` until `issue-to-plan` Step 8 re-validates the table (this procedure does not freeze it).
3. Target table (`REQ-005`): change `Validation Status` from `Needs confirmation` to `Verified` and narrow the `Change Responsibility` text of these rows without moving them:
   - `scripts/shared/write_outcome.py`: rename the value only; no new outcome, `NO_AUTO_RETRY_OUTCOMES` unchanged; keep `AUDIT_PHASES` and the field builder.
   - `scripts/agent/workflow/models.py`: comment only, recording that a refused dispatch ends in `failed`; `TOOL_CALL_STATES` unchanged.
   - `scripts/db/schema_sql.py`: verification only, the `tool_call_state.state` CHECK stays unchanged; drop the `rules/persisted-schema-change.md` sentence or mark it not applicable.
   - `scripts/shared/mcp_call_state_contract.py`: no outcome mapping is added; verify the mapping still covers ledger statuses only.
   - `docs/41_db/db_02_architecture_and_schema-schema-reference.md`: verification only, the CHECK vocabulary is unchanged.
   - `scripts/mcp_servers/dispatch.py` (stale claim, not a `UNK` row): state that the field exists and the dispatcher already attaches `write_outcome`; the remaining change is to verify the attachment and any gap the tests find.
4. Dependent text (`REQ-001` to `REQ-005`): update every sentence that presumes an open choice:
   - Assumptions bullets that say the spelling "is not taken here" and that the schema rule applies "only if the state decision adds a CHECK member".
   - Phase 1 to 5 checklist items that say "Blocked by UNK-xx", "approved outcome additions", "extended no-auto-retry membership", "map the approved outcomes to a stored state", and "Blocked until that issue lands" (Phase 5 transport field).
   - `### Release units` reasons of Units C to F that cite an undecided vocabulary or the open transport issue.
5. Execution Status and Blocker Log (`REQ-005`): use `uv run python tools/manage_workitem_stage.py set-step-status plan <target> --step N Pending` for steps whose only blocker was a decision (1, 2, 4, 6, 7), and rewrite their `Notes` as "Unblocked 2026-12-04: decision recorded"; keep Blocked, with a corrected note, where another blocker remains (step 3: Writer, event contract and emission client; step 5: the intent gate and mapping rows, the transport field having landed in `491371c1b`). Set Blocker Log rows 1, 2 and 4 to `Yes` with `2026-12-04`, and row 5 to `Yes` with `2026-12-04` noting the transport field landed; leave row 3.

### Method
- Edit with the Edit tool, one block at a time; read each block first with `sed -n` over the measured range. Do not run a formatter over the file.
- Keep the 22 `## ` headings and the `Implementation Target Files` row order and `File Path` cells unchanged.

### Details
- Do not touch `UNK-05`, `UNK-06`, `UNK-07` of the target.
- Do not edit any file other than the target. The product docs and code named in `UNK-01` stay for the target's own procedures.

## Compatibility considerations
N/A: a Plan document with no importers; the only consumers are the plan checkers and `plan-to-implementation-procedure`.

## Security considerations
N/A: no code, configuration, or credential is involved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_workitem_structure.py --file plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` reports no new finding.
- `rg -n "Needs confirmation" plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` lists no row blocked by `UNK-01` to `UNK-04` or by the transport-field claim.
- `rg -n "\| UNK-0[1-4] " plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` shows four `Closed 2026-12-04` rows ending in `False`.
- `git diff -U0 -- plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` shows no change to the first column of the `Implementation Target Files` rows (same files, same order).
- `uv run python tools/check_plan_target_overlaps.py` and `uv run python tools/run_validation_gates.py` pass (run `git add -N` first for new files).

## Completion criteria
- Four `UNK` rows closed with date, decider, and reference; the spelling row names the five sites that change.
- The Freeze status note no longer says the decisions are missing and states that freezing stays with `issue-to-plan` Step 8.
- No target row is `Needs confirmation` for these decisions or the stale transport claim; row order is unchanged.
- Phase notes, Release unit reasons, Execution Status, and Blocker Log carry no wait for an owner decision.

## Out of Scope
- Renaming the value in code, tests, or docs; freezing the target; `UNK-05` to `UNK-07`; any edit to `plans/20261203-092459_auditsql003_audit-emission-migration.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Close `UNK-01` to `UNK-04` and rewrite the Freeze status note in the target Plan | Completed | 20261204-094718 | 20261204-095551 | Files: plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md |
| 2 | Narrow the target table rows and set their Validation Status | N/A | 20261204-094818 | 20261204-094925 | N/A: no test change needed (documentation-only cycle) |
| 3 | Update dependent text: Assumptions, phase checklist items, Release unit reasons | Completed | 20261204-094925 | 20261204-095416 | also updated Requirements, Design, Risks, reference-table and Requirement Traceability rows that presumed an open decision (dependent text beyond the procedure list) |
| 4 | Update Execution Status and Blocker Log of the target Plan | N/A | 20261204-095416 | 20261204-095435 | N/A: no docs/00_index.md task-scope mapping; the only changed file is a plan document |
| 5 | Run the validation commands in Validation plan | Completed | 20261204-095435 | 20261204-095551 | N/A: documentation-only change; replaced by run_validation_gates.py. Stale check clean. Validation plan: check_workitem_structure no finding, run_validation_gates pass, check_plan_target_overlaps no findings, check_plan_citations exit 0, git diff shows no change to the target-table first column; rg Needs confirmation lists only the template vocabulary line. Row 3 of the template mapping maps to this document's row 5 by Description text. Evidence freshness re-verified: the two changed cited plans are the source decision plans; all procedure claims verified against HEAD 4db99c48d (models.py line 85, dispatch.py 257/476/562, test_write_outcome.py line 25, docs quotes 118/127/131, tool_runner.py 121, workflow_engine.py 193/223, commit 491371c1b). record refused: target uncommitted. |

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
- **Requirement ID**: `REQ-001` (spelling), `REQ-002` (membership), `REQ-003` (state), `REQ-004` (storage), `REQ-005` (dependent rows)
- **Source issue**: issues/20261204-072855_auditedec001_write-outcome-vocabulary-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-091340_auditedec001_write-outcome-vocabulary-decision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-093314
- **Related target files**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
