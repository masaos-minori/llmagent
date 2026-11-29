## Goal
- Make the tool accept backticked `File Path` cells, the Plan's `### Release units` phase rule, any backticked citation, and rows covered by an earlier document, and split `main` so no branch is added to it (`REQ-001` to `REQ-004`, `REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/append_plan_work_items.py` and its companion test file.

## Assumptions
- The tool imports only the standard library and has no importer; its command line stays `{pass timestamp} {plan.md} [--dry-run]`.
- Exit codes stay: 0 when coverage holds, 1 on a finding or an absent plan section.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 15 unchanged, 0 changed); the Plan's stale line citations of the tool were corrected in Step 3a (`DOC_RELEASE_UNIT_RE` at `:43-45`, `PATH_RE` at `:46`, uncovered-row handling at `:187-206`).
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap.

## Design decisions
- Normalize the parsed values instead of loosening a check: every coverage rule of the current tool stays.
- Phase rule follows Step 3c of `plan-to-implementation-procedure`: a document names a unit exactly when the step citing its row is listed in that unit's `Phases`.

## Alternatives considered
Strip backticks only in the comparison and keep the checks as they are, rejected: the unit rule and the `skills/` rows would still refuse every real pass.

## Implementation
### Target file
`tools/append_plan_work_items.py`

### Procedure
Edit `tools/append_plan_work_items.py` in the order of Details 1 to 7, then run the companion tests.

### Method
Use Edit on the named lines; keep the module docstring's Usage and Exit codes (update its coverage-rule list in step 3 of its numbered text only to match the new phase and earlier-pass rules).

### Details
1. `parse_target_rows` (`:57-71`): store `cols[0].strip("`")` as `path`.
2. Add `parse_release_units(plan_text) -> dict[str, list[int]]`: scan the lines under `### Release units` until the next heading and match `\*\*Unit\*\*: (?P<name>[^|]+?)\s*\|\s*\*\*Phases\*\*: (?P<phases>[\d,\s]+)`; the value is the list of ints of `phases`; `N/A: no release unit` gives `{}`.
3. `DOC_RELEASE_UNIT_RE` (`:43-45`) becomes `^\*\*Release unit\*\*: (?P<unit>.+)$`; `DocInfo.phase: int | None` becomes `unit: str | None`, `None` when the value starts with `N/A`.
4. `PATH_RE` (`:46`) becomes a pattern for a backticked token containing `/` (``r"`([^`\s]+/[^`\s]*)`"``); in `parse_phase_citations` use the captured group of each `findall` result.
5. Add `_phase_findings(doc, cited, units) -> list[str]`: if `doc["unit"]` is set and not in `units`, `"{name}: names unit {unit}, not declared in Release units"`; if set and `set(cited)` does not intersect `units[unit]`, `"{name}: names unit {unit} (Phases {phases}), the plan cites the row in {cited}"`; if `None` and some cited phase is in any unit's phases, `"{name}: Release unit is N/A but Phase {n} belongs to unit {unit}"`.
6. Add `covered_earlier(plan_path, row_path) -> bool`: for every `*.md` under `IMPL_DIR` and `IMPL_DIR / "done"` that is not a document of this pass, read `**Source plan**:` and treat it as the same Plan when `Path(value).name == plan_path.name`; return True when the document's `### Target file` path or one of its `### Companion test files` equals `row_path` (new).
7. Split `main` (`:162-`) into `collect_findings(rows, phases, units, docs, plan_path) -> tuple[list[str], dict[str, str]]` (the coverage loop; an uncovered row is skipped when `covered_earlier` (new) holds, else it stays a finding) and `render_rows(docs, phases) -> list[str]`; `main` only parses, calls them, prints, and writes. `Related Step` stays the sorted citing phases.

### Companion test files
- `tests/tools/test_append_plan_work_items.py`
  - Procedure: change `_target_row` to backticked paths, `_doc` to take a `unit` (default `N/A: not part of a release unit`) and an optional `Source plan`, and `PLAN_TEMPLATE` to hold a `### Release units` block; add tests for a backticked row, a declared unit, `N/A`, an undeclared unit (finding), `N/A` while the row's phase is in a unit (finding), a `skills/` row getting its phase, a row covered by an archived document of the same Plan (passes) and by none (finding).
  - Validation: `uv run pytest tests/tools/test_append_plan_work_items.py`.

## Compatibility considerations
N/A: command line, exit codes, and the written row format are unchanged; a pass the old tool accepted (unbackticked rows, `(Phase N)` lines) is not a supported format and is not kept.

## Security considerations
N/A: reads repository files and writes one Plan file; no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_append_plan_work_items.py`.
- `uv run ruff format tools/append_plan_work_items.py`, `uv run ruff check ...`, `uv run mypy tools/append_plan_work_items.py`, `uv run bandit tools/append_plan_work_items.py`.
- `uv run radon cc tools/append_plan_work_items.py -s`: `main` below D (26).
- Scratch run: a copy of the tool under a scratch `tools/`, the three archived documents `implementations/done/20261128-174125_0*.md` copied to a scratch `implementations/`, and `plans/done/20261128-172904_adrr003_adr013-invariant-coverage.md` copied to a scratch Plan path; `python tools/append_plan_work_items.py 20261128-174125 {scratch plan} --dry-run` exits 0 and prints three rows.

## Completion criteria
- The six checks above pass; the scratch run prints three rows; `main` complexity is below 26; the module stays below 24576 B.

## Out of Scope
- Changing the command line, the coverage rules' strictness, or `tools/TOOL_DESCRIPTIONS.md` (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the parsers, add `parse_release_units` (new), `_phase_findings` (new), `covered_earlier` (new), and split `main` | Completed | 20261129-095500 | 20261129-095500 | Changed tools/append_plan_work_items.py; stale check clean; main complexity D(26) -> B(7) |
| 2 | Update the fixtures and add the tests (companion) | Completed | 20261129-095500 | 20261129-095500 | Changed tests/tools/test_append_plan_work_items.py (companion); 13 tests pass |
| 3 | Run ruff, mypy, bandit, radon, and the scratch run | Completed | 20261129-095500 | 20261129-095500 | ruff, mypy, bandit pass; scratch run on the adrr003 copy exits 0 with 3 rows; full suite 3 baselined git MCP failures only (compare_test_baseline exit 0); diff-cover N/A: tools/ not measured |
| 4 | Update the two tool rows' wording if the Details changed it (`N/A` when row 4 owns it) | Completed | 20261129-095500 | 20261129-095500 | N/A: wording owned by row 4 (TOOL_DESCRIPTIONS.md) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` (parsers and coverage rule), `REQ-006` (split `main`)
- **Source issue**: issues/20261129-084626_flowopt014_append-work-items-current-formats.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092431_flowopt014_append-work-items-current-formats.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-092933
- **Related target files**: `tools/append_plan_work_items.py`, `tests/tools/test_append_plan_work_items.py`
