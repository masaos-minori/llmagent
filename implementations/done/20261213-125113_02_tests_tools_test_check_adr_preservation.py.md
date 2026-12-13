## Goal

- Extend `tests/tools/test_check_adr_preservation.py` with tests that pin the behavior of
  the expectation mode of `tools/check_adr_preservation.py`: matched item findings become
  `EXPECTED`, an unused expectation is an ERROR, a missing or mispaired reason exits 2, and
  every protected finding class keeps its severity, while the 31 existing tests pass
  unchanged (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan's `### Release units` is
`N/A: no release unit`)

## Assumptions

- The implementation is the one described in
  `implementations/20261213-125113_01_tools_check_adr_preservation.py.md`: keyword-only
  `compare(..., expectations=...)`, the `Expectation` dataclass, and the
  `parse_expectations` helper. Test names follow the Plan's row 2 AC references
  (AC-1, AC-2, AC-4, AC-5).
- The 20261213 verification pass confirmed the file holds exactly 31 `def test_` functions
  and imports only `compare` at line 5 plus `compare_generic` (180) and `tokens` (206) as
  function-local imports, and that scoped coverage is 78% with `main()` (412-460)
  uncovered. The new tests add the first coverage of the mode's parsing and eligibility
  logic.
- `main()` parses its arguments before touching Git, so an argument error raises
  `SystemExit(2)` without a Git repository; that is how AC-4 is testable here.
- Findings are asserted as `(severity, message)` tuples through the existing `_messages`
  helper style, keeping the tests readable.

## Design decisions

- Reuse the `_BASE` ADR fixture: new tests build their "new" text with the same
  `str.replace` idiom the existing tests use (`test_reworded_invariant_is_an_error` at
  lines 44-46 is the model), so each test changes exactly one item and nothing else.
- Add a small helper `_mode(new: str, *pairs: tuple[str, str]) -> list[tuple[str, str]]`
  (new) that builds `Expectation` objects from `(prefix, reason)` pairs and calls
  `compare`, keeping each new test one line of intent.
- Test the exit codes through `main()` with argv lists rather than shelling out:
  `pytest.raises(SystemExit)` on `main(["--expect-change", "ADR-001"])` pins AC-4's exit 2,
  and `main([...])` on a non-ADR path is avoided in favor of asserting the returned int
  only where no Git is needed (the unused-expectation ERROR is asserted on the finding
  list; its end-to-end exit 1 is covered by the AC-7 worktree smoke in document 01).
- Non-eligibility (AC-5) is asserted by naming an ineligible target with an expectation
  and confirming the original ERROR is still present, e.g. reworded `INV-02`, a `## Known
  Deviations` line, the `## Approval` section, a test citation, and a `## Decision`
  section.

## Alternatives considered

- (The Plan's Design Decision table leaves the Alternatives column empty for row 2: all
  three alternatives it considers are recorded on row 1, because they are tool-design
  choices rather than test-design choices.)
- Subprocess-based tests that run the tool against a temporary Git repository: rejected
  as slow and flaky-prone; the same guarantees come from the pure-helper tests plus the
  one live smoke run recorded in document 01 (AC-7).

## Implementation
### Target file
`tests/tools/test_check_adr_preservation.py`

### Procedure
1. Import `Expectation` and `parse_expectations` and add the `_mode` helper next to the
   existing `_messages` helper (REQ-001).
2. Add the AC-1 tests: a reworded `Related ADRs` item and a reworded `Implementation
   References` item each report `EXPECTED` under a matching expectation, while the same
   run keeps an unnamed second item change at ERROR and adds one ERROR per unmatched side
   (REQ-001, REQ-005).
3. Add the AC-2 test: an expectation whose prefix matches nothing contributes one ERROR
   naming the prefix on the `(expectations)` pseudo-file (REQ-003).
4. Add the AC-4 tests: `main(["--expect-change", "ADR-001"])` (no reason), unequal counts,
   and a blank prefix or blank reason each raise `SystemExit` with code 2
   (`parse_expectations` calls `parser.error`) (REQ-002).
5. Add the AC-5 tests: expectations naming `INV-02` text, a `## Known Deviations` line,
   the `## Approval` line, a test citation, and the `## Decision` section leave those
   findings at ERROR (REQ-004).

### Method
- Keep the existing 31 tests byte-identical: they are the REQ-005 characterization net,
  so any change to the default-mode findings or report shape fails them.
- Assert severity strings exactly (`"EXPECTED"`, `"ERROR"`, `"WARNING"`); never assert on
  the printed report layout beyond the ERROR/EXPECTED counts already pinned by document
  01's contract.

### Details
- `test_expectation_downgrades_named_implementation_reference_item` (new) and
  `test_expectation_downgrades_named_related_adr_item` (new) are the two AC-1 pairs; the
  mixed case is
  `test_unnamed_additional_item_change_still_errors_in_expectation_mode` (new).
- `test_expectation_prefix_that_matches_nothing_is_an_error` (new) pins AC-2.
- `test_missing_reason_exits_2` (new), `test_mismatched_option_counts_exit_2` (new), and
  `test_blank_reason_or_prefix_exits_2` (new) pin AC-4.
- `test_expectation_cannot_downgrade_invariant_text` (new),
  `test_expectation_cannot_downgrade_approval_or_known_deviation_text` (new),
  `test_expectation_cannot_downgrade_test_citation` (new), and
  `test_expectation_cannot_downgrade_decision_section` (new) pin AC-5.

## Compatibility considerations

- The tests import only the symbols document 01 adds; if the Plan's UNK-01/UNK-02 options
  are later widened, the new eligibility comes from the same whitelist helper, and only
  then do the AC-5 tests change.
- No test relies on `rules/tool-gates.md` or `tools/TOOL_DESCRIPTIONS.md` content; those
  rows are covered by `tests/tools/test_run_validation_gates.py` and
  `tests/tools/test_check_tool_descriptions_sync.py` (documents 03 and 04).

## Security considerations

- The tests are the safety net for the mode's security contract: they pin that a reason is
  mandatory, an unused expectation fails the run, and no protected class can be waived by
  a prefix (AC-2, AC-4, AC-5).

## Rollback considerations

- N/A: revert the commit — test-only additions, no stored data or configuration touched.

## Validation plan

- `uv run ruff format tests/tools/test_check_adr_preservation.py`; `uv run ruff check
  tests/tools/test_check_adr_preservation.py --fix` then a clean confirm; `uv run mypy
  tests/tools/test_check_adr_preservation.py` (the `routing.md` sequence).
- `uv run pytest tests/tools/test_check_adr_preservation.py -q -p no:randomly` — all
  existing 31 tests plus the new ones pass.
- `uv run pytest tests/tools/test_check_adr_preservation.py -q
  --cov=tools.check_adr_preservation --cov-report=term` — the new mode lines are covered;
  baseline measured 20261213 is 78% (235 statements, 51 missed).
- `uv run pytest tests/ -q -m "not integration and not slow and not gpu"` (expect the 4
  recorded failures in `tests/tools/test_legacy_memory_surface_inventory.py`) and
  `uv run python tools/known_test_failure_baseline.py check` exit 0.
- Mutation sample per the Plan's row 2 Test Design note: delete the eligibility guard in
  `_item_findings` or the unused-expectation ERROR and confirm the new tests fail, then
  restore.

## Completion criteria

- AC-1, AC-2, AC-4, AC-5 each have a named passing test in this file (Plan row 2
  Evidence).
- The 31 pre-existing tests are unmodified and pass (REQ-005).
- Coverage of the new `main()` and helper lines is non-zero, and ruff, mypy exit 0.

## Out of Scope

- No test for a Git-backed end-to-end run of `main()` beyond the argument-error cases;
  the live repository comparison is verified by the AC-7 worktree smoke in document 01.
- No changes to `tests/tools/test_run_validation_gates.py` or
  `tests/tools/test_check_tool_descriptions_sync.py`; both stay unchanged (Plan rows 3-4
  Test Design).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261213-161959 | 20261213-165240 | Files: tests/tools/test_check_adr_preservation.py. Red-first evidence: first run failed with ImportError: cannot import name Expectation (/tmp/opencode/p02_red.txt). 17 new tests plus the _mode helper; the git diff is additions only except the single import line, so the 31 pre-existing tests are byte-identical as the REQ-005 characterization net. Named tests: the two AC-1 downgrade tests, the mixed unnamed-item test, the AC-2 unmatched-prefix test, the three AC-4 argument tests, the four AC-5 protected-class tests, and test_broad_expectation_yields_to_the_unconsumed_narrow_one which pins the owner-approved unconsumed-preference rule. |
| 2 | Add or update tests per Validation plan | Completed | 20261213-165240 | 20261213-165300 | 48 tests pass (31 pre-existing plus 17 new) with -p no:randomly; the three argument-error tests assert SystemExit code 2 and the three main() tests assert exit codes 0/1/1 through the monkeypatched Git helpers without asserting report layout. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-165300 | 20261213-165616 | ruff format/check and mypy exit 0. Scoped coverage 92% (280 statements, 21 missed) against the recorded 78% baseline; diff-cover on the scoped run reports 100% of the 56 changed lines and exits 0 with --fail-under=90. Mutation checks all caught (/tmp/opencode/adrpres001_mutations.json, live file restored): M1 eligibility guard removed, M2 unused-expectation check removed, M3 item downgrade reverted, M4 unconsumed-expectation preference removed. Full suite once at batch end with the marker filter and repo_scan deselected: 4 failed 19576 passed 1 skipped; the four failures are the baseline-known tests/tools/test_legacy_memory_surface_inventory.py entries and tools/compare_test_baseline.py exits 0. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261213-165822 | 20261213-165822 | N/A: no documentation change in this procedure scope. |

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
- **Requirement ID**: REQ-001 (expected-item downgrade), REQ-002 (required paired reason), REQ-003 (unused expectation fails), REQ-004 (protected classes), REQ-005 (default unchanged)
- **Source issue**: `issues/20261211-104230_adrpres001_adr-preservation-mode.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-004519_adrpres001_adr-preservation-mode.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-125113
- **Related target files**: `tests/tools/test_check_adr_preservation.py`
