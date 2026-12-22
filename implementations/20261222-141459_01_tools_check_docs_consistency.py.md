## Goal
- Make `tools/check_docs_consistency.py` exit 1 with a message that names the folder when the selected domain folder holds no Markdown file, so an emptied or renamed domain folder cannot pass the gate (`REQ-001`: fail on an empty domain; `REQ-002`: keep every populated domain's result).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the empty-corpus branch of `main` in `tools/check_docs_consistency.py` and the regression tests in `tests/tools/test_check_docs_consistency_checks.py` (`REQ-003`: regression tests).
- Out of scope: see the Out of Scope section.

## Assumptions
- An empty domain folder is an error for every domain, because each of the eight domain folders holds Markdown files today (each `--domain` exited 0 when the Plan was written).
- Exit code 1 matches the existing docs-directory-missing branch of `main`, so no new exit code is introduced.
- Overlap judgment (Step 2): the overview002 Plan also edits `tests/tools/test_check_docs_consistency_checks.py`, but only the pinned governance line number in `_PROTECTED_DOCS_LINES`; this document only appends new test functions at the end of the file. The two are compatible.
- Line numbers cited in this document are hints; the symbol next to each is authoritative.

## Design decisions
- Reuse the shape of the docs-directory-missing branch: print one `ERROR:` line to stderr and return 1.
- Append the new tests at the end of the test file so the overview002 Plan's cited location of `_PROTECTED_DOCS_LINES` does not move.

## Alternatives considered
- N/A: the exit code of one branch changes; a separate warning level was rejected because the Plan's Assumptions fix the behavior to an error.

## Implementation
### Target file
`tools/check_docs_consistency.py`

### Procedure
1. In `main`, locate the block that follows `files = discover_md_files(docs_dir / subfolder, prefix="")`.
2. Replace the branch body `print(f"No *.md files found in docs/{subfolder}/.", file=sys.stderr)` followed by `return 0` with an `ERROR:` message that names `docs/{subfolder}/` and `return 1`.
3. Leave the docs-directory-missing branch above it, the per-domain check selection, and the final result computation unchanged.

### Method
- New message text: `ERROR: no *.md files in docs/{subfolder}/.` printed to `sys.stderr` (without the word `found`, so `tools/check_docs_consistency.py` stays at its recorded 40515 B ceiling in `tools/check_module_size_tools_baseline.txt`); the same f-string variable `subfolder` is already in scope.
- `discover_md_files` (`tools/_docs_markdown.py`) walks the folder with `rglob`, so a missing subfolder under a custom `--docs-dir` also yields an empty list and takes the same branch.

### Details
- Do not change the `--skip` handling, `DOMAIN_SUBFOLDERS`, or the wrappers `main_mcp` and `main_agent`.
- No documentation edit is needed: the `check_docs_consistency.py` rows of `tools/TOOL_DESCRIPTIONS.md` do not state exit codes (checked in the Plan's Step 3).

### Companion test files
- `tests/tools/test_check_docs_consistency_checks.py`
  - Procedure: append three tests at the end of the file, using `cdc.main`, `tmp_path`, and `capsys`: `test_main_fails_when_the_domain_folder_is_empty` (new) creates `docs/01_overview/` with no file and asserts `cdc.main(["--domain", "overview", "--docs-dir", str(docs)]) == 1` and that stderr contains `docs/01_overview/`; `test_main_fails_when_the_domain_folder_is_missing` (new) passes a `--docs-dir` that has no `01_overview` folder and asserts the same exit code and message; `test_main_passes_when_the_domain_folder_has_a_document` (new) uses the existing `_docs_tree` helper with a valid reference and asserts exit 0.
  - Validation: `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` passes; the first two tests fail when the branch is reverted to `return 0`.

## Compatibility considerations
- Callers read the exit code: the `check_docs_consistency` gate (`tools/_validation_gate_defs.py`) and the per-domain GitHub workflows treat non-zero as failure. Every domain exits 0 today, so none of them changes result.
- Existing tests that pass `--docs-dir` create the domain subfolder with a file, so they keep exit 0.

## Security considerations
- N/A: a local checker; no input, secret, or trust boundary changes.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_docs_consistency_checks.py -q` (new tests pass).
- `uv run python tools/check_docs_consistency.py --domain <d>` for `agent`, `mcp`, `rag`, `deployment`, `overview`, `eventbus`, `shared`, and `db`: each exits 0.
- `uv run ruff format --check tools/check_docs_consistency.py tests/tools/test_check_docs_consistency_checks.py` and `uv run ruff check` on the same files.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `uv run python tools/run_validation_gates.py`.
- No `scripts/` change, so no diff-cover baseline applies; there is no deploy step.

## Completion criteria
- An empty or missing domain folder makes `main` exit 1 and print a message naming `docs/{subfolder}/` (`REQ-001`).
- All eight domains still exit 0 on the current tree and the missing-`--docs-dir` branch still exits 1 (`REQ-002`).
- The two new failure tests fail on the old behavior and all three new tests pass on the new (`REQ-003`).
- Ruff, mypy, and the validation gates report no new finding.

## Out of Scope
- `tools/check_contract_drift.py` behavior (not inspected).
- `docs/00_governance/governance_04_documentation-checks.md` wording (no overstated coverage claim was found).
- Which checks each domain runs, and the overview002 Plan's edit to `_PROTECTED_DOCS_LINES`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the empty-corpus branch of `main` to print an `ERROR:` line and return 1 | Completed | 20261222 | 20261222 | |
| 2 | Append the empty-folder, missing-folder, and populated-folder tests | Completed | 20261222 | 20261222 | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222 | 20261222 | 40 tests pass; 8 domains exit 0; ruff/mypy clean |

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
- **Requirement ID**: `REQ-001` (fail on an empty domain), `REQ-002` (keep populated results), `REQ-003` (regression tests)
- **Source issue**: issues/20261222-121817_docchk001_empty-domain-false-pass.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-141015_docchk001_empty-domain-false-pass.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-141459
- **Related target files**: `tools/check_docs_consistency.py`, `tests/tools/test_check_docs_consistency_checks.py`
