## Goal
- `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005` (release unit from the Plan): make the spec generator write the `**Release unit**` line from the Plan's `### Release units` and refuse a block that contradicts the Plan, so the final acceptance step no longer fails for a field the Plan determines.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the resolution helpers, their call in `_generate`, the optional parameter of `render_document`, the two imports, and the module docstring. The companion test file is covered below.
- Not in scope: `tools/append_plan_work_items.py`, the templates, the Step 3c text of the skill workflow, the spec grammar, and any new mapping tool.

## Assumptions
- The generator must agree with the acceptance rule `_phase_findings` of `tools/append_plan_work_items.py` by construction, so it reuses `parse_phase_citations` and `parse_release_units` from there. The allowed units of a block are those whose phases intersect the phases that cite the block's target path.
- `finalize_plan.py` has validated the Plan's `### Release units` grammar before procedures are generated.
- Compatible with the sibling Plans of wfimp002 and wfimp003 (other rows of `tools/TOOL_DESCRIPTIONS.md`); the Issue wfimp008 (shared spec defaults) also touches this module and is not a prerequisite. This Plan edits the module by adding helpers and one call.

## Design decisions
- `_release_context` (new) reads the units first and the phase citations only when at least one unit exists: a Plan without units never reaches `parse_phase_citations`, whose `SystemExit` on a Plan without an `## Implementation steps` section would bypass `main`'s error handling. A `SystemExit` with units present becomes `GenerationError`.
- `_block_release_unit` (new) returns the name to write, or `None` when the line stays as it is. `_generate` is already at complexity B (9), so it only gains the call and the pass-through to `render_document`.
- Resolution runs before the timestamp marker is recorded and before any write, so a refusal leaves nothing behind (exit 2, like every validation error).

## Alternatives considered
- A new phase-citation parser in the generator can drift from the acceptance rule. Filling nothing and only failing on a conflict does not meet the Issue's criterion that no hand edit is needed. Picking the lowest phase for an ambiguous row could differ from the author's intent, so it is refused with the candidates listed.

## Implementation
### Target file
`tools/generate_procedures_from_spec.py`

### Procedure
1. Import `parse_phase_citations` and `parse_release_units` from `tools.append_plan_work_items` and `release_unit` from `tools._workitem_fields`.
2. Add `_release_context(plan_text)` and `_block_release_unit(block, units, cited)`.
3. In `_generate`, after `validate_blocks`, build the context once and compute one value per block; pass it to `render_document` through a new optional parameter `release` (default `None`).
4. In `render_document`, when `release` is not `None`, replace the single `**Release unit**:` line of the body with `**Release unit**: {release}`; a body without exactly one such line is a `GenerationError`. With `None` the body is untouched, so output without units is byte-identical.
5. Extend the module docstring: the `Release unit` line is set from the Plan, a conflicting name is refused before any write.

### Method
- `_release_context` (new): `units = parse_release_units(plan_text)`; if empty return `({}, {})`; else `cited = parse_phase_citations(plan_text)` with `except SystemExit as exc` raising `gw.GenerationError(str(exc))`.
- `_block_release_unit` (new): `cited_phases = set(cited.get(block.path, []))`; `allowed = [name for name, phases in units.items() if cited_phases & set(phases)]`; `named = release_unit(block.body)`.
  - no units: return `None`.
  - `named` is not `None`: raise `GenerationError` naming the block (`seq` and path) and the unit when the unit is not in `units` (undeclared) or not in `allowed` (give its phases and the phases that cite the row, or say that no unit phase cites the row); otherwise return `None`.
  - `named` is `None` (`N/A` in any wording, or an absent line): exactly one allowed unit returns its name; several raise `GenerationError` listing the candidates; none returns `None`.

### Details
- The `**Release unit**` line of the template is not a bullet (`**Release unit**: ...` under `## Scope`); the replacement matches `^\*\*Release unit\*\*:.*$` with `re.MULTILINE`.
- An absent line is an error only when a name must be written.
- Consumers: only the test helper `_render` calls `render_document` outside the module; the new parameter is optional.
- Keep `_generate` at B (9) or lower and the module far under the 32768 B gate (8471 B now).

### Companion test files
- `tests/tools/test_generate_procedures_from_spec.py`
  - Procedure: add a Plan text with `## Implementation steps` (phases that cite the two paths) and `### Release units`, and a body with `**Release unit**: N/A: not part of a release unit`. Tests, failing first against the current generator: the unit name is filled for a row cited in the phases of one unit; a matching name is kept; an undeclared name, a unit whose phases do not cite the row, and any unit for a row outside every unit are refused with exit 2, naming the block and the unit, and nothing is written; an ambiguous row with `N/A` is refused listing the candidates and accepted when the block names one; a row outside every unit with `N/A` and a Plan without units give the same bytes as before (the existing tests pass without edits); a Plan with units but no `## Implementation steps` gives exit 2, not a traceback; every generated document of the unit fixtures yields no finding from `collect_findings` of `tools/append_plan_work_items.py` for the release unit rule (use its `_phase_findings` through the public function if one exists, otherwise through a dry run of its CLI over the temporary root).
  - Validation: `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v`; the new fill and conflict tests fail when the resolution call is removed.

## Compatibility considerations
- CLI arguments and exit codes are unchanged; a spec that contradicts the Plan now fails earlier with exit 2. For a Plan without units, and a row outside every unit, the output is byte-identical.

## Security considerations
- N/A: reads the Plan and the spec already read by the tool.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- The pytest command above; `uv run ruff format` and `uv run ruff check` on both files; `uv run mypy tools/generate_procedures_from_spec.py`; `uv run bandit tools/generate_procedures_from_spec.py`; `uv run radon cc tools/generate_procedures_from_spec.py -s`.
- Smoke on live data: with a scratch copy of `plans/done/20261215-193200_sessrev007_reset-all-session-counters.md` (three units), run the generator with `--dry-run` over a spec whose blocks hold `N/A` and compare the filled names with those of the archived procedures under `implementations/done/` for that Plan.

## Completion criteria
- `AC-1`, `AC-2`, `AC-3`, `AC-6` of the Plan (and `AC-4`, `AC-5` through the companion); the smoke comparison agrees with the archived documents.

## Out of Scope
- The appender, the templates, the workflow text, the spec shared defaults, and a new mapping tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the tests and confirm that the fill and conflict tests fail | Completed | 20261218-110633 | 20261218-110633 | Files: tools/generate_procedures_from_spec.py, tests/tools/test_generate_procedures_from_spec.py; _generate stays B (9) via _release_values |
| 2 | Add the imports, helpers, call, and docstring text | Completed | 20261218-110526 | 20261218-110633 | 10 new tests; 7 failed before the change; 23 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the smoke comparison | Completed | 20261218-110633 | 20261218-113720 | ruff, mypy, bandit clean; smoke over the archived sessrev007 procedures: 9 of 9 units equal (the 2 ambiguous test rows keep their named unit); full suite pending (plan batch end) gates pass; full suite shared (see finalize_procedures procedure) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261217-195115_wfimp004_release-unit-autofill.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101647_wfimp004_release-unit-autofill.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-103008
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`
