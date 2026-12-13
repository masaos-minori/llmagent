## Goal
- Add the fixture tests that are red before the source change: the nested-directory dangling-ID test asserted through
  the discovery functions, the empty-reference-scan guard test, and the `### Approval Record` exclusion test (REQ-004,
  REQ-005, REQ-009; AC-1, AC-3, AC-6).

## Scope
**Release unit**: red fixture and fix

- In scope: `tests/tools/test_check_known_deviation_sync.py` — the imports of the two discovery functions, and the new
  tests for the nested fixture, the empty-scan guard, and the excluded region.
- Out of scope: the 25 existing tests, the live `docs/` tree, and the tool implementation itself (row 2).

## Assumptions
- The file's pattern is a `tmp_path` fixture with direct function calls (the `_write()` helper at line 33 and
  `_discover()` at line 38); the new tests follow it and assert through the discovery functions, not a hand-built file
  list, which is why they are red before the change: the existing dangling-reference class `TestDanglingGeneralReferences` at lines 338-388 passes an
  explicit file list and never exercises discovery.
- Re-verified at HEAD `fab008110` (2026-12-13): the module collects 25 tests; it imports neither
  `discover_canonical_docs` nor `discover_reference_docs` today, so the added imports are red at collection
  time; the live tool runs with canonical 177 and reference 2 (only `docs/00_index.md` and
  `docs/test_audit_report.md` pass the unfiltered derivation).
- The tests must not depend on live `docs/` contents, so each builds its own fixture tree under `tmp_path` and passes it
  as the `docs_dir` parameter (row 2).
- The guard test asserts an ERROR finding whose message names the counts, and the exit code is asserted through the
  ERROR-derived rule rather than by calling the entry point, which reads the live corpus.
- Red-before results are recorded with the command and the exit code before row 2 lands.

## Design decisions
- Assert the canonical set equals the ledger in one test, so the narrowed inputs of the other parsers cannot silently
  drift (the Plan's regression assertion).

## Alternatives considered
- Monkeypatching the module-level `DOCS_DIR`: rejected, the Plan's contract is the parameter form, and a monkeypatch
  would make the test pass without the production signature. `TestMainEntryWiring` instead patches the discovery
  functions themselves to feed fixture data into `main()`, which tests the entry-point composition, not the discovery
  contract.

## Implementation
### Target file
`tests/tools/test_check_known_deviation_sync.py`

### Procedure
- Import `discover_canonical_docs` and `discover_reference_docs` from `tools.check_known_deviation_sync`, joining the
  existing import block.
- Add `test_nested_fixture_dangling_id_is_reported` (new) in the dangling-general-references class: write a canonical
  ledger file and a document with a dangling ID under a subdirectory of `tmp_path`, call the two discovery functions
  with `tmp_path` as `docs_dir`, and assert the finding is reported and that the canonical set is the ledger alone.
- Add `test_empty_reference_scan_reports_error` (new): an empty reference scan yields one ERROR finding that names both
  counts; a non-empty scan keeps the existing exit behavior.
- Add `test_approval_record_region_is_skipped` (new): a fixture with a dangling ID inside `### Approval Record` is
  reported before the exclusion lands and is not reported after it, while a dangling ID outside that region is still
  reported.
- Add `TestMainEntryWiring` (new): a text-mode test and a JSON-mode test that patch the module's discovery functions
  and `collect_issues()` with fixture values and assert `main()` prints the counts line in text mode only, applies the
  guard ERROR, and keeps the exit codes. Added after the first diff-cover run (77%, the new `main()` lines uncovered)
  to satisfy the `--fail-under=90` gate.
- Keep every existing test unchanged.

### Method
- One fixture tree per test, following the file's existing helper style, so no test reads the live corpus.

### Details
- The new tests are placed in the existing `TestDanglingGeneralReferences` class for the fixture and exclusion cases,
  and the guard test is placed with the exit-code assertions; the recorded red run is
  `uv run pytest tests/tools/test_check_known_deviation_sync.py -q` before row 2 lands.

## Compatibility considerations
- `tests/tools/test_run_validation_gates.py` is unaffected: it asserts the gate mapping, not this tool's output.
- The tests import only names that row 2 provides, so the file is red at collection time before row 2 lands; the red
  result is recorded rather than worked around.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- Revert the commit; the tests return to the red state, which is the state the release unit exists to leave.

## Validation plan
- `uv run pytest tests/tools/test_check_known_deviation_sync.py` — red before row 2, green after it
- Mutation check: revert the `_CANONICAL_SUFFIX` filter, then the nested fixture test fails; revert the guard, then the
  guard test fails
- `uv run ruff check tests/tools/test_check_known_deviation_sync.py`, `uv run mypy tests/tools/test_check_known_deviation_sync.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The five new tests exist, are asserted through the discovery functions, are red before the source change and green
  after it, and the 25 existing tests still pass.

## Out of Scope
- The tool implementation and the live-corpus measurement (row 2 and the Plan's Phase 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three tests and record the red results against the unfixed tool | Completed | 2026-12-13 | 2026-12-13 | Red recorded 2026-12-13: `uv run pytest tests/tools/test_check_known_deviation_sync.py -q` exit 2, ImportError on `empty_scan_guard_issues` (collection) |
| 2 | Re-run the module after row 2 lands and run the mutation check | Completed | 2026-12-13 | 2026-12-13 | Green: 30 passed. Mutations: filter revert -> nested test fails; guard revert -> guard test fails. diff-cover 100% (wiring tests added after a first run at 77%) |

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
- **Requirement ID**: `REQ-004` (docs root parameter exercised by the fixture), `REQ-005` (red-before fixture test), `REQ-009` (`### Approval Record` exclusion test)
- **Source issue**: issues/20261211-104221_kdsync001_known-deviation-sync-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-190041_kdsync001_known-deviation-sync-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-015324
- **Related target files**: `tests/tools/test_check_known_deviation_sync.py`
