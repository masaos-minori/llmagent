## Goal

Give every rule of `check_decision_identifiers()` (new, procedure 03) a fixture that drives it in both
directions, and pin the current repository state — no ADR carries an identifier, so the new rules produce no
finding — inside `tests/tools/test_check_adr_structure.py` as one `TestCheckDecisionIdentifiers` (new) class
(`REQ-004`; AC-8, AC-9).

## Scope
**Release unit**: N/A: no release unit; this procedure adds test coverage for a governance checker and
changes no runtime behaviour

Plan Phase 1. One insertion set in `tests/tools/test_check_adr_structure.py`:

- one fixture helper, `_adr_doc()` (new), placed immediately before the new class at the end of the file, in
  the position `_approval_doc()` (`:251-263`) occupies relative to `TestCheckPendingApprovalForm` (`:265`);
- one new name in each existing import: `discover_md_files` in the `tools._docs_consistency_lib` line
  (`:15`), and `check_decision_identifiers` in the `tools.check_adr_structure` block (`:16-30`);
- one new class, `TestCheckDecisionIdentifiers` (new), appended after `TestLedgerIds` (the last class,
  starting at `:310`), so the eight existing scenario classes and their 34 tests keep their current text.

No existing test, helper, import, or assertion is edited or removed. Lands in the same commit as procedures
01 to 06.

## Assumptions

- Re-verified 2026-11-30 at HEAD `c83820662`: the module is 323 lines / 11500 B; the docstring at `:1-10`
  states the direct-call pattern and that "Live `docs/10_adr/*.md` validation is exercised separately by
  running the tool against the real repository, not duplicated here as a unit test"; imports are `DocFile`
  (`:15`) and 13 names from `tools.check_adr_structure` (`:16-30`); the eight scenario classes start at
  `:41`, `:67`, `:131`, `:168`, `:183`, `:199`, `:265`, `:310`; the three module-level helpers are `_doc()`
  (`:33-40`), `_full_adr()` (`:123-129`, immediately before the class that uses it), and `_approval_doc()`
  (`:251-263`, preceded by the `_PENDING` constant at `:245-249` and immediately before the class that uses
  it); `pytest tests/tools/test_check_adr_structure.py -q` collects 34 passing tests.
- Two existing tests already read the live repository: `TestAdrFileNamePattern.test_every_real_adr_file_matches`
  (`:184-188`), which builds `Path(__file__).resolve().parents[2] / "docs" / "10_adr"` and asserts 16
  `adr_02_*.md` files, and `TestCheckStatusValues.test_allowed_values_match_the_policy_document` (`:229`),
  which parses governance_01's `## ADR Status Definitions` section. The live-repository assertion this
  procedure adds follows the first precedent, including how it builds the directory path.
- `_doc()` builds `rel_path="adr_02_99_999_test.md"`, which matches `ADR_FILE_RE`
  (`tools/_adr_authority_core.py:58`), so every `_doc()` fixture is `ADR-999` to procedure 03's `_adr_id()`.
  A cross-ADR rule therefore needs two distinct filenames, which is why `_adr_doc()` (new) takes the name as
  its first argument instead of reusing `_doc()`.
- `discover_md_files(ADR_DIR, prefix="")` (`tools/_docs_consistency_lib.py:52-61`, called at
  `tools/check_adr_structure.py:376`) returns 18 documents today: the 16 `adr_02_*.md` bodies plus
  `adr_00_document-guide.md` and `adr_01_index.md`. `rel_path` is relative to `docs/10_adr`, so a fixture
  `rel_path` of bare `adr_02_...md` has the same shape as a real document's.
- The finding counts and line numbers asserted below were measured on 2026-11-30 by executing procedure 03's
  Method code block verbatim against these exact fixtures: the ten fixtures produce 0, 1, 2, 1, 0, 1, 1, 1, 2,
  and 0 findings, on lines 4, 4/4, 5, 3, 3, 4, and 4/5 where a finding exists, and the 18 documents
  `discover_md_files` returns for `docs/10_adr/` produce 0 findings. The assertions restate those numbers so
  the test file pins the measured behaviour instead of a prose restatement of the rules.
- Test files are not size-gated: `.pre-commit-config.yaml:151-160` and `.github/workflows/ci.yml:47,49`
  apply `check_module_size.py` to `scripts/` and `tools/` only. The appended block is 207 lines / 6958 B
  (`_adr_doc()`, the two shared line tuples, and the class) on top of 11500 B, which would stay under the
  24576 B `DEFAULT_LIMIT` (`tools/check_module_size.py:38`) even if the gate applied here.

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: the file is 11500 B / 323 lines; classes at `:41`, `:67`, `:131`, `:168`, `:183`, `:199`, `:265`,
  `:310`; helpers `_doc()` `:33-40`, `_full_adr()` `:123-129`, `_approval_doc()` `:251-263` with `_PENDING` at `:245-249`;
  the import line `:15` and the `check_adr_structure` block `:16-30` with `check_known_deviations_heading` as the first
  `check_*` name at `:24`; the last method at `:321-323`. `pytest tests/tools/test_check_adr_structure.py -q` collects 34
  passing tests at HEAD, including `TestAdrFileNamePattern.test_every_real_adr_file_matches` (`:184-188`) and
  `TestCheckStatusValues.test_allowed_values_match_the_policy_document` (`:229`). No anchor correction.
- Not yet re-executed: the per-fixture finding counts and line numbers recorded in Assumptions were measured by running
  procedure 03's Method code before implementation. They must be re-measured by running that code against these fixtures
  during implementation, in procedure order 03 then 04; a test asserts the measured behaviour, so a mismatch is corrected
  in the test, not in the checker.
- No test target correction: this procedure adds its tests inside `tests/tools/test_check_adr_structure.py` exactly as
  the Plan's frozen row `:77` says; `tests/docs/10_adr/` does not exist and no taxonomy rule maps a docs-domain test
  directory, so no additional test placement is required.
- Re-measured 2026-12-01 against the implemented rule group (`/tmp/opencode/adrr011_proc04_measure.py`): every asserted
  count and line number holds — 0, 1, 2, 1, 0, 1, 1, 1, 2, 0 findings on lines 4, 4/4, 5, 3, 3, 4, and 4/5, and the live
  `docs/10_adr/` discovery returns 18 documents with 0 findings. No assertion needed correcting.
- Size correction: the appended block measures 207 lines / 6883 B, not 6958 B. The conclusion is unchanged — test files
  are not size-gated — and the module the block would have been compared against is now 16667 B after procedure 03's
  split, so both stay under 24576 B.
- Import correction: `check_decision_identifiers` reaches this file through procedure 03's re-export in
  `tools/check_adr_structure.py`; the implementation lives in `tools/_adr_decision_identifier_rules.py`. The import line
  as written resolves, and this file still has no direct `tools._adr_authority_core` dependency.

## Design decisions

- One class, `TestCheckDecisionIdentifiers` (new), holding every fixture plus the live-repository assertion.
  The module groups one class per rule family (`TestCheckKnownDeviationsHeading`, `TestCheckSectionHeadings`,
  …) and `TestAdrFileNamePattern` already mixes in-memory fixtures (`:190-198`) with a live-repository
  assertion (`:184-188`) in the same class, so a single class that also asserts the live state matches both
  patterns rather than inventing a second grouping.
- Add `_adr_doc(name, *lines)` instead of changing `_doc()`'s signature: `_doc()` is called by the existing
  34 tests, and a signature change would make procedure 04 touch tests it must leave byte-identical (AC-9).
  `_adr_doc()` is the same three-field `DocFile` construction with the filename supplied, placed after the
  last class so the append is additions-only and the helper sits next to the class that uses it.
- Fixture names use the ADR body shape with unallocated ids: `adr_02_99_901_fixture.md` (ADR-901),
  `adr_02_99_902_fixture.md` (ADR-902), `adr_02_99_903_fixture.md` (ADR-903). The `99` group slot and the `901` to
  `903` ids sit outside the group and id ranges the real body files use, so a fixture can never collide with a
  real ADR id. `ADR-888` is used only in a citation and never as a filename, which is what makes the
  unknown-target fixture work.
- Assert finding counts and message substrings, not message text equality. The existing tests use the same
  shape (`assert len(issues) == 1`, `assert "Known Deviations" in issues[0].message` at `:51-54`), and the
  messages name files and line numbers an editor can legitimately reflow.
- The Method block below was executed as a standalone harness on 2026-11-30 with procedure 03's Method code
  copied verbatim as the implementation: 11 methods pass, the ten fixture methods build 13 fixture documents,
  and the live method reads `docs/10_adr/` and reports no finding. Every count and line number asserted below
  is that run's output, so the fixture text and the checker text are confirmed against each other before
  either file changes.
- Some fixtures legitimately produce more than one finding, because one malformed line breaks two rules at
  once: `2. DD-01:` copied from item 1 is both a number mismatch and a duplicate identifier, so
  `test_duplicate_identifier_is_reported` (new) asserts both findings on one line rather than shaping a fixture
  that hides the second one.
- Every violation fixture has an accepted counterpart in the same class, which is what AC-8's "drives it in
  both directions" requires: the accepted fixtures are the identifier-shaped versions of the same lists, and
  the largest one also carries the four shapes the rules must not read (reserved gap line, fenced `DD-07`,
  `## Approval` bullet, indented continuation citation).
- The live-repository assertion asserts both halves of AC-8 in one place: `len(docs) == 18` (the discovered
  set is the same one `collect_issues()` passes) and `check_decision_identifiers(docs) == []`. It is the
  regression guard for the day an ADR amends its decision list: if a migration adds identifiers, this test
  changes from "no identifier anywhere" to "the migrated ADRs identify every item", and the change is a
  visible diff in the test file rather than a silent gate flip.
- Fixture bodies use the real ADR section skeleton (`## Status`, `## Decision`, `## Consequences`,
  `## Approval`, `## Known Deviations`, `## Keywords`) rather than a bare list, because two of the six rules
  are defined by *where* a `DD-NN` sits, and a fixture with no `## Approval` heading cannot show that the
  protected sections are skipped.

## Alternatives considered

- Assert the fixture findings through `collect_issues()` instead of calling `check_decision_identifiers()`
  directly: rejected, because `collect_issues()` reads the disk (`tools/check_adr_structure.py:376`) and the
  module docstring at `:4-8` names the direct-call pattern explicitly. Direct calls are also what let a
  fixture place two documents in one call, which three of the six rules require.
- Add a second class holding only the live-repository assertion: rejected as a third grouping style that
  splits the live assertion from the fixture pair that mirrors it. The single-class form keeps
  `test_identifier_shaped_list_is_accepted` (new) and
  `test_current_repository_has_no_identifier_and_no_finding` (new) adjacent, which is the pair AC-8 states as
  one claim.
- Parametrize the fixtures with `pytest.mark.parametrize` over a rule table: rejected. The six rules need
  different document *sets* (one, two, or three files) and different assertion shapes, and no other test
  class in `tests/tools/` uses parametrization for ADR checks; the added 11 methods are cheaper to read than
  a table plus a dispatch.
- Drive the fixtures through `check_adr_structure.main()` with `capsys`: rejected, because the module's
  output shape is already covered by the gate commands in procedure 03's validation plan, and a capsys test
  would duplicate what the docstring at `:7-8` reserves for running the tool against the real repository
  rather than for a unit test.
- Reuse `_doc()` for every fixture and rely on ADR-999 being both citing and cited document: rejected. A
  self-citation fixture (`ADR-999 DD-01` inside the ADR-999 fixture) cannot distinguish "the named ADR
  identifies that item" from "the named ADR is the file being read", which is the distinction AC-6 makes.

## Implementation

### Target file
`tests/tools/test_check_adr_structure.py`

### Procedure

1. Re-read `:1-10` (docstring), `:15-30` (imports), `:33-40` (`_doc()`), `:41-65` (an existing
   fixture/assertion shape), `:123-129` and `:245-263` (the helper-before-class pattern), `:183-198`
   (`TestAdrFileNamePattern`, the live-repository precedent), and the tail of the file from `:310`
   (`TestLedgerIds`, the current last class) to confirm the append point.
2. Add `discover_md_files` to the `tools._docs_consistency_lib` import (`:15`), so the import line becomes
   `from tools._docs_consistency_lib import DocFile, discover_md_files`.
3. Add `check_decision_identifiers` to the `tools.check_adr_structure` import block (`:16-30`). The block's
   existing order is underscore-prefixed constants first (`_ADR_FILE_RE` … `_load_ledger_ids`), then the
   `check_*` functions in alphabetical order, so the new name goes immediately before
   `check_known_deviations_heading`, which is the first `check_*` name (`d` sorts before `k`). If `ruff`'s
   isort rule disagrees, let step 4 of the validation plan settle the order rather than hand-sorting again.
4. Append `_adr_doc(name: str, *lines: str) -> DocFile` (new) and `TestCheckDecisionIdentifiers` (new)
   together at the end of the file, after `TestLedgerIds.test_ledger_document_exists_and_lists_entries` (the
   file's last method, `:321-323`): the helper, then the two shared line tuples `_IDENTIFIED` (new) and `_TARGET` (new),
   then the class's eleven methods in the order the Method block gives. `_adr_doc()` builds
   `DocFile(path=Path(name), rel_path=name, lines=list(lines))`.
5. Run the validation plan below; confirm 45 tests pass (34 existing + 11 new) and that the eight existing
   scenario classes and the three existing helpers are byte-identical (`git diff` shows only additions, plus
   the two updated import lines).

### Method

```python
# --- :15, import after the change ----------------------------------------
from tools._docs_consistency_lib import DocFile, discover_md_files
```

```python
# --- :16-30, import block after the change (added line marked) -----------
from tools.check_adr_structure import (
    _ADR_FILE_RE,
    _ALLOWED_STATUSES,
    _HEADING_ORDER,
    _LEDGER_DOC,
    _REQUIRED_HEADINGS,
    _ledger_ids_from_lines,
    _load_ledger_ids,
    check_decision_identifiers,  # new
    check_known_deviations_heading,
    check_notes_references_drift,
    check_pending_approval_form,
    check_section_headings,
    check_status_values,
    check_template_residue,
)
```

```python
# --- end of file, append after TestLedgerIds (last method at :323) -------
def _adr_doc(name: str, *lines: str) -> DocFile:
    return DocFile(
        path=Path(name),
        rel_path=name,
        lines=list(lines),
    )



_IDENTIFIED = (
    "## Status",
    "Accepted",
    "## Decision",
    "1. DD-01: first rule.",
    "2. DD-02: second rule.",
    "DD-03 is not used.",
    "4. DD-04: fourth rule.",
    "   continues item four, see ADR-902 DD-01.",
    "### Subsection",
    "5. DD-05: see ADR-902 DD-01.",
    "```python",
    'marker = "DD-07"',
    "```",
    "## Consequences",
    "consequences",
    "## Approval",
    "1. Approved 2026-01-01. References DD-99 in the approval record.",
    "## Known Deviations",
    "None.",
    "## Keywords",
    "kw",
)
_TARGET = (
    "# ADR-902: fixture target",
    "## Status",
    "Accepted",
    "## Decision",
    "### Decision Details",
    "1. DD-01: one.",
    "2. DD-02: two.",
    "DD-03 is not used.",
    "## Consequences",
    "consequences",
    "## Known Deviations",
    "None.",
)


class TestCheckDecisionIdentifiers:
    def test_identifier_shaped_list_is_accepted(self) -> None:
        docs = [
            _adr_doc("adr_02_99_901_fixture.md", "# ADR-901: fixture", *_IDENTIFIED),
            _adr_doc("adr_02_99_902_fixture.md", *_TARGET),
        ]
        assert check_decision_identifiers(docs) == []

    def test_identifier_that_does_not_equal_its_list_number_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "2. DD-03: two.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 1
        assert issues[0].severity == "ERROR"
        assert issues[0].file == "adr_02_99_901_fixture.md"
        assert issues[0].line_no == 4
        assert "does not equal its list number" in issues[0].message

    def test_duplicate_identifier_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "2. DD-01: two.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 2
        assert [i.line_no for i in issues] == [4, 4]
        assert any("one identifier names exactly one item" in i.message for i in issues)

    def test_partially_identified_list_is_reported_on_the_missing_item(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "2. DD-02: two.",
            "3. third item without an identifier.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 1
        assert issues[0].line_no == 5
        assert "carries no DD-NN identifier" in issues[0].message

    def test_list_with_no_identifier_is_accepted(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "### Decision Details",
            "1. one.",
            "2. two.",
            "see Decision Detail #2.",
            "## Known Deviations",
            "None.",
        )
        assert check_decision_identifiers([doc]) == []

    def test_citation_to_a_decision_that_does_not_exist_is_reported(self) -> None:
        docs = [
            _adr_doc("adr_02_99_902_fixture.md", *_TARGET),
            _adr_doc(
                "adr_02_99_903_fixture.md",
                "# ADR-903: fixture",
                "## Decision",
                "1. see ADR-902 DD-05 for the rule.",
                "## Known Deviations",
                "None.",
            ),
        ]
        issues = check_decision_identifiers(docs)
        assert len(issues) == 1
        assert issues[0].file == "adr_02_99_903_fixture.md"
        assert issues[0].line_no == 3
        assert "does not identify that decision item" in issues[0].message

    def test_citation_to_a_reserved_identifier_is_reported(self) -> None:
        docs = [
            _adr_doc("adr_02_99_902_fixture.md", *_TARGET),
            _adr_doc(
                "adr_02_99_903_fixture.md",
                "# ADR-903: fixture",
                "## Decision",
                "1. see ADR-902 DD-03 for the rule.",
                "## Known Deviations",
                "None.",
            ),
        ]
        issues = check_decision_identifiers(docs)
        assert len(issues) == 1
        assert issues[0].line_no == 3
        assert "is declared unused in adr_02_99_902_fixture.md" in issues[0].message

    def test_reserved_identifier_used_by_an_item_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "DD-01 is not used.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 1
        assert issues[0].line_no == 4
        assert "declared unused and used by a decision item" in issues[0].message

    def test_identifier_citation_without_an_adr_name_is_reported(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "The rule is also stated in DD-02 of the same ADR.",
            "and in ADR-888 DD-07 elsewhere.",
            "## Known Deviations",
            "None.",
        )
        issues = check_decision_identifiers([doc])
        assert len(issues) == 2
        assert issues[0].line_no == 4
        assert "is not a decision-item identifier here" in issues[0].message
        assert issues[1].line_no == 5
        assert "no ADR body file defines ADR-888" in issues[1].message

    def test_approval_and_known_deviations_text_is_not_read(self) -> None:
        doc = _adr_doc(
            "adr_02_99_901_fixture.md",
            "# ADR-901: fixture",
            "## Decision",
            "1. DD-01: one.",
            "## Approval",
            "1. Approved on 2026-01-01 as DD-01, see ADR-888 DD-07.",
            "## Known Deviations",
            "DD-09 is referenced here.",
            "## Keywords",
            "kw",
        )
        assert check_decision_identifiers([doc]) == []

    def test_current_repository_has_no_identifier_and_no_finding(self) -> None:
        adr_dir = Path(__file__).resolve().parents[2] / "docs" / "10_adr"
        docs = discover_md_files(adr_dir, prefix="")
        assert len(docs) == 18
        assert check_decision_identifiers(docs) == []
```

### Details

- `_IDENTIFIED` (new) and `_TARGET` (new) are shared line tuples, not fixtures: each method expands the tuple it needs
  into its own `DocFile`, so no method can affect another's state and the file stays independent of the
  `pytest-randomly` order the repository runs under. `_IDENTIFIED` (new) is the accepted identifier-shaped document:
  five items each carrying its own identifier, a `DD-03 is not used.` gap line inside the list span, a fenced
  `marker = "DD-07"`, an indented continuation line citing `ADR-902 DD-01`, a `### Subsection` holding item 5,
  and a `## Approval` bullet naming `DD-99`. It asserts the four "must not be read" shapes and the cross-ADR
  attribution rule in one document.
- `_TARGET` (new) is the cited document, named `adr_02_99_902_fixture.md` (ADR-902), with a `### Decision Details`
  list carrying `DD-01` and `DD-02` and a `DD-03 is not used.` gap line; three fixtures expand it. Citing
  `ADR-902 DD-05` therefore hits the "does not identify that decision item" branch; citing `ADR-902 DD-03`
  hits the "declared unused" branch. Same fixture, different branch, which is how AC-6 and AC-7 are separated.
- `test_duplicate_identifier_is_reported` (new) asserts `[i.line_no for i in issues] == [4, 4]`: the copied
  identifier on fixture line 4 breaks the equality rule and the one-identifier-one-item rule on the same line, and
  pinning both findings is what stops a later refactor from silently dropping the duplicate branch.
- `test_reserved_identifier_used_by_an_item_is_reported` (new) is the only fixture where a gap declaration and an
  item identifier collide inside one document: item 1 carries `DD-01` and the next line declares
  `DD-01 is not used.`, reported on the item line. That half of the reserved-gap rule cannot be shown by a
  cross-ADR citation fixture, which is why it has its own method.
- `test_identifier_citation_without_an_adr_name_is_reported` (new) places an unattributed `DD-02` on a
  continuation line inside the list span (fixture line 4) and an attributed citation to `ADR-888` (fixture
  line 5), a file no fixture provides. Both messages are asserted because the two branches produce different remediation
  text — add the ADR name in one case, remove the identifier in the other.
- `test_list_with_no_identifier_is_accepted` (new) is the fixture-shaped half of AC-8 (the Plan's Tests section,
  "the no-identifier pass-through that keeps the current repository clean"), and it deliberately uses the
  current live shape: a `### Decision Details` host and a positional `Decision Detail #2` citation. This is
  the test that documents that the rules fire on `DD-\d{2}` only, so today's 140 positional citation sites
  inside `docs/10_adr/` stay untouched.
- `test_current_repository_has_no_identifier_and_no_finding` (new) is the live half of AC-8 and the guard procedure
  03's Compatibility considerations names. It builds the directory the same way `TestAdrFileNamePattern` does
  (`:185`) and asserts `len(docs) == 18`, matching `discover_md_files(ADR_DIR, prefix="")` at
  `tools/check_adr_structure.py:376`: the 16 `adr_02_*` bodies the neighbouring test counts, plus the guide
  and the index, which `_adr_id()` rejects via `ADR_FILE_RE`. If a future migration adds identifiers to an
  ADR, this test is the diff that says so.
- The ten fixture methods build 13 fixture documents; the eleventh method builds none and reads the
  directory instead. Each fixture document carries the section skeleton the real bodies use, because two of
  the six rules are defined by where a `DD-NN` sits rather than by what it says.
- Fixture filenames are quoted in assertions (`issues[0].file == "adr_02_99_901_fixture.md"`) exactly as
  `_doc()` fixtures assert `"adr_02_99_999_test.md"` at `:53`, because `Issue.file` is `rel_path` and
  `rel_path` is relative to `docs/10_adr` (`tools/_docs_consistency_lib.py:29,57`).
- `Path` is already imported at `:13`; `discover_md_files` is the only new import name besides
  `check_decision_identifiers`.

## Compatibility considerations

- The class is appended after the last existing class, so the eight scenario classes, `_doc()`, and
  `_full_adr()` stay byte-identical (AC-9: "the module's existing scenario classes stay unchanged, so no
  current rule loosens").
- Procedure 03 must land in the same commit: `check_decision_identifiers` in the import block does not
  resolve before `tools/check_adr_structure.py` defines it, and a split commit would break collection for the
  whole file, not just the new class.
- `tools/check_module_size.py` gates `scripts/` and `tools/` only (`.pre-commit-config.yaml:151-160`,
  `.github/workflows/ci.yml:47,49`), so this file's growth needs no baseline row, and procedure 03's own
  24576 B check is unaffected.
- No test in the file imports `tools._adr_authority_core` today. `ADR_FILE_RE` reaches this file only through
  procedure 03's `tools/check_adr_structure.py` import, so the test module's dependency graph does not change
  directly.
- `tests/tools/test_check_adr_reference.py` and `tests/tools/test_check_adr_preservation.py` are untouched;
  neither owns decision-item notation, so no neighbouring test file needs a matching fixture.
- `docs/00_governance/governance_04_documentation-checks.md` §10 (procedure 05) lists the rules the checker
  enforces and `docs/10_adr/adr_00_document-guide.md` (procedure 02) names the notation; neither cites a test
  name or a `tests/` path, so these methods create no documentation the rest of the set has to follow.

## Security considerations

`N/A` for the classic sense; the tests are what make the governance guarantee testable: an approval record
that names `ADR-008 DD-04` is only protected if a fixture proves the checker reports a list renumbered out
from under that citation (`test_identifier_that_does_not_equal_its_list_number_is_reported` (new)) and a citation
pointing at a decision that no longer exists
(`test_citation_to_a_decision_that_does_not_exist_is_reported` (new)).

## Rollback considerations

Remove the class, `_adr_doc()`, and the two import names together with procedure 03's
`check_decision_identifiers()`. Reverting procedure 04 alone breaks collection of the whole test module (the
`check_decision_identifiers` import at `:16-30` no longer resolves); reverting procedure 03 alone breaks the
same import in the other direction. `_doc()`, `_full_adr()`, and the eight existing classes are not touched,
so no partial revert is needed to restore the 34 existing tests.

## Validation plan

1. `uv run pytest tests/tools/test_check_adr_structure.py -q` -> 45 passed (34 existing + 11 new) (AC-9).
2. `uv run pytest tests/tools/test_check_adr_structure.py -q` a second time -> 45 passed again. The repository
   runs pytest with `pytest-randomly`, so the seed and therefore the method order change between runs; a
   second green run is the cheap proof that no fixture depends on order.
3. `git diff tests/tools/test_check_adr_structure.py` -> additions only, apart from the two import lines
   each gaining one name.
4. `uv run python -m tools.check_adr_structure` -> `No issues found.` and exit 0 (AC-8; the same discovery
   call the live fixture makes).
5. `uv run python tools/run_validation_gates.py` -> ruff format/lint on the changed test file,
   `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and the gate mapping unchanged (AC-9).
6. `uv run python tools/check_module_size.py --scripts-dir tools --baseline
   tools/check_module_size_tools_baseline.txt` -> `OK - no new violations` (procedure 03's enlarged module
   stays under 24576 B; this test file is not gated).
7. Full suite: `uv run pytest -q` -> no new failure outside this file, which confirms the appended class does
   not perturb the shared fixture helpers other `tests/tools/` modules import.

## Completion criteria

- `TestCheckDecisionIdentifiers` (new) exists with eleven methods: every one of the six rules has a reported
  fixture and an accepted fixture that differs from it only in the shape the rule reads, the protected-section
  and no-identifier shapes have accepted fixtures, and each reported fixture asserts the ERROR count, file,
  and line the editor must fix (AC-8, AC-9).
- The accepted fixture proves the rules do not read a `## Approval` bullet, a `## Known Deviations` line, a
  fenced code body, an indented sub-bullet, or a positional `Decision Detail #N` citation (AC-5, AC-8).
- `test_current_repository_has_no_identifier_and_no_finding` (new) passes against the live `docs/10_adr/` directory
  with 18 discovered documents, so the gate stays green until an ADR amends its decision list (AC-8).
- The eight existing scenario classes and their 34 tests are byte-identical and still pass, and
  `TestAdrFileNamePattern.test_every_real_adr_file_matches` and
  `TestCheckStatusValues.test_allowed_values_match_the_policy_document` stay green (AC-9).

## Out of Scope

- Fixtures for the positional-citation forms themselves (`Decision Details #17`, `Decision #4`): they stay
  unvalidated by design, and the migration that rewrites them is adrr012 (UNK-01, UNK-02).
- Fixtures for the ADR-006 dangling `Decision Detail #22` claims
  (`docs/adr` bodies are not read by these fixtures): resolving what those two lines mean is UNK-03.
- Tests for `tools/check_adr_preservation.py` severity changes, `tools/check_adr_reference.py` edge
  validation, or `tools/generate_adr_authority.py` manifest output.
- A `--files` contract test for `tools/check_adr_structure.py`: both invocation sites pass no arguments
  (`.pre-commit-config.yaml:66-71`, `tools/_validation_gate_defs.py:600-606`).
- Reordering, renaming, or parametrizing the existing 34 tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `:1-10`, `:15-30`, `:33-40`, `:41-65`, `:183-198`, `:310-323` | Completed | — | — | AC-9 |
| 2 | Add `discover_md_files` to the `_docs_consistency_lib` import | Completed | — | — | AC-8 |
| 3 | Add `check_decision_identifiers` to the `check_adr_structure` import block | Completed | — | — | AC-8, AC-9 |
| 4 | Append `_adr_doc()`, the two shared tuples, and `TestCheckDecisionIdentifiers` with the eleven methods | Completed | — | — | REQ-004, AC-8 |
| 5 | Run the validation plan and confirm 45 tests pass with an additions-only diff | Completed | — | — | 45 passed twice (pytest-randomly order changed between runs), diff is additions-only plus the import line gaining discover_md_files, gates green |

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
- **Requirement ID**: `REQ-004` (each enforcement rule has a fixture that drives it in both directions)
- **Source issue**: issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-115242
