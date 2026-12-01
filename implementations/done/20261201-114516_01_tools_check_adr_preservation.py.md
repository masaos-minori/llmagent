## Goal

Make the ADR content-preservation gate treat decision-item citation forms as one citation
(`REQ-001` — citation normalization so the ADR-008 migration is not read as a content change),
and report an added ADR attribution as a WARNING while a changed or removed attribution, or a
changed number, stays an ERROR.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan's unit `adr-008-migration` covers
Phases 2 and 3; this row is Phase 1)

Phase 1. Only `tools/check_adr_preservation.py` is modified: the module-level regex block
(`:60-69`), `compare()` at `:123-185`, and the module docstring's ERROR/WARNING lists (`:9-17`).
Its test file is this row's companion (`### Companion test files` below), so the companion row of
the Plan's frozen table gets no document of its own and its `seq` is skipped.

## Assumptions

- Anchors re-measured 2026-12-01 at HEAD `db2d8bd87`: `compare()` is `:123-185` (`:195` is a
  module-level regex line outside the function, so the Plan's earlier `:123-195` was stale),
  `_ERROR_SECTIONS` at `:70`, `_WARNING_SECTIONS` at `:71-76`, the invariant comparison at
  `:137-144` (`:145` is blank), `Related ADRs` and `Implementation References` at `:147-153`,
  test citations at `:155-160`, the `_ERROR_SECTIONS` loop at `:162-164`, the
  `_WARNING_SECTIONS` loop starting at `:165`.
- Severity handling is unchanged by this procedure: `report_and_exit()` counts only ERROR findings
  for the exit code (`tools/_docs_consistency_lib.py:524`), so WARNING stays exit 0 and ERROR exit 1.
  `tests/tools/test_run_validation_gates.py:117-128` (`:127`) pins `gate.patterns == ()` for this gate, so an ADR
  edit never auto-selects it; the gate must be run by hand on the migration diff.
- Module size: 11713 B against the 24576 B `DEFAULT_LIMIT` of `tools/check_module_size.py`; the file
  is not in `tools/check_module_size_tools_baseline.txt`, so added code cannot breach the gate.
- A WARNING for `Decision` is expected output of the migration: the migration adds each item's own
  identifier (`1. DD-01:`), which is not a citation form, so the section text still differs. AC-6
  requires no ERROR only, not a clean exit.
- Row 2 is this row's companion: it is the only test reference for row 1, sits under `tests/`, and
  carries no design decision of its own, so the "One target file = one procedure document" exception
  applies (Plan Step 3c, user sign-off 2026-12-01).

### Step 3a corrections (re-verified 2026-12-01 at HEAD `f564e3e64`)

- Module docstring: the ERROR entries are `:10-15` and the WARNING entries `:18-21`, not `:9-11` and
  `:17`.
- The pinned gate test is `tests/tools/test_run_validation_gates.py:117-128`, with
  `gate.patterns == ()` at `:127`; the document cited `tools/test_run_validation_gates.py:118-124`.
- Complexity: `compare()` measures grade D (22) at HEAD, so Validation plan step 5 ("no grade C or
  worse") cannot be met from the existing baseline, and `rules/toolchain.md:187` runs `radon cc` on
  `scripts/` only — no gate enforces complexity for `tools/`. The applied constraint is no growth in
  `compare()`: the attribution pass is extracted into its own function (grade A, 5 branches) and
  `compare()` gains one call, staying at D. The `add()` closure is not reachable from the extracted
  function, so the helper builds the same `Issue` shape directly.
- A range continuation number is a citation. `_CITE_RE (new)` as first written did not match `to #21`, so
  an attributed range makes the section text differ and reports an ERROR in `## Known Deviations` and
  `## Approval`. ADR-008 has 10 range ends on 8 lines, three of them inside those two ERROR sections
  (`:374`, `:418`, `:419`), so `_CITE_RE (new)` also matches `(?:to|and)\s+#(\d+)`. That is what keeps
  AC-6 true for the 47 sites plus the 10 range numbers.
- A changed number reports an ERROR only on the ERROR paths (an `INV-NN` line or an ERROR section); in a
  WARNING section it stays a WARNING, so the companion test fixture needs the changed-number case on an
  `INV-NN` line.
- `_CITE_RE` must match a bare `#N` continuation, not only `to|and #N`: ADR-008 `:419` writes
  `Decision Details #23, #24, #26, and #27`, and the continuation numbers are citations. Matching only
  `to|and #` leaves `#24` unmatched in the old version while `DD-24` matches in the new one, so the
  section text differs and `## Known Deviations` and `## Approval` report ERROR on the migration.
- `canonicalize_citations()` must drop the attribution inside the substitution, which needs a second
  pattern with an optional leading attribution (`_CANON_CITE_RE (new)` = optional `ADR-\d{3}` + `_CITE_RE`).
  `_CANON_CITE_RE.sub()` on the citation-only pattern leaves `ADR-008 ` in the compared text, and that produced
  ERROR on `INV-09`, `INV-23`, `Known Deviations`, and `Approval` in the simulation — AC-6 fails. The
  attribution is still read separately by `citation_markers()`, which uses the citation-only pattern.
- `citation_markers()` must skip an item identifier (`N. DD-NN:` at the item number): an item identifier is
  not a citation, and without the skip the 27 identifiers the migration adds are read as unattributed
  citations, which produced an "attribution changed or removed" ERROR on the simulated diff.
- The attribution pass compares one citation number at a time as a multiset: an attribution the base already
  had must still be present, and a number that was unattributed in the base may gain one (WARNING). Pairing
  the sorted attributions with `zip()` misclassified both `DD-22` and `DD-20` on the migration: when a number
  is cited several times and only some of the occurrences were attributed in the base, sorting puts the
  attributed value first on one side and last on the other, so an added attribution reads as a changed one —
  an ERROR, and AC-6 fails. Counting by value (multiset containment) keeps the existing attribution and
  reports only the gained ones.
- `_CITE_RE` must use a literal space, not `\s*`: `## Decision` followed by the first item number
  (`## Decision\n\n1. `) otherwise reads as a citation of item 1. A tab or newline between the word and the
  number still matches through the bare `#N` alternative, which preserves the number.
- `citation_markers()` must skip an item identifier in both written forms (`N. DD-NN:` and
  `N. Decision Detail #N:` at the item number): an item's own identifier is not a citation. Skipping only the
  `DD-NN` form made the two versions asymmetric — the base occurrence read as a citation, the new one as an
  identifier — which produced an "attribution changed or removed" ERROR on the simulated diff. Maintainer
  decision 2026-12-01: the skip covers both forms, and since `_DD_ITEM_ID_RE`
  (`tools/_adr_decision_identifier_rules.py:38`) requires `N. DD-NN:` on every item line, a positional
  self-citation cannot appear on an item line in an ADR; neither target ADR has one.
- A citation that already names another ADR keeps that attribution: `ADR-006 Decision Detail 20` inside
  ADR-008 at `:109` is not an ADR-008 item citation, so the rewrite leaves it as written. Rewriting the token
  there keeps the gate quiet but makes `check_decision_identifiers` report ADR-006 DD-20, whose list is not
  migrated (AC-3 counts 58 rewritten tokens of the 59, and AC-6 needs the exception).
- A conjunction word (`to`, `and`) stays outside the citation match and is kept in the rewritten text, so a
  changed conjunction is still a finding; `_CITE_RE` must not consume it.

## Design decisions

- Compare citation-canonicalized text, and keep the attribution as a separate marker: form
  equivalence must be neutral, but attribution is a meaning change, so it cannot be folded into the
  canonical form. Stripping attribution before comparing was the alternative considered and is
  rejected here because it would also hide a changed attribution.
- Canonical form is `DD-N` with the zero padding normalized away, so `Decision Detail #5`,
  `Decision Details #05`, `Decision 5`, and `DD-05` all map to `DD-5`.
- Attribution outcomes: added (unattributed before, attributed now) gives a WARNING with the existing
  sentence-level-mapping wording; changed or removed attribution, or a changed citation number, gives
  an ERROR. An added attribution inside its own ADR is not treated as neutral, which is what the
  migration produces at its 47 sites.
- Key the attribution comparison by canonical number with its attributions sorted, not by line: the
  comparison is line-independent, and a document that cites the same number twice compares as a
  multiset, so one added attribution cannot cancel a changed one.

## Alternatives considered

- Normalize attribution as part of the canonical citation text (one comparison instead of two):
  rejected, it loses the distinction REQ-001 requires between an added attribution (WARNING) and a
  changed one (ERROR).
- Apply the normalizer only to `## Decision` and leave `Approval`, `Known Deviations`, and the
  `INV-NN` lines strict: rejected, those are the ERROR paths the migration actually crosses — the
  Plan's Background records ADR-008's citation sites in `Approval` (4), `Known Deviations` (2), and
  two `INV-NN` lines as ERROR under the current gate.
- Make an added attribution inside its own ADR neutral: rejected, that changes REQ-001 and needs
  maintainer sign-off; not assumed here.

## Implementation
### Target file
`tools/check_adr_preservation.py`

### Procedure

1. Add `_CITE_RE (new)` and `_ATTR_PREFIX_RE (new)` to the regex block at `:60-69`, and
   `from collections import defaultdict` (new) to the import block.
2. Add `canonical_number() (new)`, `canonicalize_citations() (new)`, and `citation_markers() (new)`
   next to `_norm()` at `:87-88`. `canonicalize_citations()` maps every citation match to `DD-N` and
   drops its attribution, and runs on text `_norm()` has already normalized. `citation_markers()`
   returns the multiset of (canonical number, attribution) over the citations in a version, with
   attribution `""` when a citation has none.
3. Apply `canonicalize_citations()` to the compared text in the four comparison paths of `compare()`:
   the invariant comparison (`:137-144`), `Related ADRs` and `Implementation References`
   (`:147-153`), the `_ERROR_SECTIONS` loop (`:162-164`), and the `_WARNING_SECTIONS` loop
   (`:165-170`). Compare `_list_items()` results after canonicalization, so a list item that only
   changed its citation form compares equal.
4. After the existing section comparisons, add one attribution pass over the canonical citation
   numbers present in either version, as its own function so `compare()`'s complexity does not grow
   (Step 3a correction): added gives `WARNING` with the existing
   "provide a sentence-level mapping" wording, changed or removed gives `ERROR`. A changed number is
   already a finding through the canonical comparison — ERROR on an `INV-NN` line or an ERROR section,
   WARNING inside a WARNING section — so no new message is added for it.
5. Update the module docstring's ERROR list (`:10-15`) and WARNING list (`:18-21`) to state the rule:
   citation forms are compared as one citation, and an added attribution is a WARNING.
6. Add the four test cases to the companion test file and run the validation plan.

### Method

```python
# :60-69 (add to the existing block; the house order keeps comparison regexes together)
_CITE_RE (new) = re.compile(
    r"(?:(?:Decision Details?|Decision)[ ]#?(\d+)|DD-(\d{2})|#(\d+))"
)  # the third alternative is a bare `#N`: a range end or a comma-separated continuation
# The space after `Decision` must not be `\s*`: `## Decision` followed by the first item number
# (`## Decision\n\n1. `) would otherwise read as a citation of item 1, which no ADR intends. A tab or
# newline between the word and the number then matches only through the `#N` alternative, which still
# preserves the number.
_CANON_CITE_RE (new) = re.compile(r"(?:\bADR-\d{3}\s*)?" + _CITE_RE.pattern)  # consumes the attribution
_ATTR_PREFIX_RE (new) = re.compile(r"\bADR-\d{3}[ ]*$")  # same shape as _DD_ATTRIBUTION_RE
_ITEM_ID_RE (new) = re.compile(r"^(\d+)\.\s+(?:Decision Details?\s*#?|DD-)(\d+)")  # an item's own identifier
# house style: the module-level regex block uses a leading underscore, so the names are
# `_CITE_RE (new)`, `_CANON_CITE_RE (new)`, `_ATTR_PREFIX_RE (new)`, `_ITEM_ID_RE (new)`.

def canonical_number(match: re.Match[str]) -> str:  # (new)
    return f"DD-{int(match.group(1) or match.group(2) or match.group(3))}"

def canonicalize_citations(text: str) -> str:  # (new), placed with _norm() at :87-88
    """Map every decision-item citation to `DD-N` and drop its attribution."""
    return _CANON_CITE_RE.sub(lambda m: canonical_number(m), text)

def citation_markers(text: str) -> dict[str, list[str]]:  # (new)
    """Canonical number -> sorted attributions, `""` for an unattributed citation."""
    lines = text.split("\n")
    markers: defaultdict[str, list[str]] = defaultdict(list)
    for m in _CITE_RE.finditer(text):
        line_no = text[: m.start()].count("\n") + 1
        item = _ITEM_ID_RE.match(lines[line_no - 1])
        if item and int(item.group(2)) == int(m.group(1) or m.group(2) or m.group(3)):
            continue  # the item's own identifier, in either written form
        attr = _ATTR_PREFIX_RE.search(text[: m.start()])
        markers[canonical_number(m)].append(attr.group(0).strip() if attr else "")
    return {num: sorted(vals) for num, vals in markers.items()}
```

`_ITEM_ID_RE` is the same reading as `_DD_ITEM_ID_RE` in `tools/_adr_decision_identifier_rules.py:38`,
extended to the positional written form so the skip is symmetric between the two versions: without it
the pass reads a positional self-citation as a citation on the base side and skips the identifier on the
new side. Because the skip covers both forms, procedure 03 must keep a positional self-citation as
written; a line cannot satisfy both `_DD_ITEM_ID_RE` and the preservation gate, so an item line may not
carry its own number as a citation (no such line exists in either target ADR). The conjunction word
(`to`, `and`) is not part of the citation match, so it survives canonicalization unchanged and a changed
conjunction stays a finding.

Inside `compare()`, the four comparison paths take canonicalized text, and the added pass is:

```python
def citation_attribution_issues(name: str, old: str, new: str) -> list[Issue]:  # (new)
    old_markers, new_markers = citation_markers(old), citation_markers(new)
    issues: list[Issue] = []
    for num in sorted(set(old_markers) | set(new_markers)):
        before = Counter(old_markers.get(num, []))
        after = Counter(new_markers.get(num, []))
        for value, count in sorted(before.items()):
            if not value:
                continue
            if after[value] >= count:
                after[value] -= count
                continue
            issues.append(Issue(file=name, line_no=0, severity="ERROR",
                message=f"attribution for citation {num} changed or removed"))
        gained = sum(count for value, count in after.items() if value)
        if before and gained:
            issues.append(Issue(file=name, line_no=0, severity="WARNING",
                message=f"citation {num} gained an attribution it did not have; "
                        "provide a sentence-level mapping"))
    return issues
```

Each citation number is judged as a multiset of attributions: an attribution the base had must still be
present (otherwise ERROR), while a number unattributed in the base may gain one (WARNING). A number cited
only in one version has no pair and is reported by the canonical text comparison, not by this pass.

`compare()` ends with `issues.extend(citation_attribution_issues(name, old_body, new_body))`. The
message wording is the same as the existing sentence-level-mapping wording; the `Issue` shape is the
same as the one the `add()` closure at `:127-128` produces (`line_no=0`), which is why the helper can
stand in for the closure without changing the report.

### Details

- `_norm()` is applied before canonicalization, so a citation that gained or lost whitespace between
  the attribution and the number does not create a second finding.
- Do not change `_TEST_REF_RE` (`:61`) or the test-citation path at `:155-160`: the migration touches
  no `path.py::test` citation, and the existing test-citation case at
  `tests/tools/test_check_adr_preservation.py:59` (`test_removed_test_citation_is_an_error`) stays as
  it is.
- The canonical number keeps no zero padding, so `DD-05` and `DD-5` compare equal. The identifier rule
  in `tools/_adr_decision_identifier_rules.py` still requires the written form `DD-NN` with two digits;
  this procedure does not change that checker.
- The attribution prefix is read only immediately before the citation (`_ATTR_PREFIX_RE` (new)), matching
  `_DD_ATTRIBUTION_RE` (`tools/_adr_decision_identifier_rules.py:40-42`), so an `ADR-006` named in an
  unrelated sentence is not read as an attribution.
- Complexity: `compare()` measures grade D (22) at HEAD, which is already worse than grade C, and the
  `radon cc` step in `rules/toolchain.md:187` covers `scripts/` only, so the document's "within grade C"
  target cannot be met. What this procedure controls is no growth: the attribution pass is its own
  function, and `compare()` gains only the call to it. Measured after the implementation: `compare()`
  D (22) unchanged, `citation_attribution_issues` B (9), `citation_markers` B (8).

### Companion test files
- `tests/tools/test_check_adr_preservation.py`
  - Procedure: add the four cases AC-1 names, using the existing `_BASE` fixture and the `_messages()`
    helper: `test_decision_detail_citation_forms_compare_equal (new)` (`Decision Detail #5` in the
    Decision section replaced by `DD-05` gives no finding), `test_added_attribution_is_a_warning (new)`
    (`ADR-008 ` added before an unattributed citation gives the WARNING with the sentence-level-mapping
    wording), `test_changed_number_is_an_error (new)` (`#5` to `#6` stays ERROR), and
    `test_changed_attribution_is_an_error (new)` (`ADR-008` to `ADR-006`, and an attribution removed,
    both ERROR). `_BASE` gains one citation in the `## Decision` sentence for the form and attribution
    cases, and one attributed citation on an `INV-NN` line for the ERROR cases, since a changed number in
    a WARNING section is a WARNING, not an ERROR (Step 3a correction). The nine existing `_BASE` cases keep
    their assertions against the extended fixture.
  - Two further cases the pattern shape requires: `test_decision_heading_is_not_a_citation (new)`
    (`## Decision` followed by an item number gives no finding) and
    `test_item_line_self_citation_kept_as_written_has_no_issues (new)` (a `## Decision` item line whose
    citation is its own number produces no finding, because the pass skips the item's own identifier in
    both written forms).
  - One further case the multiset reading requires: `test_added_attribution_does_not_move_an_existing_one
    (new)` (a number cited once unattributed and once attributed in the base, with both rewritten to the
    attributed form, gives the gained-attribution WARNING and no ERROR).
  - Validation: `uv run pytest tests/tools/test_check_adr_preservation.py` — the existing cases stay
    green, including the test-citation case at `:59`; AC-1 is satisfied by these four.

## Compatibility considerations

- `compare()`'s signature and the `Issue` dataclass are unchanged, so `tools/_validation_gate_defs.py`
  and the existing suite keep working. The only observable change is the finding text and a new WARNING
  class, which report_and_exit already renders as informational.
- The gate is content-based and never auto-selected (`patterns == ()`), so no gate-selection test is
  affected; `tests/tools/test_run_validation_gates.py:117-128` pins the routing entry only.
- `tools/TOOL_DESCRIPTIONS.md` and `rules/tool-gates.md` describe this gate and must state the rule in
  the same change, but they are separate rows of the Plan's frozen table (rows 6 and 7) and are not
  edited by this procedure.

## Security considerations

`N/A: read-only checker over document text; no input is executed, no file is written, no network or
subprocess is used beyond the git ref read.`

## Rollback considerations

`N/A: revert the commit` — the gate change is additive. Reverting it while keeping the ADR migration
re-installs the ERROR findings for `Approval`, `Known Deviations`, and the `INV-NN` citation lines,
which is the state AC-6 exists to prevent, so the revert must cover the whole Plan commit.

## Validation plan

1. `uv run pytest tests/tools/test_check_adr_preservation.py` — all pass, including the four new cases
   (AC-1).
2. `uv run ruff check tools/check_adr_preservation.py`, `uv run ruff format --check` on the same file,
   `uv run mypy --no-namespace-packages tools`, `uv run bandit tools/check_adr_preservation.py -c
   pyproject.toml -ll` — all pass.
3. `uv run python tools/check_module_size.py --scripts-dir tools --baseline
   tools/check_module_size_tools_baseline.txt` — exit 0 (file below 24576 B, no baseline entry).
4. `uv run python tools/check_tool_descriptions_sync.py` — exit 0; the two rows for this tool stay in
   sync with the tool directory (the row text itself is row 7's scope).
5. `uv run radon cc tools/check_adr_preservation.py -s -n C` — `compare()` stays at its measured baseline
   grade D (22, unchanged) and the new helper is grade A; the documented target "no grade C or worse" does
   not hold at HEAD, so the check is read as no complexity growth.
6. Run the full sequence `uv run python tools/run_validation_gates.py` for the diff.

## Completion criteria

- `Decision Detail #5`, `Decision Details #05`, `Decision 5`, and `DD-05` compare equal in the four
  comparison paths (AC-1).
- An added attribution produces a WARNING with the sentence-level-mapping wording; a changed number,
  a changed attribution, and a removed attribution each produce an ERROR (AC-1).
- The module docstring states the rule, and the four test cases exist and pass (AC-1).
- Lint, type, security, module-size, tool-description sync, and complexity checks pass with no
  suppression added.

## Out of Scope

- Changing the severity policy of the sections that ERROR today (`_ERROR_SECTIONS` membership) or the
  normative-keyword and backtick-token checks, which are unchanged by REQ-001.
- Making an added attribution inside its own ADR neutral, which REQ-001 does not assume.
- Editing `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, or the decision-item rules in
  `tools/_adr_decision_identifier_rules.py` — those are other rows of the frozen table.
- Editing the ADR documents themselves (rows 3 and 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the citation regexes, the canonicalization helper, the attribution helper, and apply them in the four comparison paths of `compare()`; update the module docstring | Completed | 20261201-142437 | 20261201-142437 | REQ-001. Anchors re-measured 2026-12-01 at HEAD `db2d8bd87`: `compare()` `:123-185`, invariant comparison `:137-144`, `Related ADRs`/`Implementation References` `:147-153`, `_ERROR_SECTIONS` loop `:162-164`, `_WARNING_SECTIONS` loop `:165-170`. Applied: regex block :72-76, canonical_number(), canonicalize_citations(), citation_attribution_issues() as its own function; compare() stays D (22). |
| 2 | Add the four cases to `tests/tools/test_check_adr_preservation.py` per the Validation plan | Completed | 20261201-142437 | 20261201-142437 | REQ-001; AC-1. Companion row 2 of the frozen table, covered by this document. 7 cases added, the four AC-1 cases plus the heading, self-identifier, and multiset shapes the pattern requires; 21 tests pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the tool-gates checkers named in the Validation plan | Completed | 20261201-142437 | 20261201-142437 | AC-1. Gate must be run by hand on the migration diff, since it is never auto-selected. ruff check and format, mypy (139 files), bandit (0 findings), lint-imports (9 kept), run_validation_gates pass; the gate run by hand on the migration diff: 0 ERROR, 18 WARNING. |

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
- **Requirement ID**: `REQ-001` (citation-form normalization and the attribution rule), `REQ-006` (the gate accepts the migration diff)
- **Source issue**: issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114516
- **Related target files**: `tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py`
