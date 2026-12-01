## Goal

Point the ADR directory guide at the decision-item identifier convention without restating it: rewrite the
one sentence under `## Canonical Sources` so it names the convention and the governance_01 subsection that
owns it, keeping the guide a pointer and governance_01 the single owner (`REQ-002`; AC-4).

## Scope
**Release unit**: N/A: no release unit; a pointer sentence that no tool reads

Plan Phase 1. One sentence rewrite at `docs/10_adr/adr_00_document-guide.md:87`. The guide's front matter,
its ten `##` headings, its `## Known Deviations` text at `:21-23`, and every other section stay
byte-identical. Lands in the same commit as procedure 01, which writes the subsection this sentence names.

## Assumptions

- Re-verified 2026-11-30 at HEAD `c83820662`: `## Canonical Sources` is at `:85` and its one sentence is
  `:87` — "See [Documentation Policy](../00_governance/governance_01_documentation-policy.md) for ADR naming
  conventions, status definitions, and section header rules." That is the guide's only Markdown link to
  governance_01 (`grep -o` counts 1); `:19` and the `:83` table row refer to it as a backticked name.
- The guide is 5581 B (103 lines) against `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`), with no
  entry in `tools/_docs_size_exceptions.py`, so the sentence's growth needs no ceiling record.
- The guide's headings are `Purpose` (`:17`), `Known Deviations` (`:21`), `Reading Order` (`:25`), `File
  Naming` (`:47`), `ADR Authority Model` (`:66`), `AI Query Routing` (`:77`), `Canonical Sources` (`:85`),
  `Known Issues / Deferred Items` (`:89`), `Reference API` (`:93`), and `Keywords` (`:97`). None of them
  states a numbering, identifier, or gap convention, which is the gap `REQ-002` routes to governance_01.
- `tools/check_docs_structure.py`'s tail-section rules (`check_tail_sections` at `:208-220`) require a
  `## Keywords` section (`:218-219`) and forbid a body `## Related Documents`, `## Related Docs`, or
  `## Related Chapters` heading through `_RELATED_HEADING_RE` (`:178-180`, banned at `:210-214`): the new
  sentence adds no heading, so neither rule moves.
- `tools/check_adr_structure.py` scopes its ADR body rules to files matching `_ADR_FILE_RE` (`:184`, used as
  the guard at `:216`, `:260`, `:305`, `:329`), so `adr_00_document-guide.md` takes no finding from the new
  identifier rules procedure 03 adds.
- `tools/check_adr_preservation.py` compares every changed file under its default `--dir docs/10_adr`
  (`changed_docs` at `:246-249`, dispatched by `path.parent == ADR_DIR` at `:286`), so this guide edit is
  compared by `compare()` (`:123-168`): front matter, H2 heading sequence, `- INV-NN:` lines, `Related ADRs`
  and `Implementation References` items, test citations, and the `Known Deviations` and `Approval` sections
  (`_ERROR_SECTIONS` at `:70`) must all stay identical. The guide has no `- INV-NN:` line, no `.py::` test
  citation, and no `MUST`, `MUST NOT`, `SHOULD`, or `MAY` token (measured 2026-11-30), and
  `## Canonical Sources` is in neither `_ERROR_SECTIONS` (`:70`) nor `_WARNING_SECTIONS` (`:71-76`).

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: `## Canonical Sources` `:85` and the sentence at `:87`; 5581 B / 103 lines; 10 `## ` headings; two
  Markdown links, exactly one of them to `governance_01_documentation-policy.md`; `check_docs_structure.py:41`
  (`MAX_SIZE`), `_RELATED_HEADING_RE` `:178-180`, `check_tail_sections` `:208-220`, duplicate-link rule `:258-262`;
  `check_adr_structure.py:184` with the `_ADR_FILE_RE` guard at `:216`, `:260`, `:305`, `:329`;
  `check_adr_preservation.py` `_ERROR_SECTIONS` `:70` and `compare()` `:123-168`. No correction.
- One correction, recorded above: the Plan-status claim. Both Plans are still under `plans/`, and
  `check_plan_target_overlaps.py` reports one finding at HEAD (`tools/TOOL_DESCRIPTIONS.md`, adrr011 vs adrr012). That
  finding is procedure 06's file, and the two designs do not contradict: adrr012 changes only the citation form of the
  `check_adr_preservation.py` rows, which procedure 06 leaves out of scope.
- No test reads the guide sentence and `check_test_taxonomy.py` has no docs-domain directory mapping (its rule set is
  `pytestmark`, requirement citations, and `tools/test_taxonomy_baseline.txt`), so AC-4 is verified by the gates in the
  validation plan, not by a test. No test step is missing from this procedure's validation plan.

## Design decisions

- Rewrite the existing sentence instead of adding one, and add no new link: the guide already links
  governance_01 exactly once, and `check_docs_structure.py`'s duplicate-link mode counts links per resolved
  target (`:258-262`, run by `.github/workflows/governance-docs-consistency.yml:95`), so a second link to the
  same file is a finding waiting to happen.
- Name the subsection in prose ("its 'ADR Decision and Invariant Identifiers' subsection") rather than
  linking its anchor: the sentence's first half still points at the whole policy document, and narrowing the
  existing link's target to a subsection anchor would misstate what the guide sends a reader to.
- Name the convention without stating it: the sentence says the convention exists and who owns it, and quotes
  the identifier form (`DD-NN`) so a reader recognises it in an ADR, while every rule stays in governance_01
  (AC-3, AC-4).
- Keep `## Canonical Sources` as the host section rather than `## Purpose` or a new section: `:19` already
  routes ADR content rules to governance_01, `## Canonical Sources` is the section whose whole job is saying
  where a rule lives, and adding a heading would trip `tools/check_adr_preservation.py`'s H2 sequence check
  (`:134-135`).

## Alternatives considered

- State the `DD-NN` rules in the guide so an ADR editor sees them where they work: rejected, it creates a
  second normative source (Plan Assumptions; `docs/10_adr/adr_00_document-guide.md:19` and ADR-016 make the
  guide non-normative), and `tools/check_canonical_document_prose.py` scans `docs/*.md` for unregistered
  canonical-document claims.
- Add a second Markdown link with the subsection anchor: rejected for the duplicate-link count reason above,
  and the plan's AC-4 requires a pointer, not a specific link form.
- Add a `### Decision Item Identifiers` subsection under `## Canonical Sources`: rejected, it restates
  governance_01 and gives the guide a rule it is not the owner of.
- Leave the guide untouched and rely on governance_01 alone: rejected, the Issue's Target Files name the guide
  (`issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md:25`) and it is a frozen row of this Plan;
  the reader who is editing an ADR opens the guide, not the policy.

## Implementation
### Target file
`docs/10_adr/adr_00_document-guide.md`

### Procedure

1. Re-read `:85-87` and confirm the sentence is the section's only content.
2. Replace `:87` with the shape below, keeping one Markdown link to
   `../00_governance/governance_01_documentation-policy.md`.
3. Confirm no other line of the file changed (`git diff` shows one hunk in `## Canonical Sources`) and that
   the front matter at `:1-15` and `## Known Deviations` at `:21-23` are byte-identical.
4. Confirm the guide still has exactly ten `##` headings in the same order and no new link target.
5. Run the validation plan below.

### Method

```markdown
# :87 (Before -> After).
# Before:
See [Documentation Policy](../00_governance/governance_01_documentation-policy.md) for ADR naming conventions, status definitions, and section header rules.
# After:
See [Documentation Policy](../00_governance/governance_01_documentation-policy.md) for ADR naming conventions, status definitions, section header rules, and the `DD-NN` decision-item identifier convention stated in its "ADR Decision and Invariant Identifiers" subsection.
```

### Details

- Keep the sentence free of `MUST`, `MUST NOT`, `SHOULD`, and `MAY`: the guide carries none today, and the
  preservation check only warns when a normative keyword count decreases (`tools/check_adr_preservation.py:171-177`),
  so a new normative token would be an unforced asymmetry between the guide and the policy.
- Do not remove or rename any backticked token that already exists in the file: the same check warns when a
  backtick-quoted path or symbol stops appearing in a compared file (`tools/check_adr_preservation.py:179-183`).
- The quoted subsection title must match the `### ADR Decision and Invariant Identifiers` heading text
  procedure 01 writes, character for character inside the quotes; `check_workitem_structure.py` does not
  resolve prose titles, so a mismatch would be invisible to a gate and visible only to a reader.

## Compatibility considerations

- Procedure 01 must land in the same commit: this sentence names a subsection that does not exist until
  procedure 01 inserts it.
- `docs/23_agent/agent_18_01_reference-documentation-documentation-system.md` and the other area guides copy
  the "Canonical sources for this area are defined in the [Canonical Source Registry]" sentence
  (`docs/01_overview/overview_00_document-guide.md:34`, `docs/90_deployment/deployment_00_document-guide.md:40`);
  this Plan changes no registry row and none of those guides.
- `tools/check_adr_structure.py` and `tools/check_adr_invariant_matrix.py` read `docs/10_adr/*.md`
  (`tools/check_adr_structure.py:376`, `discover_md_files(ADR_DIR, prefix="")`): the guide is discovered by
  both, so a heading or front-matter slip here would surface in the ADR gates rather than the documentation
  gate.
- `docs/10_adr/adr_00_document-guide.md` is not a frozen row of `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`
  (`tools/check_plan_target_overlaps.py` reported only the `tools/TOOL_DESCRIPTIONS.md` overlap while both Plans were
  frozen). Corrected 2026-12-01 at HEAD `3f637170d`: neither Plan is archived — both are still under `plans/`, so the
  tool still reports that one finding — and the overlap is on procedure 06's target file, not on this guide. The two
  designs do not contradict: adrr012 changes only the citation form of the two `check_adr_preservation.py` rows
  (`:108` and `:243` here), which this procedure leaves untouched. So no other Plan needs this sentence re-read
  before editing.

## Security considerations

`N/A: one pointer sentence. Its only effect is that a reader editing an ADR decision list is sent to the
policy that states the identifier rule, instead of inventing a local numbering convention.`

## Rollback considerations

Revert the commit. Reverting this sentence while keeping procedure 01 leaves the convention stated in
governance_01 with no route from the ADR directory guide, which is the routing gap `REQ-002` exists to close.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> "All checks passed": no new heading,
   `## Keywords` present, no banned `## Related` body heading (`tools/check_docs_structure.py:208-220`) (AC-4).
2. `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json --check-duplicates`
   -> no finding naming the guide: the file keeps exactly one link to
   `governance_01_documentation-policy.md` and its front matter is untouched.
3. `grep -c "^## " docs/10_adr/adr_00_document-guide.md` returns 10 and the heading list matches `HEAD`
   (`git diff` shows one hunk inside `## Canonical Sources`) (AC-4).
4. `uv run python tools/check_adr_structure.py` -> "No issues found": the guide does not match
   `_ADR_FILE_RE` (`tools/check_adr_structure.py:184`), so the new identifier rules do not read it (AC-8).
5. `uv run python tools/check_adr_preservation.py` -> the guide is listed as the only compared file and the
   report carries no ERROR and no WARNING (AC-11).
6. `wc -c docs/10_adr/adr_00_document-guide.md` stays well under 32768 and `tools/_docs_size_exceptions.py`
   gains no entry.

## Completion criteria

- `docs/10_adr/adr_00_document-guide.md` names the decision-item identifier convention and the governance_01
  subsection that owns it, in the existing `## Canonical Sources` sentence, and restates none of its rules
  (AC-4).
- The file gains no heading, no new link target, and no front-matter change; its ten `##` headings and
  `## Known Deviations` text are byte-identical (AC-4, AC-11).
- `tools/check_docs_structure.py`, `tools/check_adr_structure.py`, and `tools/check_adr_preservation.py`
  report nothing beyond listing the guide as a compared file (AC-4, AC-8, AC-11).

## Out of Scope

- Writing the identifier rules into the guide, or adding a `###` subsection under `## Canonical Sources`
  (AC-3).
- Changing `docs/10_adr/adr_01_index.md`, whose citation rows a migration would rewrite (UNK-01).
- Editing the ADR body files, the `## Known Deviations` section of the guide, or the guide's front matter
  `related:` list (AC-11).
- Registering a Canonical Source Registry row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `:85-87` and confirm the section holds one sentence | Completed | — | — | REQ-002 REQ-002 sentence at :87 confirmed as the section's only content |
| 2 | Rewrite `:87` with one link and the named subsection | Completed | — | — | AC-4 |
| 3 | Confirm one hunk, unchanged front matter and `## Known Deviations` | Completed | — | — | AC-11 |
| 4 | Confirm ten headings unchanged and no added link target | Completed | — | — | AC-4 |
| 5 | Run the documentation, ADR structure, and preservation gates | Completed | — | — | AC-4, AC-8, AC-11 |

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
- **Requirement ID**: `REQ-002` (the ADR directory guide points at the convention without restating it)
- **Source issue**: issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-115242
- **Related target files**: `docs/10_adr/adr_00_document-guide.md`
