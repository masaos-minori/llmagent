## Goal
- Lock the current behavior of `tools/fix_citation_drift.py` with a characterization test module, so the Plan's Phase 2 retirements (rows 3-5) cannot silently remove the only tool that re-cites rebase-drifted line citations without a tested survivor behind it (`REQ-004` characterization coverage for the surviving repair tools).

## Scope
**Release unit**: N/A: not part of a release unit (Plan Phase 1; the `retire-and-inventory` unit covers Plan steps that cite rows 3-6)

## Assumptions
- The Plan's disposition is keep-and-test: `tools/fix_citation_drift.py` is not modified by this Plan (AC-3), so every assertion in this module describes behavior as it exists at HEAD `624fda63f`, not desired behavior.
- The tool shells out to `git` with `cwd=ROOT` (`git_show`, `current`, `diff_mapping`), so the tests need a real throwaway git repository and a monkeypatched `tools.fix_citation_drift.ROOT`; no network and no repository state outside `tmp_path` is touched.
- `main()` parses `sys.argv` and takes no `argv` parameter, so CLI-level cases drive it through `pytest.MonkeyPatch` on `sys.argv` rather than a subprocess.
- The fixture-git-repository pattern of `tests/tools/test_manage_binaries.py` (build the repo inside `tmp_path`, configure user identity, commit) is the model for hermeticity; the synthetic-document pattern of `tests/tools/test_check_procedure_line_citations.py` is the model for the document side.

## Design decisions
- Test the module's own functions (`resolve`, `resolve_name`, `resolve_file`, `diff_mapping`, `process_document`, `apply_to_tree`) for the five citation outcomes, and use one `main()`-level case for the CLI surface (`--dry-run`, `--accept-mapped`, the printed `changes:` / `manual:` summary): the outcome vocabulary is the contract downstream users rely on, and only `main()` shows the exit code.
- A citation is called `kept`, `renumbered`, or `reported` in test names after its resolved status (`ok`, `moved` or `mapped` accepted as `moved`, and `removed` or `ambiguous(n)`), because the status strings are the tool's output format and are asserted verbatim.

## Alternatives considered
- Subprocess-level tests invoking `uv run python tools/fix_citation_drift.py`: rejected — slower, and the printed tuples are already assertable from the in-process call, matching how `tests/tools/test_check_procedure_line_citations.py` tests its checker.
- Snapshot/golden-file comparison of a rewritten document: rejected — a characterization suite must state each expected outcome in a name a reader can act on, per the Plan's `REQ-004`.

## Implementation
### Target file
`tests/tools/test_fix_citation_drift.py` (new)

### Procedure
- Build one fixture repository per case through a `_corpus(tmp_path)` helper that returns `(base, head)`: commit a `scripts/cited.py` source file and an `implementations/fixture_doc.md` procedure document whose `### Target file` section names `scripts/cited.py` and whose body carries the citations under test; commit a second revision that produces the drift the case names.
- Point `tools.fix_citation_drift.ROOT` at the fixture root, then call the module directly with `base` and `head` set to the fixture revisions and `changed` computed from `git diff --name-only base head`.

### Method
- `ok`: reported only by the `name (line)` form, while the positional block form has no `ok` status: an unchanged block resolves as `moved` at the same number, so the document is not rewritten, and a file that does not differ between the revisions is skipped before any citation on it is resolved.
- `moved`: lines inserted above the cited block, so `diff_mapping` maps the old start and the tool renumbers to the mapped span (`(mapped, "moved")`).
- `removed`: the cited block is deleted at head, so the citation is reported for manual rewriting (`(None, "removed")`) and appears in `process_document`'s `manual` list.
- `ambiguous`: the cited block is duplicated at head so two positions match, reported as `ambiguous(2)`.
- `mapped` and `--accept-mapped`: the cited block survives line by line with modified content; without the flag it is reported, with the flag and the claim's symbol still inside the block it becomes `moved` and a `mapped-symbol-accepted: {symbol}` note is recorded.
- Second-pass no-op: run the pass twice against the same working tree; the already-rewritten citation is read from `--doc-rev` (the document as written) and `apply_to_tree` reports it as skipped instead of shifting the number twice.
- Clean-document no-op: a document whose citations are all correct produces zero pending writes, and `main()` returns 0 when no manual items exist.

### Details
- `main()` cases monkeypatch `sys.argv` with `["fix_citation_drift.py", "--base", base, "--head", head, "--doc-rev", head, "--docs", "implementations/fixture_*.md", "--plan", ""]`: the empty `--plan` value keeps the hardcoded default plan path out of the run, and `--doc-rev` is the fixture head so the fixture document is readable through `git_show`.
- Assert the printed summary lines (`changes:`, `applied:`, `skipped (citation already rewritten in the working tree):`, `manual:`) with `capsys` for the CLI cases, and assert the exit code (`0` with no manual items, `1` with at least one).
- Fixture documents are written with the citation forms the tool handles: the single-line form (`path` cited at line 12), the range form (lines 12-15), a comma-separated list, a bare "line 12" attributed to the file named earlier on the same line, and the parenthesized-symbol form (a fixture-local function name followed by a line number in parentheses) attributed to the `### Target file`.
- The fixture-local function names written into fixture documents are not symbols of this repository, so they are never written as a backticked repository reference; backticked names of real repository files stay byte-exact so `tools/detect_stale_references.py` resolves them.

## Compatibility considerations
- The module imports nothing from the Plan's retired tools; the two survivors `tools/fix_procedure_line_citations.py` and `tools/check_procedure_line_citations.py` are unaffected, and no existing test module changes (AC-3).
- `diff-cover` sees this file as new test code: the Plan's Validation plan requires `--fail-under=90` on the diff, and the module exercises the survivor through the same import path the CLI uses.

## Security considerations
- N/A: no production code path, no config, and no credential is touched; the git calls run inside `tmp_path` with fixed argv built from the tool's own `subprocess` calls.

## Rollback considerations
- N/A: revert the commit that adds the module; the Plan's rows 3-5 depend on this module's passing, so a rollback of this row re-opens Phase 2.

## Validation plan
- `uv run pytest tests/tools/test_fix_citation_drift.py` — all cases pass against the unchanged tool (AC-2).
- `uv run ruff format --check` and `uv run ruff check` on the new file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (the module carries full annotations, the repo convention).
- `uv run python tools/run_validation_gates.py` and `uv run python tools/detect_stale_references.py` plus `tools/check_workitem_structure.py --file` on this document.
- The module must pass before Phase 2 (rows 3-5) starts, so the survivor is locked before the retired entry points are removed (Plan Implementation step 1 before step 2).

## Completion criteria
- `uv run pytest tests/tools/test_fix_citation_drift.py` reports zero failures with the `ok`, `moved`, `removed`, `ambiguous`, `mapped`, `--accept-mapped`, `--dry-run`, second-pass, and clean-document cases each named by a test.
- `git diff` after this row shows no change under `tools/`: the characterization tests describe `tools/fix_citation_drift.py` as it stands (AC-3).
- The suite runs without writing outside `tmp_path` and without reading this repository's `implementations/` or `plans/` documents.

## Out of Scope
- Fixing any defect a characterization test surfaces: the Plan records such a finding as a new issue (Plan Risks).
- Changing `tools/fix_citation_drift.py`, its argparse defaults, or its output format (`REQ-005`).
- Testing `tools/check_plan_citations.py` or `tools/check_procedure_line_citations.py`: `tests/tools/test_check_procedure_line_citations.py` already covers the checker.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `tests/tools/test_fix_citation_drift.py` per Implementation > Procedure/Method/Details | Completed | — | — | fixture git repository in `tmp_path` adversarial verification at 4895d1cd2, citation form fixed on doc line 41 |
| 2 | Run the validation sequence for this row (`pytest`, ruff, mypy, gates) | Completed | — | — | must pass before Plan Phase 2 13 tests pass, ruff and mypy clean, gates pass, stale finding is this cycle created target |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261212-130112_citetool001_consolidate-citation-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-101650_citetool001_consolidate-citation-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-175457
- **Related target files**: `tests/tools/test_fix_citation_drift.py`
