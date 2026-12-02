## Goal
- Align ADR-006 with the recorded 2026-11-29 approval: rewrite the end of Decision Detail 18 (`REQ-001`, `REQ-002` — remove the unapproved-registry statements), replace the satisfied Review Trigger with a future-change trigger (`REQ-003`), and make the empty `## Known Deviations` section explicit (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- Three targeted edits in the target file, plus editorial fixes in those passages only (`REQ-005`).
- Verified against current source: Decision Detail 18 ends at line 90 with the unapproved-registry sentence; the Review Trigger bullet is at line 334; `## Known Deviations` is at line 320 and is empty; the Approval Record bullet at line 361 records the 2026-11-29 approval; Decision Detail 19 is at line 91 and INV-19 at line 215, and both already rely on the approved registry; the INV-19 Verification row is at line 278.

## Assumptions
- The AAL-042 entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is the approved source text for the rewrite; every new sentence maps to it, to INV-19, or to Decision Detail 19, and nothing beyond them is added (`REQ-001`).
- Gate behavior, confirmed from tool source before writing this procedure: a `## Known Deviations` text change is an ERROR category, so the `REQ-004` addition is expected to report an ERROR by design and MUST be reported, not passed silently; the Decision Detail 18 rewrite is a WARNING that requires the sentence-level mapping to the recorded approval (`REQ-006`).
- The `## Known Deviations` body is written as a prose paragraph, not a top-level bullet, so the Known-Issue-ID rule does not apply (`REQ-004`).
- Step 2 start conditions: no blocking Unknown, no open dependency (dependency order: `ready`), no Plan-level target overlap.

## Design decisions
- Status-alignment wording only: no retention behavior, schema, eligibility rule, invariant ID, test path, table structure, approval date, or front matter is changed (`REQ-006`).
- The Review Trigger is replaced by a future-change trigger rather than removed, so a later change to the approved model still forces a review (`REQ-003`).

## Alternatives considered
- N/A: status-alignment wording change; no alternative was needed.

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Procedure
1. Replace the last sentence of Decision Detail 18 with the approved contract sentence set (registry table shape, registration at the first successful ACK, ADMIN decommission, legal hold, ownership).
2. Replace the Review Triggers bullet that waits for the registry approval with the future-change trigger, keeping the retention-rules and capacity-thresholds part.
3. Add the `Not applicable.` statement as a prose paragraph under `## Known Deviations`.
4. Fix spelling, punctuation, capitalization, and hyphenation in the edited passages only, and unify `retention participant` and `retention-participant registry` usage (`REQ-005`).

### Method
- One sentence replacement, one line replacement, one paragraph addition; no heading, table, or front-matter change.
- Every added sentence is traceable to the recorded approval, INV-19, or Decision Detail 19; the removed statements are the three named by `REQ-002`.

### Details
- Decision Detail 18 replacement text for its last sentence (inline code kept for the table and column names):

  The model of that persistent source is the approved retention-participant registry table, `retention_participants` (`consumer_id` primary key, `status` `active` or `decommissioned`, EventBus-generated `registered_at` and `updated_at`); a Consumer becomes a participant in the transaction of its first successful ACK, is decommissioned only by the ADMIN-role operation `POST /admin/consumers/{consumer_id}/decommission`, the registry is owned by the Event Bus service owner, and a legal hold is one persisted flag read by the purge query.
- Review Triggers replacement line: `- A change to the retention-participant registry shape, registration timing, decommission procedures, legal-hold semantics, or ownership boundaries, or a change to the retention rules or capacity thresholds`
- `## Known Deviations` body: `Not applicable. No open decision, gap, or pending approval is recorded as a deviation.`

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: Decision Detail 18 ended with the
  unapproved-registry sentence, the Review Triggers bullet was the approval-based one, `## Known Deviations`
  was empty, the 2026-11-29 Current Decision Approval bullet covers Decision Detail 18, Decision Detail 19
  and INV-19 already state the approved contract, and the INV-19 Verification row names participant
  registration at first ACK and decommission. Every position recorded at procedure generation is a
  pre-change position; the edited passages are replaced by this cycle.
- Sentence-level mapping for the Decision WARNING (the gate requires it): table shape maps to the AAL-042
  registry table `retention_participants` and its columns; registration at the first successful ACK maps to
  the AAL-042 registration rule; the ADMIN decommission operation maps to the AAL-042 decommission
  procedure; ownership maps to the AAL-042 ownership clause; the legal-hold flag maps to the AAL-042 legal
  hold clause. Nothing in the replacement adds a claim beyond the recorded approval, and AAL-042's Scope
  names Decision Detail 18, so the WARNING is informational and no new approval is required.
- Gate results as expected and reported, not passed silently: check_adr_preservation.py ERRORs on the
  `## Known Deviations` text change by design; the same run reports the Decision WARNING above.
  check_adr_structure.py, check_known_deviation_sync.py, check_adr_invariant_matrix.py,
  check_docs_quality.py, check_docs_content_policy.py, check_docs_japanese.py, check_adr_authority.py,
  generate_adr_authority.py, check_needs_confirmation_inventory.py, check_workitem_structure.py,
  check_skills_references.py, check_docstrings.py, check_metadata_field_policy.py, and the fast gate set
  pass. Coverage gate: N/A — documentation-only cycle, no test step.
- Assumption falsified and resolved by owner decision on 2026-12-02: check_docs_structure.py failed because
  the target file was exactly at its recorded ceiling, 43021 bytes, and the required wording grew it to
  43591. Per the convention documented in tools/_docs_size_exceptions.py the ceiling was re-recorded at the
  accepted size with a dated comment naming this procedure; the gate passes. The wording was not shortened,
  because the sentence is the approved contract.
- Out-of-scope discrepancy recorded, not changed: the 2026-11-29 approval bullet states that individual
  reviewer names are not recorded, while the governance AAL-042 entry records the approver name and the
  approval date. Approval text is an ERROR category for check_adr_preservation.py and outside this
  procedure's three edits, so the statement stays as it is; a separate decision is needed to align it.
- Step 4 found no editorial defect in the edited passages: "retention participants" is the term defined in
  Decision Detail 18 and "retention-participant registry" names the table, so the usage is already
  consistent; no additional change was made.

## Compatibility considerations
- The ADR Index summary is updated by a separate plan that reads this ADR as its source; no other document changes here.

## Security considerations
- N/A: documentation wording change; no security behavior is affected.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Text search (`T-001`) | `rg -i -F "not yet approved" docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, and the same for `open owner decision` and `no purge may run until` | No match remains (`AC-001`) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Cross-section comparison (`T-002`) | Manual review against INV-19, Decision Detail 19, the Verification row, the Approval Record, and `## Known Deviations` | Same approved contract in every section (`AC-002`, `AC-004`, `AC-005`) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | ADR gates (`T-003`) | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_known_deviation_sync.py`, `uv run python tools/check_adr_invariant_matrix.py` | Pass (exit 0); heading and position preserved |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Preservation gate, run deliberately for the record (`T-003`) | `uv run python tools/check_adr_preservation.py` | WARNING for the Decision change with the sentence-level mapping; ERROR expected for the intentional `## Known Deviations` addition — report it and stop if the gate requires an approval (`AC-006`) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Path-keyed docs gates | `uv run python tools/run_validation_gates.py` (docs rows: `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`) | Pass for all matched rows |

## Completion criteria
- The ADR no longer states that the registry is unapproved or that purge is blocked pending approval (`AC-001`).
- Decision Details, INV-19, the Verification row, and the Approval Record state the same approved contract (`AC-002`).
- The approval-based Review Trigger is replaced by a future-change trigger (`AC-003`).
- `## Known Deviations` is not empty and no open decision, gap, or pending approval is classified as a deviation (`AC-004`).
- No pending approval entry changed and no retention behavior was invented (`AC-005`).
- Markdown stays valid, the structure and sync gates pass, and the preservation findings are reported with the sentence-level mapping (`AC-006`).

## Out of Scope
- The registry schema, retention eligibility, and purge behavior; the replay-start open decision and the missing INV-17 test; pending amendments; EventBus producers and consumers; `docs/10_adr/adr_01_index.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-090901 | 20261202-090901 | the three edits are applied - Decision Detail 18 last sentence replaced with the approved contract sentence set, the approval-based Review Trigger replaced with the future-change trigger, and the Known Deviations statement added as a prose paragraph; no editorial defect found in the edited passages |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` and report each result, including the expected preservation ERROR (docs-only row; no test step) | Completed | 20261202-090901 | 20261202-090901 | the three text searches return no match; ADR structure, known-deviation sync, invariant matrix, docs quality, content policy, japanese pass; check_adr_preservation.py reports the expected ERROR for the Known Deviations change plus the Decision WARNING with the sentence-level mapping to AAL-042 recorded in Verification findings; docs structure first failed at the recorded size ceiling and passes after the ceiling was re-recorded at the accepted size by owner decision; coverage gate N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at procedure generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | Doc Change | Pending | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (rewrite Decision Detail 18 to the approved contract), `REQ-002` (remove the unapproved-registry statements), `REQ-003` (future-change Review Trigger), `REQ-004` (fill `## Known Deviations`), `REQ-005` (editorial consistency), `REQ-006` (preserve invariants and report gate results)
- **Source issue**: issues/20261201-174056_adrdocs002_adr-006-retention-registry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-193604_adrdocs002_adr-006-retention-registry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-210404
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
