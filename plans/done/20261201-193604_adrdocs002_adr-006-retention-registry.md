# Plan: docs(adr-006): synchronize retention-registry decisions and clarify Known Deviations

## Goal
- Remove the obsolete unapproved-registry statements from ADR-006 Decision Detail 18, replace the satisfied Review Trigger with a future-change trigger, and make the empty `Known Deviations` section explicit, all traceable to the recorded 2026-11-29 approval.

## Priority
High

## Scope
- **In-Scope**: Decision Detail 18 (line 90), the Review Triggers line (line 334), the `## Known Deviations` section (line 320), and editorial consistency fixes in those passages of `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`.
- **Out-of-Scope**: modifying the registry schema, retention eligibility, or purge behavior; resolving the replay-start open decision and adding the missing INV-17 test; approving pending amendments; defining EventBus producers or consumers.
- **Dependencies**: `N/A: none`. Sequencing note: this Plan blocks `adrdocs004` (ADR Index summary), which must be updated from the corrected source ADR.

## Background
Line 90 ends with "The model of that persistent source (a consumer registry) is not yet approved; this is an open owner decision, and no purge may run until it is approved." The Current Decision Approval at line 361 (given 2026-11-29, recorded as AAL-042 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` line 644, approver masaos-minori, approved) covers Decision Detail 18, the acknowledgement and decommission clause of Decision Detail 19 and INV-19, and the dedicated-task wording of Decision Detail 20 and INV-22. INV-19 (line 215), Decision Detail 19 (line 91), and the Verification row (line 278) already rely on the approved registry. The Review Trigger at line 334 waits for an approval that has been given. `## Known Deviations` (line 320) is empty while other ADRs write "Not applicable" there (confirmed for `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` line 230 and `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` line 281, both prose form).

## Problem
The ADR contradicts itself on whether the registry is approved; an implementer reading line 90 would conclude purge must not run, the opposite of the approved contract. The empty `Known Deviations` section reads as an omission.

## Reason for Change
Both defects concern the current status and classification of the same ADR; the obsolete sentence contradicts the recorded approval. Priority High per the issue.

## Implementation Intent
- Rewrite the end of Decision Detail 18 to state the approved contract (registry table shape, registration at first successful ACK, ADMIN decommission, legal hold blocks purge, non-substitutes), taking each statement only from the approval at line 361, INV-19, and Decision Detail 19.
- Replace the Review Trigger at line 334 with a future-change trigger.
- Replace the empty `Known Deviations` with the issue's given "Not applicable." text, written as a prose paragraph (corpus prose form), not as a top-level bullet.

## Requirements
- `REQ-001`: Rewrite the end of Decision Detail 18 to the approved contract, with every sentence traceable to the approval at line 361, INV-19, or Decision Detail 19; add nothing beyond them.
- `REQ-002`: Remove the statements that the model is unapproved, that ownership is an open owner decision, and that purge is prohibited until approval. A Step 2 search (`rg`, case-insensitive) found these wordings only at line 90, so no other Decision Detail repeats them.
- `REQ-003`: Replace the Review Trigger at line 334 with a future-change trigger covering changes to the registry shape, registration timing, decommission procedures, legal-hold semantics, or ownership boundaries, keeping the "retention rules or capacity thresholds change" part.
- `REQ-004`: Replace the empty `Known Deviations` with the issue's "Not applicable." text, keeping the heading and position; write it in prose form so `tools/check_known_deviation_sync.py` does not treat it as a bullet needing a Known Issue ID.
- `REQ-005`: Fix spelling, punctuation, capitalization, and hyphenation in the edited passages; use `retention participant` and `retention-participant registry` consistently.
- `REQ-006`: Preserve invariant IDs, test paths, table structure, approval dates, and front matter; run the ADR checkers and report results. Corrected understanding from tool source: `tools/check_adr_preservation.py` ERRORs on any `## Known Deviations` text change (`_ERROR_SECTIONS`, `tools/check_adr_preservation.py:86`, comparison at `:257-259`), so `REQ-004`'s addition will report an ERROR by design; the Decision Detail 18 rewrite is a WARNING (`_WARNING_SECTIONS`, `:87-88`) requiring the sentence-level mapping to the recorded approval. The implementer runs the tool, reports the findings, and stops if the gate requires an approval, per the issue's instruction.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b validation passed for every row; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify: rewrite the end of Decision Detail 18 (`:90`), replace the Review Trigger line (`:334`), fill `## Known Deviations` (`:320`) in prose form, editorial fixes in the edited passages | Contradicts the recorded 2026-11-29 approval (`:361`); the satisfied Review Trigger (`:334`) and the empty Known Deviations (`:320`) misstate the current status | `REQ-001`–`REQ-006` / `AC-001`–`AC-006` | Line 90 contains the obsolete statements (checked in Step 2); approval at line 361 covers DD-18/DD-19/INV-19/DD-20/INV-22 with the AAL-042 entry at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:644` recorded as approved 2026-11-29 (checked in Step 2); Review Trigger at line 334 and empty Known Deviations at line 320 confirmed (checked in Step 2); `rg` found the obsolete wordings only at line 90 (checked in Step 2); `tools/check_adr_preservation.py:86,257` ERROR categories and `:87,260` WARNING categories confirmed from tool source (checked in Step 6) | `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_replay_floor.py`, `tests/eventbus/test_eventbus_health.py` (cited by the Verification rows; reference only, not run or changed) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The AAL-042 entry (`:644-651`) is the approved source text for the Decision Detail 18 rewrite | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` / `REQ-001` |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Confirms the corpus prose form for an explicit non-applicable Known Deviations statement (`:230`) | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` / `REQ-004` |
| `tools/check_adr_preservation.py` | Gate-behavior evidence for `REQ-006`: Known Deviations text change is ERROR, Decision text change is WARNING with sentence-level mapping | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` / `REQ-006` |

## Acceptance Criteria
- `AC-001`: ADR-006 no longer says the registry is unapproved or that purge is blocked pending approval (`REQ-001`, `REQ-002`).
- `AC-002`: Decision Details, INV-19, the Verification row, and the Approval Record describe the same approved contract (`REQ-001`).
- `AC-003`: The approval-based Review Trigger is replaced by a future-change trigger (`REQ-003`).
- `AC-004`: `Known Deviations` is not empty, and no open decision, gap, or pending approval is classified as a deviation (`REQ-004`).
- `AC-005`: No pending approval entry changed, and no retention behavior was invented (`REQ-001`, `REQ-006`).
- `AC-006`: The Markdown stays valid; `tools/check_adr_structure.py` and `tools/check_known_deviation_sync.py` pass; `tools/check_adr_preservation.py` findings are reported with the sentence-level mapping, stopping if it requires an approval for the Known Deviations addition (`REQ-006`).

## Tests
- `T-001`: Search for `not yet approved`, `open owner decision`, `no purge may run until`, and equivalent wording; none remains (`REQ-002`).
- `T-002`: Compare the revised Decision Detail 18 with INV-19 and the 2026-11-29 Approval Record; review the Replay Contract, Verification, Approval Record, and Known Deviations sections together (`REQ-001`).
- `T-003`: Run `tools/check_adr_structure.py`, `tools/check_known_deviation_sync.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py`; report each result (`REQ-006`).

## Documentation Impact
N/A: this Plan's target file is itself the documentation change; no other document requires updating (the ADR Index is updated by the `adrdocs004` issue).

## Assumptions
- The issue's given `Known Deviations` wording is used as given (`Explicit in issue`), written as a prose paragraph in the corpus form.
- No new approval is assumed for the Decision Detail 18 rewrite because it restates an approval already recorded (`AC-005`); the preservation gate is run to confirm this at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/check_adr_preservation.py` accepts the rewritten Decision Detail 18 or requires a recorded approval | None remaining: tool source `tools/check_adr_preservation.py:86,257` (Known Deviations change = ERROR) and `:87,260` (Decision change = WARNING with sentence-level mapping). The rewrite passes as WARNING with the mapping to the AAL-042 approval; the `REQ-004` Known Deviations addition is an expected ERROR at pre-commit comparison and must be reported, not passed silently | Resolved from tool source (checked in Step 6); confirm by running the tool at implementation time per the issue's instruction | False |
| UNK-02 | Whether the `Known Deviations` text must be a bullet or prose to satisfy `tools/check_known_deviation_sync.py` | None remaining: `tools/check_known_deviation_sync.py` docstring (`:23-24`, `:121`) — a top-level bullet must cite a Known Issue ID; the `- Not applicable` bullet form and the corpus prose form are accepted | Resolved: write as prose (checked in Step 6); confirmed by running the tool at implementation time | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Status-alignment wording change only; every new sentence maps to one approved statement (AAL-042, INV-19, Decision Detail 19). No retention behavior, schema, or eligibility rule is invented or changed. No design decision is left open.

## Implementation steps
1. **Phase 1: Rewrite Decision Detail 18** (REQ-001, REQ-002; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Replace the last sentence of Decision Detail 18 with the approved contract; each sentence traceable to line 361, INV-19, or Decision Detail 19 (`REQ-001`, `REQ-002`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`).
2. **Phase 2: Replace the Review Trigger** (REQ-003; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Replace the line at `:334` with the future-change trigger, keeping the retention-rules/capacity-thresholds part (`REQ-003`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`).
3. **Phase 3: Fill Known Deviations** (REQ-004; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Add the issue's "Not applicable." text under the heading at `:320` as a prose paragraph (`REQ-004`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`).
4. **Phase 4: Editorial pass** (REQ-005; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Fix spelling, punctuation, capitalization, and hyphenation in the edited passages; unify `retention participant` / `retention-participant registry` usage (`REQ-005`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`).
5. **Phase 5: Verification and gate report** (REQ-006; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Run `T-001` searches, `T-002` comparison, and the `T-003` checkers; report each result; stop and report if `tools/check_adr_preservation.py` requires an approval for the Known Deviations addition.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Text search | `rg -i -F "not yet approved\|open owner decision\|no purge may run until" docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | No match remains |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | ADR structure gate | `uv run python tools/check_adr_structure.py` | Pass (exit 0); heading and position preserved |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Known Deviations sync gate | `uv run python tools/check_known_deviation_sync.py` | Pass (exit 0); prose form accepted |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Preservation gate, run deliberately for the record | `uv run python tools/check_adr_preservation.py` | WARNING for the Decision section change with the sentence-level mapping to the recorded approval; ERROR expected for the intentional Known Deviations addition at pre-commit comparison — report it and stop if the gate requires an approval |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | ADR invariant matrix | `uv run python tools/check_adr_invariant_matrix.py` | Pass (exit 0) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Path-keyed gates for the changed docs file | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Risks
- **Risk**: `tools/check_adr_preservation.py` reports an ERROR for the intentional Known Deviations text change (confirmed from tool source), which the issue's "must keep passing" expectation cannot satisfy mechanically → **Mitigation**: run the gate, report the finding with the mapping to the recorded AAL-042 approval, and stop for the owner decision as the issue instructs; do not silently pass it.
- **Risk**: writing the Known Deviations text as a top-level bullet could trip `tools/check_known_deviation_sync.py`'s Known-Issue-ID rule → **Mitigation**: write it as a prose paragraph, matching the corpus form (`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:230`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: rewrite Decision Detail 18 (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`) | Completed | — | 20261202-090956 | executed by procedure 20261201-210404_01 on 2026-12-02 |
| 2 | Phase 2: replace the Review Trigger (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`) | Completed | — | 20261202-090956 | executed by procedure 20261201-210404_01 on 2026-12-02 |
| 3 | Phase 3: fill Known Deviations (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`) | Completed | — | 20261202-090956 | executed by procedure 20261201-210404_01 on 2026-12-02 |
| 4 | Phase 4: editorial pass (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`) | Completed | — | 20261202-090956 | executed by procedure 20261201-210404_01 on 2026-12-02 |
| 5 | Phase 5: verification and gate report (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`) | Completed | — | 20261202-090956 | executed by procedure 20261201-210404_01 on 2026-12-02 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at plan generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-210404_01_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 1,2,3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-174056_adrdocs002_adr-006-retention-registry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-193604
- **Evidence revision**: c1d689fb64408754975cd5d40b3c0475b0d40f5f
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; approval at `:361` and AAL-042 entry (Step 2) | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 1 | AC-001, AC-002, AC-005 | T-002 | Confirmed by repository evidence |
| REQ-002 | Required Changes; `rg` search found the wordings only at `:90` (Step 2) | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 1 | AC-001 | T-001 | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; Review Trigger line `:334` confirmed (Step 2) | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 2 | AC-003 | T-003 | Confirmed by repository evidence |
| REQ-004 | Implementation Intent; empty `## Known Deviations` at `:320`, prose form examples (Step 2/6) | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 3 | AC-004 | T-003 | Confirmed by repository evidence |
| REQ-005 | Required Changes | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 4 | AC-006 | T-003 | Explicit in issue |
| REQ-006 | Constraints; tool-source gate behavior confirmed (Step 6) | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 5 | AC-006 | T-003 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-210404 -->
