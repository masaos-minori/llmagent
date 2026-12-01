## Goal

Give ADR-008's 27 decision items stable `DD-NN` identifiers and rewrite the ADR's 47 positional
citation sites to the attributed form `ADR-008 DD-NN` (`REQ-003` — the migration the maintainer chose),
changing nothing else in the wording.

## Scope
**Release unit**: adr-008-migration

Plan Phase 2. Only `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` is modified: the 27
decision-item lines, and the 47 citation sites on 28 lines that sit anywhere in the document. No other
file, including the size-exception table and the other ADR, is touched by this procedure.

## Assumptions

- Anchors re-measured 2026-12-01 at HEAD `db2d8bd87`: `## Decision` at `:71`, `### Decision Details` at
  `:115`, the 27 top-level numbered items at `:117-143` (the decision list `_decision_list()` resolves to
  this span because `## Decision` is the host and the `###` subsection under it is part of its span), and
  no other top-level numbered line inside the host span.
- Citation-site lines by section (the Plan's counting method: one site per match, one line per matching
  line): `Summary` 4 on `:40`; `Decision` 31 on `:78`, `:79`, `:80`, `:93`, `:94`, `:103`, `:104`,
  `:107`, `:108`, `:109`, `:123`, `:125`, `:137`, `:138`, `:139`, `:167`; `Rationale` 1 on `:181`;
  `Alternatives Considered` 1 on `:207`; `Consequences` 1 on `:255`; `Invariants` 3 on `:273`, `:287`;
  `Known Deviations` 2 on `:374`, `:376`; `Approval` 4 on `:412`, `:416`, `:418`, `:419`.
- Three sites are ranges: `:40`, `:80`, `:138`. Under the attributed form each number of a range carries
  its own attribution, so a range reads `ADR-008 DD-14 to ADR-008 DD-21` and, under the Plan's counting
  method, becomes two sites (47 → 50). Corrected 2026-12-01 at HEAD `f564e3e64`: eight lines carry range
  numbers, ten range ends in total (`:40` 2, `:80` 2, `:138` 1, `:181` 1, `:255` 1, `:374` 1, `:418` 1,
  `:419` 1), and `:419` also continues a comma list (`#24, #26, and #27`). Counting one match per number
  (59 tokens on the same 28 lines, since four table rows repeat a citation in several columns), the rewrite
  covers 58 of them, not 50: the token at `:109` is attributed to ADR-006 and stays as written, see the
  correction below.
- Five sites sit on lines that also carry the item's own identifier (`:123`, `:125`, `:137`, `:138`,
  `:139`); those two forms must not be merged: the item identifier stays glued to the item number, the
  citation stays attributed.
- `## Approval` (`:396-428`) and `## Known Deviations` (`:371-378`) are rewritten too, even though
  `check_decision_identifiers` skips the protected sections and fenced code (`tools/_adr_decision_identifier_rules.py:47-65`): they are
  rewritten because REQ-003 covers all 47 sites, and they are validated by the preservation gate rather
  than by the identifier checker.
- The rewrite reduces the file from 55792 B to 55695 B. The ceiling in
  `tools/_docs_size_exceptions.py:74` is not edited here; that is row 5 of the frozen table. Corrected
  2026-12-01 at HEAD `f564e3e64`: the prediction does not reproduce from this procedure's own scope. A
  faithful simulation measures the citation tokens at -192 B (47 sites plus the 10 range ends) and the 27
  identifier insertions at +189 B, so the file lands at 55789 B. Row 5 writes the value measured from the
  tree.
- The decision list is append-only under the adrr011 convention, so the 28 attributed citation sites of
  ADR-008 items in other files stay positional and correct (`ADR-008 Decision Detail #N`); none of those
  files is a modification target of this Plan.
- Overlap (Plan Assumptions, Step 8b): adrr005 and adrr009 also targeted this ADR; both are archived, so
  the rewrite keys on citation text, not on the recorded line numbers, and the anchors above are the
  current ones.

### Step 3a corrections (re-verified 2026-12-01 at HEAD `f564e3e64`)

- `:109` is not an ADR-008 item citation: it reads `ADR-006 Decision Detail 20`, so its attribution names
  ADR-006 and must not change. Rewriting that token to `ADR-006 DD-20` makes
  `check_decision_identifiers` report ADR-006 DD-20, whose list carries no identifiers and is not a target of
  this Plan. The rewrite leaves it as written, so 58 of the 59 tokens change, not 59, and AC-3's "0 positional
  citations remain" applies to ADR-008's own items.
- Measured on the applied rewrite: 27 identifier insertions (+189 B) and 58 citation tokens (-161 B), so the
  file lands at 55820 B, not the 55789 B the simulation predicted. Changed lines: 50 (27 item lines, of which
  five also carry a citation, plus 23 citation-only lines).
- `_CITE_RE` must match `Decision` followed by a same-line space, not `\s*`, so the `## Decision` heading plus
  the first item number is not read as a citation of item 1.
- An item line may not carry its own number as a citation: the preservation pass skips the item's own
  identifier in both written forms, while `_DD_ITEM_ID_RE` requires the `DD-NN` form, so a positional
  self-citation cannot satisfy both gates. No target ADR line has one.

## Design decisions

- Rewrite only the citation token and leave the sentence around it byte-identical, so the preservation
  gate sees a form change only: `Decision Detail #8` and `Decision 8` become `ADR-008 DD-08`; a range
  keeps its `to` and attributes both ends.
- Write each item as `N. DD-NN: text` with two digits, the form `_DD_ITEM_ID_RE`
  (`tools/_adr_decision_identifier_rules.py:38`) requires, so the identifier equals the list number.
- Keep the attribution on citations inside ADR-008 itself: `governance_01:349` requires a citation to name
  its ADR even inside that ADR, and `check_decision_identifiers` reports the plain `DD-NN` form on a
  non-item line as an ERROR (40 findings on the simulated plain rewrite, 0 on the attributed form).
- Do not declare any identifier as unused: no gap line is added, since all 27 numbers are in use.

## Alternatives considered

- Convert only the 15 item lines and leave the prose citations positional: rejected, REQ-003 covers all 47
  sites, and a mixed list is what the "one identifier names exactly one item" and whole-list rules report.
- Add identifiers as a separate line or as a prefix outside the item number: rejected, the checker reads
  the identifier only when it is glued to the number.
- Shorten the attribution inside the ADR to `DD-NN`: rejected for the reason above (40 ERROR findings).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

### Procedure

1. Add the identifier to each of the 27 items at `:117-143`: `1. \`rag.sqlite\`: ...` becomes
   `1. DD-01: \`rag.sqlite\`: ...`, through `27. DD-27: ...`.
2. Rewrite each of the 47 citation sites on the 28 lines listed in Assumptions to `ADR-008 DD-NN`,
   attributing each number of a range separately (`:40`, `:80`, `:138`).
3. On the five lines that carry both an item identifier and a citation (`:123`, `:125`, `:137`, `:138`,
   `:139`), keep the item identifier at the item number and attribute the citation.
4. Change no other word on any of those lines: punctuation, parentheses, backticked names, and the
   surrounding sentence stay as they are.
5. Run the validation plan; the file must land in the same commit as the size-exception row (row 5),
   because the unit `adr-008-migration` cannot be validated alone.

### Method

The rewrite is token-level, so a script form is the safest way to apply it and to prove that nothing else
changed:

```python
# Apply to the whole document; the item lines are handled by the same rule with the
# "identifier glued to the number" exception.
_CITE_RE = re.compile(r"(Decision Details?|Decision)\s*#?(\d+)")
# `Decision Detail #8` / `Decision Details #14 to #21` -> `ADR-008 DD-08` /
# `ADR-008 DD-14 to ADR-008 DD-21`
```

Item lines: insert `DD-{n:02d}: ` immediately after `n. ` where `n` is the line's list number.

### Details

- The two forms must not be confused on an item line: `22. DD-22: ... (Decision Details #14 to #21)`
  becomes `22. DD-22: ... (ADR-008 DD-14 to ADR-008 DD-21)`, where the first identifier is the item's own
  and the second is a citation.
- Keep the `#`-form out of the result entirely: the file must contain no `Decision Detail #N` after the
  rewrite (AC-3), including in `Approval` and `Known Deviations`.
- `Invariants` sites at `:273` and `:287` are `INV-NN` lines, so the invariant text comparison in the
  preservation gate is what accepts them once row 1's normalizer is in place.
- `check_decision_identifiers` reads only the `DD-NN` form, so a positional citation elsewhere in the
  repository produces no finding; this procedure does not touch those files.

## Compatibility considerations

- No tool reads decision-item citation text except `tools/_adr_decision_identifier_rules.py` and
  `tools/check_adr_preservation.py`, so the rewrite is a content change only.
- The 28 sites in the 12 files outside `docs/10_adr/` (Plan Background, re-measured at HEAD
  `db2d8bd87`) keep referring to the same items because an identifier equals the list number; nothing
  there has to change.
- `docs/10_adr/adr_01_index.md` and `registry/manifests/invariant_coverage.yaml` cite no ADR-008 item, so
  no manifest regeneration is required (Plan Background).

## Security considerations

`N/A: documentation text change; no code path or trust boundary is involved.`

## Rollback considerations

`N/A: revert the commit`. The rewrite is a single-commit token change; reverting it restores the
positional form and leaves the identifier checker reporting no finding, because the identifier rules read
only the `DD-NN` form.

## Validation plan

1. `uv run python tools/check_adr_structure.py` — exit 0: 27 identifiers each equal to their list number,
   the whole-list rule satisfied, no bare `DD-NN` on a non-item line, no duplicate identifier (AC-3, AC-6).
2. `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
   run by hand on the migration diff — no ERROR (AC-6). Expected output: added-attribution WARNINGs for the
   47 sites and the `Decision` section WARNING, since item identifiers are added.
3. `uv run python tools/check_adr_reference.py` and `uv run python tools/check_docs_quality.py` — exit 0.
4. `uv run python tools/check_docs_structure.py` — exit 0 with the measured post-rewrite size (55820 B on
   the simulation), which requires row 5's tightened ceiling in the same commit.
5. `git diff` shows only the item-identifier insertions and the citation-token rewrites (AC-3).

## Completion criteria

- All 27 items carry `DD-NN` equal to their list number, written as `N. DD-NN:`.
- 0 positional citations of ADR-008's own items remain in the file; all 47 sites are in the attributed form,
  with each range number attributed. The cross-ADR citation at `:109` (`ADR-006 Decision Detail 20`) is the
  recorded exception and stays as written (AC-3).
- The diff contains no wording change other than the identifier insertion and the citation rewrite
  (AC-3), and the ADR checkers pass (AC-6).

## Out of Scope

- The other 13 ADRs with a `### Decision Details` list (maintainer decision 2026-11-29: ADR-008 first).
- The attributed citations of ADR-008 items in the 12 files outside `docs/10_adr/`.
- `tools/_docs_size_exceptions.py`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, and the gate
  itself — other rows of the frozen table.
- Regenerating the invariant manifest or `adr_01_index.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `DD-NN` to the 27 items and rewrite the 47 citation sites to the attributed form (REQ-003) | Completed | 20261201-142437 | 20261201-142437 | Rows 3 and 4 land in the same commit as row 5 (unit `adr-008-migration`). Measured at HEAD `db2d8bd87`: 55792 -> 55695 B. Applied on the tree: 27 identifiers (+189 B) and 58 citation tokens (-161 B), 50 changed lines, file 55792 -> 55820 B; the cross-ADR citation at :109 left as written. |
| 2 | Run the ADR and docs checkers named in the Validation plan | Completed | 20261201-142437 | 20261201-142437 | AC-3, AC-6. `check_adr_preservation.py` is content-based and never auto-selected, so it is run by hand on the diff. check_adr_structure: No issues found. The gate on the diff: 0 ERROR, 18 WARNING. |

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
- **Requirement ID**: `REQ-003` (ADR-008 items and their citation sites move to the stable attributed form)
- **Source issue**: issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114516
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
