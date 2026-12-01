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
  `tools/test_run_validation_gates.py:118-124` pins `gate.patterns == ()` for this gate, so an ADR
  edit never auto-selects it; the gate must be run by hand on the migration diff.
- Module size: 11713 B against the 24576 B `DEFAULT_LIMIT` of `tools/check_module_size.py`; the file
  is not in `tools/check_module_size_tools_baseline.txt`, so added code cannot breach the gate.
- A WARNING for `Decision` is expected output of the migration: the migration adds each item's own
  identifier (`1. DD-01:`), which is not a citation form, so the section text still differs. AC-6
  requires no ERROR only, not a clean exit.
- Row 2 is this row's companion: it is the only test reference for row 1, sits under `tests/`, and
  carries no design decision of its own, so the "One target file = one procedure document" exception
  applies (Plan Step 3c, user sign-off 2026-12-01).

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

1. Add `CITE_RE (new)` and `ATTR_PREFIX_RE (new)` to the regex block at `:60-69`, and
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
   numbers present in either version: added gives `WARNING` with the existing
   "provide a sentence-level mapping" wording, changed or removed gives `ERROR`. A changed number is
   already an ERROR through the canonical comparison, so no new message is added for it.
5. Update the module docstring's ERROR list (`:9-11`) and WARNING list (`:17`) to state the rule:
   citation forms are compared as one citation, and an added attribution is a WARNING.
6. Add the four test cases to the companion test file and run the validation plan.

### Method

```python
# :60-69 (add to the existing block; the house order keeps comparison regexes together)
CITE_RE (new) = re.compile(r"(?:(?:Decision Details?|Decision)\s*#?(\d+)|DD-(\d{2}))")
ATTR_PREFIX_RE (new) = re.compile(r"\bADR-\d{3}[ ]*$")  # same shape as _DD_ATTRIBUTION_RE

def canonical_number(match: re.Match[str]) -> str:  # (new)
    return f"DD-{int(match.group(1) or match.group(2))}"

def canonicalize_citations(text: str) -> str:  # (new), placed with _norm() at :87-88
    """Map every decision-item citation to `DD-N` and drop its attribution."""
    return CITE_RE.sub(lambda m: canonical_number(m), text)

def citation_markers(text: str) -> dict[str, list[str]]:  # (new)
    """Canonical number -> sorted attributions, `""` for an unattributed citation."""
    markers: defaultdict[str, list[str]] = defaultdict(list)
    for m in CITE_RE.finditer(text):
        prefix = text[: m.start()]
        attr = ATTR_PREFIX_RE.search(prefix)
        markers[canonical_number(m)].append(attr.group(0).strip() if attr else "")
    return {num: sorted(vals) for num, vals in markers.items()}
```

Inside `compare()`, the four comparison paths take canonicalized text, and the added pass is:

```python
old_markers, new_markers = citation_markers(old_body), citation_markers(new_body)
for num in sorted(set(old_markers) | set(new_markers)):
    before, after = old_markers.get(num, []), new_markers.get(num, [])
    if before == after:
        continue
    if not before:
        add("WARNING", f"citation {num} gained an attribution it did not have; "
                       f"provide a sentence-level mapping")
    else:
        add("ERROR", f"attribution for citation {num} changed or removed")
```

`add()` is the existing closure at `:127-128`, so the findings carry the same `Issue` shape as the
rest of the report.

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
- The attribution prefix is read only immediately before the citation (`ATTR_PREFIX_RE` (new)), matching
  `_DD_ATTRIBUTION_RE` (`tools/_adr_decision_identifier_rules.py:40-42`), so an `ADR-006` named in an
  unrelated sentence is not read as an attribution.
- Keep `radon cc` for `compare()` within grade C (`rules/toolchain.md` section on complexity): the
  attribution pass is one loop, and the four paths only gain a function call.

### Companion test files
- `tests/tools/test_check_adr_preservation.py`
  - Procedure: add the four cases AC-1 names, using the existing `_BASE` fixture and the `_messages()`
    helper: `test_decision_detail_citation_forms_compare_equal (new)` (`Decision Detail #5` in the
    Decision section replaced by `DD-05` gives no finding), `test_added_attribution_is_a_warning (new)`
    (`ADR-008 ` added before an unattributed citation gives the WARNING with the sentence-level-mapping
    wording), `test_changed_number_is_an_error (new)` (`#5` to `#6` stays ERROR), and
    `test_changed_attribution_is_an_error (new)` (`ADR-008` to `ADR-006`, and an attribution removed,
    both ERROR).
  - Validation: `uv run pytest tests/tools/test_check_adr_preservation.py` — the existing cases stay
    green, including the test-citation case at `:59`; AC-1 is satisfied by these four.

## Compatibility considerations

- `compare()`'s signature and the `Issue` dataclass are unchanged, so `tools/_validation_gate_defs.py`
  and the existing suite keep working. The only observable change is the finding text and a new WARNING
  class, which report_and_exit already renders as informational.
- The gate is content-based and never auto-selected (`patterns == ()`), so no gate-selection test is
  affected; `tests/tools/test_run_validation_gates.py:118-124` pins the routing entry only.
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
5. `uv run radon cc tools/check_adr_preservation.py -s -n C` — no grade C or worse after the added loop.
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
| 1 | Add the citation regexes, the canonicalization helper, the attribution helper, and apply them in the four comparison paths of `compare()`; update the module docstring | Pending | — | — | REQ-001. Anchors re-measured 2026-12-01 at HEAD `db2d8bd87`: `compare()` `:123-185`, invariant comparison `:137-144`, `Related ADRs`/`Implementation References` `:147-153`, `_ERROR_SECTIONS` loop `:162-164`, `_WARNING_SECTIONS` loop `:165-170`. |
| 2 | Add the four cases to `tests/tools/test_check_adr_preservation.py` per the Validation plan | Pending | — | — | REQ-001; AC-1. Companion row 2 of the frozen table, covered by this document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the tool-gates checkers named in the Validation plan | Pending | — | — | AC-1. Gate must be run by hand on the migration diff, since it is never auto-selected. |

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
