## Goal
- Make the withdrawn ADR-010 readable only as history by rewriting its Summary, Context, Decision, Consequences, Invariants framing, Failure Policy, Verification, and Review Triggers as past-tense non-normative record, track the conversion as a Canonical Source Conflict from registration to closure, and remove the one document that still cites ADR-010 as authority for a current claim.

## Priority
Medium

## Scope
- **In-Scope**: past-tense, non-normative rewrite of the ADR-010 body inside its existing section headings; registration of one Canonical Source Conflict entry in the governance Issue and Uncertainty Management document's Part 3 inventory with the 13 fields its Entry Template requires, and its removal with validation evidence after the ADR checkers pass; rewriting the single current-authority citation of ADR-010 found in the RAG system overview so it names the approved ADR-004 fallback prohibition and the configuration-reference rejection rule instead.
- **Out-of-Scope**: replacing the `Withdrawal Reference` line in ADR-010's `### Withdrawal Approval Record` (no durable repository evidence exists for it; the Issue's own unresolved question and its instruction not to invent a reference keep it deferred, tracked as UNK-01 and its companion unknowns issue); reinstating or amending any fallback decision; annotating the individual `INV-01` to `INV-10` statements (forbidden by the `tools/check_adr_preservation.py` invariant-text rule, see Design); adding or renaming an ADR section heading; editing `## Known Deviations`, `## Approval`, or the ADR front matter; any change to `config/adr_authority.toml` (read-only verification).
- **Dependencies**: Coordinate with the two other active Plans that edit the same governance inventory and the ADR index rows for different Known Issues — implement this Plan after them and rebase the governance edits (sequencing note, no ordering dependency). No ordering dependency on another Plan or Issue.
  - **Depends on**: N/A: none

## Background
Verified against master on 2026-11-28 (HEAD 704137d8f):
- Confirmed: `docs/10_adr/adr_02_06_010_rag-fallback.md` has `## Status` = `Withdrawn` (`:26-28`) and a `### Withdrawal Approval Record` (`:286-290`), yet its `## Summary` (`:36`) opens "Canonicalizes the automatic fallback...", `## Context` > Problem states "This ADR therefore governs the delegation code path as a capability that is not currently exercised in production" (`:44`), `## Assumptions` states "the decisions below apply when a process is configured with a non-empty `rag_query_service_url`" (`:57`), and Decision Details 1 to 10 and 12 to 13 (`:68-92`), INV-01 to INV-08 and INV-10 (`:177-186`), and the `## Failure Policy` subsections (`:190-211`) are all present tense.
- Confirmed: a partial conversion already exists, so this Plan extends it rather than starting it — the Status paragraph (`:31-33`) names the passages already written in the past tense (Decision Details 11 and 14, the two identity rows of the failure-outcome table `:90-91`, INV-09 `:186`, one Negative Consequence, and one Review Trigger `:266`), and `## Verification` > Automated Tests (`:226`) already states that no automated test remains for this ADR.
- Partly refuted: the Issue's "remove current `MUST` wording" has no target — the file contains no uppercase `MUST` or `MUST NOT` at all (grep 2026-11-28); the only modal wording is lowercase "must" at `:52`, `:209` (inside a restatement of ADR-004 policy), and `:265`. `tools/check_adr_preservation.py` counts only the uppercase normative keywords, so its keyword-count WARNING cannot be triggered by this Plan.
- Confirmed staleness that makes the present tense actively false: `rag_query_service_url` survives only as a rejected key (`scripts/shared/config_validator.py:94`), and no `ResultSource`, `HttpResultKind`, or `in_process_fallback` symbol exists anywhere under `scripts/` (grep 2026-11-28). INV-01, INV-03, INV-04, INV-06, INV-07, and INV-10 describe components that were removed, which `## Implementation Notes` (`:246`) already records.
- Confirmed: `docs/00_governance/governance_01_documentation-policy.md:284-286` defines `Withdrawn` and states that "present-tense decision wording that survives in it is tracked as a Canonical Source Conflict"; `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 3 (`:426-445`, re-verified 2026-11-29; the positions shifted when the executed adrr004 Plan removed Part 1 entries) holds that inventory, its 13-field Entry Template (`:434`), and the line "No active Canonical Source Conflict items remain" (`:445`).
- Confirmed: the withdrawal reference is not durable — `memo-issue.md` is gitignored (`.gitignore:2` `memo*.md`, untracked), and neither `AAL-013` nor `AAL-002` appears in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, whose recorded approval ids run AAL-003 to AAL-042 with 002 and 013 absent (grep 2026-11-28). ADR-004's own Group-10 approval record cites the same untracked file (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:350`).
- Confirmed: the authority model already matches what the Issue expects — `config/adr_authority.toml` contains no ADR-010 target or edge (grep 2026-11-28) and `docs/10_adr/adr_01_index.md:56` lists ADR-010 as `Withdrawn`. The one remaining current-authority citation is `docs/21_rag/rag_01_system_overview.md:180`: "HTTP delegation (`rag_query_service_url`) is not used in production (ADR-010)".
- Confirmed baseline: `check_adr_structure.py`, `check_adr_reference.py`, `check_adr_preservation.py`, `check_adr_authority.py`, and `check_canonical_source_conflicts.py` each report no findings at HEAD (run 2026-11-28).

## Problem
A Withdrawn ADR still reads like a live specification: its Summary, Decision, Invariants, and Failure Policy describe a fallback path and a result vocabulary that no longer exist in the code, and one RAG document cites that ADR as the authority for a current claim. `governance_01:286` requires the surviving present-tense wording to be tracked as a Canonical Source Conflict, and the inventory records no such item.

## Reason for Change
Read as authoritative, ADR-010 contradicts ADR-004 Decision Group 10 (fallback prohibited without exception) and asserts invariants the current code makes false; the documentation policy names this exact situation a Canonical Source Conflict, and the current ADR-hygiene batch (`memo1.md`) resolves it while the withdrawal record is still incomplete.

## Implementation Intent
Keep the ADR's identity, headings, invariant statements, and approval evidence byte-stable, and change only voice and framing: declare in `## Status` that the body below it is a withdrawn historical record with no normative force, rewrite the body's claims in the past tense while keeping the same facts, extend the passages the file already marks as withdrawn, register the conflict in the governance inventory while the conversion is in flight, and remove the entry with the passing checkers as its validation evidence.

## Requirements
- `REQ-001`: ADR-010's `## Status` states explicitly that the body below it is a withdrawn historical record with no normative authority, and every body section that currently reads as a live rule (Summary, Context > Problem and Constraints, Assumptions, Decision Details 1 to 10 and 12 to 13, Scope, Rationale, Alternatives Considered, Consequences, the Failure Policy subsections, Data Ownership and Persistence, Verification, and Review Triggers) is rewritten in the past tense as the record of the withdrawn design, with no sentence claiming current applicability or obligation.
- `REQ-002`: the ADR's structural contract is preserved: identical front matter, identical `##` heading sequence and names, the `INV-01` to `INV-10` statements verbatim, `## Known Deviations` and `## Approval` byte-identical, the Related ADRs and Implementation References lists unchanged, no test citation added or removed, and the uppercase normative-keyword counts unchanged (they are zero).
- `REQ-003`: the `## Invariants` section and `## Verification` > Manual Review carry a framing sentence stating that the invariant statements and the manual-review gaps describe the withdrawn design and are not current requirements, so a reader cannot take INV-01, INV-03, INV-04, INV-06, INV-07, or INV-10 as live claims.
- `REQ-004`: a Canonical Source Conflict entry carrying the 13 fields of the governance Part 3 Entry Template is added to its Active Items list, naming ADR-010 as the decision target and `governance_01` `Withdrawn` rule plus ADR-004 Decision Group 10 as the canonical sources, and is removed from the active inventory once the ADR checkers pass, with the passing commands recorded as the closing evidence in the change description; Part 3 returns to its no-active-items state.
- `REQ-005`: the `Withdrawal Reference` line, its approver, its date, and the approval sentences are not altered, and no reference is invented; the deferred replacement is closed as UNK-01 (the in-ADR Withdrawal Approval Record is accepted as sufficient, 2026-11-29).
- `REQ-006`: `docs/21_rag/rag_01_system_overview.md` supports the same claim through sources that own it — ADR-004's fallback prohibition and the configuration reference's rule that the remote-delegation keys are rejected at load — instead of citing the withdrawn ADR.

## Implementation Target Files
**Freeze status**: Frozen (Implementation Target Files Validation passed at Step 8:
one row per file, every row `Verified`, `tools/audit_plan_target_paths.py` reports 0 findings).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Modify: declare the non-normative status of the body in `## Status`, rewrite the body sections listed in `REQ-001` in the past tense, add the invariant and manual-review framing sentences, and extend the existing withdrawn-history markers; keep front matter, the `##` heading sequence, the `INV-NN` statements, `## Known Deviations`, `## Approval`, Related ADRs, and Implementation References unchanged | A Withdrawn ADR whose Summary, Decision, Invariants, and Failure Policy still read as live rules, several of them false against the current code | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; AC-1, AC-2, AC-3 | present-tense claims at `:36,44,57,68-92,177-186,190-211,242,256-268`; already-past-tense passages at `:31-33,78,90-91,94,186,226,266`; removed symbols named by the invariants are absent from `scripts/` (grep 2026-11-28) (checked in Step 3) | `N/A: documentation row, checked by the ADR checkers` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: add one Canonical Source Conflict entry with the 13 Entry-Template fields to Part 3 Active Items in the same change that converts the ADR, then remove that entry after the ADR checkers pass so Part 3 returns to a no-active-items state | `governance_01:286` requires the surviving present-tense wording of a Withdrawn ADR to be tracked as a Canonical Source Conflict, and the inventory currently records none | `REQ-004`; AC-4 | Part 3 template at `:434`, status values at `:436-439`, "No active Canonical Source Conflict items remain" at `:445` (re-verified 2026-11-29 against the post-adrr004 file) | `N/A: governance row, checked by the canonical-source-conflict and docs-quality checkers` | Verified |
| `docs/21_rag/rag_01_system_overview.md` | Modify: replace the `(ADR-010)` citation in the HTTP-delegation note with ADR-004's fallback prohibition and the configuration reference's rejected-keys rule; keep every other sentence and backticked path in the note unchanged | The note cites a Withdrawn ADR that owns no authority edge as the source of a current production claim | `REQ-006`; AC-5 | citation at `:180`; the claim's normative owner is `docs/21_rag/rag_05_01-configuration-reference.md:93` and ADR-004 Decision Group 10 (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:350`) (checked in Step 3) | `N/A: documentation row, checked by the docs-quality checker` | Verified |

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
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/adr_authority.toml` | Verify-only target named by the Issue: confirm the model holds no ADR-010 decision target or non-`Reference` edge before and after the conversion | `docs/10_adr/adr_02_06_010_rag-fallback.md`; `REQ-002`, AC-2 |
| `docs/00_governance/governance_01_documentation-policy.md` | Source of the `Withdrawn` status contract (`:284-286`) that the rewrite must satisfy and that requires the conflict registration | `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; `REQ-004` |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Supplies the canonical wording of Decision Group 10 (fallback prohibited without exception) quoted in the conflict entry and cited by the rewritten RAG note | `docs/21_rag/rag_01_system_overview.md`; `REQ-004`, `REQ-006` |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Holds the current normative rule that the remote-delegation keys are rejected at load (`:93`), which becomes the citation the RAG overview points at | `docs/21_rag/rag_01_system_overview.md`; `REQ-006` |
| `docs/10_adr/adr_01_index.md` | Confirms ADR-010 is registered as `Withdrawn` (`:56`) and owns no invariant-matrix row, so no index edit is in scope | `docs/10_adr/adr_02_06_010_rag-fallback.md`; `REQ-002` |
| `scripts/shared/config_validator.py` | Evidence that `rag_query_service_url` is now a rejected key (`:94`), which is what makes the invariant statements stale | `docs/10_adr/adr_02_06_010_rag-fallback.md`; `REQ-001`, `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): no body section of `docs/10_adr/adr_02_06_010_rag-fallback.md` states a present-tense rule, applicability, or obligation; `## Status` states that the body is a withdrawn historical record with no normative authority; every rewrite preserves the original fact it states.
- AC-2 (`REQ-002`): `tools/check_adr_preservation.py` reports no ERROR finding for the changed ADR (front matter, heading sequence, `INV-NN` text, Related ADRs, Implementation References, test citations, `## Known Deviations`, `## Approval` all unchanged), and any WARNING it raises for a `Decision`, `Failure Policy`, or `Invariants` section change is answered with a sentence-level mapping in the change report; `config/adr_authority.toml` still holds no ADR-010 target or edge.
- AC-3 (`REQ-003`): the `## Invariants` section and `## Verification` > Manual Review each open with a framing sentence that names them as the withdrawn design's record, and `tools/check_adr_structure.py` and `tools/check_adr_reference.py` report no findings.
- AC-4 (`REQ-004`): Part 3 of the governance document holds the entry with all 13 template fields while the conversion is in flight, and after the checkers pass holds no active item again; `tools/check_canonical_source_conflicts.py` and `tools/check_docs_quality.py` report no findings.
- AC-5 (`REQ-006`): no document under `docs/` cites ADR-010 as the authority for a current claim; the rewritten note in `docs/21_rag/rag_01_system_overview.md` cites ADR-004 Decision Group 10 and the configuration-reference rejection rule, and `grep -rn "ADR-010" docs/` outside the ADR file and its front-matter `related` lists returns no normative citation.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`: `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_preservation.py` (run against `HEAD` before the conversion is committed), and `uv run python tools/check_adr_authority.py`.
- `REQ-004`: `uv run python tools/check_canonical_source_conflicts.py` and `uv run python tools/check_canonical_source_registry.py`.
- `REQ-006`: `uv run python tools/check_docs_quality.py` plus a `grep -rn "ADR-010" docs/` citation scan.
- All target files: `uv run python tools/run_validation_gates.py` (no `diff-cover` coverage step: no test-executable code changes).

## Documentation Impact
- Yes, and the Plan is documentation-only. `REQ-001` to `REQ-003` drive the ADR row of `docs/00_index.md` "Document References by Task" (Architecture Decision Records), `REQ-004` drives the governance row (Issue and Uncertainty Management), and `REQ-006` drives the RAG row (system overview and configuration reference). Every document reached is a row of `Implementation Target Files`; no new document and no decision or approval text is added.

## Assumptions
- Rewriting a claim in the past tense preserves its factual content: the record of what the withdrawn decision said stays complete, so no information is lost by the conversion. This is falsifiable by diffing each converted sentence against its original in the change report.
- `tools/check_adr_preservation.py` compares the working tree against `HEAD`, so Phase 1's preservation check runs before its commit; Phase 2's check runs against the Phase 1 commit (`--base`) so the already-converted text is not compared against the pre-conversion state twice.
- The conflict entry is registered in the commit that converts the ADR and removed in the following commit after the checkers pass; the intermediate repository state is a legitimate `investigating` item per the governance Part 3 status values.
- Cross-plan overlaps (judged after `tools/check_plan_target_overlaps.py`): this Plan also edits the governance inventory that two other Frozen Plans edit for different Known Issues, and reads the ADR index; judged **compatible** — this Plan only adds then removes one Part 3 entry, the other Plans change Part 1 Known Issue and Known Deviations entries and ADR index rows for other ids, so the edits touch different sections and stay mergeable with a rebase between the commits.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What durable repository evidence replaces the `Withdrawal Reference` line that cites the gitignored task file `memo-issue.md` (Part 1, `AAL-013`); `AAL-013` and the cited `AAL-002` are absent from the governance approval-id list | No tracked repository record of the ADR-010 withdrawal decision exists: `memo-issue.md` is gitignored (`.gitignore:2`) and ADR-004's own Group-10 record cites the same untracked file (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:350`) (checked in Step 3) | Maintainer supplies the durable reference (an approval-ledger entry id or a committed decision record); then a follow-up Issue amends the `Withdrawal Reference` line only, since `REQ-002` keeps `## Approval` unchanged here. Filed as the companion unknowns issue for standalone tracking. Re-check 2026-11-29: `AAL-002` and `AAL-013` are absent by design, because `governance_03` removes an approval-ledger entry once its approval is recorded in the ADR (`governance_03:482`, re-verified 2026-11-29); the open question is therefore whether the in-ADR record that cites the untracked task file is accepted as the durable reference (the same pattern ADR-004 uses), not a missing ledger entry. Decision 2026-11-29 (maintainer, via the unknowns review): the in-ADR `Withdrawal Approval Record` is accepted as sufficient evidence; no replacement is needed and this Unknown is closed | False |
| UNK-02 | Whether the stale invariant statements (INV-01, INV-03, INV-04, INV-06, INV-07, INV-10 describing removed components) also need a Known Issue entry, which the canonical-conflict routing rules assign to design-versus-code mismatches | No governance rule states which inventory a Withdrawn ADR's stale invariant takes: `governance_01:286` names the Canonical Source Conflict path and the ADR's `## Known Deviations` (`:252`) says "Not applicable" but is protected from edit by the preservation checker | This Plan records only the Canonical Source Conflict entry, which is the route `governance_01:286` names for a Withdrawn ADR's surviving wording; if the maintainer wants the invariant staleness tracked separately, file a Known Issue in Part 1 in a follow-up change | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Modify | Medium: a reader or a downstream document can take its wording as current authority, and `tools/check_adr_preservation.py` treats heading, invariant, and approval changes as ERROR | N/A | N/A | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: one inventory entry added and then removed in Part 3; the file is also targeted by two other active Plans in different sections | N/A | N/A | not applicable (rsynced) |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Low: one citation in a note; the surrounding claim and its paths stay unchanged | N/A | N/A | not applicable (rsynced) |

## Design
- Path A by `SKILL.md` Routing: three modified files, no public or runtime-facing interface change, no database schema change. The Issue's third `Target Files or Areas` entry, `config/adr_authority.toml`, is verify-only, so it is a `Reference Files` row rather than a target row; the count stays inside the Path A bound. No Path B criterion appeared during Step 3 verification, so no reclassification.
- Step 5 depth for Path A: direct verification of the three files plus the validation-quality baseline (the five checkers run clean at HEAD) and the read-only code check that makes the invariants stale (`scripts/shared/config_validator.py:94`, no `ResultSource` or `HttpResultKind` symbol under `scripts/`). Architecture, dependency-graph, historical, and operational analyses are the Path B steps this Path A Plan skips.
- Constraint-driven design decision (the Issue leaves the conversion mechanism open): the Issue's `Implementation Intent` proposes a `Withdrawn Decision History` heading and reworked invariants, and its `Acceptance Criteria` require `check_adr_structure.py` and `check_adr_preservation.py` to pass. Those two requirements are incompatible as written: `tools/check_adr_preservation.py` reports ERROR when the `##` heading sequence changes (`:134-135`) or when any `INV-NN` statement's text changes (`:139-144`), and `tools/check_adr_structure.py` requires the fixed heading set and order (`:149-172`, `Summary`, `Decision`, `Invariants` required; `Failure Policy` a permitted conditional heading). The Plan therefore converts **voice and framing inside the existing headings** instead of restructuring them: a non-normative declaration in `## Status`, past-tense rewrites of the body claims, and framing sentences over `## Invariants` and Manual Review. `Decision`, `Failure Policy`, and `Invariants` section-text changes are WARNING-level in the preservation checker (`:71-76`, `:165-170`), so each must be answered with a sentence-level mapping in the change report; `## Known Deviations` and `## Approval` stay byte-identical (`:70`, `:162-164`).
- Fallout found in Step 3 and handled inside this Plan: `docs/21_rag/rag_01_system_overview.md:180` cites ADR-010 as the authority for a current claim (`(ADR-010)`) even though the ADR owns no authority edge, which is the "unregistered authority declaration" class `tools/check_canonical_source_conflicts.py` reports. The replacement citation names ADR-004 Decision Group 10 and `docs/21_rag/rag_05_01-configuration-reference.md:93`, both of which state the claim normatively today.
- Fallout deliberately not handled: the `Withdrawal Reference` line (UNK-01, `REQ-002` protects `## Approval`) and the staleness of the individual invariant statements (UNK-02). `docs/21_rag/rag_00_document-guide.md:23` and `docs/21_rag/rag_05_01-configuration-reference.md:16` list this ADR in their front matter `related` key; a front-matter change is an ERROR in the preservation checker for both ADR and non-ADR files (`:131-133`), so the lists stay as they are — a withdrawn ADR is a legitimate related document.
- Predictable fallout check: no persisted schema change (not applicable); no config key change; no `scripts/` change, so the deploy hand-off step and the `diff-cover` coverage step are not applicable; the generated manifests are untouched because no handler or symbol changes; no module-size or skill-text gate is reached (documentation only).
- Operational dependency inspection: no runtime surface reads ADR-010 wording; the only machine consumers of the file are the ADR checkers, and the inventory edit is consumed only by `tools/check_canonical_source_conflicts.py` and `tools/check_canonical_source_registry.py`, both clean at HEAD.

## Implementation steps

1. **Phase 1: Convert the withdrawn text and open the conflict record (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`)**
   - [ ] Add the non-normative declaration to `## Status` and rewrite the `REQ-001` body sections of `docs/10_adr/adr_02_06_010_rag-fallback.md` in the past tense, keeping each claim's facts and leaving `## Known Deviations`, `## Approval`, the front matter, the heading sequence, and the `INV-NN` statements untouched (`REQ-001`, `REQ-002`)
   - [ ] Add the framing sentences over `## Invariants` and `## Verification` > Manual Review in `docs/10_adr/adr_02_06_010_rag-fallback.md` (`REQ-003`)
   - [ ] Run the preservation checker against `HEAD` and write the sentence-level mapping for every WARNING-level section change it reports into the commit message (`REQ-002`)
   - [ ] Add the 13-field Canonical Source Conflict entry to Part 3 Active Items of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with Status `investigating` and the Phase 2 checker commands named as the pending validation evidence (`REQ-004`)
2. **Phase 2: Close the conflict record and re-point the RAG citation (`REQ-004`, `REQ-006`)**
   - [ ] Run the four ADR checkers and the two canonical-source checkers against the Phase 1 commit; only when all report no findings, remove the entry from Part 3 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` so the list returns to its no-active-items state, recording the passing commands as the closing evidence (`REQ-004`)
   - [ ] Replace the `(ADR-010)` citation in the HTTP-delegation note of `docs/21_rag/rag_01_system_overview.md` with ADR-004 Decision Group 10 and the configuration-reference rejected-keys rule, leaving the rest of the note unchanged (`REQ-006`)
3. **Phase 3: Final validation and deploy confirmation**
   - [ ] Run the Validation plan commands, then confirm with `git status` that no `scripts/` or `config/` path changed, so no deploy hand-off step applies to this Plan (all Requirements)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Structure and content preservation | `uv run python tools/check_adr_structure.py && uv run python tools/check_adr_reference.py && uv run python tools/check_adr_preservation.py` | No ERROR finding; the only reports are the WARNING for the changed `Decision`, `Failure Policy`, and `Invariants` section text, each answered by the sentence-level mapping recorded in Phase 1 |
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Authority model | `uv run python tools/check_adr_authority.py` | `Authority model OK: no findings`, with no ADR-010 target or edge before and after |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Conflict-inventory semantics | `uv run python tools/check_canonical_source_conflicts.py && uv run python tools/check_canonical_source_registry.py` | No findings while the entry is open and none after its removal |
| `docs/21_rag/rag_01_system_overview.md` | Documentation quality and citation scan | `uv run python tools/check_docs_quality.py` and `grep -rn "ADR-010" docs/` | No findings; the remaining hits are the ADR file itself, the front-matter `related` lists, the ADR index row, and the ADR document-guide row |
| All target files | Gate run | `uv run python tools/run_validation_gates.py` | Pass; no `diff-cover` step applies because no test-executable code changed |

## Risks
- **Risk**: the rewrite loses decision history or silently changes a decision → **Mitigation**: `tools/check_adr_preservation.py` treats front matter, heading-sequence, invariant, reference, `## Known Deviations`, and `## Approval` changes as ERROR (`:131-164`); every WARNING-level section change carries a sentence-level mapping in the commit message, and Phase 3 confirms the diff touches only the three target documents.
- **Risk**: keeping the `INV-NN` statements verbatim under a non-normative frame leaves a reader with false-sounding invariant lines → **Mitigation**: the `## Status` declaration plus the `## Invariants` and Manual Review framing sentences state that the statements describe the withdrawn design, and UNK-02 tracks whether the maintainer wants the staleness registered separately.
- **Risk**: the Part 3 entry stays open because a checker fails after Phase 1 → **Mitigation**: Phase 2 removes the entry only after all five checkers report no findings; a failing checker keeps the entry open with its evidence field updated and is recorded in the Blocker Log rather than bypassed.
- **Risk**: an approval text is invented to fill the missing withdrawal reference → **Mitigation**: `REQ-005` forbids it, `## Approval` stays byte-identical under the preservation checker, and UNK-01 is closed by the maintainer's decision of 2026-11-29.
- **Risk**: the governance inventory edit conflicts with the two other active Plans that edit the same file → **Mitigation**: the sequencing note in `Scope`, the compatibility judgement in `Assumptions`, and a rebase between the Plan commits; this Plan only adds and then removes one Part 3 entry while the other Plans edit Part 1 entries and ADR index rows.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Convert the ADR-010 body in `docs/10_adr/adr_02_06_010_rag-fallback.md` and register the Part 3 entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Completed | 2026-11-29 | 2026-11-29 | One commit: conversion plus registration |
| 2 | Close the Part 3 entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` after the checkers pass and re-point the citation in `docs/21_rag/rag_01_system_overview.md` | Completed | 2026-11-29 | 2026-11-29 | The six checkers passed in commit f87cbfa9a; the entry was removed in the closing commit |
| 3 | Run the Validation plan commands and confirm no `scripts/` or `config/` change | Completed | 2026-11-29 | 2026-11-29 | No deploy hand-off applies |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | The `Withdrawal Reference` replacement in `docs/10_adr/adr_02_06_010_rag-fallback.md` needs a durable repository reference the maintainer must supply (UNK-01); closed 2026-11-29: the in-ADR record is accepted as sufficient, so no replacement is planned | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-134745_01_docs_10_adr_adr_02_06_010_rag-fallback.md.md | 1 | Procedure | Pending | — | — |
| implementations/20261129-134745_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,2 | Procedure | Pending | — | — |
| implementations/20261129-134745_03_docs_21_rag_rag_01_system_overview.md.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261125-103312_adrr006_adr010-withdrawn-history.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261128-184847
- **Evidence revision**: f1a7cb72083a0e4bedc91073cc79f3227b0660c5
- **Related target files**: `docs/10_adr/adr_02_06_010_rag-fallback.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/21_rag/rag_01_system_overview.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Required Changes (rewrite as historical text); present-tense lines at `:36,44,57,68-92,190-211,256-268` | `docs/10_adr/adr_02_06_010_rag-fallback.md` | Step 1 | AC-1 | `check_adr_structure.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints (keep identity, file name, Status first line); `tools/check_adr_preservation.py:131-170` | `docs/10_adr/adr_02_06_010_rag-fallback.md` | Step 1 | AC-2 | `check_adr_preservation.py`, `check_adr_authority.py` | Confirmed by repository evidence |
| REQ-003 | Issue Problem (a reader or parser can take the withdrawn rules as current requirements); stale invariants versus `scripts/shared/config_validator.py:94` | `docs/10_adr/adr_02_06_010_rag-fallback.md` | Step 1 | AC-3 | `check_adr_structure.py`, `check_adr_reference.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (register then close the conflict); `governance_01:286` and `governance_03:434,445` (re-verified 2026-11-29) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Step 1 | AC-4 | `check_canonical_source_conflicts.py`, `check_canonical_source_registry.py` | Confirmed by repository evidence |
| REQ-004 | Issue Acceptance Criteria (the inventory records and then closes the item) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Step 2 | AC-4 | The same two checkers after the step 1 commit | Explicit in issue |
| REQ-005 | Issue Constraints (do not alter approver, date, or approval sentence) and Unresolved Questions (`不明`) | `docs/10_adr/adr_02_06_010_rag-fallback.md` | Step 1 | AC-2 | `check_adr_preservation.py` `## Approval` ERROR rule | Explicit in issue |
| REQ-006 | Citation found in Step 3 verification (`docs/21_rag/rag_01_system_overview.md:180`); claim owner at `docs/21_rag/rag_05_01-configuration-reference.md:93` | `docs/21_rag/rag_01_system_overview.md` | Step 2 | AC-5 | `check_docs_quality.py` and the `grep -rn "ADR-010" docs/` citation scan | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-134745 -->