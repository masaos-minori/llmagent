## Goal
- Register the surviving present-tense wording of the Withdrawn ADR-010 as Canonical Source Conflict `CSC-002` in the Part 3 inventory while the ADR conversion is in flight, then remove the entry after the ADR checkers pass so Part 3 returns to its no-active-items state (REQ-004; AC-4).

## Scope
**Release unit**: N/A: no release unit
- Phase 1 (the entry is added in the same commit as the ADR conversion, procedure 01) and Phase 2 (the entry is removed in the commit that closes the Plan). Only Part 3 Active Items of this file is touched; Part 1 entries and the Part 5 approval ledger belong to the other Plans.

## Assumptions
- Anchors re-verified 2026-11-29 against HEAD: `## Part 3: Canonical Source Conflict` `:426`, 13-field Entry Template `:434`, Status values `open`/`investigating` `:436-439`, the removal rule `:441` ("An item is removed from this active inventory once it is resolved ... it is not retained here with a closed-out status"), `### Active Items` `:443`, and "No active Canonical Source Conflict items remain." `:445`.
- Field style follows the `CSC-001` entry as it existed before its removal (`git show 3bc4f34a2~1:...governance_03...:345-359`): a `#### CSC-NNN` heading followed by `- **Field:**` bullets and a final `- **Status**: <value>` bullet. `tools/check_issue_inventory_conformance.py:322` requires 13 field bullets per Part 3 entry (`required_by_part` Part 3 = 13) and Part 3 Status values are `open`/`investigating` (`:61`).
- Neither `tools/check_canonical_source_conflicts.py` nor `tools/check_canonical_source_registry.py` parses this document: the conflict checker validates the canonical-source registry (`config/documentation_canonical_sources.toml`, `check_canonical_source_registry.py:56`) and cross-document claims, not the governance inventory. The Part 3 entry's wording is therefore free text inside the 13-field template, and its ID prefix follows the removed `CSC-` precedent.
- `tools/check_issue_inventory_conformance.py` already exits 1 at HEAD with one pre-existing finding: `AAL-042` (`:684`, the Part 5 ADR Approval Ledger entry added by the executed adrr004 Plan, commit `4208eb063`) reports "expected 6 fields, found 7" because of its `Implementation status` bullet. That finding is outside this Plan's frozen rows and is not fixed here; this row's expected result is no new finding for `CSC-002`.
- Closing evidence is recorded in the commit message, not in a retained closed-out entry (governance_03 `:441`; the CSC-001 removal in commit `3bc4f34a2` is the precedent).

## Design decisions
- Severity `Medium`, Blocking status `Non-blocking`: the claim the conflict concerns (RAG HTTP delegation is not used in production) is independently owned by live sources — ADR-004 `INV-15` "Fallback is prohibited without exception" (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:236`, Decision Group 10 at `:350`) and the rejected-keys rule (`docs/21_rag/rag_05_01-configuration-reference.md:93`, enforced by `_check_removed_rag_delegation_keys`, `scripts/shared/config_validator.py:90-104`) — so the defect is a documentation-authority contradiction, not an operational blocker. The removed `CSC-001` was `High`/`Blocking` because it concerned accepting a retrieval result under unverifiable corpus identity.
- Status `investigating` at registration, per Plan Step 1: the conversion work is already underway in the same commit, so `open` ("acknowledged but not yet investigated") would misstate the state.
- Add-then-remove inside one Plan rather than a permanent entry: the governance removal rule (`:441`) forbids keeping a resolved item with a closed-out status.

## Alternatives considered
- Skip the registration and convert the ADR in one silent change: rejected — `docs/00_governance/governance_01_documentation-policy.md:284-286` requires present-tense decision wording surviving in a Withdrawn ADR to be tracked as a Canonical Source Conflict, and REQ-004 names registration as part of the deliverable.
- Keep the entry after closure with a `resolved` status: rejected — the checker forbids resolved-type Status values in Parts 1-4 (`tools/check_issue_inventory_conformance.py` vocabulary rule (a)), and Part 3 defines only `open` and `investigating` (`:436-439`).

## Compatibility considerations
- The same file is edited by the adrr005 procedures (`implementations/20261129-132519_06_...md`: the `EVENTBUS-001` Part 1 entry deletion) and by the executed adrr004 Plan; those edits touch Part 1 only, so the row-level edits do not overlap. Any Part 1 line shift moves the Part 3 anchors, so re-check `:426-445` before inserting.
- `tools/check_known_deviation_sync.py` and the AAL-citation rule (`governance_03:482`, every `Current Decision Approval (pending)` bullet must cite an existing entry) are untouched: no AAL ID is added, removed, or cited here.

## Security considerations
- N/A: governance inventory edit.

## Rollback considerations
- N/A: revert the Phase 1 and Phase 2 commits; the file returns to "No active Canonical Source Conflict items remain."

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
1. Phase 1 (same commit as procedure 01): replace the single line at `:445` under `### Active Items` with the following entry, keeping the `### Active Items` heading and the Part 3 text above it unchanged.

```markdown
#### CSC-002

- **ID:** CSC-002
- **Decision target:** The authority for the current production claim that RAG HTTP delegation (`rag_query_service_url`) is not used, and the decision wording of the Withdrawn ADR-010
- **Claim type:** Present-behavior claim retained in a Withdrawn ADR
- **Canonical source:** `docs/00_governance/governance_01_documentation-policy.md` `Withdrawn` rule (`:284-286`) and ADR-004 Decision Group 10 (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:350`, INV-15 at `:236`)
- **Conflicting source or evidence:** `docs/10_adr/adr_02_06_010_rag-fallback.md` Summary, Context, Assumptions, Decision Details 1 to 10 and 12 to 13, Consequences, Failure Policy, Data Ownership and Persistence, Verification, and Review Triggers still read as live rules, and `docs/21_rag/rag_01_system_overview.md:180` cites ADR-010 as the authority for a current production claim
- **Conflict category:** Canonical source conflict: a Withdrawn ADR with surviving present-tense decision wording cited as authority for a current claim
- **Impact:** Readers take the withdrawn fallback decision and the delegation claim it states as current policy, although the current rule is owned by ADR-004 and the rejected-keys rule in the configuration reference
- **Severity:** Medium
- **Blocking status:** Non-blocking
- **Required action:** Rewrite the ADR-010 body sections listed above in the past tense with a non-normative `## Status` declaration and invariant and manual-review framing sentences, and re-point the `docs/21_rag/rag_01_system_overview.md` citation to ADR-004 Decision Group 10 and the configuration-reference rejected-keys rule
- **Owner:** Repository owner
- **Validation evidence:** Pending: `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_adr_authority.py`, `uv run python tools/check_canonical_source_conflicts.py`, `uv run python tools/check_canonical_source_registry.py`
- **Status**: investigating
```

2. Phase 2 (Plan Step 2): run the six commands named in the `Validation evidence` field against the Phase 1 commit. Only when all report no findings, delete the whole `#### CSC-002` entry and restore the line "No active Canonical Source Conflict items remain." as the only content of `### Active Items`, naming the passing commands as the closing evidence in the commit message.
3. If any checker reports a finding, keep the entry with Status `investigating`, update its `Validation evidence` field with the failing command and finding, and record the step in the Blocker Log instead of removing the entry.
4. Touch nothing else in the file: Parts 1, 2, 4, 5, the Part 3 Purpose, Entry Template, and Status Values subsections, and the Resolution Rules.
### Method
- Template-conformant insertion and removal: a `####` heading plus exactly 13 `- **Field**` bullets matching the Part 3 Entry Template field names and order at `:434`.
### Details
- N/A.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Conflict-inventory semantics | `uv run python tools/check_canonical_source_conflicts.py && uv run python tools/check_canonical_source_registry.py` | No findings while the entry is open and none after its removal |
| Inventory conformance | `uv run python tools/check_issue_inventory_conformance.py docs/00_governance/governance_03_issue-and-uncertainty-management.md` | No `CSC-002` finding at either phase; the only finding is the pre-existing `AAL-042` field-count report present at HEAD |
| Docs quality | `uv run python tools/check_docs_quality.py` | Exit 0 |
| Gate run | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- AC-4: while the conversion is in flight Part 3 holds exactly one entry with all 13 template fields (`CSC-002`, Status `investigating`); after the checkers pass Part 3 again holds no active item, and the closing commands are recorded in the commit message.

## Out of Scope
- The ADR body rewrite (procedure 01) and the RAG overview citation (procedure 03).
- The pre-existing `AAL-042` field-count finding, the Part 1 `EVENTBUS-001` entry deletion (adrr005 procedure 06), and registering the stale invariant statements as a separate Known Issue (Plan UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: insert the 13-field `CSC-002` entry replacing the `:445` line | Completed | 2026-11-29 | 2026-11-29 | Same commit as procedure 01 CSC-002 inserted at :425 with the 13 template fields, Status investigating |
| 2 | Phase 2: run the six checkers, then remove the entry and restore the no-active-items line | Completed | 2026-11-29 | 2026-11-29 | Keep the entry and log a blocker on any finding Six checkers exit 0 with no findings against the Phase 1 commit f87cbfa9a; entry removed, no-active-items line restored |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 | Validation plan row results recorded in the closing commit message |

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
- **Requirement ID**: `REQ-004` (conflict registered and closed with validation evidence)
- **Source issue**: issues/20261125-103312_adrr006_adr010-withdrawn-history.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-184847_adrr006_adr010-withdrawn-history.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134745
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`