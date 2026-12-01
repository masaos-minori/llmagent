## Goal

Make the documentation-check inventory describe the rules procedure 03 adds: six bullets in
`### 10. ADR Structure Check` and a statement in `### 18. ADR Section Header Compliance` that the decision-item
identifier convention is enforced while positional citations stay review-only (`REQ-005`; AC-10).

## Scope
**Release unit**: N/A: no release unit; this procedure documents a checker whose behaviour procedure 03 changes

Plan Phase 3. Two edits in `docs/00_governance/governance_04_documentation-checks.md`, applied bottom-up:

- extend the one paragraph at `:234` under `### 18. ADR Section Header Compliance` (`:232`);
- append six bullets after the last existing bullet at `:175` in `### 10. ADR Structure Check` (`:165`).

No existing bullet, heading, section number, matrix row, or link is edited or removed. Lands in the same commit
as procedures 01 to 04 and 06.

## Assumptions

- Re-verified 2026-11-30 at HEAD `c83820662`: the file is 27859 B / 371 lines against `MAX_SIZE = 32768`
  (`tools/check_docs_structure.py:41`), leaving 4909 B. `### 10. ADR Structure Check (`check_adr_structure.py`)`
  is at `:165`, its intro line "Validates `docs/10_adr/*.md` structure:" at `:167`, its six bullets at
  `:168-175`, the blank line at `:176`, and `### 11.` at `:177`. `### 18. ADR Section Header Compliance` is at
  `:232` and is one paragraph at `:234`, ending "The review below covers what the tool cannot check."; the
  review items follow it.
- `## Automated Checks` numbers items 1-15 and `## Manual Checks` numbers items 16-21, stated at `:209`
  ("Numbering continues from `## Automated Checks` above (items 1-15); the manual checks are items 16-21").
  This procedure adds no section, so no number moves.
- `check_adr_structure.py` appears in this file exactly twice: `:165` (the section heading) and `:234` (the
  review paragraph). No Governance Verification Matrix row names it — the ADR rows nearby are `GV-003` at `:286`
  and `GV-004` at `:287`, whose Method is `check_docs_structure.py` — so no matrix row changes.
- `tools/check_auto_check_inventory.py` reads this file's `Method = Auto` matrix cells, plus the tool tables in
  `routing.md` and `rules/tool-gates.md`, and flags a documented token with no matching script under `tools/` or
  `scripts/` at Warning (`tools/check_auto_check_inventory.py:4-15`). The new text names only
  `check_adr_structure.py`, which exists, and adds no `Method = Auto` token.
- `tools/check_docs_content_policy.py --strict` is a blocking CI step
  (`.github/workflows/governance-docs-consistency.yml:97-100`), and this file documents at `:41` that
  change-history annotations naming an Issue, Plan, or implementation path are rejected in active documents. The
  new prose therefore names no such path: it names the migration only as "a citation migration".
- `tools/check_canonical_document_prose.py` reports unregistered canonical-status assertions matching
  `canonical source (?:for|of)`, `normative reference (?:for|of)`, `normative source (?:for|of)`,
  `authoritative source for`, `canonical authority (?:for|of)`, and `canonical definition (?:for|of)`
  (`tools/check_canonical_document_prose.py:92-97`). Today it reports nothing for this file (measured
  2026-11-30: no finding line names `governance_04`), even though `:234` already says "The single normative
  source of the headings is the `check_adr_structure.py` constants" — the sentence names a *section header
  list* rather than a registered claim type, and the tool's phrase list is what decides that, not the wording's
  intent. The new sentences use neither "canonical" nor "normative", so no new finding can appear.
- Link inventory, measured 2026-11-30: this file has six Markdown links (`grep -oE '\]\([^)]*\.md(#[^)]*)?\)'`),
  four of them to `governance_01_documentation-policy.md` with different anchors. `check_docs_structure.py`
  therefore already reports one finding for this file — `duplicate link ->
  '.../governance_01_documentation-policy.md' (appears 4 times)` — and that step runs with
  `continue-on-error: true` (`.github/workflows/governance-docs-consistency.yml:91-95`) while the plain
  structure check at `:88-89` is blocking. The new §18 sentence adds no link, so the count stays 4 and no new
  finding appears.
- Markdown anchors are not validated: `LINK_RE` (`tools/check_docs_structure.py:43`) captures the path up to
  `.md` and drops the `#…` fragment, and `check_links()` builds `resolved` from that capture (`:236,238`), so a
  fragment that names no heading is not reported. The plain-text reference used here ("Policy's ADR Decision and Invariant
  Identifiers subsection") follows the precedent at `docs/00_governance/governance_01_documentation-policy.md:345`
  ("see governance_04 §18 \"ADR Section Header Compliance\"") and cannot drift into an unresolvable link.
- No file outside `plans/` and `implementations/` cites a `governance_04` line number (measured 2026-11-30 by
  grepping `docs`, `rules`, `skills`, `tools`, `prompts`, `routing.md`, `AGENTS.md`), and the only name-based
  citations of this file point at section numbers (`governance_01_documentation-policy.md:345` cites §18), which
  this procedure does not renumber.

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: the file is 27859 B / 371 lines; `### 10. ADR Structure Check` at `:165` with its intro line at
  `:167`, six bullets spanning `:168-175`, blank `:176`, `### 11.` at `:177`; `### 18. ADR Section Header Compliance` at
  `:232` with its paragraph at `:234`; the numbering statement at `:209`; `GV-003` `:286`, `GV-004` `:287`;
  `MAX_SIZE` `check_docs_structure.py:41`, `LINK_RE` `:43`, `check_links()` resolution at `:236,238`; CI anchors
  `:88-89`, `:91-95`, `:97-100`; `check_canonical_document_prose.py:92-97`. No anchor correction.
- Clarification: the duplicate-link finding for this file appears only in the `--check-duplicates` run — measured at HEAD,
  `check_docs_structure.py docs/00_governance/governance_04_documentation-checks.md` alone prints "All checks passed", and
  with `--schema schemas/doc_front_matter.json --check-duplicates` it prints the `governance_01` four-link duplicate. That
  is the non-blocking CI step at `:91-95`; the blocking run at `:88-89` is clean. The new sentences add no link, so the
  count stays 4 and the finding stays the same.
- No file outside `plans/` and `implementations/` cites a `governance_04` line number at HEAD, and the new prose names no
  Issue, Plan, or `done/` path, so `check_docs_content_policy.py --strict` cannot gain a finding from this edit.
- Correction to the Validation plan step 3 expectation: `check_docs_content_policy.py --strict` does not exit 0 at HEAD. It
  exits 1 on one pre-existing warning, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85` (error-handling table), which is
  outside this procedure's target file. Measured after the edit: no warning names `governance_04_documentation-checks.md`,
  so the procedure's own claim — no new finding naming this file — holds.
- Post-edit measurement (2026-12-01): `check_docs_structure.py "docs/**/*.md"` -> All checks passed; the `--check-duplicates`
  run still reports only the existing `governance_01` duplicate link at count 4; `check_canonical_document_prose.py` -> no
  finding; `check_auto_check_inventory.py` -> no documented-but-absent or drifted token; `generate_adr_authority.py --check`
  -> No drift found. §10's bullets now span `:168-184` (six existing plus six new), the blank line before §11 is `:185`,
  and the §18 paragraph is at `:243`; the file is 28915 B / 380 lines, still under `MAX_SIZE = 32768`, so no
  `tools/_docs_size_exceptions.py` key is needed.

## Design decisions

- Six bullets, one per rule, in the order procedure 03 implements them (identifier equals number, one identifier
  one item, cited identifier exists in the named ADR, declared gap never reused, fully identified list, citation
  names its ADR). The plan's target row names "the six identifier rules", and §10 exists so a reviewer can tell
  which risk the gate covers: a compressed bullet hides the duplicate-identifier and reserved-gap rules that no
  other document states. The order matches AC-5 to AC-7 so a fixture name, a checker message, and an inventory
  bullet can be read side by side.
- Each bullet states the finding, not the algorithm, and ends with the severity in parentheses, matching the six
  existing bullets at `:168-175` (`… (Error)`, `… → Warning; …`). Severity is what a reviewer acts on.
- The scope statement ("the rules fire on the `DD-NN` form only, so an ADR with no identifier produces no
  finding") goes in §18, not §10. §10's bullets are findings the tool reports; "produces no finding" is not a
  finding, and §18's closing sentence — "The review below covers what the tool cannot check." — is the one place
  in this file designed for the boundary between enforced and reviewed. Positional `Decision Details #N`
  citations are named there, which is also where a reader looking for them will find them.
- §18 is extended, not restructured: the existing four sentences keep their text, the identifier rules join the
  first sentence's list of automatically verified items, and the new boundary sentence is inserted immediately
  before the closing sentence so the review list that follows it still reads as what the tool cannot check.
- Apply the two edits bottom-up (§18 `:234` first, then §10 after `:175`). §10's anchors `:165-:177` sit before
  §18, so editing the later paragraph first keeps every anchor this document quotes valid while the editor works.

## Alternatives considered

- One bullet summarising the identifier group: rejected, because the frozen target row names the six rules and
  four of them (duplicate identifier, reserved gap, partly identified list, attribution) exist nowhere else in
  the documentation set, so a single bullet would leave them undiscoverable from the check inventory.
- A new numbered section (for example a §10a or a new item in either list): rejected. Section numbers are the
  inventory's addressing scheme (`:209` states the 1-15 / 16-21 split) and existing documents cite them by
  number, so a new item would renumber §11 to §21 and every `§NN` citation that points at them.
- A new `GV-NNN` matrix row with `Method = Auto` and `check_adr_structure.py`: rejected. No matrix row names that
  tool today (`GV-003` at `:286` and `GV-004` at `:287` name `check_docs_structure.py`), `GV` ids are allocated
  by the matrix's own history, and `tools/check_auto_check_inventory.py` would then have to resolve a new id
  against `routing.md` and `rules/tool-gates.md` as well. §10 already records what the checker enforces.
- A `**Enforcement:**` line under §10, as §15 carries at `:205`: rejected, because §10 has none today and the
  commands that run the checker are already recorded in `.pre-commit-config.yaml:66-71`,
  `tools/_validation_gate_defs.py:600-606`, and `rules/tool-gates.md:60`.
- A Markdown link to the new governance_01 anchor (`#adr-decision-and-invariant-identifiers`): rejected. It
  would raise this file's governance_01 link count from 4 to 5, growing an existing duplicate-link finding, and
  anchors are not validated (`tools/check_docs_structure.py:43`), so the link would buy nothing a plain-text
  section reference does not already say.

## Implementation

### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure

1. Re-read `:165-:177` (§10 heading, intro, six bullets, the blank line before §11) and `:232-:234` (§18 heading
   and its paragraph) to confirm both insertion points, and `:41` (the rejected change-history annotation forms)
   and `:209` (the numbering statement) to confirm the two prose constraints.
2. Rewrite the single §18 paragraph at `:234` with the four-sentence text plus the new boundary sentence given in
   the Method block. Keep the existing link to
   `governance_01_documentation-policy.md#adr-section-header-standardization` byte-identical and keep the closing
   sentence last.
3. Insert the six new bullets after `:175`, before the blank line at `:176`, so §11 at `:177` still follows a
   single blank line.
4. Run the validation plan below; confirm `check_docs_structure.py` reports no finding naming this file beyond
   the one duplicate-link finding it reports today, `check_docs_content_policy.py --strict` stays clean, and
   `check_auto_check_inventory.py` names no new token.

### Method

```markdown
# :175+: Six bullets appended after the pending-approval bullet, in the order
# procedure 03 implements them. Existing bullets :168-:175 are untouched.

- Decision-item identifier `DD-NN` written after an item's number must equal that number (Error)
- One `DD-NN` identifies exactly one decision item in an ADR's decision list (Error)
- A `DD-NN` cited as `ADR-NNN DD-NN` must name an ADR body file whose decision list carries that identifier
  (Error)
- A number declared unused inside the decision list (`DD-NN is not used.`) must not appear as an item
  identifier or as a citation target (Error)
- A decision list that carries an identifier for one item must carry one for every item (Error)
- A `DD-NN` citation must name the ADR whose item it refers to; a `DD-NN` written with no ADR name is not a
  citation (Error)
```

```markdown
# :234 (Before -> After). Four existing sentences, the first extended and one new sentence before the last.
# Before:
The heading list, heading order, template-instruction residue and global `INV-NNN` ids are verified automatically by `check_adr_structure.py` (section ADR Structure Check above). The single normative source of the headings is the `check_adr_structure.py` constants; the readable list in [Policy's ADR Section Header Standardization](governance_01_documentation-policy.md#adr-section-header-standardization) is a generated mirror of those constants written only by `generate_adr_authority.py` inside a guard block, with drift gated by `generate_adr_authority.py --check`. That Policy section also lists the duplicate notes shared across all ADRs. The review below covers what the tool cannot check.
# After:
The heading list, heading order, template-instruction residue, global `INV-NNN` ids, and the decision-item `DD-NN` identifier rules are verified automatically by `check_adr_structure.py` (section ADR Structure Check above). The single normative source of the headings is the `check_adr_structure.py` constants; the readable list in [Policy's ADR Section Header Standardization](governance_01_documentation-policy.md#adr-section-header-standardization) is a generated mirror of those constants written only by `generate_adr_authority.py` inside a guard block, with drift gated by `generate_adr_authority.py --check`. That Policy section also lists the duplicate notes shared across all ADRs. The `DD-NN` notation those rules read is stated in Policy's "ADR Decision and Invariant Identifiers" subsection; the rules read that notation form only, so a decision list that carries no identifier produces no finding, and a positional `Decision Details #N` citation stays review-only until a citation migration names the ADR it refers to. The review below covers what the tool cannot check.
```

### Details

- The six bullets use the file's own bullet shape: the finding first, severity in parentheses last, no bold
  label, and at most two lines each (the two longest existing bullets, `:169-171` and `:175`, are longer than
  any of these). No bullet quotes a file path, so `tools/check_docs_content_policy.py`'s implementation-location
  patterns have nothing to match.
- `DD-NN` and `ADR-NNN DD-NN` stay backticked, like `INV-NNN` at `:173` and `:234`. Backticks are also what keep
  them out of `tools/check_tool_descriptions_sync.py`'s `_BACKTICKED_PY_RE` (`` `([a-zA-Z0-9_]+\.py)` ``,
  `tools/check_tool_descriptions_sync.py:36`), which scans only `` `name.py` `` tokens and would otherwise treat
  a bare identifier token as a filename claim.
- Bullet 3 and bullet 6 are the two halves of AC-6 and read as a pair: bullet 3 rejects a citation whose target
  ADR does not carry the identifier, bullet 6 rejects a citation with no target ADR at all. Keeping them separate
  is what lets a reviewer tell "wrong target" from "missing attribution", which are different fixes.
- The §18 boundary sentence names three facts a reviewer needs together: where the notation is defined, that an
  unidentified list is out of scope, and that positional citations are not yet enforced. Naming them in §18 is
  also the record that the enforcement is additive, which is the claim AC-8 makes testable.
- Do not write counts (ADRs, items, citation sites) into either edit. The file already keeps counts out of these
  two sections, and a count in a live governance document is the kind of claim `tools/detect_stale_references.py` reports
  once the repository moves.

## Compatibility considerations

- Procedures 01, 03, and 06 must land in the same commit: the §18 sentence names the subsection procedure 01
  writes, the six bullets name the rules procedure 03 implements, and procedure 06's description row names the
  same rules. Documenting rules that do not exist yet makes this file's inventory false for the length of one commit.
- The insertion moves every line at or after `:176` down by six lines, and the §18 rewrite moves every line at or
  after `:235` by the paragraph's growth. Nothing outside `plans/` and `implementations/` cites a `governance_04`
  line number (Assumptions), and the name-based citations in `docs/00_governance/governance_01_documentation-policy.md:345`
  and procedure 01's new subsection point at section numbers and section titles, which are unchanged.
- `tools/check_adr_preservation.py` compares only changed files under its default `--dir docs/10_adr`
  (`tools/check_adr_preservation.py:246-249,286`), so this file is not compared; the only `docs/10_adr/` change in
  this plan is procedure 02's guide sentence (AC-11).
- The overlap with the migration plan on `tools/TOOL_DESCRIPTIONS.md` (recorded in the Plan's Assumptions) does
  not touch this file: `governance_04` is not a target row of that plan, so no rebase conflict is expected here.
- `docs/00_governance/governance_04_documentation-checks.md` is listed as a `related:` entry in several documents'
  front matter (for example the guide's own front matter and `governance_03`'s); front matter cites the basename,
  not a section, so no front matter edit is needed.

## Security considerations

`N/A` for the classic sense; this file is the inventory a reviewer uses to decide which gate covers which risk.
Its accuracy is the control: an enforced rule absent from §10 reads as "no gate covers this", which is how an
approval-protecting rule gets bypassed in review.

## Rollback considerations

Delete the six bullets and restore the §18 paragraph's four sentences; nothing else in the file changes and no
generated block is involved, so the revert is a two-hunk removal. Reverting procedure 03 without reverting this
procedure leaves §10 naming rules the checker no longer has, so the two revert together; `tools/check_adr_preservation.py`
does not gate this file, so no waiver or re-approval is needed to roll it back.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> "All checks passed" (blocking CI step
   `.github/workflows/governance-docs-consistency.yml:88-89`) (AC-10).
2. `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json
   --check-duplicates` -> this file's only finding is the existing `duplicate link ->
   '.../governance_01_documentation-policy.md' (appears 4 times)`; the count stays 4 (continue-on-error step
   `:91-95`).
3. `uv run python tools/check_docs_content_policy.py --strict` -> exit 0 (blocking step `:97-100`).
4. `uv run python tools/check_canonical_document_prose.py` -> no finding naming
   `governance_04_documentation-checks.md` (measured baseline: none).
5. `uv run python tools/check_auto_check_inventory.py` -> no new documented-but-absent token (Warning-level,
   non-blocking).
6. `uv run python tools/generate_adr_authority.py --check` -> "No drift found." (procedure 01's guard block and
   this file's generated-mirror sentence must still agree).
7. `wc -c docs/00_governance/governance_04_documentation-checks.md` -> under 32768 B (27859 B plus roughly 1.1 KB
   of added text).
8. `uv run python tools/run_validation_gates.py` -> the gate mapping for the changed docs file runs the same
   checkers as steps 1 to 6, with no new gate required (AC-10).

## Completion criteria

- `### 10. ADR Structure Check` lists the six identifier rules as Errors, in the order procedure 03 implements
  them, alongside the six existing bullets (AC-10).
- `### 18. ADR Section Header Compliance` states that the identifier rules are enforced, names Policy's "ADR
  Decision and Invariant Identifiers" subsection as the place the notation is stated, and says explicitly that an
  unidentified decision list produces no finding and a positional `Decision Details #N` citation stays review-only
  (AC-10).
- The file adds no section, no section renumbering, no matrix row, and no new link, and the new prose names no
  Issue, Plan, or implementation path, and the gates in the Validation plan report no new finding naming this
  file (AC-10).
- The six existing bullets, the §11 to §21 numbering, and the `generate_adr_authority.py` mirror sentence stay
  byte-identical.

## Out of Scope

- Rewriting the positional `Decision Details #N` citations this file names as review-only: that is the migration
  plan's `REQ-002` documentation work, and its `governance_04` rows are not part of this plan.
- Governance Verification Matrix rows: no `GV` id changes, because no new tool and no new `Method = Auto` token
  is introduced.
- `rules/tool-gates.md`: its `:60` row already maps an ADR structure risk to `uv run python tools/check_adr_structure.py`,
  and this change adds no new checker command, so no gate row is added (the same judgement procedure
  `20261130-091329_07_rules_tool-gates.md.md` applied to `check_db_separation.py`).
- `docs/00_governance/governance_01_documentation-policy.md` prose (procedure 01), the ADR guide sentence
  (procedure 02), the checker (procedure 03), its fixtures (procedure 04), and the tool inventory row
  (procedure 06).
- Adding a `--files` or severity option contract description: the checker's invocation sites pass no arguments
  (`.pre-commit-config.yaml:66-71`, `tools/_validation_gate_defs.py:600-606`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `:41`, `:165-:177`, `:209`, `:232-:234` | Completed | — | — | REQ-005 |
| 2 | Extend the §18 paragraph at `:234` | Completed | — | — | AC-10 |
| 3 | Append the six §10 bullets after `:175` | Completed | — | — | AC-10 |
| 4 | Run the validation plan and confirm no new finding naming this file | Completed | — | — | no new finding naming this file; content policy --strict stays at its pre-existing 22_mcp warning, not caused by this edit |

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
- **Requirement ID**: `REQ-005` (the enforced rules are recorded in the check inventory and the tool inventory)
- **Source issue**: issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-115242
