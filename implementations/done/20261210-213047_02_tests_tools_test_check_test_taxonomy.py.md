## Goal
- Add the pins that cover the new report-only unconditional-skip rule in `tools/check_test_taxonomy.py`
  (unconditional `skip`, unconditional `skipif(True)`, conditional `skipif` including the
  computed-constant form, and a module with no skip marker), assert the report is informational (the
  findings list stays empty and the exit code stays 0), and keep the existing 40 pins' asserted behavior.

## Scope
**Release unit**: checker-and-pins
- In scope: new test classes and pins in `tests/tools/test_check_test_taxonomy.py` on the existing
  fixture-root pattern.
- Out of scope: the checker implementation (procedure 01); edits to the existing 40 pins; other test
  modules.

## Assumptions
- The checker's report reaches the pins through stdout (`capsys`), not a return value, per procedure
  01's design (`RunResult.unconditional_skips` printed in `main`); pin text therefore asserts on
  captured stdout plus the exit code. If the implementation exposes a callable that returns the list
  directly, pins may additionally assert on it, but the stdout assertion is the contract.
- `_run()` (line 39-40) is the only existing invocation helper and stays the invocation path; pins do
  not import any fixture module (the checker stays AST-only).

## Design decisions
- One new test class `TestUnconditionalSkipRule` (new) holding the scenario pins, matching the file's
  existing class-per-theme layout (`TestUnclassifiedModule`, `TestReportMode`, ...).
- Pins assert both halves of the report-only contract: a report line naming the file and line, and
  the unchanged exit code with an empty findings section, so a future change that makes the rule
  blocking fails here first.
- Fixture modules are written with the existing `_write()`/`_fixture_root()`/`_baseline()` helpers;
  each pin gets its own temporary root to keep the pins order-independent.

## Alternatives considered
- Extending `TestReportMode` instead of a new class: rejected — the file groups by theme, and a new
  rule deserves its own named class for discoverability.
- Parameterizing the four scenarios into one `@pytest.mark.parametrize` pin: rejected — the four
  scenarios assert different report presence/absence shapes, and the file's existing style is one
  explicit pin per scenario.

## Implementation
### Target file
`tests/tools/test_check_test_taxonomy.py`

### Procedure
- Additive-only test extension: new class, new pins, no edit to existing pins (REQ-007). Each pin
  builds a temporary repository root via `_fixture_root()`, writes one fixture module with
  `_write()`, and invokes the checker through `_run()`.

### Method
1. Helper `def _skip_fixture(root: Path, name: str, source: str) -> Path`: writes
   `tests/agent/<name>.py` containing a taxonomy marker plus the skip-family code under test, and
   returns a baseline path with no entries for it (via `_baseline(root, [])`).
2. Pin `test_unconditional_skip_on_test_function_is_reported` (new): fixture module with
   `@pytest.mark.skip` on a test function. Asserts capsys output contains
   `tests/agent/<name>.py` and `Unconditional-skip`, and `_run(...) == 0`.
3. Pin `test_unconditional_skip_on_class_is_reported` (new): `@pytest.mark.skip` on a `class TestX:`.
   Same assertions.
4. Pin `test_unconditional_skipif_true_on_class_is_reported` (new): `@pytest.mark.skipif(True, reason=...)`
   on a class, and a second fixture with `@pytest.mark.skipif(1 == 1, ...)` on a function. Same
   assertions; the line number appears in the report.
5. Pin `test_unconditional_skip_in_module_pytestmark_is_reported` (new): fixture with
   `pytestmark = [pytest.mark.skip]` and a fixture with bare `pytestmark = pytest.mark.skip`.
   Same assertions.
6. Pin `test_conditional_skipif_is_not_reported` (new): fixtures using the models verified in the Plan —
   `pytestmark = pytest.mark.skipif(not Path("/absent/vec0.so").exists(), ...)` (comparison form) and
   a computed-constant form (`_FLAG = os.environ.get("X") is None` then
   `skipif(_FLAG)`). Asserts the report section is absent and the module is otherwise judged normally.
7. Pin `test_module_without_skip_marker_reports_nothing` (new): clean classified module; asserts neither
   `Unconditional-skip` nor findings appear and exit code 0.
8. Pins `test_unconditional_skip_never_enters_findings` (new) and
   `test_unconditional_skip_keeps_exit_code_zero` (new): fixture with several unconditional markers;
   assert the findings header/list ("Findings" block emitted by the checker's existing print path)
   stays empty and `_run(...) == 0`, including with `--junit-xml` absent and present.

### Details
- Fixture modules must carry a registered taxonomy marker (`@pytest.mark.contract` plus a citation
  comment, or `@pytest.mark.characterization`) so the only reported condition is the skip rule, not
  `unclassified-module`.
- Fixture module names must not collide with real repository paths in assertions; assert on the
  path as printed relative to the fixture root, as existing pins do.
- New pins must not add skip-family markers to the test file itself (a self-violation would be
  reported by the real-repository run in the full suite).

## Compatibility considerations
- Additive pins only; the existing 40 pins keep their asserted behavior (REQ-007), so no existing
  assertion text is edited.
- The file's own module docstring and header stay unchanged unless the repo docstring checker
  requires the new pins documented; `check_docstrings.py` applies to `tools/`, not `tests/`.
- After the pins land, `git add -N` them before `uv run python tools/run_validation_gates.py` so the
  gates see the new file state (AC-006).

## Security considerations
- Fixture roots are `tmp_path`-based; no writes outside the temporary directory, matching the
  existing pins.

## Rollback considerations
- Delete the new class and helper to revert; no existing pin depends on them.

## Validation plan
- `uv run pytest tests/tools/test_check_test_taxonomy.py -q` → all pins pass (40 existing + new).
- `uv run python tools/check_test_taxonomy.py; echo exit=$?` → exit 0, no `Unconditional-skip` line
  (this test module itself must stay free of unconditional markers).
- Mutation check: temporarily flip the checker's print guard to append to `findings` and confirm the
  exit-code pins fail, then revert (done in the implementing session, not committed).
- `uv run ruff check tests/tools/test_check_test_taxonomy.py`

## Completion criteria
- The six scenario groups each pass, each assertion naming the fixture file and its marker line.
- The two exit-code/finding-purity pins pass with unconditional markers planted in the fixture root.
- The existing 40 pins pass unchanged.

## Out of Scope
- The checker implementation (procedure 01) and any change to it driven by these pins.
- Pins for aliased marker spellings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-234218 | 20261210-234218 | Files: tests/tools/test_check_test_taxonomy.py. New class TestUnconditionalSkipRule (8 pins) plus the _skip_fixture helper; no existing pin edited. Correction: the Goal and Compatibility '40 pins' claim is a grep artifact (fixture sources contain def test_a() strings); the file has 22 pin methods in 7 classes, so 22 existing + 8 new = 30 pins. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-234218 | 20261210-234218 | Pins assert captured stdout plus the exit code. Deviation from Method step 5: a module whose pytestmark carries only a skip marker has no taxonomy marker, so the pins give each fixture a taxonomy marker (list form [contract, skip]; single-value form pytestmark = pytest.mark.skip plus a per-test contract marker), per Details. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-234218 | 20261210-234218 | End-of-batch full suite (-n logical, --cov=scripts): 4 failed / 19029 passed / 1 skipped; all 4 failures are the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py. diff-cover pass at 90%. Targeted run 30 passed; ruff clean; the test module itself carries no unconditional marker (checker reports nothing for it). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is procedures 04-06. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-007
- **Source issue**: issues/done/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-204922_test003_skip-marker-rule-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-213047
- **Related target files**: `tests/tools/test_check_test_taxonomy.py`
  - Plan target-table row 2; the row's `Related Tests` cell names this file, so
    `tools/check_plan_target_rows.py` does not classify it as a companion of another row and this
    document carries none. Reformatted at close: the parenthetical on the Traceability line made
    `tools/close_procedures_batch.py` read the path as part of the value, so plan step 2 had to be
    marked manually.
