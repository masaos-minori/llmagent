## Goal

Make ADR decision items addressable by stable identifiers that a checker enforces, so an approval scope cannot silently move when a decision list is edited: state the identifier convention once in the documentation policy, enforce it additively in the ADR structure checker with unit fixtures, and document it in the ADR check inventory — while applying it to no ADR body, because whether the 189 existing decision items are migrated is an unresolved maintainer decision.

## Priority

Low

## Scope

- **In-Scope**:
  - One `### ADR Decision and Invariant Identifiers` subsection under `## ADR Change Protocol` in `docs/00_governance/governance_01_documentation-policy.md`: per-ADR `DD-NN` identifiers; an identifier equals the item's source list number; identifiers are append-only, never renumbered; a declared gap (`DD-NN is not used.`) is reserved and never reused; a citation names the ADR whose item it refers to; an identifier-only or citation-only edit stays in the class governance_01 `:329` already defines as not reopening approval.
  - One sentence in `docs/10_adr/adr_00_document-guide.md` `## Canonical Sources` pointing at that subsection, so the convention keeps exactly one owner and the guide keeps pointing at governance_01 as it already does at `:19`.
  - One additive rule group in `tools/check_adr_structure.py`: identifier/list-number agreement, duplicate identifiers, dangling `DD-NN` citations, reserved-gap integrity, no partially identified decision list, and cross-ADR citations that must name the ADR; wired into `collect_issues()`; scoped to the identifier form so an ADR carrying no identifier produces no finding.
  - Unit fixtures for each rule in `tests/tools/test_check_adr_structure.py`, built on the module's existing in-memory `DocFile` pattern.
  - The new rules recorded where ADR checks are documented: the `### 10. ADR Structure Check` bullet list and the `### 18. ADR Section Header Compliance` review paragraph in `docs/00_governance/governance_04_documentation-checks.md`, plus the `check_adr_structure.py` row in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**:
  - Renumbering or reordering any ADR `### Decision Details` list, and any change to an accepted ADR's Decision, Invariants, Verification, Known Deviations, or Approval text.
  - Adding `DD-NN` identifiers to the 14 ADRs that carry a `### Decision Details` list (189 items), including the ADR-008 migration the Issue names at `:31` and `:56`: which ADRs migrate is UNK-01, and the protected-text half of that migration is UNK-02.
  - Rewriting any existing `Decision Detail` citation, including the 28 citations inside the `## Approval` and `## Known Deviations` sections that `tools/check_adr_preservation.py` protects at ERROR (`rules/tool-gates.md:53`): UNK-02.
  - Attributing or fixing the pre-existing dangling cross-ADR citation in ADR-006 (`:76,203`): UNK-03. The new rules validate the identifier form only, so they do not flag positional citations today.
  - A checker rule for invariant-id gap notation: ADR-009 states `INV-09 is not used.` (`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:169`) and ADR-002 states the non-renumbering rule (`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:224`); both conventions exist unenforced and belong to the ADR-006/ADR-007/ADR-008 verification plans.
  - A new checker file: the rules extend the existing ADR checker instead of adding a tool, so no `tools/` file is added and `tools/check_tool_descriptions_sync.py` sees no add or remove.

## Background

ADRs record approved decisions as numbered items under `### Decision Details`, and approval bullets, invariant texts, Guides, References, and the invariant-coverage manifest name those items positionally: `Decision Detail 4`, `Decision Details #23`, `Decision Details 23 to 25`, `Decision 9`, `Decision #12`. `docs/10_adr/` holds 107 such citations across the 11 ADRs that cite them, and 155 across `docs/`, `registry/`, `tests/`, and `tools/` combined. A positional citation means "whatever is at this list position now", so inserting, deleting, or reordering an item silently moves what an approval record covers. ADR-002 `:224` already states the rule for the neighbouring namespace — invariant IDs are not contiguous and must not be renumbered — and `config/adr_authority.toml` `:11` shows the repository's existing machine-readable decision key form (`decision_target = "agent.workflow-control"`). The Issue asks for the same stability for decision items, with a checker enforcing it.

## Problem

Verified, and the Issue's premise holds:

- No document defines a decision-item identifier convention. `docs/10_adr/adr_00_document-guide.md` has no numbering or gap section, and `docs/00_governance/governance_01_documentation-policy.md` `## ADR Change Protocol` (`:326`) governs edits and approval but never names a decision item.
- Notation is inconsistent across the repository, counted in `docs/10_adr/` and `docs/00_governance/`: `Decision Detail #N` (68), `Decision Detail N` (24), `Decision Details #N` (27), `Decision Details N to M` (3), `Decision N` (34), and `Decision #N` (1). Only 32 of the 151 citations in `docs/` name the ADR whose item they mean; 119 carry no attribution and resolve only against the file they sit in.
- All 189 decision items in the 14 ADRs that carry a `### Decision Details` list are contiguous `1..N`, so no identifier anchor exists today and nothing distinguishes an intentional item from a shifted position.
- A dangling citation already exists. `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:76` and `:203` cite `Decision Detail #22` without naming an ADR; ADR-006 carries 20 items, so the citation is valid only if it means ADR-008, which carries 27 (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:115-143`). Whether it names the wrong ADR or the wrong number is undecidable from the text.
- No checker validates a decision-item citation. `tools/check_adr_structure.py` covers headings, template residue, global `INV-NNN` ids, Status values, and pending-approval ledger ids; `tools/check_adr_reference.py` covers the matrix `Source ADR` column and front matter. `uv run python tools/generate_adr_authority.py --check` reports "No drift found", so the Issue's generator-defect speculation is refuted: the gap is missing rules, not a generator fault.
- The Issue's own migration instruction collides with an existing gate. Issue `:31` and `:56` ask to migrate ADR-008's approval references, and ADR-008 carries 6 citations inside `## Approval` and 2 inside `## Known Deviations`; `tools/check_adr_preservation.py` reports "section '…' text changed" as ERROR (exit 1) for those two sections, its `main()` accepts only `files`, `--base`, and `--dir`, so no waiver flag exists, and the tool is documented only at `rules/tool-gates.md:53` — it has no entry in `.pre-commit-config.yaml`, `.github/workflows/`, or `tox.ini`, so it is a manual gate a change must still pass. The `## Decision` half (31 citations) is WARNING-class and passable with a sentence-level mapping.

## Reason for Change

An approval record names the decisions it approved. With positional citations, editing a decision list edits the meaning of every approval bullet, invariant, and manifest entry that cites it, and no gate reports the shift: `tools/check_adr_preservation.py` compares section text and token counts (`rules/tool-gates.md:53`) but has no notion of a decision identifier. Stable identifiers make a moved reference detectable, which is what the Issue requests.

## Implementation Intent

1. State the convention once, in the document that already owns ADR edit and approval rules (governance_01 `## ADR Change Protocol`), and link it from the ADR directory guide without creating a second source.
2. Enforce the convention in the checker that already owns ADR body structure (`tools/check_adr_structure.py`), with rules that fire only on the identifier form so the current repository passes unchanged.
3. Cover each rule with a unit fixture in the existing checker test module.
4. Record the enforced rules wherever ADR checks and tools are documented, so the gate inventory and the tool inventory stay accurate.

## Requirements

- `REQ-001`: one normative decision-item identifier convention exists, in the document that governs ADR edits and approval, and defines the identifier form, its anchor to the source list number, append-only numbering, reserved gaps, citation attribution, and its approval-neutral status.
- `REQ-002`: the ADR directory guide points at that convention without restating it, keeping one authoritative owner.
- `REQ-003`: the ADR structure checker enforces identifier agreement, no duplicate identifier, no dangling identifier citation, no reuse of a reserved gap, no partially identified decision list, and attribution for cross-ADR identifier citations, additively: no finding for an ADR that carries no identifier.
- `REQ-004`: each new rule has a unit fixture, and the live repository still passes the checker.
- `REQ-005`: the documented ADR check inventory and the tool description describe the enforced rules.
- `REQ-006`: no accepted ADR body, invariant, Known Deviations text, or Approval text changes, and no existing citation is rewritten; the migration that would require them stays an open decision.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed: 6 rows, all `Verified`, 0 path-audit findings, `tools/check_workitem_structure.py` reports no findings; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

**Target row contract**:

- Exactly one row per file: an existing file, or a file the plan will create. No
  directory rows, no second row for the same file, no `*` or glob patterns. A row
  that cites a test asserts only that the test passes as written. A new-test row
  states the behavior its initial content asserts.
- Every validation status in this table starts with `Verified`, `Waived`,
  `Draft`, or `Blocked`, then states what was checked.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Modify: add one `### ADR Decision and Invariant Identifiers` subsection between `### ADR Responsibilities and Historical Content` (`:333`) and `## ADR Section Header Standardization` (`:341`), stating the `DD-NN` form, its anchor to the item's source list number, append-only numbering, the reserved-gap declaration form, the rule that every item of an identified list carries an identifier, the rule that a citation names the ADR whose item it refers to, and that an identifier-only or citation-only edit does not reopen approval | No document today defines a decision-item identifier, so 107 positional citations inside `docs/10_adr/` and 155 across the repository name a list position rather than a decision; the section that governs ADR edits and approval is the only place a renumbering rule can bind an approval record | `REQ-001`; AC-1, AC-2, AC-3 | `## ADR Change Protocol` at `:326`; the approval-neutral edit class at `:329`; `### ADR Responsibilities and Historical Content` at `:333`; `## ADR Section Header Standardization` at `:341` and the generated mirror guard block at `:351-352`, which this edit must not enter; the file is 25585 B against the 32768 B `MAX_SIZE` (`tools/check_docs_structure.py:40`), leaving 7183 B, so no ceiling entry is needed | `tools/check_docs_structure.py` | Verified: section anchors and byte headroom read from the file at HEAD `704137d8fa3a` |
| `docs/10_adr/adr_00_document-guide.md` | Modify: extend the one sentence in `## Canonical Sources` (`:87`) so it names the decision-item identifier convention and points at the governance_01 subsection; no new heading | The guide states no numbering or gap convention in any of its sections (`Purpose`, `Known Deviations`, `Reading Order`, `File Naming`, `ADR Authority Model`, `AI Query Routing`, `Canonical Sources`, `Known Issues / Deferred Items`, `Reference API`, `Keywords`), while `:19` already assigns ADR content rules to governance_01; the pointer must exist where a reader of an ADR looks | `REQ-002`; AC-4 | Guide `:19` and `:87`; `tools/check_docs_structure.py:345-360` requires a `## Keywords` section and forbids a body `## Related` section, and `tools/check_adr_structure.py:184` (`_ADR_FILE_RE`) scopes the ADR body rules to `adr_02_*` files, so a guide sentence changes nothing structural; the guide is 5581 B | `tools/check_docs_structure.py` | Verified: guide sections and byte size read at HEAD `704137d8fa3a` |
| `tools/check_adr_structure.py` | Modify: add one `check_decision_identifiers()` rule group with the six additive checks (identifier equals list number; no duplicate identifier; a cited `DD-NN` exists in the named ADR; a declared `DD-NN is not used.` gap is never reused; every item of a list that carries one identifier carries one; a cross-ADR identifier citation names the ADR), extend the module docstring's rule list, and append the group to the `collect_issues()` return chain | The Issue requires the convention to be enforced, not recommended; this module already owns ADR body structure, and its rules fire only on the identifier form, so the 14 ADRs that carry no identifier produce no finding and the gate stays green | `REQ-003`; AC-5, AC-6, AC-7, AC-8 | `collect_issues()` at `:375-384` (six rule groups chained, `discover_md_files(ADR_DIR, prefix="")` at `:376`); the per-file guard pattern `_ADR_FILE_RE.match(...)` at `:216`, `:260`, `:305`, `:329`; `_top_level_headings()` at `:200-210`; `_GLOBAL_INV_RE` at `:183` as the notation-rule precedent; `Issue` and `DocFile` shapes in `tools/_docs_consistency_lib.py:25-44`; the module is 15469 B against the 24576 B `DEFAULT_LIMIT` (`tools/check_module_size.py:38`, `rules/tool-gates.md:22`), leaving 9107 B, so no entry in `tools/check_module_size_tools_baseline.txt` is needed | `tests/tools/test_check_adr_structure.py` | Verified: rule-chain shape, guards, and byte headroom read at HEAD `704137d8fa3a` |
| `tests/tools/test_check_adr_structure.py` | Modify: add one `TestCheckDecisionIdentifiers` class with a fixture per rule (matching identifier, mismatched number, duplicate identifier, dangling citation, reused reserved gap, partially identified list, unattributed cross-ADR citation) plus a no-identifier pass-through fixture, calling the rule function directly on `_doc()` built files | A rule with no fixture is invisible to the next editor, and the module's stated pattern is direct function calls on in-memory files rather than live `docs/10_adr` validation | `REQ-004`; AC-8, AC-9 | Module docstring `:1-10` states the direct-call pattern and that live validation is exercised by running the tool, not duplicated here; `_doc()` helper at `:33-40`; imports of the module's constants and check functions at `:16-31`; class-per-rule grouping at `:41`, `:67`, `:131`; the file is 11500 B and test files are not size-gated | `tests/tools/test_check_adr_structure.py` | Verified: helper, imports, class grouping, and size read at HEAD `704137d8fa3a` |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify: add the six identifier rules to the `### 10. ADR Structure Check` bullet list (`:167-175`), and extend the `### 18. ADR Section Header Compliance` review paragraph (`:232-235`) so the decision-item convention is named as enforced rather than reviewed | Section 10 is the inventory of what the ADR checker validates and section 18 states what remains review-only; leaving the new rules out makes the gate inventory false | `REQ-005`; AC-10 | `### 10. ADR Structure Check (check_adr_structure.py)` at `:165` with its bullet list at `:167-175`; `### 18. ADR Section Header Compliance` at `:232` and its "covers what the tool cannot check" sentence at `:234`; the file is 27859 B against 32768 B, leaving 4909 B | `tools/check_docs_structure.py` | Verified: section anchors and byte headroom read at HEAD `704137d8fa3a` |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the `check_adr_structure.py` row at `:89`, so its description names the decision-item identifier rules alongside the existing heading, template-residue, status, and pending-approval checks | The tool's checked behaviour changes and this file is the tool inventory; a stale row is exactly the drift `tools/check_tool_descriptions_sync.py` exists to prevent | `REQ-005`; AC-10 | Row `:89`; `tools/check_tool_descriptions_sync.py:41-48` verifies each `tools/*.py` file and each documented row exist in both directions (`rules/tool-gates.md:26`); the file is 131401 B and the size ceilings in `tools/check_docs_structure.py:40` apply to `docs/` only | `N/A: documentation row, checked by the tool-description sync gate` | Verified: row position, sync-gate scope, and size read at HEAD `704137d8fa3a` |

## Reference Files

**Reference marker**: a row in this table commits to no change in the named file
beyond the `Why It Must Be Read` column.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | The largest decision list (27 items, `:115-143`) and the densest citation load (47 positional citations, 6 in `## Approval` at `:410-418`, 2 in `## Known Deviations`); it is the file a migration would touch first and the one whose 20 B headroom prices that migration | `REQ-001`, `REQ-006`; UNK-01, UNK-02 |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Holds the confirmed dangling citation: `:76` and `:203` cite `Decision Detail #22` with no ADR named, against a 20-item list | `REQ-003`, `REQ-006`; UNK-03 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | `:224` already states the neighbouring rule for invariant ids ("IDs are not contiguous … do not renumber them"), the wording the new decision-item rule must agree with | `REQ-001` |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | `:169` states `INV-09 is not used.`, the reserved-gap notation the decision-item gap form mirrors | `REQ-001`, `REQ-003` |
| `docs/10_adr/adr_02_07_016_adr-authority-model.md` | Defines which document is authoritative for what an ADR holds, which is why the convention lands in governance_01 and the guide only points | `REQ-001`, `REQ-002` |
| `tools/check_adr_preservation.py` | The gate an identifier migration must pass: `_ERROR_SECTIONS = ("Known Deviations", "Approval")` and the section-text comparison at `:161-166`, plus the `## Decision` WARNING path at `:167-173` that requires a sentence-level mapping | `REQ-006`; UNK-02 |
| `tools/check_adr_reference.py` | The neighbouring ADR checker, read to confirm that cross-file citation validation is not already owned there and that the new rules belong in `check_adr_structure.py` | `REQ-003` |
| `config/adr_authority.toml` | `decision_target` keys (for example `:11`) are the repository's existing machine-readable decision identifiers; the convention must not collide with them | `REQ-001` |
| `registry/manifests/invariant_coverage.yaml` | `:105` carries `INV-04 (Decision Detail #15)`: a generated file whose positional citation a migration would have to regenerate | `REQ-006`; UNK-01 |

## Acceptance Criteria

- `AC-1`: `docs/00_governance/governance_01_documentation-policy.md` contains one `### ADR Decision and Invariant Identifiers` subsection under `## ADR Change Protocol` and nowhere else.
- `AC-2`: the subsection states the identifier form, the list-number anchor, append-only numbering with a reserved gap, cross-ADR citation attribution, and the approval-neutral status of an identifier-only or citation-only edit.
- `AC-3`: the policy names no second normative source: the subsection references `### ADR Responsibilities and Historical Content` and is outside the `generate_adr_authority.py` guard block at `:351-352`.
- `AC-4`: `docs/10_adr/adr_00_document-guide.md` points at the subsection and adds no new heading.
- `AC-5`: `tools/check_adr_structure.py` reports an ERROR when an item's `DD-NN` does not equal its list number, and an ERROR for a duplicate `DD-NN` in one ADR.
- `AC-6`: it reports an ERROR when a `DD-NN` citation names an ADR whose decision list has no such item, and an ERROR when a cross-ADR identifier citation names no ADR.
- `AC-7`: it reports an ERROR when a number declared as `DD-NN is not used.` appears as an item identifier or a citation target in the same ADR, and an ERROR when a decision list carries an identifier for some items and none for others.
- `AC-8`: with no ADR carrying an identifier, `uv run python -m tools.check_adr_structure` exits 0 with no finding, and every new rule has a fixture that drives it in both directions.
- `AC-9`: `uv run pytest tests/tools/test_check_adr_structure.py` passes, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` passes with the enlarged checker.
- `AC-10`: `### 10. ADR Structure Check` and `### 18. ADR Section Header Compliance` in `governance_04` describe the enforced rules, `tools/TOOL_DESCRIPTIONS.md` `:89` names them, and `uv run python tools/check_tool_descriptions_sync.py` plus `uv run python tools/generate_adr_authority.py --check` report no drift.
- `AC-11`: no `docs/10_adr/*.md` file appears in the change, so `uv run python tools/check_adr_preservation.py` reports no section-text or test-citation finding.

## Tests

- Unit (fixtures in `tests/tools/test_check_adr_structure.py`): identifier/number agreement, mismatch, duplicate identifier, dangling cross-ADR citation, unattributed cross-ADR citation, reserved-gap reuse, partially identified list, and the no-identifier pass-through that keeps the current repository clean.
- Regression: the module's existing scenario classes stay unchanged, so no current rule loosens; `test_live_repository_has_no_findings`-style live expectations stay green.
- Gate commands: `uv run python -m tools.check_adr_structure`; `uv run pytest tests/tools/test_check_adr_structure.py`; `uv run python tools/check_docs_structure.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/generate_adr_authority.py --check`; `uv run python tools/check_adr_preservation.py` (no ADR file changes).
- No `scripts/` module and no runtime behaviour changes, so no integration or deployment test is added; `deploy.sh` is untouched.

## Documentation Impact

- `docs/00_governance/governance_01_documentation-policy.md`: one new subsection under `## ADR Change Protocol`.
- `docs/10_adr/adr_00_document-guide.md`: one sentence in `## Canonical Sources`.
- `docs/00_governance/governance_04_documentation-checks.md`: the ADR Structure Check bullet list and the section-header review paragraph.
- `tools/TOOL_DESCRIPTIONS.md`: the `check_adr_structure.py` row.
- No ADR, index row, or generated manifest changes in this plan: the citation migration that would touch them is UNK-01 and UNK-02, and `registry/manifests/` regeneration is therefore not part of any step.

## Assumptions

- The Issue's own `不明` (`issues/20261125-103317_adrr011_adr-stable-decision-ids.md:53`, "repository-wide migration or ADR-008 only") is a maintainer decision, so the approved scope is the convention plus enforcement plus documentation, and no ADR body is touched. Recorded as UNK-01.
- Additive enforcement is meaningful without a migration: the rules bind the moment an ADR amends its decision list, and an amended list is the only moment identifiers can be added without rewriting approved text.
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is 54845 B against its accepted ceiling 54865 (`tools/_docs_size_exceptions.py:65`) and `docs/10_adr/adr_01_index.md` is 45685 B, exactly at its ceiling (re-accepted 2026-11-29 by adrr003; both ceilings live in `tools/_docs_size_exceptions.py:65,108`, not `tools/check_docs_structure.py`): an ADR-008 identifier pilot therefore needs a dated ceiling re-acceptance and an `adr_01_index.md` re-acceptance if its citations are rewritten. That cost is stated here and not paid in this plan.
- The Issue's Implementation Intent (`:22`) and Target Files (`:25`) name the ADR guide as the place to define the convention. This Plan defines it in governance_01 and gives the guide a pointer instead, because `docs/10_adr/adr_00_document-guide.md:19` already states that what an ADR holds and how amendments are marked are defined in `governance_01_documentation-policy.md`, and `docs/10_adr/adr_02_07_016_adr-authority-model.md` makes the guide non-normative; a second normative statement in a guide would create a Canonical Source conflict. The Issue's named guide file is still a target row, so the deviation is one sentence of placement, not a skipped file.
- `tools/check_adr_preservation.py` is a manual gate documented only at `rules/tool-gates.md:53`: no `.pre-commit-config.yaml` hook, no CI step, and no waiver flag in its `main()` argument list (`files`, `--base`, `--dir`). Its ERROR on `## Approval` and `## Known Deviations` text therefore cannot be bypassed by an option, which is why UNK-02 is a decision request rather than an implementation detail.
- Overlap judgement with the frozen Plans in this batch: `tools/TOOL_DESCRIPTIONS.md` is also a target row of the adrr009 Plan (`20261128-220018`), which edits the `check_db_separation.py` row at `:160` while this Plan edits the `check_adr_structure.py` row at `:89`: compatible, no shared text region, sequencing note only. No other target file of this Plan is a target row of any frozen Plan; `tools/check_docs_structure.py`-class rows deliberately do not appear here because no document exceeds its ceiling, which keeps this Plan clear of the ceiling and baseline rows of adrr007, adrr008, adrr009, and adrr010.
- Sequencing note, not a dependency: the decision-item convention is written so that the ADR-006, ADR-007, and ADR-008 verification plans (adrr006, adrr007, adrr008) can adopt it later; their invariant-gap and matrix rows are unaffected by this Plan because no invariant text and no index row changes here.
- Notation precedent, not an invention: the reserved-gap form mirrors `INV-09 is not used.` (`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:169`) and the non-renumbering rule mirrors `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:224`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the 189 decision items in the 14 ADRs that carry a `### Decision Details` list get identifiers, only ADR-008's 27 get them as the Issue proposes at `:31` and `:56`, or identifiers appear only when an ADR next amends its list | The Issue states the alternatives and no maintainer choice (`issues/20261125-103317_adrr011_adr-stable-decision-ids.md:53`); no document ranks the options | Maintainer decision recorded in the companion Unknowns Issue. Non-blocking: this Plan's scope works under every answer, because the convention and the checker are identical in all three cases Decision 2026-11-29 (maintainer, via the unknowns review): ADR-008 first (its 27 items and 47 citations); the other ADRs stay out of the migration Plan. | False |
| UNK-02 | Whether existing positional citations inside `## Approval` and `## Known Deviations` (28 across five ADRs) may be rewritten into identifier form, and if so under what approval classification | `tools/check_adr_preservation.py` errors on any text change in those two sections (`rules/tool-gates.md:53`) and exposes no waiver flag, and `governance_01:337` forbids an Amendment section, so the choice is between classifying the rewrite as the approval-neutral edit at `:329` or as an approved-text change needing a new approval record, which would in turn need the gate rule itself amended | Maintainer decision recorded in the companion Unknowns Issue. Non-blocking: no protected citation changes here Decision 2026-11-29 (maintainer, via the unknowns review): a citation-form rewrite inside `## Approval` or `## Known Deviations` is approval-neutral under `governance_01:329`; the migration Plan states that in `governance_01` and reconciles `tools/check_adr_preservation.py` with it before touching protected text. | False |
| UNK-03 | What `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:76` and `:203` mean by `Decision Detail #22`: the wrong ADR name, the wrong number, or an intended ADR-008 reference | ADR-006 carries 20 decision items and ADR-008 carries 27; neither citation names an ADR, so under the new rule both are dangling. ADR-008 item 22 (`:108` in its Decision Details list) is the schema-mismatch rule, which is the rule both sentences cite, so an omitted `ADR-008` name is the likeliest reading — but the two sentences sit in `## Decision` (`:64`) and `## Invariants` (`:195`), where `tools/check_adr_preservation.py` requires a sentence-level mapping in the change report (`rules/tool-gates.md:53`), so resolving it is an accepted-text edit, and no ledger entry records the intent | Maintainer decision recorded in the companion Unknowns Issue. Non-blocking: the new rules validate identifier-form citations only, so the ambiguity is reported by this Plan rather than silently "fixed" | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Modify | Medium: the policy every ADR edit and every ADR checker cites; a wrong approval-neutrality clause would change how amendments are approved | 5 | Medium (2 authors) | rsynced via `deploy/deploy.sh` (docs) |
| `docs/10_adr/adr_00_document-guide.md` | Modify | Low: one pointer sentence in the directory guide, read by every ADR editor and by the AI query routing table | 8 | Medium (2 authors) | rsynced via `deploy/deploy.sh` (docs) |
| `tools/check_adr_structure.py` | Modify | Medium: a pre-commit hook (`adr-structure`, `.pre-commit-config.yaml:66-71`) and a CI step read it; a wrong rule fails every ADR edit | 2 | Low (2 authors) | not applicable (tooling) |
| `tests/tools/test_check_adr_structure.py` | Modify | Low: test-only, but it is the only place the new rules are exercised with a failing case | 3 | Low (1 author) | not applicable |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Medium: the check inventory a reviewer uses to decide which gate covers which risk | 7 | Medium (2 authors) | rsynced via `deploy/deploy.sh` (docs) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: an inventory description row, checked for existence in both directions | 86 | Medium (2 authors) | not applicable |

## Design

1. **Identifier form and owner.** Per-ADR identifiers `DD-NN`, cited as `ADR-008 DD-04` across files, defined once in `governance_01_documentation-policy.md` under `## ADR Change Protocol`. The Issue writes the form as `DD-###` (`:22`); `DD-NN` is chosen because every ADR body numbers its invariants with two digits (`INV-01` to `INV-23` in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:273`), so the two namespaces read alike. That section already governs what an edit to an ADR means for approval (`:326-331`), so the rule that protects an approval scope belongs there; the guide and `governance_04` point at it. `docs/10_adr/adr_00_document-guide.md:19` and ADR-016's authority model already state that the guide is not a normative source, so a second definition would be a conflict under `tools/check_canonical_source_conflicts.py`.
2. **Anchor, append-only, reserved gap.** An identifier equals the item's source list number, so `DD-07` is item 7 forever: inserting an item appends a number, and an item that is retired leaves its number declared unused in the list (`DD-12 is not used.`) rather than shifting later items. This is the same rule the repository already applies to invariant ids (`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:224`) and the same shape as the existing gap notation `INV-09 is not used.` (`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:169`), so no new vocabulary is invented. All 189 current items are contiguous `1..N`, so an adoption is additive, never a renumbering.
3. **Namespace separation.** `DD-NN` never collides with the invariant ids an ADR already uses (`INV-NN`, and the global `INV-NNN` form `tools/check_adr_structure.py:183` rejects), nor with `config/adr_authority.toml`'s `decision_target` slug keys (`:11`), which name a decision *area* for the authority ledger rather than an item in an ADR list.
4. **Enforcement location.** `tools/check_adr_structure.py` owns ADR body rules, discovers every file under `docs/10_adr` (`:375-384`), and its severity vocabulary already carries ERROR for body-contract violations. `tools/check_adr_reference.py` owns a different contract (every ADR-cited source file carries an ADR reference), and `tools/check_adr_preservation.py` owns change comparison against a git base, which cannot express a standing identifier rule. Adding a tool would also add a `tools/` file to size gates and `tools/TOOL_DESCRIPTIONS.md` (`rules/tool-gates.md:26`), so the rules extend the existing checker.
5. **Additive scoping.** The rules validate the identifier form only: agreement with the list number, no duplicate, no dangling citation, reserved gaps never reused, no partially identified list, and attribution for a cross-ADR identifier citation. An ADR carrying no identifier produces no finding, which keeps the current repository green and keeps this plan free of any approved-text edit. The rules deliberately do not parse the 107 positional citations: making them findings would edit accepted ADR text through the gate, collide with `tools/check_adr_preservation.py`'s ERROR on `## Approval` and `## Known Deviations` text (`rules/tool-gates.md:53`), and pre-empt UNK-01 and UNK-02.
6. **Approval neutrality.** An identifier edit labels existing approved text; it does not change the decision, so governance_01 `:329` already classifies it as an edit that does not reopen approval. The new subsection states this explicitly instead of leaving each editor to infer it, and this plan exercises none of it: no `docs/10_adr/*.md` file is a target row, so `tools/check_adr_preservation.py` sees no ADR change.
7. **No manifest or matrix movement.** `registry/manifests/invariant_coverage.yaml` carries positional citations (for example `:105`), so a citation migration would regenerate it in the same commit; that coupling belongs to the migration decision (UNK-01), not here.

## Implementation steps
1. **Phase 1: state the convention where ADR edits are governed**
   - [ ] Write the `### ADR Decision and Invariant Identifiers` subsection between `### ADR Responsibilities and Historical Content` and `## ADR Section Header Standardization`, covering the `DD-NN` form, the list-number anchor, append-only numbering with the reserved-gap declaration, the fully-identified-list rule, cross-ADR attribution, and the approval-neutral status of an identifier-only or citation-only edit, citing `:329` and staying outside the generated guard block at `:351-352` (`REQ-001`; `docs/00_governance/governance_01_documentation-policy.md`)
   - [ ] Extend the `## Canonical Sources` sentence so the guide names the convention and links to the new subsection, adding no heading (`REQ-002`; `docs/10_adr/adr_00_document-guide.md`)
2. **Phase 2: enforce the convention and prove each rule detects a violation**
   - [ ] Add `check_decision_identifiers()` implementing the six checks — identifier equals list number, no duplicate identifier, a cited `DD-NN` exists in the named ADR, a declared gap is never reused, no partially identified list, and a cross-ADR identifier citation names its ADR — plus the module docstring's rule list, and append the group to the `collect_issues()` chain after `check_pending_approval_form()` (`REQ-003`; `tools/check_adr_structure.py`)
   - [ ] Add the `TestCheckDecisionIdentifiers` fixtures for all six checks plus the no-identifier pass-through, following the module's direct-call pattern (`REQ-004`; `tests/tools/test_check_adr_structure.py`)
   - [ ] Prove each new assertion can fail: comment out one check at a time, record the fixture that stops failing, restore the file, and confirm `uv run python -m tools.check_adr_structure` still reports no finding against the live `docs/10_adr/` (`AC-5`, `AC-6`, `AC-7`, `AC-8`, `AC-9`)
3. **Phase 3: record the enforced rules and run the gate set**
   - [ ] Add the six rules to the `### 10. ADR Structure Check` bullet list and name the decision-item convention as enforced in the `### 18. ADR Section Header Compliance` paragraph (`REQ-005`; `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Update the `check_adr_structure.py` description row at `:89` to name the identifier rules (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run the Validation plan gate set, confirm no `docs/10_adr/*.md` file appears in the diff so the preservation gate reports nothing, confirm `deploy/deploy.sh` needs no change (docs-only rsync, no new path), and file UNK-01, UNK-02, and UNK-03 as the companion Unknowns Issue for the maintainer (`AC-1` to `AC-11`)

### Release units
N/A: no release unit. Phase 1 changes prose no tool reads; Phase 2 lands the rule and its fixtures in one commit, so neither half is validated without the other across phases; Phase 3 documents a rule that already exists.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Documentation structure and size; generated-mirror drift | `uv run python tools/check_docs_structure.py`; `uv run python tools/generate_adr_authority.py --check` | Pass; the new subsection sits between the two named headings, the guard block is byte-identical, and 25585 B plus the new text stays under 32768 B |
| `docs/10_adr/adr_00_document-guide.md` | Documentation structure; link resolution | `uv run python tools/check_docs_structure.py` | Pass; `## Keywords` and the tail sections unchanged, the new link resolves, no `## Related` body section appears |
| `tools/check_adr_structure.py` | Gate behaviour on the live repository | `uv run python -m tools.check_adr_structure`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Exit 0 with no finding; the module stays under the 24576 B limit with 9107 B of headroom before the change |
| `tests/tools/test_check_adr_structure.py` | Unit fixtures, six failing cases plus the pass-through | `uv run pytest tests/tools/test_check_adr_structure.py -q` | Pass; each fixture fails when its check is removed |
| `docs/00_governance/governance_04_documentation-checks.md` | Check-inventory accuracy and size | `uv run python tools/check_docs_structure.py` | Pass; 27859 B plus the added bullets stays under 32768 B |
| `tools/TOOL_DESCRIPTIONS.md` | Tool inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | Pass; no tool file added or removed and the row names the enforced rules |
| Whole repository | No behaviour change, no ADR text change | `uv run python tools/check_adr_preservation.py`; `uv run python tools/check_adr_reference.py`; `uv run python tools/check_workitem_structure.py --file plans/20261128-230626_adrr011_adr-stable-decision-ids.md --kind plan`; `uv run pytest tests/tools/ -q`; then `uv run pytest` | "No changed ADR files."; no new findings; every existing test unchanged in state |
| Plan record | Target-row, path, overlap, and evidence gates | `uv run python tools/check_plan_target_rows.py plans/20261128-230626_adrr011_adr-stable-decision-ids.md`; `uv run python tools/audit_plan_target_paths.py plans/20261128-230626_adrr011_adr-stable-decision-ids.md`; `uv run python tools/check_plan_target_overlaps.py`; `uv run python tools/check_evidence_freshness.py check plans/20261128-230626_adrr011_adr-stable-decision-ids.md`; `uv run python tools/check_workitem_traceability.py --plan-coverage plans/20261128-230626_adrr011_adr-stable-decision-ids.md` | 6 rows all `Verified` or `Waived`; 0 path-audit findings; overlap judgements recorded; evidence recorded at the current HEAD; every `REQ` traced to a row or an explicit `N/A` row |

## Risks

- **Risk**: additive enforcement can read as the convention being optional, because no ADR carries an identifier and the gate stays silent. → **Mitigation**: the policy subsection binds the moment a decision list is amended, the fully-identified-list rule forbids a half-migrated list, and the Step 9 report states that adoption happens at the next amendment of each ADR rather than through a bulk edit.
- **Risk**: 107 positional citations, including one dangling cross-ADR citation, stay ambiguous after this plan, so the Issue's core complaint is not fully closed. → **Mitigation**: the ambiguity is quoted with file and line evidence in Problem and Unknowns, the three maintainer decisions are filed as a companion Unknowns Issue, and the new checker rules make every future citation unambiguous, which is what bounds the remaining damage.
- **Risk**: the reserved-gap rule could be read as licence to delete a decision item from an accepted ADR. → **Mitigation**: the policy subsection sits next to the ADR Change Protocol text that governs decision changes (`:326-331`) and states that a gap declares an identifier unused, not that a decision was removed; removing an item is still an approval-bearing change, and `tools/check_adr_preservation.py` still errors on any Approval or Known Deviations text change.
- **Risk**: a future migration rewrites 28 protected citations and regenerates `registry/manifests/invariant_coverage.yaml`, and this plan's silent gate could make that step look cheaper than it is. → **Mitigation**: Assumptions price it explicitly (ADR-008 has 20 B of ceiling headroom, `adr_01_index.md` is exactly at its ceiling, the preservation ERROR applies to Approval and Known Deviations text), and UNK-02 records the approval-classification question the migration must answer first.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: state the convention in policy and point at it from the ADR guide | Pending | — | — | |
| 2 | Phase 2: add the identifier rules and their fixtures, then prove each rule can fail | Pending | — | — | Live `docs/10_adr/` must stay finding-free |
| 3 | Phase 3: record the rules in the check inventory and tool description, run the gate set, file the decision requests | Pending | — | — | Companion Issue carries UNK-01 to UNK-03 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| n/a (deferred scope) | The decision-item migration itself is unresolved: UNK-01 (which ADRs migrate), UNK-02 (whether the 28 citations inside `## Approval` and `## Known Deviations` may be rewritten, given `tools/check_adr_preservation.py` errors on those sections and `governance_01:337` keeps history in version control), and UNK-03 (what ADR-006 `:76,203` mean by `Decision Detail #22`); no row of this Plan is affected | No: reported as maintainer decision requests in the companion Issue | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| companion unknowns Issue `issues/20261128-232259_unknowns.md` (created at Phase 3) | Phase 3 | Issue: decision request | Open | Repository owner | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261128-230626
- **Evidence revision**: 704137d8fa3a3a82fbf510d206bd02d770d25732
- **Related target files**: `docs/00_governance/governance_01_documentation-policy.md`, `docs/10_adr/adr_00_document-guide.md`, `tools/check_adr_structure.py`, `tests/tools/test_check_adr_structure.py`, `docs/00_governance/governance_04_documentation-checks.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent `:22` ("Define the id convention (for example `DD-###` and a reserved or retired invariant notation)") and Issue Required Changes `:30` ("Define and document the id convention and reserved notation"); the verified absence of any convention in `docs/00_governance/governance_01_documentation-policy.md:326-341` and in `docs/10_adr/adr_00_document-guide.md` | `docs/00_governance/governance_01_documentation-policy.md` | Step 1 | AC-1, AC-2, AC-3 | `tools/check_docs_structure.py`; `tools/generate_adr_authority.py --check` | Explicit in issue |
| REQ-002 | Issue Target Files `:25` and Issue Documentation Impact `:44` ("The ADR guide and ADR-008 references"); guide `:19` and `:87` confirmed at HEAD `704137d8fa3a`; the Assumptions record why the definition itself sits in governance_01 | `docs/10_adr/adr_00_document-guide.md` | Step 1 | AC-4 | `tools/check_docs_structure.py` | Explicit in issue |
| REQ-003 | Issue Required Changes `:31` ("add checker rules and tests for dangling, duplicate, reused, and reserved ids") and Issue Acceptance Criteria `:38` ("Reserved ids cannot be reused silently; ADR checks pass"); the confirmed absence of any decision-citation rule in `tools/check_adr_structure.py:375-384` and `tools/check_adr_reference.py`; the dangling citation at `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:76,203` | `tools/check_adr_structure.py` | Step 2 | AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_check_adr_structure.py`; `uv run python -m tools.check_adr_structure` | Explicit in issue |
| REQ-004 | Issue Testing Expectations `:41` ("Dangling, duplicate, and reserved-id tests, plus `generate_adr_authority.py --check` and the ADR checkers"); the module's direct-call fixture pattern at `tests/tools/test_check_adr_structure.py:1-10` and `:33-40` | `tests/tools/test_check_adr_structure.py` | Step 2 | AC-8, AC-9 | `uv run pytest tests/tools/test_check_adr_structure.py -q` | Explicit in issue |
| REQ-005 | `AGENTS.md` Policy 9 and `rules/tool-gates.md:26` (a checker's documented behaviour and its description row must move with it); `docs/00_governance/governance_04_documentation-checks.md:165-175` and `:232-235`; `tools/TOOL_DESCRIPTIONS.md:89` | `docs/00_governance/governance_04_documentation-checks.md` | Step 3 | AC-10 | `tools/check_docs_structure.py` | Derived from confirmed evidence |
| REQ-005 | Same evidence as the `governance_04` row; `tools/TOOL_DESCRIPTIONS.md:89` and the sync gate at `tools/check_tool_descriptions_sync.py:41-48` | `tools/TOOL_DESCRIPTIONS.md` | Step 3 | AC-10 | `tools/check_tool_descriptions_sync.py` | Derived from confirmed evidence |
| REQ-006 | Issue Constraints `:34` ("Preserve approval history; do not change any decision or approval wording beyond the id references"), Issue AI Implementation Instruction `:56` ("keep history intact, and stop if a reference cannot be mapped to one decision"), and Issue Unresolved Questions `:53`; `rules/tool-gates.md:53`, `docs/00_governance/governance_01_documentation-policy.md:337`, and the 28 protected citations counted at HEAD `704137d8fa3a` | N/A: no target file carries the citation migration; it is gated by UNK-01 and UNK-02 and recorded as deferred scope in Scope, Risks, and the Blocker Log | — | — | The Unknowns table (UNK-01 to UNK-03) and the companion Issue | Explicit in issue |
| REQ-001, REQ-003 | Issue Background `:12` (the generator-defect claim, refuted again by `uv run python tools/generate_adr_authority.py --check`) and Issue Problem `:16` ("gap notation is inconsistent"); Step 3 findings the Issue did not state: five different citation forms across 155 citations, all 189 decision items contiguous `1..N`, and the dangling cross-ADR citation | N/A: no file carries these findings; they are recorded in Problem and in Design items 1, 2, and 5 | — | — | N/A: verification findings, not a change | Confirmed by repository evidence |
