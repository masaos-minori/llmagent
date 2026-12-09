## Goal
Render the optional heading in the `governance_01` header-list mirror (`REQ-007`, `REQ-009`; `Plan`: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md)

## Scope
**Release unit**: adr-retention-cutover

## Assumptions
- Release unit adr-retention-cutover (Plan Phases 1 to 5): the Issue requires one commit, and Phase 1 alone fails `generate_adr_authority.py --check`. Run the static checks per row and the unit validation named in the last row of the unit (seq 12).
- Phase 3; after seq 1 (`_OPTIONAL_HEADINGS` exists, resolved from that sibling). The module is 14802 B; the change is about 0.3 KB. `main` (C, 16) and `render_intentional_cycles` (C, 13) are not touched.
- The generator writes `governance_01` only through its guard block; running it is part of row 7, not of this row.

## Design decisions
- The mirror shows the optional heading in its position: the required list numbers 1 to 7, then the optional line, then the required list continues from `Consequences`; the conditional line and the remaining numbers follow as today, so the numbering stays one continuous sequence of required headings (Plan D1).

## Alternatives considered
List the optional heading inside the numbered list with a suffix: rejected, a numbered item reads as required.

## Implementation
### Target file
`tools/generate_adr_authority.py`

### Procedure
1. Import `_OPTIONAL_HEADINGS` from `tools.check_adr_structure` beside `_CONDITIONAL_HEADINGS` and `_REQUIRED_HEADINGS`.
2. In `render_header_list`, compute `optional_at = _REQUIRED_HEADINGS.index("Consequences")` besides `split`; emit the numbered required headings before `optional_at` (new), then a blank line, the line ``Optional heading, allowed only between `Rationale` and `Consequences`:`` and the optional heading names joined by commas, a blank line, the numbered headings from `optional_at` (new) up to `split` (numbers continue), then the existing conditional lines, then the headings from `split` (numbers continue).
3. Update the docstring of `render_header_list` and the module docstring line that names `_REQUIRED_HEADINGS`/`_CONDITIONAL_HEADINGS` so they also name `_OPTIONAL_HEADINGS`.

### Method
- Keep the existing blank-line layout so the rest of the block (guards, the generated notice line) is unchanged; only the optional lines are new.

### Details
- `generate_adr_authority.py --check` fails after this row until row 7 regenerates the `governance_01` block: that is why the Plan declares the release unit.
- No change to `render_reference_graph`, `render_authority_graph`, `render_intentional_cycles`, or the guard registry.

### Companion test files
- `tests/tools/test_generate_adr_authority.py`
  - Procedure: Import `_OPTIONAL_HEADINGS` with the other constants. In `test_generated_header_list_mirrors_the_checker_constant` add a loop asserting each optional heading is in the block and an assertion that the optional line sits after the numbered `Rationale` line and before the numbered `Consequences` line. Leave the hand-edit drift test and the guard tests unchanged.
  - Validation: `uv run pytest tests/tools/test_generate_adr_authority.py tests/tools/test_adr_authority.py -v`

## Compatibility considerations
The generated block changes by the optional lines and the renumbering of the headings after `Rationale`; row 7 regenerates it in the same unit.

## Security considerations
N/A: the generator writes only guarded blocks of two documents.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_adr_authority.py tests/tools/test_adr_authority.py -v`
- `uv run ruff format --check tools/generate_adr_authority.py tests/tools/test_generate_adr_authority.py` and `uv run ruff check tools/generate_adr_authority.py tests/tools/test_generate_adr_authority.py`; `uv run mypy --no-namespace-packages tools/generate_adr_authority.py tests/tools/test_generate_adr_authority.py`; `uv run bandit tools/generate_adr_authority.py tests/tools/test_generate_adr_authority.py -c pyproject.toml`
- Unit validation after seq 12: `uv run python tools/generate_adr_authority.py --check` reports no diff.

## Completion criteria
- The rendered block shows the optional heading in its position and the headings from `Consequences` on are renumbered; the mirror test passes.

## Out of Scope
Regenerating `governance_01` (row 7); `adr_01_index.md` sections (unchanged output).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-174107 | 20261209-174139 | Step 2: stale check clean (_OPTIONAL_HEADINGS resolved from seq 01); freshness unchanged; baseline: seq 01 and 03 files modified ; Files: tools/generate_adr_authority.py, tests/tools/test_generate_adr_authority.py |
| 2 | Update the companion test file as described in Companion test files | Completed | 20261209-174139 | 20261209-174139 | mirror test extended (56 passed with test_adr_authority.py) |
| 3 | Run the static checks and the companion tests (`rules/toolchain.md`); the unit validation runs after seq 12 | Completed | 20261209-174139 | 20261209-175102 | release unit adr-retention-cutover static checks passed (ruff, mypy, bandit, radon unchanged main C(16)/render_intentional_cycles C(13), module size, gates); allowed red state: test_live_docs_and_model_have_no_drift until seq 07 regenerates the governance_01 mirror; Step 5: N/A no docs/00_index.md task-scope row ; end-of-unit run (release unit adr-retention-cutover): full suite 18672 passed, 1 unrelated pre-existing failure (tests/audit_store/test_maintenance_cli.py restore case; no audit_store file touched); five ADR checkers, generate_adr_authority.py --check, mypy (733 files), lint-imports, run_validation_gates.py pass; diff-cover N/A (changed Python files are under tools/ and tests/tools/, which --cov=scripts does not measure) |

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
- **Requirement ID**: `REQ-007`, `REQ-009`
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-172818
- **Related target files**: `tools/generate_adr_authority.py`, `tests/tools/test_generate_adr_authority.py`
