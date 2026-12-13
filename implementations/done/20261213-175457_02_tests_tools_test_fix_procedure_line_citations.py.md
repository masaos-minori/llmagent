## Goal
- Add the missing test module for `tools/fix_procedure_line_citations.py`, the surviving line-citation fixer, so its dry-run default, its clean-document no-op, and its symbol-only rewrite are locked before the Plan retires the wrapper that was its only live consumer (`REQ-004` characterization coverage for the surviving repair tools).

## Scope
**Release unit**: N/A: not part of a release unit (Plan Phase 1; the `retire-and-inventory` unit covers Plan steps that cite rows 3-6)

## Assumptions
- The tool is not modified by this Plan (AC-3): each test states behavior at HEAD `624fda63f`, including the exact printed prefixes `would change:`, `applied:`, `missing_file:`, and `environment_error:`.
- With `tools/fix_procedure_citations.sh` retired in Phase 2, this module becomes the test-level consumer that keeps the tool referenced in the tools inventory sense the `toolinv001` Plan measures.
- `tools/fix_procedure_line_citations.py` resolves cited source files against its module-level `ROOT_DIR`, so the tests point that attribute at `tmp_path` exactly as `tests/tools/test_check_procedure_line_citations.py` does.

## Design decisions
- Drive `fix_document(doc_path, apply, window)` directly for the rewrite rules and `main(argv)` for the exit codes and printed lines: `main()` accepts an `argv` list, so no `sys.argv` monkeypatch is needed and the CLI surface is asserted without a subprocess.
- One case per documented rule in the tool's own docstring (multi-identifier switch, in-file re-cite, absent-identifier switch, missing-file report, never-rewrite-missing-document) rather than one broad round-trip test, so a future behavior change names the rule it broke.

## Alternatives considered
- Extending `tests/tools/test_check_procedure_line_citations.py` with fixer cases: rejected — the checker and the fixer have different contracts (report versus rewrite) and the Plan's row 2 is a distinct target file.
- Testing only `main()` end to end: rejected — the `--window` spread rule and the `name()` needle normalization are only reachable through `fix_document` assertions.

## Implementation
### Target file
`tests/tools/test_fix_procedure_line_citations.py` (new)

### Procedure
- A `_corpus(tmp_path, monkeypatch)` helper writes the cited source file under `tmp_path`, sets `tools.fix_procedure_line_citations.ROOT_DIR` to it, and returns the document path; each case writes a one-line procedure document that carries the citation under test.

### Method
- clean-document no-op: citations already correct produce empty `changes` and empty `reported`, `main()` returns 0, and the document's bytes are unchanged.
- dry-run default: calling `main([...])` without `--apply` returns 1, prints `would change: \`old\` -> \`new\` (doc line N)`, and leaves the document unwritten.
- `--apply` writes the corrected document and prints `applied:` for each change, ending with a trailing newline.
- single identifier inside the cited file: the citation is re-cited to the tight span containing it — the single-line form `path` plus the identifier's only line, and the range form when it spans lines — and the needle for a `name()` citation is the name with the trailing `()` removed.
- multi-identifier line: more than one attributed identifier on the citing line switches the citation to the symbol-only form `` `path` ``.
- identifier absent from the cited file: the citation cannot be verified and is switched to the symbol-only form.
- `--window` rule: positions whose spread exceeds the window switch to the symbol-only form; with a window wide enough the same document is re-cited to the span.
- missing cited file: `missing_file: {path} (doc line N)` is reported, the document is not rewritten, and the exit code is 1.
- bare citation with no attributed identifier on the line is left unchanged.
- non-existent procedure path: `environment_error: {path} is not a file` on stderr, exit code 2.

### Details
- Keep `--window` cases on the default 12 so the constant itself is characterized, and add one case with `--window 1` to show the spread rule is the window, not an accident of the fixture.
- Fixture source files use two or three function definitions so a tight range and an out-of-window spread are both reachable in a short file.

## Compatibility considerations
- No existing test module changes, and `tests/tools/test_check_procedure_line_citations.py` keeps covering the report side; the two modules test different tools (AC-3).
- The Plan retires `tools/fix_procedure_citations.sh` (row 5), which was this tool's only documented caller: after Phase 2 the tool is run directly at its unchanged command line, and this module is what proves that command line still behaves.

## Security considerations
- N/A: the tests write only inside `tmp_path`; the tool performs no subprocess, network, or credential use.

## Rollback considerations
- N/A: revert the commit that adds the module.

## Validation plan
- `uv run pytest tests/tools/test_fix_procedure_line_citations.py` — all cases pass and the clean-document case proves the document is byte-identical (AC-2).
- `uv run ruff format --check`, `uv run ruff check`, and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` on the new file.
- `uv run python tools/run_validation_gates.py` after Phase 1 completes, plus `tools/detect_stale_references.py` and `tools/check_workitem_structure.py --file` on this document.

## Completion criteria
- Every rule stated in `tools/fix_procedure_line_citations.py`'s docstring has a named test, including the no-op, the dry-run default, the `--window` re-cite, the multi-identifier and absent-identifier switches to symbol-only form, and the never-rewrite-missing-file case.
- `git diff` after this row shows no change under `tools/` (AC-3).

## Out of Scope
- Changing the fixer's rewrite rules or adding a flag (`REQ-005`: the survivors stay byte-identical).
- Replacing the retired wrapper's batch loop with a new script: the Plan's Phase 2 keeps the per-document CLI loop the skills already document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|-------|
| 1 | Write `tests/tools/test_fix_procedure_line_citations.py` per Implementation > Procedure/Method/Details | Completed | — | — | adversarial verification at 4895d1cd2, citation form fixed on doc line 31 |
| 2 | Run the validation sequence for this row (`pytest`, ruff, mypy, gates) | Completed | — | — | must pass before Plan Phase 2 10 tests pass, ruff and mypy clean, gates pass, stale finding is this cycle created target |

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
- **Related target files**: `tests/tools/test_fix_procedure_line_citations.py`
