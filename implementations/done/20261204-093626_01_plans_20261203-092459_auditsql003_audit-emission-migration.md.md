## Goal
- Record the owner decision of 2026-12-04 on the File write dedicated-audit policy in `plans/20261203-092459_auditsql003_audit-emission-migration.md` and close its `UNK-02` and the freeze blocker it causes (`REQ-001` decision record, `REQ-002` classification, `REQ-003` dependent text, `REQ-004` failed-append test requirement, `REQ-005` health impact). Record only; no code, test, or product-doc file changes.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one file `plans/20261203-092459_auditsql003_audit-emission-migration.md`, edited in place without reordering or removing any row of its `Implementation Target Files` table and without touching the REQ-016, AC-16, `UNK-07`, ADR-018, and `mcp_06_10` additions made the same day.
- Source plan: `plans/20261204-091542_auditedec002_file-write-audit-policy.md` (`REQ-001` to `REQ-005`).

## Assumptions
- The 2026-12-04 session statement of the repository owner is the maintainer statement that `rules/coding.md` Explicit sign-off gates requires (decider: repository owner; reference: session statement of 2026-12-04 through the question dialog). The health mapping `unavailable` for a failed dedicated-file append was confirmed by the owner the same day (`UNK-01` of the source plan).
- Step 3a of this cycle re-measured the target after the READ-tool additions of 2026-12-04 and corrected the source plan: the Scope of the target names no `UNK-02`; the places that name it as open, measured at lines 157-161, 358-362, 371, 553, 618, 660-661, 673, and 686 of the target, are the Freeze status note, the Assumptions bullet, the `UNK-02` row, Phase 2, the Unit A release-unit reason, the Risks bullet, the Execution Status step 2 note, and the Blocker Log row.
- The archived policy issue (its file name contains `filemcp005`, under `issues/done/`) is cited as the open decision source in the Freeze status note, the Assumptions bullet, the Resolution Path of the `UNK-02` row, and the Blocker Log row of the target. Re-run `rg -n "UNK-02|filemcp005" <target>` before editing; shifted lines are not a defect.
- The `write_service.py` row has no validation line of its own; the failed-append test requirement goes into its `Related Tests` cell and the `MCP consumers` line of the target's Validation plan.
- No overlap with the Frozen plan `plans/done/20261204-091340_auditedec001_write-outcome-vocabulary-decision.md` (archived; its procedure edits `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`); `tools/check_plan_target_overlaps.py` reports no finding.

## Design decisions
- The decision record lives in the target Plan's own `UNK-02` row and Blocker Log (`rules/coding.md` Explicit sign-off gates, preferred channel); no governance ledger entry is added and `NC-004` is not closed, because its remaining question, the audit query interface, belongs to Plan `auditsql005`.
- The target stays `Draft`: after `UNK-02` closes the remaining wait is the naming decisions of Plan `auditsql004` (Blocker Log row 4); freezing stays with `issue-to-plan` Step 8.

## Alternatives considered
N/A: the decision and its health mapping are given by the owner.

## Implementation
### Target file
`plans/20261203-092459_auditsql003_audit-emission-migration.md`

### Procedure
1. `UNK-02` row (`REQ-001`, `REQ-002`, `REQ-005`): rewrite it as `Closed 2026-12-04` with `Blocking? = False`:
   - Description: the File write dedicated audit log is mandatory audit evidence under the fail-closed policy, written through the single client to `audit.sqlite`; it is not non-evidence observability, so no second destination exists (ADR-018 INV-06, Fallback Policy).
   - `write_service.py` cannot report success when the append fails: it reports the `applied_audit_failed` outcome (a member of `NO_AUTO_RETRY_OUTCOMES`, so no automatic retry), as `delete_service.py` already does (`delete_service.py` lines 163-165 and 176-184); the decision sits inside INV-04 and INV-06 and does not narrow them.
   - Health: a dedicated-file failure is reported as `unavailable` for the audit capability; `UNK-05` still decides the field and its name.
   - Evidence and Resolution Path cells: the owner approval of 2026-12-04 (decider: repository owner; reference: session statement of 2026-12-04); `NC-004` stays open for the query interface owned by Plan `auditsql005`.
2. Freeze status note (`REQ-003`): remove the sentence that `UNK-02` remains `True` and that the table cannot be `Frozen` until it closes; state that `UNK-01`, `UNK-02` (2026-12-04), and `UNK-03` are closed, that every row is `Verified`, and that the table stays `Draft` until `issue-to-plan` Step 8 re-validates it after the Plan `auditsql004` naming decisions are frozen. Do not set it to `Frozen`.
3. Assumptions bullet (`REQ-003`): replace the "open owner decision recorded in `issues/20261130-093457_filemcp005_audit-docs-write-policy.md`" bullet with the decision: mandatory fail-closed evidence, inside INV-04 and INV-06, decided 2026-12-04; the archived issue recorded no approval and is not a source.
4. Phase 2 heading and Unit A reason (`REQ-003`): drop "gated on UNK-02" from the Phase 2 line and from the Unit A `Reason`, keeping "`UNK-01` and `UNK-03` closed" and adding that `UNK-02` closed 2026-12-04.
5. Risks bullet (`REQ-003`): in the "client is in a package whose contract exists only on paper" risk, remove "until `UNK-02` closes and" so the Plan stays `Draft` only until the naming decisions owned by issue 004 are frozen.
6. Execution Status and Blocker Log (`REQ-003`): rewrite the step 2 `Notes` as `UNK-01, UNK-02 (2026-12-04), and UNK-03 closed`; keep step 2 `Pending` (no status change). In the Blocker Log, set the `UNK-02` row `Resolved` to `Yes` with `2026-12-04, owner approval recorded in UNK-02`, and replace the archived issue path in its description with the decision summary.
7. `write_service.py` row and Validation plan (`REQ-004`): in the `Related Tests` cell of the `scripts/mcp_servers/file/write_service.py` row, name the new failed-append test (an append failure returns `applied_audit_failed` and never success) in `tests/mcp_servers/file/test_file_server_audit_records.py`; in the `MCP consumers` line of the Validation plan add that `tests/mcp_servers/file/test_delete_service.py` stays green and the failed-append test passes. Do not add or reorder rows.
8. Stale path sweep (`REQ-003`): after steps 1-7, `rg -n "filemcp005" <target>` must report no remaining use as an open decision source.

### Method
- Edit with the Edit tool, one block at a time; read each block first with `sed -n` over the measured range. Do not run a formatter over the file.
- Keep the 22 `## ` headings, the `Implementation Target Files` row order, and every `File Path` cell unchanged.
- Use `uv run python tools/manage_workitem_stage.py set-step-status` only if a step status must change; here none does.

### Details
- Do not touch `UNK-01`, `UNK-03`, `UNK-04`, `UNK-05`, `UNK-06`, `UNK-07`, REQ-016, AC-16, or the ADR-018 and `mcp_06_10` rows.
- Do not edit any file other than the target. The failed-append test, the write-service change, and the audit docs stay for the target's own procedures.

## Compatibility considerations
N/A: a Plan document with no importers; the only consumers are the plan checkers and `plan-to-implementation-procedure`.

## Security considerations
N/A: no code, configuration, or credential is involved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_workitem_structure.py --file plans/20261203-092459_auditsql003_audit-emission-migration.md` reports no new finding.
- `rg -n "UNK-02" plans/20261203-092459_auditsql003_audit-emission-migration.md`: every hit reads closed; no "gated on UNK-02" and no "remains `True`" remain.
- `rg -n "filemcp005" plans/20261203-092459_auditsql003_audit-emission-migration.md`: no hit names the archived issue as an open decision source.
- `git diff -U0 -- plans/20261203-092459_auditsql003_audit-emission-migration.md` shows no change to the first column of the `Implementation Target Files` rows (same files, same order).
- `uv run python tools/check_plan_target_overlaps.py` and `uv run python tools/run_validation_gates.py` pass.

## Completion criteria
- `UNK-02` reads `Closed 2026-12-04`, `False`, cites decider and reference, states that `write_service` cannot report success on a failed append and reports `applied_audit_failed`, and states that `NC-004` stays open.
- No text of the target names `UNK-02` as open or gates a phase on it; the Blocker Log row is resolved with the date; the archived issue path is no longer an open decision source.
- The `write_service.py` row's `Related Tests` cell and the Validation plan name the failed-append test; the health impact points to `UNK-05` for the field name; row order is unchanged.

## Out of Scope
- Implementing the client append, the write-service change, or the failed-append test; freezing the target; the audit docs and the `NC-004` evidence edit (target rows owned by `plans/20261203-092459_auditsql003_audit-emission-migration.md` Phase 8); any edit to `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Close `UNK-02` and rewrite the Freeze status note, Assumptions bullet, and Risks bullet in the target Plan | Completed | — | 20261204-100027 | Step 1 gated check passed at cycle start: source plan ready, no Gated marker. Freshness: 2 changed citations are the two plan docs this cycle and procedure 1 edits; all claims re-verified at HEAD 4db99c48d (measured lines 157-161/358-362/371/553/618/660-661/673/686 confirmed, delete_service.py 163-165/176-184, write_service.py 134/146, NC-004 open for the query interface, ADR-018 INV-04/INV-06, archived issue under issues/done/). record refused: target uncommitted. No correction needed in the procedure. Files: plans/20261203-092459_auditsql003_audit-emission-migration.md |
| 2 | Drop the `UNK-02` gate from Phase 2, the Unit A reason, the Execution Status note, and the Blocker Log | N/A | — | — | N/A: no test change needed (documentation-only cycle) |
| 3 | Record the failed-append test requirement in the `write_service.py` row and the Validation plan | Completed | 20261204-100027 | 20261204-100036 | Validation plan: check_workitem_structure no finding; every UNK-02 hit reads closed and no 'gated on UNK-02' or 'remains True' remains; rg filemcp005 reports no open-decision-source hit; git diff -U0 shows no change to the target-table first column; check_plan_target_overlaps and run_validation_gates pass; check_plan_citations exit 0. Row 3 of the template mapping maps to this document's row 4 by Description text; rows 1,2,3 of this document map to the template rows 1,2,3. Row order and the 22 headings unchanged. |
| 4 | Run the validation commands in Validation plan | N/A | — | — | N/A: no docs/00_index.md task-scope mapping; the only changed file is a plan document |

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
- **Requirement ID**: `REQ-001` (decision record), `REQ-002` (classification), `REQ-003` (dependent text), `REQ-004` (failed-append test requirement), `REQ-005` (health impact)
- **Source issue**: issues/20261204-073050_auditedec002_file-write-audit-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-091542_auditedec002_file-write-audit-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-093626
- **Related target files**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
