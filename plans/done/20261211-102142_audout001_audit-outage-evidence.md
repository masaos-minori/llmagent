## Goal
- Record, in the audit-store document, the audit-side evidence rule for a Writer outage (NC-011) and the per-call operator resolution step for a no-auto-retry outcome (NC-012) as decided by the maintainer, align the two referring documents by reference, and remove the two resolved inventory entries.

## Priority
Medium

## Scope
- **In-Scope**: the decided evidence rule and outage cases in `docs/41_db/db_10_audit_store.md`; the decided operator step in its runbook; a reference from the write-outcome table of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and from the Reconciliation section of `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`; removal of the NC-011 and NC-012 entries from the inventory once the Resolution Targets are met.
- **Out-of-Scope**: implementing an audit-query-backed reconciler, changing stored outcomes, or rebuilding the store from a source (separate Issue); an operator-resolution audit event (separate Issue); ADR-018, ADR-001, and ADR-012 status edits (the adrstat001 Plan); AAL-021 to AAL-023, AAL-044, NC-015, and the Shell sandbox entries; any code, config, or test change.
- **Dependencies**: Related, not blocking: the adrstat001 Plan states that the Audit Writer is implemented and leaves NC-011 and NC-012 to this Plan; the two touch different files.

## Background
- NC-011 asks what counts as evidence that a write landed when the Audit Writer is unavailable; its Resolution Target is an audit-side evidence rule recorded in `db_10_audit_store.md`. NC-012 asks for the per-call operator step that resolves a no-auto-retry outcome; it is blocked by NC-011 (`governance_03` lines 380-430).
- The maintainer decided both on 2026-12-11 (recorded in the Issue's Decision section): only a completion record shows a write landed; an intent record alone and an absent record prove nothing; the outage cases, the mapping to the existing reconcile vocabulary (`evidence_found`, `no_evidence`, `ambiguous`, `unverifiable`), and the operator step are fixed there; documentation only.
- Verified in Step 2: the contract carries `operation_id` (one operation across its intent and completion records), `request_id`, `idempotency_key_hash`, and `write_outcome`; the query filter whitelist includes `request_id` and `operation_id`; the file delete and GitHub write paths append an intent record (fail-closed) before the write and a completion record after, while the file write path appends a completion record only and returns `applied_audit_failed` when that append is refused; the store is append-only and no code path rewrites a stored outcome (the ledger's own claim, not re-verified end to end).
- `RECONCILE_OUTCOMES` and the control codes `not_reconcilable` and `reconciler_failed` exist in `scripts/shared/mcp_call_state_contract.py`; only the CI/CD dispatch reconciler is implemented. Declared `reconciliation_policy` values: 39 `not_required`, 15 `local_state`, 10 `external_state`.

## Problem
A reconciliation result is reported with codes whose conditions are undefined for the audit side, and the outcome table names an operator resolution path that no document defines, so two operators can resolve the same call differently.

## Reason for Change
Both entries are open maintainer decisions with no time limit; the decision is now made and the documentation must state it so the inventory entries can be removed.

## Implementation Intent
Write the decided rule once, in the document that owns the event contract, and let the two referring documents point to it. State intent, boundaries, and failure behavior as the docs content policy requires; do not record the approval or its date in `docs/`; remove each inventory entry only when its Resolution Target is met, NC-011 before NC-012.

## Requirements
- `REQ-001`: `db_10_audit_store.md` MUST state that only a completion record (same `operation_id` or `request_id`, `outcome` `ok`, an applied-type `write_outcome`) shows that a write landed, that an intent record alone and the absence of a record prove nothing, and the four Writer-outage cases (intent append refused; completion append refused with the `applied_audit_failed` response as primary evidence; response also lost, `outcome_unknown`; tools with no intent phase).
- `REQ-002`: `db_10_audit_store.md` MUST map the audit-side result to the existing reconcile vocabulary (`evidence_found`, `no_evidence`, `ambiguous`, `unverifiable`), state that no result authorizes re-execution, and define `not_reconcilable` and `reconciler_failed` in audit-side terms.
- `REQ-003`: The operator runbook of `db_10_audit_store.md` MUST state the per-call step: look up the record by `request_id` or `operation_id`, classify it, check the target by the tool's `reconciliation_policy` when no completion exists, accept an applied state without retry, replay only after the target is confirmed not applied, and record the resolution outside the audit store because the store is append-only.
- `REQ-004`: `mcp_02_03_audit-logging-and-errors.md` and `db_09_mcp_dedup_and_execution_snapshot.md` MUST refer to the db_10 rule and step instead of restating them, and no document MAY name a resolution path that another document does not define.
- `REQ-005`: The NC-011 and NC-012 inventory entries MUST be removed once REQ-001 to REQ-004 hold, and no remaining document MAY cite either ID.
- `REQ-006`: The edits MUST NOT write the approval, an approver, or a date into `docs/`, and the documentation gates MUST pass.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_10_audit_store.md` | Add the audit-side evidence rule for a Writer outage and the per-call operator resolution step, as behavior and boundaries only | The document owns the event contract and the operator runbook, which names no per-call step and no outage evidence rule | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | Event contract section lines 59-125 (`operation_id`, `request_id`, `write_outcome`); capacity fail-closed rule line 209; retention protection line 297; operator runbook lines 220-256 (checked in Step 2) | N/A: documentation-only; checkers listed in Validation plan | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Replace "resolved by an operator" in the write-outcome table with a reference to the db_10 step, without restating it | The outcome table names an operator resolution path that no document defines | REQ-004; AC-3 | Row `applied_audit_failed` at line 130 (checked in Step 2) | N/A: documentation-only | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Add a pointer from the Reconciliation section to the db_10 rule for the audit side | The section states that a ledger transition proves ledger state only and names no audit-side evidence | REQ-004; AC-3 | `### Reconciliation` section, lines 239-260 (checked in Step 2) | N/A: documentation-only | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Remove the NC-011 and NC-012 inventory entries once their Resolution Targets are met | Both entries are open and their Resolution Targets are met by rows 1 to 3 | REQ-005; AC-4 | `#### NC-011` (line 380) and `#### NC-012` (line 408); no other document cites either ID outside work-item files (`rg`, checked in Step 3) | N/A: documentation-only | Verified |

Verification record (20261212): the four rows landed in commit `f3286249f` (2026-12-11) before this
Plan was read from the work list, and the audout001 Issue is archived in `issues/done/`. Every
acceptance criterion was re-verified against the current tree and holds:

- AC-1 and AC-2: `docs/41_db/db_10_audit_store.md` carries `### Writer outage evidence` (line 220)
  with the four outage cases, the `evidence_found` / `no_evidence` / `ambiguous` / `unverifiable`
  mapping, the "no result authorizes re-execution" rule, and the `not_reconcilable` /
  `reconciler_failed` definitions; `#### Per-call resolution after a Writer outage` (line 283) inside
  `### Operator resolution runbook` carries all five steps of REQ-003 in order.
- AC-3: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 132 links
  `db_10_audit_store.md#per-call-resolution-after-a-writer-outage`; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
  line 256 links `db_10_audit_store.md#writer-outage-evidence`; `rg "resolved by an operator" docs`
  matches only the db_10 definition (line 285) and that referring row.
- AC-4: the inventory holds no `NC-011` or `NC-012` entry (its `#### NC-` headings run
  NC-003, NC-006 to NC-010, NC-013 to NC-015, NC-021) and `rg "NC-011|NC-012" docs` has no match.
- AC-5: `check_issue_inventory_conformance.py`, `python -m tools.check_known_deviation_sync`, and
  `check_docs_content_policy.py --strict` all exit 0; the landed sections contain no approval,
  approver, or decision date.
- Background counts re-measured 20261212: `reconciliation_policy` declarations are 39
  `not_required`, 15 `local_state`, 10 `external_state` (unchanged).

No implementation procedure is generated for this Plan: there is no remaining change to describe.

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_call_state_contract.py` | Defines `RECONCILE_OUTCOMES` (`evidence_found`, `no_evidence`, `ambiguous`, `unverifiable`) and the control codes `not_reconcilable` and `reconciler_failed` | REQ-002 |
| `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | The only implemented reconciler; shows the outcome mapping the audit-side rule aligns with | REQ-002 |
| `scripts/mcp_servers/audit.py` | `build_event` and the per-call emission guard that carry `operation_id`, `request_id`, and `write_outcome` | REQ-001 |
| `scripts/mcp_servers/file/delete_service.py` | Intent-then-completion ordering with fail-closed intent | REQ-001 |
| `scripts/mcp_servers/file/write_service.py` | Completion-only record and the `applied_audit_failed` return | REQ-001 |
| `scripts/mcp_servers/github/github_service_security.py` | Intent and completion phases of GitHub writes | REQ-001 |
| `scripts/audit_store/maintenance_query.py` | The query filter columns include `request_id` and `operation_id` | REQ-003 |
| `scripts/shared/write_outcome.py` | The write-outcome vocabulary the rule reads | REQ-001 |
| `docs/22_mcp/mcp_06_05_reading-audit-logs.md` | States the query command the operator step uses | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): `db_10_audit_store.md` states the evidence rule, the four outage cases, and the mapping to the reconcile vocabulary.
- AC-2 (REQ-003): `db_10_audit_store.md` states the per-call operator step and what it resolves against when the audit record is missing.
- AC-3 (REQ-004): the outcome table and the Reconciliation section refer to the db_10 rule; `rg "resolved by an operator" docs` finds no path that is undefined.
- AC-4 (REQ-005): `rg "NC-011|NC-012" docs` finds no match; the inventory loses exactly those two entries.
- AC-5 (REQ-006): `uv run python tools/run_validation_gates.py`, `uv run python tools/check_issue_inventory_conformance.py`, and `uv run python -m tools.check_known_deviation_sync` report no new finding, and `docs/` contains no approval statement for this decision.

## Tests
- Documentation consistency checks only (no behavior change): the checkers of AC-5 with commands and exit codes recorded (REQ-006).
- Manual comparison of each rule statement with the contract fields, `scripts/shared/mcp_call_state_contract.py`, and the intent and completion ordering of the file delete, file write, and GitHub write paths (REQ-001, REQ-002).
- `rg "NC-011|NC-012" docs` and `rg "resolved by an operator" docs` (REQ-004, REQ-005).

## Documentation Impact
`docs/41_db/db_10_audit_store.md` gains the evidence rule and the per-call operator step (failure behavior, operational notes); the two referring documents gain references; the inventory loses NC-011 and NC-012. Target documents are located through `docs/00_index.md`'s "Document References by Task" table. No decision or approval text is written into `docs/`.

## Assumptions
- The maintainer's decision is the instruction of 2026-12-11 recorded in the Issue's Decision section; it is not an approval record and is not copied into the documents.
- The four outage cases and the operator step state only what the code shows: the intent-before-write ordering applies to the file delete and GitHub write paths, the file write path has a completion record only, and git and shell have no intent phase (`rg intent scripts/mcp_servers`).
- The statement that no code path rewrites a stored outcome is taken from the ledger text and from the store's append-only design; the documents state it as the store's property, not as a code audit.
- The adrstat001 Plan leaves NC-011 and NC-012 to this Plan; the documents differ, so the edits do not overlap.
- Compatible overlap on `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` with the gitreview003 and gitreview005 Plans: they edit the details-key table (`termination_result`) and the audit-write failure policy paragraph; this Plan edits only the `applied_audit_failed` row of the write-outcome table. Re-read the file before editing.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How often a Writer outage coincides with a tool that has no intent phase (file write, git, shell) | No operational data | None needed; the rule states that a completion record is the only evidence for those tools | False |
| UNK-02 | Whether the two follow-up Issues the landing filed (`plans/20261212-142431_audout002_audit-backed-reconciler.md`, `plans/20261212-180559_audout003_operator-resolution-audit-event.md`) stay separate from this Plan's scope | Open plans exist for both | Out-of-Scope by this Plan's Scope section; they are executed as their own Plans | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_10_audit_store.md` | Modify | Medium: owner of the event contract; referenced by the audit and MCP documents | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low | 17 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium: inventory parsed by `check_known_deviation_sync` and `check_issue_inventory_conformance` | 66 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (4 target files; classified Path B by the more-than-three-files criterion although all are documentation), decided in Step 3. Architecture, dependency, and operational analyses do not apply to a documentation-only change; the dependency check is the reference list and the `rg` search for NC-011 and NC-012 (only the inventory cites them). Python quality baseline: `N/A: no Python target`; diff-cover: `N/A: no scripts/ change`.
- Placement: the evidence rule goes under the event contract area of `db_10_audit_store.md` as its own subsection, the operator step in the existing `### Operator resolution runbook`, so the document stays the single owner; the two referring documents get one sentence each and a link.
- Outage cases (state of the audit trail → what it proves): intent refused → the write did not start (tools with an intent phase); completion refused → the write landed, evidence is the caller's `applied_audit_failed` response; response also lost → `outcome_unknown`; no intent phase → a completion record is the only evidence.
- Vocabulary mapping: completion with an applied-type outcome → `evidence_found`; intent only or no record → `no_evidence`; conflicting completions for one operation → `ambiguous`; query not possible → `unverifiable`. No result authorizes re-execution (consistent with db_09).
- Consumer scan: no symbol or schema changes; the inventory entries are cited only by the inventory itself. Predictable fallout: no tool added or removed, no covered instruction file gains text, no pinned count; `docs/` size gate: `db_10_audit_store.md` is 27095 bytes against the 65536-byte limit — not affected.
- Historical analysis: see Affected areas.

## Implementation steps
1. **Phase 1: Evidence rule and operator step**
   - [ ] Add the outage evidence rule (evidence of effect, outage cases, mapping to the reconcile vocabulary) and the per-call operator step to the audit-store document (REQ-001, REQ-002, REQ-003; `docs/41_db/db_10_audit_store.md`)
2. **Phase 2: Outcome table reference**
   - [ ] Replace the unspecific operator wording with a reference to the db_10 step (REQ-004; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`)
3. **Phase 3: Dedup snapshot pointer**
   - [ ] Point the Reconciliation section at the audit-side rule (REQ-004; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`)
4. **Phase 4: Inventory cleanup**
   - [ ] Remove the NC-011 and NC-012 entries and any now-dangling reference (REQ-005; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
5. **Phase 5: Verification**
   - [ ] Run the documentation gates, `uv run python tools/check_issue_inventory_conformance.py`, and `uv run python -m tools.check_known_deviation_sync` (REQ-006; `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| The four documents | Documentation consistency | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_issue_inventory_conformance.py`; `uv run python -m tools.check_known_deviation_sync`; `uv run python tools/check_docs_content_policy.py --strict` | Exit 0, no new finding |
| The four documents | Search | `rg "NC-011|NC-012" docs`; `rg "resolved by an operator" docs` | No dangling reference |

## Risks
- **Risk**: the written rule over-claims what the code proves (for example for tools without an intent phase) → **Mitigation**: the rule states only the per-tool-class facts verified in Step 2 and says a completion record is the only evidence where no intent phase exists.
- **Risk**: the removal of NC-011 and NC-012 leaves a dangling reference or breaks the inventory counts → **Mitigation**: `rg` for both IDs and `check_issue_inventory_conformance.py` run in Phase 5; NC-011 is removed before NC-012.
- **Risk**: the docs restate implementation detail the content policy forbids → **Mitigation**: state intent, boundaries, and failure behavior; reference `scripts/shared/mcp_call_state_contract.py` by name only; `check_docs_content_policy.py --strict` runs.
- **Risk**: the decision text leaks into `docs/` as an approval claim → **Mitigation**: REQ-006 and AC-5 forbid it; the record stays in the Issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Add the evidence rule and the operator step to `docs/41_db/db_10_audit_store.md` | Completed | — | 20261212 | Verified landed in `f3286249f` (2026-12-11): `### Writer outage evidence` at line 220, `#### Per-call resolution after a Writer outage` at line 283 |
| 2 | Refer to the rule from `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Completed | — | 20261212 | Verified landed in `f3286249f`: line 132 links the db_10 per-call step |
| 3 | Refer to the rule from `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Completed | — | 20261212 | Verified landed in `f3286249f`: line 256 links the db_10 rule |
| 4 | Remove NC-011 and NC-012 from `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Completed | — | 20261212 | Verified landed in `f3286249f` (53 lines removed); `rg "NC-011|NC-012" docs` finds no match |
| 5 | Verification: documentation gates and inventory checks | Completed | — | 20261212 | `check_issue_inventory_conformance.py`, `python -m tools.check_known_deviation_sync`, and `check_docs_content_policy.py --strict` all exit 0 (20261212) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-143551_audout001_audit-outage-evidence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-102142
- **Evidence revision**: 5d742e1904db93c1f1f44ce921ef3f30b92d69ac
- **Related target files**: `docs/41_db/db_10_audit_store.md`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Decision (evidence of effect, outage cases); Background | `docs/41_db/db_10_audit_store.md` | 1, 5 | AC-1, AC-2 | Manual comparison with the contract and write paths | Confirmed by repository evidence |
| REQ-002 | Issue Decision (mapping to the reconcile vocabulary) | `docs/41_db/db_10_audit_store.md` | 1, 5 | AC-1, AC-2 | Manual comparison with `mcp_call_state_contract.py` | Confirmed by repository evidence |
| REQ-003 | Issue Decision (operator step); NC-012 | `docs/41_db/db_10_audit_store.md` | 1, 5 | AC-1, AC-2 | Manual comparison with `reconciliation_policy` declarations | Explicit in issue |
| REQ-004 | Issue Required Changes 3 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 2, 5 | AC-3 | `rg "resolved by an operator" docs` | Explicit in issue |
| REQ-004 | Issue Required Changes 3 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 3, 5 | AC-3 | `rg "resolved by an operator" docs` | Explicit in issue |
| REQ-005 | Issue Required Changes 4 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 4, 5 | AC-4 | `rg "NC-011|NC-012" docs`; `check_issue_inventory_conformance.py` | Explicit in issue |
