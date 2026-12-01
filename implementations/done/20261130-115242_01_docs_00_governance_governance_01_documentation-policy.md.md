## Goal

State the decision-item identifier convention once, in the section that already governs what an edit to
an ADR means for approval: one `### ADR Decision and Invariant Identifiers` subsection that fixes the
`DD-NN` form, its anchor to the item's list number, append-only numbering with a reserved gap, the
fully-identified-list rule, cross-ADR citation attribution, and the approval-neutral status of an
identifier-only or citation-only edit (`REQ-001`; AC-1, AC-2, AC-3).

## Scope
**Release unit**: N/A: no release unit; the policy text is read by no tool in Phase 1, and procedures 02
and 05 point at it while procedure 03 enforces it

Plan Phase 1. One insertion in `docs/00_governance/governance_01_documentation-policy.md`: a new `###`
subsection between `### ADR Responsibilities and Historical Content` (`:333`, whose last paragraph ends at
`:339`) and `## ADR Section Header Standardization` (`:341`). No existing paragraph, heading, bullet, or
generated guard line is edited. Lands in the same commit as procedures 02 to 06.

## Assumptions

- Re-verified 2026-11-30 at HEAD `c83820662`: `## ADR Change Protocol` starts at `:326`; the sentence that
  defines the approval-neutral edit class sits at `:329` ("An edit that does not change the decision
  (wording, evidence, references) does not reopen approval; an edit that changes the decision needs a new
  approval record in the same change"); `### ADR Responsibilities and Historical Content` is at `:333` and
  its last paragraph is `:339`; `## ADR Section Header Standardization` is at `:341`; the generated mirror
  guard block is `:351-352` (`<!-- AUTO-GENERATED: generate_adr_authority.py adr-section-header-list -->`
  and the "Do not hand-edit between the guard comments" line). The insertion point is `:340`, the blank
  line between `:339` and `:341`.
- The file is 25585 B (437 lines) against `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`): 7183 B of
  headroom. `tools/_docs_size_exceptions.py` carries no entry for this file, so no ceiling re-acceptance is
  needed for a subsection of the size planned here (about 2 KB).
- No live document cites a governance_01 line number at or after `:341`. The only non-archived citations
  found by `grep -rn "governance_01_documentation-policy\.md:[0-9]"` are `:329`
  (`issues/done/20261129-183033_adrr017_adr002-approval-record-bullet.md:15,23,65` and
  `issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md:12`),
  above the insertion point, so the shift those lines cause does not invalidate a citation outside
  `plans/`. A `:337` citation no longer exists anywhere (measured 2026-12-01 at HEAD `1aff0ab0e`); the
  archived procedures that cite `:273-275` and `:284-286` are also above the insertion point.
- Correction (2026-12-01, HEAD `1aff0ab0e`): procedure 05 cites `governance_01_documentation-policy.md:345`
  for the "see governance_04 §18" precedent. That line is after the insertion point, so this insertion moves
  it to `:368` (23 lines). The citation names a section title, so its claim is not invalidated, but the line
  number must be read as `:368` after this procedure lands.
- Gate baselines measured 2026-12-01 at HEAD `1aff0ab0e`: `tools/check_docs_structure.py "docs/**/*.md"`
  prints "All checks passed"; `tools/generate_adr_authority.py --check` prints "No drift found" (the write path's
  "No changes: guarded sections already current." at `tools/generate_adr_authority.py:385` is a different
  message, `--check` uses `:362`); `tools/check_canonical_document_prose.py` and
  `tools/check_canonical_source_conflicts.py` exit 0 with no finding.
- The neighbouring notations the subsection points at already exist and are quoted, not restated: the
  invariant non-renumbering rule at `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:224` and
  the gap declaration form `INV-09 is not used.` at
  `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:169`.

### Verification (2026-12-01, HEAD `1aff0ab0e`)

- Adversarially re-verified against current source. All anchors hold: `## ADR Change Protocol` `:326`, the
  approval-neutral/approval-bearing sentence `:329`, `### ADR Responsibilities and Historical Content` `:333`,
  its last paragraph `:339`, blank insertion line `:340`, `## ADR Section Header Standardization` `:341`,
  guard block `:351-352` (`<!-- AUTO-GENERATED: generate_adr_authority.py adr-section-header-list -->` at `:351`
  and the "Do not hand-edit between the guard comments" line at `:352`, closed at `:378`), the prose
  governance_04 reference at `:345`. File is 25585 B / 437 lines against `MAX_SIZE = 32768`
  (`tools/check_docs_structure.py:41`), no entry in `tools/_docs_size_exceptions.py`.
- `generate_adr_authority.py` writes this guard block from `config/adr_authority.toml`; the insertion at `:340`
  is outside the block, so `--check` cannot be disturbed by it. Baseline at current HEAD: "No drift found"
  (`tools/generate_adr_authority.py:362`).
- `check_workitem_structure.py --file` reports "No findings." for this procedure, and
  `tools/detect_stale_references.py` reports no stale reference. `check_docs_quality.py` baseline: No issues
  found (176 files). `check_canonical_document_prose.py` and `check_canonical_source_conflicts.py` exit 0.
- `check_docs_content_policy.py --strict` exits 1 today on one pre-existing warning
  (`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`), outside this Plan's scope: the assertion to test is
  that governance_01 gains no finding, not that the tool exits 0.

## Design decisions

- Land the rule under `## ADR Change Protocol` rather than in the ADR directory guide: that section is the
  one that already classifies an edit as approval-neutral or approval-bearing (`:329`), and a renumbering
  rule only means something next to the approval rule it protects (Plan Design 1).
- State the identifier as a per-ADR namespace (`ADR-008 DD-04`), not a repository-global one: the number is
  the item's position in one ADR's list, so a global namespace would force a second numbering scheme no
  document owns.
- Write the item notation and the citation notation as separate rules, because procedure 03 parses them
  separately: an item writes its identifier immediately after its list number (`17. DD-17: <text>`), and a
  citation writes the ADR name followed by the identifier (`ADR-008 DD-04`).
- Add the invariant half as a pointer, not a second statement: the subsection says `INV-NN` follows the same
  append-only rule and names the two ADRs that already record it for their own lists, so AC-3's
  "no second normative source" holds and `tools/check_canonical_document_prose.py` sees no new
  canonical-source claim. The wording avoids "canonical", "authoritative", and "source of truth".
- Cite governance_04 in prose (`see governance_04 §10 "ADR Structure Check"`), the style
  governance_01 `:345` already uses, instead of adding a Markdown link: `check_docs_structure.py`'s
  duplicate-link mode (`--check-duplicates`, run in
  `.github/workflows/governance-docs-consistency.yml:95`) counts links per target.

## Alternatives considered

- Put the convention in `docs/10_adr/adr_00_document-guide.md` as the Issue's Implementation Intent
  (`issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md:22,25`) names: rejected, the guide's own
  `:19` assigns ADR content rules to governance_01 and ADR-016 makes the guide non-normative, so a
  definition there would be a second source; the guide still gets a pointer (procedure 02).
- Insert the subsection inside the generated guard block at `:351-352`: rejected, that block is rewritten
  only by `tools/generate_adr_authority.py`, so hand-written text there is erased on the next refresh and
  fails `--check`.
- Register the convention as a Canonical Source Registry entry in
  `config/documentation_canonical_sources.toml`: rejected, this subsection adds a rule to a document that is
  already the owner of ADR edit policy; a registry row would assert a new claim type no gate was asked to
  validate.
- Fold the rule into `### ADR Responsibilities and Historical Content` instead of a new subsection: rejected,
  AC-1 requires a named subsection, and the responsibilities text answers "what an ADR holds" while this rule
  answers "how an item is addressed", which is an edit rule.

## Implementation
### Target file
`docs/00_governance/governance_01_documentation-policy.md`

### Procedure

1. Re-read `:326-352` and confirm the insertion point is the blank line at `:340` (after the `:339`
   paragraph, before `## ADR Section Header Standardization`).
2. Insert the `### ADR Decision and Invariant Identifiers` subsection (shape in Method below) with six
   identifier bullets and one invariant pointer bullet.
3. Keep every line from `:341` onward byte-identical, including the `:351-352` guard block and the heading
   list it wraps.
4. Confirm the subsection text uses no canonical-source wording and adds no link to
   `governance_04_documentation-checks.md`.
5. Run the validation plan below, then hand the shifted line numbers to procedures 02, 05, and 06 (same
   commit).

### Method

```markdown
# :340 (insert; Before -> After shape).
# Before: :339 paragraph, blank line, then "## ADR Section Header Standardization".
# After (the inserted subsection):

### ADR Decision and Invariant Identifiers

Decision items are addressed by stable identifiers, not by list position.

- A decision-item identifier is written `DD-NN` and belongs to one ADR's decision list. In the list, an item
  writes its identifier immediately after its number: `17. DD-17: the decision text`. An identifier written
  anywhere else in an item is not that item's identifier.
- An identifier equals the item's number in its ADR's `### Decision Details` list at the moment the
  identifier is written, and it never changes afterwards: `ADR-008 DD-04` names item 4 for as long as the ADR
  records that decision.
- Identifiers are append-only. A new item takes the next number, and no item is renumbered to close a gap. A
  retired item declares its identifier unused inside the list (`DD-12 is not used.`); a declared gap is
  reserved and never reused. Declaring a gap makes an identifier unused; it does not approve removing a
  decision, which stays a decision change under this section.
- A decision list is identified as a whole: when a list is amended, every item in it carries its identifier
  in the same change. A list that identifies some items and not others is a defect.
- A citation names the ADR whose item it refers to: `ADR-008 DD-04`, also when the citation sits inside
  ADR-008 itself. A positional citation (`Decision Detail 4`, `Decision Details #23`) names a list position
  and resolves only against the document it sits in.
- An edit that only adds identifiers, or rewrites a positional citation into identifier form, labels existing
  approved text: it is the edit class this section already defines as not reopening approval, and it needs no
  new approval record. Changing what a decision says still needs one in the same change.
- `tools/check_adr_structure.py` reports a violation of these rules as an error (see governance_04 §10 "ADR
  Structure Check"). The rules read the `DD-NN` form only: a decision list that carries no identifier
  produces no finding.

Invariant identifiers (`INV-NN`) follow the same append-only rule. The statements an ADR already makes for its
own invariants — `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:224` (do not renumber) and the
gap form at `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:169` (`INV-09 is not used.`) — stay as
they are; this subsection does not restate them.
```

### Details

- The Method block is a shape, not a literal: keep the file's existing prose style (one sentence per bullet,
  no bold labels), and keep the subsection to at most 24 lines so the file stays well inside its 7183 B of
  headroom.
- Keep the two notation examples exactly as written (`17. DD-17:` and `ADR-008 DD-04`): procedure 03's
  fixtures and procedure 05's bullet list quote them, and the migration Plan (adrr012) applies them to ADR-008.
- Do not write "the 14 ADRs", item counts, or citation counts into the policy: those figures move with the
  repository, and `tools/detect_stale_references.py` reports a stale count in an archived procedure far more cheaply
  than a policy document that has to be re-edited.
- The subsection is the only place the convention is stated; procedures 02 and 05 name it and point at it
  without restating its rules (AC-3, AC-4, AC-10).

## Compatibility considerations

- The insertion moves every line at or after `:341` down by the subsection's length. Nothing outside `plans/`
  cites a governance_01 line number in that range (Assumptions), and `tools/generate_adr_authority.py` locates
  the mirror by its `adr-section-header-list` guard comments
  (`tools/generate_adr_authority.py:79,88`), not by line number, so the mirror refresh is unaffected.
- Procedures 02, 05, and 06 must land in the same commit: the guide and the check inventory name the
  subsection title this procedure writes, and procedure 03 enforces the notation it defines.
- `tools/check_adr_structure.py:371-372` reads the governance_03 ledger for approval IDs and
  `tools/check_adr_structure.py:186-187` pins its allowed Status values to the governance_01 ADR Status
  Definitions section (test at `tests/tools/test_check_adr_structure.py:229`); this procedure touches neither
  the status list nor the ledger, so that test keeps passing unchanged.
- `docs/00_governance/` changes trigger `.github/workflows/governance-docs-consistency.yml`, which runs
  `tools/check_docs_structure.py`, `tools/check_canonical_document_prose.py`,
  `tools/check_issue_inventory_conformance.py`, and `tools/check_known_deviation_sync.py`; the last two pass
  today only for `check_known_deviation_sync.py` — `check_issue_inventory_conformance.py` already exits 1 on
  the pre-existing `AAL-042` finding recorded by adrr010 procedure 03, which this procedure does not touch.
- Overlap: `tools/TOOL_DESCRIPTIONS.md` is a frozen row of both this Plan and adrr012
  (`tools/check_plan_target_overlaps.py`); adrr012 edits the `check_adr_preservation.py` rows while procedure 06
  edits the `check_adr_structure.py` row, so no shared text region. Re-measured 2026-12-01 at HEAD
  `1aff0ab0e`: procedure 06's row is at `:98` (not `:93`) and adrr012's rows are at `:108` and `:243` (not
  `:100` and `:228`, which are that Plan's own recorded anchors).

## Security considerations

`N/A: documentation change. The rule it adds is the safety property: an approval record stops tracking a
list position it cannot silently move, which is what makes a later edit to a decision list detectable rather
than a quiet re-approval.`

## Rollback considerations

Revert the commit: the subsection is one insertion and procedures 02 to 06 point at it by title, so a partial
revert (keeping the guide sentence or the checker rules while removing the policy text) leaves a pointer with
no target and a gate enforcing a convention no document states. Revert all six procedures together.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> "All checks passed": the new `###` heading
   does not disturb the tail-section rules (`tools/check_docs_structure.py:208-220`) and the file stays under
   `MAX_SIZE` (`:41`) (AC-1, AC-6 of the Plan's size row).
2. `grep -c "^### ADR Decision and Invariant Identifiers$"` on the file returns 1, and the only heading of
   that name in `docs/` is this one (`grep -rn` over `docs/`), so AC-1 holds.
3. `git diff` shows exactly one inserted hunk ending before `## ADR Section Header Standardization`, and
   `:351-352`'s guard lines are byte-identical (AC-3).
4. `uv run python tools/generate_adr_authority.py --check` -> "No drift found" (AC-3, AC-10).
5. `uv run python tools/check_canonical_document_prose.py` and `uv run python tools/check_canonical_source_conflicts.py`
   -> exit 0 with no new finding naming the new subsection (AC-3).
6. `uv run python tools/check_adr_preservation.py` -> "No changed ADR files." (AC-11).
7. `wc -c` on the file stays below 32768, and `tools/_docs_size_exceptions.py` gains no entry.

## Completion criteria

- `docs/00_governance/governance_01_documentation-policy.md` carries exactly one
  `### ADR Decision and Invariant Identifiers` subsection, under `## ADR Change Protocol` and between
  `### ADR Responsibilities and Historical Content` and `## ADR Section Header Standardization` (AC-1).
- The subsection states the `DD-NN` form with its item and citation notations, the list-number anchor,
  append-only numbering with the reserved-gap declaration and its non-renumbering consequence, the
  fully-identified-list rule, cross-ADR attribution, and the approval-neutral status of an identifier-only or
  citation-only edit (AC-2).
- The subsection names no second normative source, references
  `### ADR Responsibilities and Historical Content`, and sits outside the `:351-352` generated guard block
  (AC-3).
- `tools/check_docs_structure.py`, `tools/generate_adr_authority.py --check`,
  `tools/check_canonical_document_prose.py`, and `tools/check_canonical_source_conflicts.py` report nothing
  new, and no ADR file is changed (AC-3, AC-11).

## Out of Scope

- Adding `DD-NN` identifiers to any ADR body, rewriting any existing positional citation, and the ADR-008
  migration itself: UNK-01 and UNK-02 (`plans/20261128-230626_adrr011_adr-stable-decision-ids.md:141,142`),
  carried by `issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`.
- A checker rule for invariant gap notation: the `INV-NN` conventions stay unenforced and belong to the
  ADR-006/ADR-007/ADR-008 verification Plans (Plan Out-of-Scope).
- Editing `## ADR Section Header Standardization`, the generated mirror, or any other governance_01 section.
- Registering a Canonical Source Registry entry or a `Needs Confirmation` ledger entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `:326-352` and confirm the `:340` insertion point | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-1 executed 2026-12-01; gates pass |
| 2 | Insert the `### ADR Decision and Invariant Identifiers` subsection | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | REQ-001, AC-2 executed 2026-12-01; gates pass |
| 3 | Keep `:341` onward and the `:351-352` guard block byte-identical | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-3 executed 2026-12-01; gates pass |
| 4 | Confirm no canonical-source wording and no new governance_04 link | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-3 executed 2026-12-01; gates pass |
| 5 | Run the documentation, mirror, canonical, and preservation gates | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-3, AC-11 executed 2026-12-01; gates pass |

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
- **Requirement ID**: `REQ-001` (one normative decision-item identifier convention in the document that governs ADR edits and approval); `REQ-006` (no accepted ADR text or citation changes)
- **Source issue**: issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-115242
- **Related target files**: `docs/00_governance/governance_01_documentation-policy.md`
