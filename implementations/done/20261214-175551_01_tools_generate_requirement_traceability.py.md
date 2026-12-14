## Goal

- Make `tools/generate_requirement_traceability.py` (plan
  `20261214-003839_reqtrace001_traceability-verification-reqs` row 1) print the whole `### Requirement
  Traceability` table: read the Plan's `## Requirements` bullets as a second row source so a Requirement no target
  row cites still gets a row (`REQ-001`, whole-table output), give that row the verification-only shape with the
  derived step and acceptance cells (`REQ-002`, the verification-only row), resolve the literal `itself` in a
  `Related Tests` cell to the row's own test module (`REQ-003`, the `itself` cell), report what cannot be derived
  as `unmapped:` instead of guessing (`REQ-004`, the reports), and leave every existing contract byte-identical
  (`REQ-005`, unchanged contracts), including the module docstring (`REQ-006`, the records).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the target file immediately before editing. Measured 2026-12-14 at HEAD `17baa1e2d`: 279 lines,
  11,049 B, no row in `tools/check_module_size_tools_baseline.txt`; `Refusal` `:64`, `section_bounds` `:68`,
  `expand_ids` `:76`, `parse_target_rows` `:101`, `phase_citations` `:106-123`, `acceptance_for` `:126-132`,
  `build_rows` `:135-159`, `load_columns` `:162`, `apply_columns` `:186-203`, `insert_rows` `:206`,
  `_parse_args` `:240`, `main` `:256`; `_AUTHOR_CELLS` `:55`, `_TEST_RE` `:61`.
- The Plan pins evidence at `4602dab3e2d3458fbf724b62b466693d03e9c98e`, which `git cat-file` cannot resolve, so
  every figure here is a live measurement at the current HEAD (Plan, Step 3a finding).
- The probe artifact named in the Plan's Background no longer exists; the two gaps were reproduced from the
  recreated fixture in the batch scratch directory (the file `probe.md` there) with the same result, and T-005 runs
  against it, recording the missing original as a caveat in Notes (Plan, Step 3a finding).
- The Plan reports `companion test rows: 0` from `tools/check_plan_target_rows.py`, which contradicts
  `skills/plan-to-implementation-procedure/SKILL.md` companion condition (2); this cycle follows the rule, so
  row 2 is covered here as a companion and not as its own document.
- The Requirements bullet grammar accepts both the backticked and the plain form, matching the pattern at
  `tools/_workitem_markdown.py:309` (Plan Design decision D3, UNK-01).

## Design decisions
- Two row sources, one order: target-derived rows keep their current order and content, and the appended rows for
  uncited Requirements follow them in ascending Requirement order (Plan D1).
- Derivation reads the Plan only: the step cell from the phases citing the Requirement id in backticks, the
  acceptance cell from `acceptance_for` (Plan D2); no inference from Requirement prose.
- A `## Requirements` section that yields no id produces an `unmapped:` line and exit 0, not a refusal (Plan D3).
- The generated row's target cell carries the fixed text `N/A: verification only, no file row`, because a stable
  string is what a later check or an author record can match (Plan D4).
- `itself` resolves only to a row whose own path is a test module under `tests/`; otherwise it is reported while
  the cell keeps the other paths the cell names (Plan D5).
- The writing half does not change: `insert_rows`' placeholder test and refusals, `apply_columns`' fill-only-empty
  rule, `--dry-run`, and the `0`/`1`/`2` exit codes stay as measured (Plan D6).

## Alternatives considered
- Interleaving the appended rows by Requirement id — rejected: it reorders existing output and breaks the pinned
  fixture stdout (Plan D1).
- Reusing `phase_citations`' path map for Requirement ids — rejected: it couples two derivations in one dict and
  makes the existing path reports ambiguous (Plan D2).
- Raising `Refusal` and exit 1 for an unparseable Requirements section — rejected: it changes an exit-code contract
  the Issue fixes (Plan D3).
- Emitting a Plan-derived reason in the target cell, or leaving it empty — rejected: unstable string, and an empty
  cell could read as a placeholder row (Plan D4).
- Resolving `itself` to any row's path, or dropping it silently — rejected: it would put a docs or registry path in
  a test column and hide an author's cell (Plan D5).

## Implementation
### Target file
`tools/generate_requirement_traceability.py`

### Procedure
- Phases 1 to 3 of the Plan, in order: the Requirements reader and the appended row, the `itself` resolution, then
  the report additions, the unchanged contracts, and the docstring.

### Method
- Add `requirement_ids` (new), a reader of the `## Requirements` section bounds that accepts a bullet id plain or
  in backticks, and emit one appended row per Requirement no target row cites with the fixed target-cell text, the
  ascending citing-phase numbers, the acceptance ids, and an empty author cell for `--columns`.
- Resolve `itself` in a `Related Tests` cell to the row's own `File Path` when that path starts with `tests/` and
  ends with `.py`; keep the other named paths in cell order, keep `N/A` when nothing resolves, and report an
  unresolvable `itself` as an `unmapped:` line (`REQ-003`).
- Add the `unmapped:` line for a Requirement no phase cites, and keep every existing report, refusal, exit code,
  `--columns` fill rule, `--insert` placeholder rule, and `--dry-run` behavior unchanged (`REQ-004`, `REQ-005`).

### Details
- The appended row's `Test or validation item` cell stays empty on purpose: it is one of the three author cells
  `--columns` fills, and a verification-only Requirement's validation item is a Plan-specific record the tool cannot
  derive (Plan, Assumptions).
- For a Plan whose every Requirement is cited by a target row, stdout is byte-identical except where a `Related
  Tests` cell held `itself` (`REQ-005`, AC-5).

### Companion test files
- `tests/tools/test_generate_requirement_traceability.py`
  - Procedure: add the verification-only-row node (T-001), the three `itself` nodes over the three shapes (T-002),
    the three report nodes (T-003), and the unchanged-contract nodes (T-004); the existing 16 functions stay
    byte-identical, including the fixture `PLAN` and `test_rows_are_read_as_written`.
  - Validation: `uv run pytest tests/tools/test_generate_requirement_traceability.py -q -p no:randomly` exits 0.

## Compatibility considerations
- The only importer is the module's own test file, at line 13; no `scripts/` module, CI workflow, or hook imports or
  spawns the tool (Plan, consumer scan).
- `tools/fill_plan_traceability_columns.py` addresses a generated row by the `Target file` cell through `cell_path`,
  so the fixed `N/A:` text decides how an author record can target it; the limitation is recorded in Notes and left
  to that tool's own Issue (Plan, UNK-02).
- `templates/requirement-traceability.md` keeps the canonical seven-column format and the Notes rule the new row
  satisfies; it is read, not modified (Plan, Reference Files).
- The tool's two rows in `tools/TOOL_DESCRIPTIONS.md` and the skill sentence must state the new behavior —
  procedures `20261214-175551_03` and `20261214-175551_04`.

## Security considerations
- N/A: the tool reads Plan markdown and writes only through the existing `--insert` path; no network, database, or
  credential access, and `uv run bandit -q -c pyproject.toml` reports no issue (Plan, Validation quality baseline).

## Rollback considerations
- Revert the commit; the fixture Plan's stdout is byte-identical, so no downstream record changes (`REQ-005`).

## Validation plan
- Unit suite: `uv run pytest tests/tools/test_generate_requirement_traceability.py -q -p no:randomly` exits 0
  (T-001 to T-004).
- Comparison run: the changed tool over the recreated probe fixture, compared with the hand-written tables of the
  two archived precedent Plans, recorded in Notes (T-005).
- Manual run recorded in Notes: `--insert --columns <map.json>` on a scratch Plan with a verification-only
  Requirement, quoting the printed rows and the `unmapped:` lines.
- Contract checks: the fixture stdout byte for byte, the two `--insert` refusals with exit 1, `--columns` never
  overwriting a filled cell, `--dry-run` writing nothing (AC-5, T-004).
- Gates: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`,
  `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`,
  `uv run python tools/check_workitem_structure.py --file` on a Plan the tool wrote, and
  `uv run python tools/run_validation_gates.py` (T-006).

## Completion criteria
- Every Requirement in a Plan's `## Requirements` list has at least one row in the generated table, and the last row
  of a verification-only case is the appended one (AC-1, AC-2).
- Each `itself` shape behaves as specified, and each undecidable case produces exactly one `unmapped:` line with the
  Requirement id or row path named, exit 0, no invented row (AC-3, AC-4).
- The unchanged contracts hold and the fixture output is byte-identical (AC-5).
- The docstring states the whole-table behavior (AC-6).

## Out of Scope
- Generating the `Source Issue section or evidence` and `Status` columns, which stay author judgment (Plan
  `Out-of-Scope`).
- The canonical column format, `templates/requirement-traceability.md`, and the `itself` convention in
  `templates/plan.md` or `tools/check_plan_target_rows.py`, which the sibling Plan of this batch owns.
- The records in `tools/TOOL_DESCRIPTIONS.md` (`20261214-175551_03`) and `skills/issue-to-plan/workflow.md`
  (`20261214-175551_04`).
- `deploy/deploy.sh`: no change needed, it syncs `scripts/`, `registry/`, `tests/`, `docs/` only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: `requirement_ids` (new) and the appended verification-only row | Completed | 20261215-071840 | 20261215-071840 | REQ-001, REQ-002, REQ-004 requirement_ids added; appended verification-only row with the fixed cell text, ascending REQ order, phases and ACs derived, empty author cell for --columns |
| 2 | Phase 2: the `itself` resolution and its report | Completed | 20261215-071840 | 20261215-071840 | REQ-003, REQ-004 itself resolves to the row path when it is a tests/*.py module; other named paths keep cell order; unresolvable itself reported as unmapped |
| 3 | Phase 3: the new `unmapped:` line, unchanged contracts, docstring | Completed | 20261215-071840 | 20261215-071840 | REQ-004, REQ-005, REQ-006 new unmapped lines for no parseable section id, no phase citing a requirement, and itself on a non-test row; existing reports, refusals, exit codes, --columns and --dry-run rules unchanged; docstring states the whole-table behavior |
| 4 | Companion tests: T-001 to T-004, existing 16 functions unchanged | Completed | 20261215-071849 | 20261215-071849 | REQ-001 to REQ-005 T-001 to T-004 added as eight functions; the existing 16 functions and the PLAN fixture are unchanged; 27 nodes pass with -p no:randomly |
| 5 | Run the validation sequence (`rules/toolchain.md`), the comparison run, and the manual run | Completed | 20261215-071849 | 20261215-071849 | T-005, T-006 ruff format/check, mypy, module size OK (15,150 B, no baseline row needed), gates pass; comparison run over probe.md reproduces the hand-written rows of shellci002 and shellci001 in target and step cells; manual --insert --columns run fills the derived test cell; full suite 19701 passed 1 skipped; check_plan_target_rows.py takes a positional path and reports no empty-cell findings, so the plain-path rule was checked through tools/_workitem_citation_check.py and check_workitem_structure.py --file reports No findings on a Plan the tool wrote |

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
- **Requirement ID**: `REQ-001` (whole-table output from the Requirements list), `REQ-002` (the verification-only
  row), `REQ-003` (the `itself` test cell), `REQ-004` (the `unmapped:` reports), `REQ-005` (unchanged contracts),
  `REQ-006` (the records)
- **Source issue**: `issues/20261213-170617_reqtrace001_traceability-verification-reqs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-175551
- **Related target files**: `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`
