## Goal
- Add a separate, report-only unconditional-skip rule to `tools/check_test_taxonomy.py`: an AST path
  that reports `pytest.mark.skip` and `pytest.mark.skipif(<literal true>)` anywhere under `tests/` at
  class, function, and module-level `pytestmark` positions, printed as its own stdout section that
  never enters the blocking findings list and never changes the exit code, and record that contract in
  the module docstring.

## Scope
**Release unit**: checker-and-pins
- In scope: the detection function and data flow in `tools/check_test_taxonomy.py` (docstring rule
  text, `ModuleScan` field, `scan_module` extension, `find_unconditional_skips` (new), `RunResult` field,
  `main` print block).
- Out of scope: the six existing findings and the exit-code logic; `--junit-xml` suite reporting; the
  baseline file format; `tests/` content (procedure 03); governance and tool-description documents
  (procedures 04-06).

## Assumptions
- The rule is report-only: exit-code behavior is unchanged, per the Plan's `Decision record`
  (`Unknowns Resolution Q1`) and `Open Questions OQ-1` — the deployed CI environment's config state
  cannot be verified from this repository, and a blocking rule could turn CI green runs red.
- The checked-in tree currently has no unconditional skip marker under `tests/` (fresh run of
  `tools/check_test_taxonomy.py` exits 0; the Plan's full-suite run reported the known pass/fail set
  with this finding type absent), so a new finding here always means a genuine new violation.
- Marker syntax is limited to `pytest.mark.skip`, `pytest.mark.skipif`, and `pytest.mark.skip_if`;
  aliases assigned elsewhere are out of the AST's reach and stay undetected (stated in the docstring).

## Design decisions
- Detection reuses the single `ast.walk` traversal `scan_module` already performs; no second parse,
  no new CLI flag (the Plan rejects a flag or config knob as scope creep).
- The report travels as data, not as prints inside scanning: `ModuleScan.unconditional_skips` ->
  `find_unconditional_skips` (new) -> `RunResult.unconditional_skips` -> `main` print block. Scanning stays
  side-effect-free and the report is composable in tests.
- Truthiness is literal-only: `ast.Constant` that is `True` or a nonzero int, and
  `ast.Compare(left=True, ops=[Eq], comparators=[True])`. Any other condition is a genuine
  environment gate and is not reported, so no condition is silently treated as false.
- Extension, not restructure: the existing findings pipeline (`find_findings`, `blocking_failure`)
  is never touched by the new path, which keeps the "never blocking" contract structural rather than
  a comment.

## Alternatives considered
- A seventh blocking finding category: rejected — would immediately break CI lint if the deployed CI
  environment lacks the config/extension gates the Plan could not verify (`Open Questions OQ-1`).
- A dedicated AST-scanning pass over all of `tests/` separate from `scan_module`: rejected — a second
  parse of every module for one rule doubles the tool's runtime and duplicates the position-parsing
  code.
- A `--report-skips` flag: rejected — the rule is meant to always be visible; a flag hides the
  finding behind an opt-in and adds parser surface.

## Implementation
### Target file
`tools/check_test_taxonomy.py`

### Procedure
- Extension pattern per `python-design` Step 3/4: add one frozen-dataclass field with a default,
  extend the existing walk in `scan_module`, add one pure detection function, extend `RunResult`,
  add one print block guarded by emptiness in `main`. No existing signature changes.

### Method
1. Docstring (lines 17-25 block): add a `Report-only output` paragraph after the six findings:
   `unconditional-skip: a pytest.mark.skip or pytest.mark.skipif(<literal true>) marker at module,
   class, or function level; reported as a separate printed list, never a blocking finding, never an
   exit-code change; only pytest.mark.* spellings are detected.`
2. `ModuleScan` (line 90-97): add the field `unconditional_skips: frozenset[str] = frozenset()`.
   The default keeps every existing construction site valid, including the fake scans built in
   `tests/tools/test_check_test_taxonomy.py`.
3. `scan_module` (function at line 176): inside the walk loop that already collects markers, call a
   new helper `_skip_candidate(node: ast.AST) -> str | None` and collect the non-`None` results into
   `unconditional_skips: list[str]`. The helper reports one violation string or `None`:
   - `ast.ClassDef`/`ast.FunctionDef`/`ast.AsyncFunctionDef` decorators: for each decorator that is
     an `ast.Call` whose `func` is `ast.Attribute(attr in {"skip", "skip_if"})` with an empty base
     chain ending in `Name(id="pytest")`, the violation is `mark.skip at line <n>`; for
     `attr == "skipif"`, evaluate `node.args[0]` (or the `condition` keyword) with
     `_is_literal_true(expr) -> bool` and report `mark.skipif(True) at line <decorator lineno>`.
   - `ast.Assign` whose targets include `Name(id="pytestmark")` at module level (parent tracking by
     scanning only module-body statements, not inside function bodies): evaluate each element of an
     `ast.List`/`ast.Tuple` value, or a single `ast.Call` value, with the same two checks.
   - `ast.AnnAssign`/`ast.AugAssign` on `pytestmark` with a list/tuple/Call value: same handling.
   - `ast.UnaryOp(USub)`-style negations, names, and calls used as conditions are not evaluated:
     they are gates, not literals.
4. `find_unconditional_skips(modules: list[ModuleScan]) -> list[dict[str, str]]` placed next to
   `find_findings` (line 231): one entry per violation via the existing `make_finding`, category
   `unconditional-skip`, file the module path, detail
   `reports an unconditional skip marker (<violation>); report-only`.
5. `RunResult` (line 110): add `unconditional_skips: list[dict[str, str]] = field(default_factory=list)`
   (import `field` from `dataclasses` — already imported for `dataclass`; verify and add if absent).
   Populate it in `main` from `find_unconditional_skips(scans)` at the point `RunResult` is built for
   the no-`--junit-xml` path, and in the `--junit-xml` path on the `RunResult` instance already in
   use; if the junit path does not build a `RunResult` there, print from `find_unconditional_skips` (new)
   directly (re-derive the exact construction site before editing).
6. `main` (line 425): after the findings block and before the `exit_code` computation (line ~434),
   insert:
   ```python
   skips = find_unconditional_skips(scans)
   if skips:
       print("Unconditional-skip markers (report-only, never blocking):")
       for entry in skips:
           print(f"  {entry['file']}: {entry['detail']}")
   ```
   `exit_code = 1 if findings else 0` and every `exit_code = 1` site stay untouched; the only guard
   that may reference skips is none.

### Details
- Violation strings must contain the line number so one module with several markers yields distinct
  entries.
- Order: modules sorted by path (as `scan_modules` already returns), violations ascending by line.
- `--junit-xml` mode prints the same section; the two modes must produce identical skip-report text.
- `blocking_failure` (line 398) and `find_findings` (line 231) are not modified; do not import the
  new list into either.

## Compatibility considerations
- Output is purely additive: existing finding lines, the two suite sections, and exit codes (0/1/2)
  are unchanged; consumers that parse stdout line-by-line see only appended lines.
- The `ModuleScan` field default preserves all construction sites (checker line 207 and the fake
  scans in `tests/tools/test_check_test_taxonomy.py`); no caller needs an edit.
- `tools/check_adr_invariant_matrix.py` cites this tool's docstring finding list: it cites the
  citation mechanism, not the finding enumeration (Plan Out-of-Scope), so it needs no edit. Re-run
  `uv run python tools/check_adr_invariant_matrix.py` after the docstring edit and confirm exit 0; if
  it fails, stop and report before any edit to that checker.
- `tests/agent/test_context.py` stays in `tools/test_taxonomy_baseline.txt` (replaced by procedure
  03) and the baseline semantics are unchanged.

## Security considerations
- No new I/O, subprocess, or environment reads; the checker stays read-only over the repository.

## Rollback considerations
- Revert the commit: the rule has no persisted state, no baseline or registry change, and no config
  key. The companion tests are additive and revert with it.

## Validation plan
- Companion tests (procedure 02): `tests/tools/test_check_test_taxonomy.py` — six new pins covering
  the three declaration positions, the `pytestmark` forms, conditional non-reporting, findings-list
  purity, and exit-code invariance.
- Commands:
  - `uv run pytest tests/tools/test_check_test_taxonomy.py -q`
  - `uv run python tools/check_test_taxonomy.py; echo exit=$?` → must stay 0 on the current tree
  - `uv run python tools/check_test_taxonomy.py --junit-xml <run>` prints the same report section
  - `uv run python tools/check_adr_invariant_matrix.py` → exit 0
  - `uv run mypy tools/check_test_taxonomy.py` and `uv run ruff check tools/check_test_taxonomy.py`

## Completion criteria
- A planted `skip` in a class decorator, a planted `skipif(1 == 1)` in a function decorator, and a
  planted module-level `pytestmark = [pytest.mark.skip]` each produce exactly one
  `Unconditional-skip` report line naming the file and line, with exit code 0 and an empty findings
  list.
- A planted `skipif(not Path(_VEC_SO).exists())` produces no report line.
- `tools/check_test_taxonomy.py` exits 0 on the checked-in tree, and the full `rules/toolchain.md`
  sequence is green.

## Out of Scope
- Governance and tool-description documentation (procedures 04-06) and the `tests/agent/test_context.py`
  gate (procedure 03).
- Detection of aliased or dynamically constructed skip markers.
- Any exit-code or findings-list change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-234218 | 20261210-234218 | Files: tools/check_test_taxonomy.py. Deviation from Method step 5: RunResult is built only by read_junit(), so no RunResult field was added; the Step 5 alternative named by the procedure (print from find_unconditional_skips directly) is used. Docstring Report-only paragraph, SKIP_MARKERS constant, ModuleScan field, _is_literal_true/_mark_attr/_skip_candidate/_pytestmark_values/_is_pytestmark helpers, find_unconditional_skips, main print block. radon: scan_module C(13) -> C(16), no new grade. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-234218 | 20261210-234218 | N/A: no test change needed here; pins are procedure 02. Mutation check on the print guard (flip to findings.append) made 6 pins fail, then reverted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-234218 | 20261210-234218 | End-of-batch full suite (-n logical, --cov=scripts): 4 failed / 19029 passed / 1 skipped; all 4 failures are the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py. diff-cover pass at 90%. Gates: ruff, mypy, lint-imports, bandit, check_test_taxonomy, module-size-tools pass. Both modes print identical skip-report text (verified). |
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
- **Requirement ID**: REQ-003
- **Source issue**: issues/done/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-204922_test003_skip-marker-rule-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-213047
- **Related target files**: `tools/check_test_taxonomy.py`
  - Companion test row: `tests/tools/test_check_test_taxonomy.py` (row 2). `tools/check_plan_target_rows.py`
    does not classify it as a companion because its `Related Tests` cell names itself, so the Plan's row table
    yields six documents and this document carries no companion; the pins themselves are specified in
    procedure 02.
