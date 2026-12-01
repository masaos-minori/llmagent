## Goal

Make the `DD-NN` convention enforceable in the checker that already reads every ADR body: add one
`check_decision_identifiers` (new) rule group to `tools/check_adr_structure.py` implementing the six
frozen-row checks — an identifier that does not equal its list number, a duplicated identifier, a cited
`DD-NN` that does not exist in the named ADR, a number declared `DD-NN is not used.` that is reused, a
decision list that identifies some items and not others, and a cross-ADR identifier citation that names no
ADR — each reported as an ERROR, without reading anything inside `## Approval` or `## Known Deviations` and
without producing a finding on a decision list that carries no identifier yet (`REQ-003`; AC-5, AC-6, AC-7,
AC-8).

## Scope
**Release unit**: N/A: not part of a release unit; the gate is the pre-commit `adr-structure` hook and the
`check_adr_structure` fast-mode gate

Plan Phase 2, landed after procedure 01 states the convention it enforces and in the same commit as
procedures 02, 04, 05, 06. One new module-level regex block, three new helpers, one new public check
function, one new term in the module docstring's check list, one new conjunct in `main()`'s argparse
description, and one new conjunct in `collect_issues()`'s chain. No existing check's behavior, message, or
severity changes. No ADR body file is edited by this procedure.

## Assumptions

- Re-verified 2026-11-30 at HEAD `c83820662`: the module is 15469 B (427 lines) against
  `DEFAULT_LIMIT = 24576` (`tools/check_module_size.py:38`); `tools/check_module_size_tools_baseline.txt`
  holds 13 entries and no `check_adr_structure.py` row, so the file must stay under 24576 B rather than be
  baselined. The additions below are about 130 lines.
- Anchor map of the file: `_GLOBAL_INV_RE` `:183`, `_ADR_FILE_RE` `:184`
  (`^adr_02_\d{2}_\d{3}_.*\.md$`, no capture group), `_ALLOWED_STATUSES` `:187`,
  `_LEDGER_HEADING_RE` `:192`, `_LEDGER_DOC` `:194-198`, `_top_level_headings()` `:200-207` (fence-aware
  `## ` heading collector), `check_section_headings()` `:212`, `check_template_residue()` `:256` (uses
  `_ADR_FILE_RE` as its file guard at `:260`), `check_status_values()` `:301`,
  `check_pending_approval_form()` `:323-362`, `_ledger_ids_from_lines()` `:364-368`, `_load_ledger_ids()`
  `:371-372`, `collect_issues()` `:375-384`, `render_json()` `:387-397`, `main()` `:400-423`.
- Import contract: `tools/_adr_authority_core.py` imports stdlib plus `yaml` only, defines the shared ADR
  body-filename pattern `ADR_FILE_RE` (`:58`, `^adr_02_\d{2}_(\d{3})_.*\.md$`, with the id capture group the
  local `_ADR_FILE_RE` (`:184`) does not have), and imports nothing from `tools/check_adr_structure.py`, so
  importing `ADR_FILE_RE` from it adds no import cycle. `tools/check_adr_reference.py` already imports from
  `_adr_authority_core`, which is the precedent for this edge (`skills/DESIGN.md` Shared Vocabulary).
- Decision-list shape, measured 2026-11-30 by `/tmp/opencode/adrr011_probe_dd.py` over all 16
  `docs/10_adr/*.md`: every file that carries `### Decision Details` also carries `## Decision`, and the
  `### Decision Details` subsection is nested **inside** the `## Decision` section. Scanning the
  `## Decision` span alone therefore finds the whole list exactly once, and the item counts are contiguous
  `1..N`: adr002 16, adr004 27 (items spread over `### Group 1:`-`### Group 10:` at `:63-111`),
  adr001 11, adr003 18, adr014 4, adr007 12, adr012 10, adr017 6, adr006 20,
  adr013 18 (items `1.`-`8.` under `### Decision Details` `:67`, items `9.`-`18.` under the later
  `###` subsections at `:87-117`), adr008 27, adr005 11, adr009 12, adr010 14, adr015 0, adr016 10.
  `adr_00_document-guide.md` and `adr_01_index.md` have neither host heading, and no file uses a
  `**Decision items:**` host (searched 2026-11-30).
- Item lines start at column 0 as `N. ` (adr008 writes `1. \`rag.sqlite\`: ...` with no bold title,
  `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:117-143`; adr013 writes
  `3. Only a Consumer principal...` at `:78`); item bodies continue on indented or blank lines inside the
  item's own block (adr013 `:71-77`). A numbered host heading such as `### Group 1:` is not an item line.
- No `docs/10_adr/*.md` line contains `DD-` today (`grep -rn '\bDD-[0-9]' docs/10_adr/` is empty), and the
  140 positional citation sites in `docs/10_adr` all use the `Decision Detail(s) [#]N` forms, which none of
  the new regexes match, so the checker reports "No issues found" after this procedure and before any
  migration (AC-8).
- Baseline gate state measured 2026-11-30 at HEAD `c83820662`:
  `uv run python tools/check_adr_structure.py` -> `No issues found.` (exit 0);
  `uv run python tools/check_module_size.py --scripts-dir tools --baseline
  tools/check_module_size_tools_baseline.txt` -> `OK - no new violations`;
  `uv run pytest tests/tools/test_check_adr_structure.py -q` -> 34 passed;
  `uv run python tools/check_adr_preservation.py` -> `No changed ADR files.`
- Invocation sites that must not change: `.pre-commit-config.yaml:66-71` (`adr-structure`,
  `uv run python -m tools.check_adr_structure`, `pass_filenames: false`) and
  `tools/_validation_gate_defs.py:600-606` (`check_adr_structure`, `uv run python
  tools/check_adr_structure.py`, `MODE_FAST`). Both call the tool with no positional file arguments, so the
  `--files`-style path that other checkers have is not part of this tool's contract.

### Verification (2026-12-01, HEAD `1aff0ab0e`)

- Adversarially re-verified against current source. Sizes and counts hold: 427 lines / 15469 B,
  `DEFAULT_LIMIT = 24576` (`tools/check_module_size.py:38`), 13 baseline entries and no
  `check_adr_structure.py` row, 34 passing tests in the sibling test file, `pytest-randomly` installed.
- Anchor corrections at current HEAD: `_LEDGER_HEADING_RE` is at `:191` (not `:192`), `_LEDGER_DOC` at
  `:192-197` (not `:194-198`), `_top_level_headings()` at `:200-209` (not `:200-207`). The insertion point
  after `_ADR_FILE_RE` (`:184`) and the region between `check_pending_approval_form()`'s end (`:362`) and
  `_ledger_ids_from_lines()` (`:364`) are confirmed unchanged, as are `check_section_headings()` `:212`,
  `check_template_residue()` `:256` with its file guard at `:260`, `check_status_values()` `:301`,
  `check_pending_approval_form()` `:323-362`, `_ledger_ids_from_lines()` `:364-368`, `_load_ledger_ids()`
  `:371-372`, `collect_issues()` `:375-384` with `check_pending_approval_form(docs, _load_ledger_ids())` at
  `:383`, `render_json()` `:387-397`, `main()` `:400-423` and its argparse description at `:402-407`.
  `_ADR_FILE_RE` call sites confirmed at `:216`, `:260`, `:305`, `:329`.
- Docstring correction: rule `(f)` is at `:29-31`, not `:35`; rule `(g)` must be inserted after `:31`,
  before the blank line at `:32` and the `Usage:` block at `:33`. The "Six checks" first line is at `:4`.
- Import-order correction (blocks Procedure step 2 as written): ruff isort requires
  `from tools._adr_authority_core import ADR_FILE_RE` **before** the `tools._docs_consistency_lib` block at
  `:50-56`; the after-position reported by this procedure is `I001` (probed 2026-12-01 with the existing
  parenthesized block plus the new line). Apply the import before the `:50` line, or run `ruff check` after
  the edit and let it reorder.
- Line-length correction: 14 lines of the Method code block exceed `line-length = 88` (`rules/coding.md`).
  `ruff format` fixes only the `headings` comprehension and the `end` condition in `_decision_list()`; the
  remaining twelve are comment, docstring, and f-string lines that cannot be auto-wrapped and must be wrapped
  by hand when the block is applied (`E501` is ignored in the project ruff config, so no gate fails, but the
  convention still applies). Run `uv run ruff format tools/check_adr_structure.py` after applying the block.
- Method block executed as a harness against procedure 04's fixtures 2026-12-01 at HEAD `1aff0ab0e`
  (`/tmp/opencode/adrr011_verify_procedure03.py`, output `/tmp/opencode/procedure03_harness_out.txt`): all
  ten fixture reports reproduce the counts and lines procedure 04 asserts (0; 1 at 4; 2 at 4/4; 1 at 5; 0;
  1 at 3; 1 at 3; 1 at 4; 2 at 4/5; 0), and `discover_md_files(Path("docs/10_adr"), prefix="")` returns 18
  documents with 0 findings. Gate baselines re-measured at current HEAD match `Assumptions`.

## Design decisions

- Enforce the notation, not the migration: every rule fires only on a token matching `DD-\d{2}`, so an ADR
  whose list is still positional produces nothing. This is what lets phase 2 (this procedure) land before
  phase 3 (fixtures) and phase 4 (the ADR-008 migration, adrr012) without a red gate.
- Use one host rule per document instead of one per heading: `## Decision` when present, otherwise
  `### Decision Details`. Scanning both in the same file would read the same items twice, because the
  `### Decision Details` subsection sits inside the `## Decision` span, and a partly identified list would
  then be reported twice with contradictory item counts.
- Anchor the identifier to the item number and require the two numbers to be equal (`_DD_ITEM_ID_RE` (new)
  `^(\d+)\.\s+DD-(\d{2}):` plus an `int()` comparison), because the rule the policy states is that the
  identifier equals the item's list number at the moment it is written. A single regex backreference cannot
  express that: item 4 is `DD-04`, and `DD-\1` would demand `DD-4`. A rule that only required `DD-NN`
  somewhere in the line would accept `12. ... DD-04 ...`, which is exactly the drift `REQ-003` exists to
  prevent.
- Do not require a bold item title: the migration target's items have no bold title (adr008 `:117-143`), so
  a rule that required `N. **Title**:` would fail the file the convention is being introduced into.
- Detect a duplicated identifier from the identifier occurrences written on item lines (`item_ids` (new)), not from
  the identifiers that passed the equality rule: an identifier copied from another item never equals its own
  number, so a duplicate scan over matched identifiers would find nothing, and the copy would be reported
  only as a number mismatch — a message that never names the duplication the editor introduced.
- Report a partly identified list on the **missing** item, not on the list host: a list that identifies 26
  of 27 items has one line to fix, and the governance_01 rule procedure 01 writes says the defect is the
  item without an identifier.
- Treat an unattributed bare `DD-NN` inside a body as a finding rather than as an ambiguity to ignore:
  without attribution the token cannot be resolved when the citing document is not the owning ADR
  (AC-7), and the notation procedure 01 states is `ADR-008 DD-04`.
- Validate attributed citations against the owning ADR's own list (dangling-citation check) in a second
  pass over the same `docs` list. `collect_issues()` already passes all 16 discovered documents
  (`tools/check_adr_structure.py:376`), so both the target's identifiers and its filename come from that one
  list rather than from a second disk read: `adr_files_by_id()` is deliberately not imported, because a unit
  fixture that passes two `DocFile` objects would otherwise be judged against the files on disk instead of
  the documents the test supplied. This is what makes a half-migrated citation fail the gate.
- Skip `## Approval` and `## Known Deviations` spans and fenced code, the same two exclusions
  `check_pending_approval_form()` (`:323-362`) and `_top_level_headings()` (`:200-207`) already make:
  approval records quote positional citations (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:412-419`)
  and a rule that read them would demand rewriting approved text (AC-5).
- Keep all six findings at ERROR: governance_01's subsection (procedure 01) says a violation is reported as
  an error, and every finding names a line the author can fix in the same commit.

## Alternatives considered

- Enforce the rules only on files matching `### Decision Details`: rejected, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
  carries its 27 decision items as plain numbered lines under `## Decision` (`:65-115`) with no `###
  Decision Details` heading, and it is the file the Issue names as the anchor-first case.
- Add a `--files` argument so the check can run on changed ADRs only: rejected, both invocation sites pass
  no filenames (`Assumptions`), and a cross-ADR dangling check needs the whole directory in one pass.
- Reuse `check_template_residue()`'s loop and add the rules inside it: rejected, that function reports
  template text and global `INV-NNN` IDs (docstring rule (d)); decision-identifier rules need a
  document-level two-pass structure (target identifiers before citation validation), which a per-line loop
  cannot express.
- Report each rule as its own public function (`check_dd_attachment()`, `check_dd_gaps()`, …) and chain six
  of them in `collect_issues()`: rejected, all six share the same per-document scan (skipped lines, list
  span, item blocks), so six functions would each recompute it and the finding order would depend on
  chaining order rather than on line number.
- Put the identifier rules in `tools/check_adr_preservation.py` as a diff-scoped check: rejected, that tool
  only reads changed files (`changed_docs()` `:246-249`), so it cannot see an unchanged target of a new
  citation, and it is not wired into CI or pre-commit (`rules/tool-gates.md:54` records it as a manual
  gate).

## Implementation
### Target file
`tools/check_adr_structure.py`

### Procedure

1. Re-read `:180-198` (module regex block), `_top_level_headings()` (`:200-207`),
   `check_template_residue()`'s file guard (`:256-262`), `collect_issues()` (`:375-384`), and `main()`
   (`:400-423`).
2. Add one import statement after the `tools._docs_consistency_lib` import (`:50-56`):
   `from tools._adr_authority_core import ADR_FILE_RE` (the module has no `_adr_authority_core` import today,
   verified 2026-11-30).
3. Insert the new regex block immediately after `_ADR_FILE_RE` (`:184`), and the three helpers plus
   `check_decision_identifiers()` (new) immediately after `check_pending_approval_form()` (that is, between
   `:362` and `_ledger_ids_from_lines()` at `:364`), so every decision-identifier name sits in one contiguous
   region.
4. Add rule `(g)` to the module docstring's check list (after `(f)` at `:35`) and change the docstring's
   first line's "Six checks" to "Seven checks".
5. Append `check_decision_identifiers(docs)` to the `collect_issues()` chain, after
   `check_pending_approval_form(docs, _load_ledger_ids())` (`:383`).
6. Extend `main()`'s argparse description (`:402-407`) with the new ERROR class.
7. Run the validation plan below; confirm zero findings on the live repository before procedure 04's tests
   are added.

### Method

```python
# --- :184, insert after _ADR_FILE_RE -------------------------------------
_DECISION_HOST_RES = {
    "## Decision": re.compile(r"^## Decision\s*$"),
    "### Decision Details": re.compile(r"^### Decision Details\s*$"),
}
_DD_ITEM_RE = re.compile(r"^(\d+)\.\s+")                      # top-level decision item
_DD_ITEM_ID_RE = re.compile(r"^(\d+)\.\s+(DD-\d{2}):")       # identifier glued to its number
_DD_ID_RE = re.compile(r"\bDD-\d{2}\b")
_DD_ATTRIBUTION_RE = re.compile(r"\bADR-\d{3}[ ]*$")          # text before an attributed citation
_DD_GAP_RE = re.compile(r"^(DD-\d{2}) is not used\.$")
_PROTECTED_SECTIONS = ("Approval", "Known Deviations")

# --- :363, insert after check_pending_approval_form() --------------------
def _unscanned_lines(lines: list[str]) -> set[int]:
    """1-based line numbers the identifier rules must not read: fenced code bodies and
    the `## Approval` and `## Known Deviations` sections."""
    skipped: set[int] = set()
    headings: list[tuple[int, str]] = []
    in_fence = False
    for i, line in enumerate(lines, start=1):
        if line.startswith("```"):
            in_fence = not in_fence
            skipped.add(i)
        elif in_fence:
            skipped.add(i)
        elif line.startswith("## "):
            headings.append((i, line[3:].strip()))
    for n, (start, title) in enumerate(headings):
        if title in _PROTECTED_SECTIONS:
            end = headings[n + 1][0] if n + 1 < len(headings) else len(lines) + 1
            skipped.update(range(start, end))
    return skipped


def _decision_list(
    lines: list[str], skipped: set[int]
) -> tuple[str, int, int, list[tuple[int, int, int]]] | None:
    """The document's one decision-item list as (host, start_line, end_line, items).

    Host is `## Decision` when the document has that heading, else `### Decision Details`. Each item is
    (item_line, item_number, last_line_of_the_item_block); items are the top-level numbered lines in the
    host span, which covers every `###` subsection nested under it. Returns None when neither host exists.
    """
    headings = [
        (i, line) for i, line in enumerate(lines, start=1) if i not in skipped and line.startswith("#")
    ]
    host = ""
    host_line = 0
    for title in ("## Decision", "### Decision Details"):
        for i, line in headings:
            if _DECISION_HOST_RES[title].match(line):
                host, host_line = title, i
                break
        if host_line:
            break
    if not host_line:
        return None
    end = len(lines)
    for i, line in headings:
        if i > host_line and (line.startswith("## ") or (host.startswith("###") and line.startswith("### "))):
            end = i - 1
            break
    starts: list[tuple[int, int]] = []
    for i in range(host_line + 1, end + 1):
        if i in skipped:
            continue
        item = _DD_ITEM_RE.match(lines[i - 1])
        if item:
            starts.append((i, int(item.group(1))))
    items = [
        (line, num, (starts[k + 1][0] - 1) if k + 1 < len(starts) else end)
        for k, (line, num) in enumerate(starts)
    ]
    return host, host_line, end, items


def _adr_id(rel_path: str) -> str | None:
    """`ADR-NNN` for an ADR body filename, from the shared filename pattern."""
    match = ADR_FILE_RE.match(Path(rel_path).name)
    return f"ADR-{int(match.group(1)):03d}" if match else None


def check_decision_identifiers(docs: list[DocFile]) -> list[Issue]:
    """Flag (ERROR) the six decision-item identifier violations: an identifier that does not equal its
    list number, a duplicated identifier, a missing identifier in a partly identified list, an identifier
    citation that names no ADR, a citation to a number declared unused, and a citation to an item the named
    ADR does not identify."""
    issues: list[Issue] = []
    identified: dict[str, set[str]] = {}
    retired: dict[str, set[str]] = {}
    known: dict[str, str] = {}
    citations: list[tuple[DocFile, int, str, str]] = []
    for doc in docs:
        adr_id = _adr_id(doc.rel_path)
        if adr_id is None:
            continue
        known[adr_id] = Path(doc.rel_path).name
        skipped = _unscanned_lines(doc.lines)
        found = _decision_list(doc.lines, skipped)
        own: dict[int, tuple[str, int, int]] = {}
        gaps: dict[int, str] = {}
        item_lines: set[int] = set()
        if found:
            host, start, end, items = found
            listed: set[int] = set()
            item_ids: dict[str, list[int]] = {}
            for line, num, _last in items:
                item_lines.add(line)
                text = doc.lines[line - 1]
                if match := _DD_ITEM_ID_RE.match(text):
                    identifier = match.group(2)
                    listed.add(line)
                    if identifier != f"DD-{num:02d}":
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=line,
                                severity="ERROR",
                                message=(
                                    f"decision item {num}: {identifier} does not equal its list number, "
                                    f"which must be written '{num}. DD-{num:02d}:'"
                                ),
                            )
                        )
                    else:
                        own[line] = (identifier, match.start(2), match.end(2))
                elif bare := next(
                    (
                        m
                        for m in _DD_ID_RE.finditer(text)
                        if not _DD_ATTRIBUTION_RE.search(text[: m.start()])
                    ),
                    None,
                ):
                    listed.add(line)
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=line,
                            severity="ERROR",
                            message=(
                                f"decision item {num}: {bare.group(0)} must sit immediately after "
                                f"the item number and equal it, as '{num}. DD-{num:02d}:'"
                            ),
                        )
                    )
            for line, _num, _last in items:
                text = doc.lines[line - 1]
                for found_id in _DD_ID_RE.finditer(text):
                    if _DD_ATTRIBUTION_RE.search(text[: found_id.start()]):
                        continue
                    item_ids.setdefault(found_id.group(0), []).append(line)
            for identifier, id_lines in sorted(item_ids.items()):
                if len(id_lines) > 1:
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=id_lines[1],
                            severity="ERROR",
                            message=(
                                f"{identifier} identifies the decision items at lines "
                                f"{', '.join(str(n) for n in id_lines)}: one identifier names exactly "
                                "one item"
                            ),
                        )
                    )
            used_ids = set(item_ids)
            if used_ids and len(listed) != len(items):
                for line, num, _last in items:
                    if line not in listed:
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=line,
                                severity="ERROR",
                                message=(
                                    f"decision item {num} carries no DD-NN identifier while other items "
                                    f"of the same {host} list do"
                                ),
                            )
                        )
            for i in range(start + 1, end + 1):
                if i in skipped:
                    continue
                if gap := _DD_GAP_RE.match(doc.lines[i - 1]):
                    gaps[i] = gap.group(1)
                    if gaps[i] in used_ids:
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=i,
                                severity="ERROR",
                                message=f"{gaps[i]} is declared unused and used by a decision item",
                            )
                        )
            identified[adr_id] = used_ids
            retired[adr_id] = set(gaps.values())
        for i, line in enumerate(doc.lines, start=1):
            if i in skipped or i in gaps or "DD-" not in line:
                continue
            own_span = own[i][1:] if i in own else None
            for match in _DD_ID_RE.finditer(line):
                if own_span and (match.start(), match.end()) == own_span:
                    continue
                prefix = _DD_ATTRIBUTION_RE.search(line[: match.start()])
                if prefix:
                    citations.append((doc, i, prefix.group(0).strip(), match.group(0)))
                    continue
                if i in item_lines:
                    continue  # the item-level identifier rule already reported this line
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=i,
                        severity="ERROR",
                        message=(
                            f"{match.group(0)} is not a decision-item identifier here: cite the item as "
                            f"'ADR-NNN {match.group(0)}' or declare an unused identifier as "
                            f"'{match.group(0)} is not used.' inside the decision list"
                        ),
                    )
                )
    for doc, line, adr, identifier in citations:
        if adr not in known:
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=line,
                    severity="ERROR",
                    message=f"{adr} {identifier}: no ADR body file defines {adr}",
                )
            )
        elif identifier in retired.get(adr, set()):
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=line,
                    severity="ERROR",
                    message=(
                        f"{adr} {identifier} is declared unused in {known[adr]}: a citation must name "
                        f"a decision item that carries {identifier}"
                    ),
                )
            )
        elif identifier not in identified.get(adr, set()):
            issues.append(
                Issue(
                    file=doc.rel_path,
                    line_no=line,
                    severity="ERROR",
                    message=(
                        f"{adr} {identifier}: {known[adr]} does not identify that decision item "
                        f"(no item carries {identifier} and it is not declared unused)"
                    ),
                )
            )
    return issues
```

```python
# --- :375-384, collect_issues() after the change -------------------------
def collect_issues() -> list[Issue]:
    docs = discover_md_files(ADR_DIR, prefix="")
    return (
        check_known_deviations_heading(docs)
        + check_notes_references_drift(docs)
        + check_section_headings(docs)
        + check_template_residue(docs)
        + check_status_values(docs)
        + check_pending_approval_form(docs, _load_ledger_ids())
        + check_decision_identifiers(docs)
    )
```

```python
# --- :402-407, main() description after the change -----------------------
        description=(
            "Check docs/10_adr/*.md for a missing '## Known Deviations' heading "
            "(ERROR), Implementation Notes vs Implementation References "
            "file/symbol drift (WARNING), an unknown Status value (ERROR), a "
            "pending approval bullet without a resolving ledger ID (ERROR), and "
            "a decision-item identifier that does not equal its list number, is "
            "duplicated, is missing from a partly identified list, is cited "
            "without naming its ADR, or is cited to a reserved or unidentified "
            "item (ERROR)."
        )
```

### Details

- Docstring rule `(g)` wording: `(g) Decision-item identifiers (ERROR): a DD-NN identifier in an ADR body
  must sit immediately after its decision-item number and equal it, one identifier names exactly one item,
  every item of a list that carries one identifier carries its own, a DD-NN must be an item identifier, an
  attributed citation (`ADR-NNN DD-NN`), or a `DD-NN is not used.` declaration inside the decision list, and
  an attributed citation must resolve to an identifier a live
  item of the named ADR carries — a number declared `DD-NN is not used.` is not citable. `## Approval` and
  `## Known Deviations` bodies are not read.`
- `_unscanned_lines()` deliberately re-implements the fence/heading walk instead of calling
  `_top_level_headings()` (`:200-207`): the identifier rules need fenced line numbers as well as heading
  positions, and `_top_level_headings()` returns neither. Do not refactor `_top_level_headings()` as part of
  this procedure — its four call sites (`:216`, `:260`, `:305`, `:329`) are outside this scope.
- `_decision_list()` returns `None` for `adr_00_document-guide.md` and `adr_01_index.md`, and
  `_adr_id()` returns `None` for both because they fail `ADR_FILE_RE` — a guide or index line that mentions
  `DD-NN` is therefore never treated as a decision item, while its prose stays readable.
- `identified` is keyed by `ADR-NNN` and holds only the identifiers live items carry; `retired` holds the
  numbers declared `DD-NN is not used.`. A citation to a retired number is an ERROR (AC-7): a reserved
  number is a promise not to reuse the identifier, not an addressable decision. A citation to a
  still-positional list is likewise an ERROR, which forces the citing edit and the migration into the same
  commit.
- Retirement keeps the ordinal slot: the list keeps the `DD-12 is not used.` line where item 12 was, so
  items 13 and later keep both their written numbers and their identifiers, and the equality rule keeps
  holding for them. Nothing in the checker renumbers a list, and nothing in it can be satisfied by
  renumbering one.
- A file with no `## Decision` and no `### Decision Details` heading contributes no entry to `identified`,
  so a citation naming such an ADR is caught by the dangling branch rather than failing on a missing key
  (`identified.get(adr, set())`).
- `_DD_ATTRIBUTION_RE` (new) (`\bADR-\d{3}[ ]*$`) is **searched** against `line[: match.start()]` rather than
  matched from the line start: a citation reads `see ADR-003 DD-05`, and the `$` anchor is what forces the
  `ADR-NNN ` to sit immediately before the identifier. A `DD-05` with `ADR-003` somewhere earlier in the
  same sentence is therefore reported as a citation that names no ADR, which is the drift AC-6 must catch.
- `own[line]` stores the identifier's `(start, end)` offsets from `_DD_ITEM_ID_RE` (new) group 2, so the body scan
  can skip exactly the item's own identifier occurrence on a line that also carries a citation
  (`18. DD-18: see ADR-003 DD-05.`) and still validate that citation.
- Item blocks are contiguous by construction (`last_line` (new) is the line before the next item), so an
  identifier written in an item's continuation line is reported by the body scan as a bare `DD-NN`, not
  silently accepted as part of the item.
- The body scan tests the attribution prefix **before** it skips a line the item-level rule already reported.
  An item written as `3. see ADR-902 DD-05 for the rule.` carries no identifier of its own, so the
  item-level rule reports it as missing (or the partly-identified rule does), and the body scan must still
  validate the citation. Skipping such a line first — the shape this procedure originally specified — makes an
  unidentified item invisible to the dangling-citation rule, which is the case AC-6 exists to catch.
- `_DD_ITEM_RE` (new) matches only column-0 numbered lines, so adr013's `   - 401: ...` sub-bullets (`:79-80`)
  never become items, and adr004's `### Group 1:` headings (`:63-111`) never become items either.
- Keep the file under 24576 B: the additions above are about 4.6 KB on top of 15469 B. If the finished file
  crosses the limit, do not add a `tools/check_module_size_tools_baseline.txt` row; split the helper block
  into a new `tools/_adr_decision_identifier_rules.py` module that `check_adr_structure.py` imports, which is
  the pattern `_adr_authority_core.py` already demonstrates.
- Type-safety: `_decision_list()`'s tuple is a 4-tuple with an explicit return annotation; use
  `doc.lines[i - 1]` indexing consistently with the 1-based `Issue.line_no` convention the other checks use.
- The new `ADR_FILE_RE` import pulls `yaml` into this module's transitive dependency graph
  (`tools/_adr_authority_core.py` imports it). `yaml` is already a production dependency of the environment
  (`rules/env.md`), and `tools/check_adr_structure.py` runs in the same venv as
  `tools/check_adr_reference.py`, which imports the same core, so no new dependency boundary is crossed.

## Compatibility considerations

- The rules are additive to a 6-member chain in `collect_issues()`; `render_json()` (`:387-397`) sorts by
  `(file, line_no)`, so the new findings interleave with existing ones by position instead of appending a
  new block, and `report_and_exit()` needs no change.
- The pre-commit hook and the fast-mode gate invoke the tool without arguments
  (`.pre-commit-config.yaml:66-71`, `tools/_validation_gate_defs.py:600-606`), and `tools/run_validation_gates.py
  drift` compares hooks to gate mappings: neither the hook nor the gate mapping changes, so the drift check
  stays clean.
- `tools/check_tool_descriptions_sync.py` compares backticked `tools/*.py` names in
  `tools/TOOL_DESCRIPTIONS.md` against live tool files (`_live_tool_files()` `:63`, `_documented_tool_files()`
  `:67`): this procedure adds no new tool file, so only procedure 06's row edit is needed to keep the
  description accurate (the sync check would pass either way).
- `tests/tools/test_check_adr_structure.py:16-30` imports 13 names from this module; none of them is
  renamed, removed, or re-typed, so that import list keeps resolving unchanged, and the status-list pin at
  `:229` and the live-repo tests at `:184-188` and `:229` keep passing.
- Procedure 04 lands in the same commit and is the only place the new fixtures live; the live-repository
  assertion that today's 16 ADR files produce zero findings is part of that file, and it is the guard that
  proves AC-8.
- `docs/00_governance/governance_04_documentation-checks.md` §10 and §18 (procedure 05) are the human-facing
  inventory of what this checker enforces; the check list there must be extended in the same commit or the
  gate enforces a rule no document names.

## Security considerations

`N/A` in the classic sense; the check is the safety property for ADR governance: an approval record that
names `ADR-008 DD-04` cannot be silently re-pointed at a different decision by renumbering a list, and the
dangling-citation rule makes a citation to a decision that does not exist fail the gate instead of being
discovered during review.

## Rollback considerations

Revert this procedure's hunks (regex block, three helpers, one check function, docstring rule `(g)`,
`collect_issues()` conjunct, `main()` description conjunct) together with procedure 04's test class: leaving
the fixtures while removing the function breaks `tests/tools/test_check_adr_structure.py`'s import list, and
leaving the function while removing governance_04's §10 bullet leaves an enforced rule with no documented
inventory. Reverting procedure 01's policy text alone would leave a gate enforcing a convention no document
states.

## Validation plan

1. `uv run python tools/check_adr_structure.py` -> `No issues found.` and exit 0 on the unmodified ADR
   bodies (AC-8). This is the AC-8 gate: no `docs/10_adr` line carries `DD-` today, so no rule fires.
2. `uv run python tools/check_adr_structure.py --format json` -> `[]` (message and severity plumbing
   unchanged through `render_json()` `:387-397`).
3. Targeted tests: `uv run pytest tests/tools/test_check_adr_structure.py -q` -> the 34 existing tests pass
   plus procedure 04's `TestCheckDecisionIdentifiers` (new) class.
4. Full fast gate: `uv run python tools/run_validation_gates.py` (covers ruff format/lint on the changed
   Python, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and the `check_adr_structure`
   gate mapping).
5. `uv run python tools/check_module_size.py --scripts-dir tools --baseline
   tools/check_module_size_tools_baseline.txt` -> `OK - no new violations`, and `wc -c
   tools/check_adr_structure.py` stays below 24576.
6. `uv run python tools/check_tool_descriptions_sync.py` -> `No issues found.` (procedure 06 keeps the row
   truthful).
7. `uv run python tools/check_adr_preservation.py` -> `No changed ADR files.`: this procedure touches no
   `docs/10_adr/*.md` file (AC-11).

## Completion criteria

- `tools/check_adr_structure.py` exports `check_decision_identifiers()` (new) and enforces the six checks the
  Plan's frozen row names, chained as the last term of `collect_issues()` (AC-5, AC-6, AC-7).
- A fixture list written `N. DD-NN:` is accepted, and each violation — an identifier that does not equal its
  list number, a duplicated identifier, a `DD-NN` citation naming no ADR, a citation to a number declared
  unused, a list identifying some items and not others, and a citation to an item the named ADR does not
  identify — produces exactly one ERROR naming the citing file and line (AC-5, AC-6, AC-7).
- Nothing inside a `## Approval` or `## Known Deviations` body is read by the new rules, and no existing
  positional citation form produces a finding (AC-5, AC-8).
- `tools/check_adr_structure.py` reports no finding on the current repository, stays under 24576 B, and the
  existing 34 tests and the status-list pin pass unchanged (AC-8, AC-9).

## Out of Scope

- Writing `DD-NN` identifiers into any ADR body or rewriting any positional citation, including the two
  dangling `Decision Detail #22` claims at `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:76,203`
  (UNK-01, UNK-02; carried by adrr012).
- A checker rule for `INV-NN` gap notation in ADR invariant lists (Plan Out-of-Scope).
- `docs/10_adr/adr_01_index.md` citation rows: `tools/check_adr_preservation.py` is the gate that would see a
  changed index, and that file is a Phase 4 concern (UNK-01).
- Changes to `tools/check_adr_preservation.py`, `tools/check_adr_reference.py`,
  `tools/generate_adr_authority.py`, or the `_REQUIRED_HEADINGS` constant.
- Adding a `tools/check_module_size_tools_baseline.txt` row or a `--files` argument.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `:180-198`, `:200-207`, `:256-262`, `:375-384`, `:400-423` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-7 |
| 2 | Add the `ADR_FILE_RE` import from `tools._adr_authority_core` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | executed 2026-12-01; the import moved with the split and now lives in tools/_adr_decision_identifier_rules.py, so check_adr_structure.py no longer imports ADR_FILE_RE (ruff F401 at the original placement) |
| 3 | Insert the regex block after `:184` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | executed 2026-12-01 via tools/split_module_nodes.py extract: the file reached 28082 B against the 24576 B gate, so the regex block moved verbatim to tools/_adr_decision_identifier_rules.py (12460 B); check_adr_structure.py is 16539 B |
| 4 | Insert the three helpers and `check_decision_identifiers()` after `check_pending_approval_form()` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | executed 2026-12-01; the three helpers and check_decision_identifiers() were moved to the same new module, and check_adr_structure.py imports the check function, which keeps procedure 04's import path resolving |
| 5 | Add docstring rule `(g)` and change "Six checks" to "Seven checks" | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-9 |
| 6 | Append the new check to `collect_issues()` and extend `main()`'s description | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-7 |
| 7 | Run the validation plan and confirm zero findings on the live repository | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | executed 2026-12-01: ruff format/check, mypy, module size OK, tool reports no findings on the live repository, 45 tests pass |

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
- **Requirement ID**: `REQ-003` (the ADR structure checker enforces the identifier notation without touching
  approval or deviation text); `REQ-006` (no accepted ADR text or citation changes)
- **Source issue**: issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-115242
- **Related target files**: `tools/check_adr_structure.py`
