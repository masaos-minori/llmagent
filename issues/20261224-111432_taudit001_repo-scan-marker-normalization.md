# Whole-repository test scans run locally without the marker the filter documents

## Priority
Medium

## Summary
Make the `repo_scan` marker cover every test def that reads the whole repository, or narrow the
documented rule so the current set is correct. Either way, one def's marker status must follow one
written boundary.

## Background
`rules/toolchain.md` section 6 states the rule: "The `repo_scan` marker labels tests that scan the
whole repository with a checker", deselects them in local full-suite runs, and names six checkers
whose changes require running `-m repo_scan`. `pyproject.toml:150` declares the marker. Counts at
HEAD `1ccb5881b`:
`rg -c "^\s*@pytest\.mark\.repo_scan" tests/` → 29 decorator lines across 19 files
(`rg -l "^\s*@pytest\.mark\.repo_scan" tests/ | wc -l` → 19); one additional `pytestmark` list at
`tests/mcp_servers/mdq/test_mdq_rag_boundary.py:34`. `uv run pytest tests/ -m repo_scan
--collect-only -q` → `42/20718 tests collected (20676 deselected)`. All 17 defs named below were
re-checked at this HEAD: each still carries no `repo_scan` decorator.

## Problem
17 defs read repository-wide state and carry no marker, so they run in every local full run and are
invisible to the "run `-m repo_scan` when a checker changes" rule. Each enclosing def was read at
HEAD and holds no decorator (`rg -n -B 2 "def <name>" <file>`).
- 10 defs enumerate repository files directly: `tests/mcp_servers/test_mcp_server_base.py::test_all_server_app_modules_are_importable`,
  `tests/rag/test_fts_sync.py::test_no_unsanctioned_direct_chunks_fts_write`,
  `tests/rag/test_removed_rag_config_fields.py::test_no_packaged_sqlite_vec_path_in_scripts_or_tools`,
  `tests/shared/test_mcp_dedup_identity.py::test_resolve_lost_store_and_touch_are_removed`,
  `tests/shared/test_runtime_tool.py::test_scripts_do_not_import_the_fixture_builder`,
  `tests/tools/test_check_adr_structure.py::test_every_real_adr_file_matches`,
  `tests/tools/test_check_docs_structure.py::test_real_adr_files_give_unique_ids`,
  `tests/tools/test_check_needs_confirmation_inventory.py::test_current_governance_filenames_are_covered`,
  `tests/tools/test_inprocess_checks.py::test_a_passing_document_and_a_missing_procedure_exit_like_the_subprocess`,
  `tests/tools/test_no_compatibility_policy_gate.py::test_no_legacy_auth_state_in_eventbus`.
- 7 defs call a `tools.*` entry point with no path argument, so the tool walks the whole tree:
  `tests/tools/test_audit_plan_target_paths.py::test_main_returns_1_with_findings_and_prints_summary`,
  `::test_main_returns_0_without_findings`, `::test_main_without_arguments_reads_plans_directory_in_sorted_order`,
  and in `tests/tools/test_check_compat_shims.py`: `::test_directory_with_violation_is_expanded_and_flagged`,
  `::test_directory_with_no_violations_returns_clean_without_crashing`,
  `::test_relative_directory_argument_does_not_crash`,
  `::test_worker_failure_exits_one_and_prints_the_failure_in_process`.
The marker is applied per def, and `tests/tools/test_check_compat_shims.py` already marks two defs
(`test_jobs_one_and_two_agree_on_live_corpus`, `test_real_repo_manifest_passes`) while leaving the
four above unmarked, so the inconsistency is inside one file.

## Reason for Change
The local full filtered run measures 414.55 s at this HEAD (`uv run pytest tests/ -n logical -m "not
integration and not production_paths_allowed and not repo_scan" --durations=40`; a repeat of the same
command finished in 336.27 s, so the figure is a load-dependent measurement, not a constant), and the
marker is the only signal the documented rules give an agent for deciding when repository-scanning
tests must run. A scan the marker does not cover is a scan the rule cannot gate: a change to a checker
can pass every local run while its whole-tree pin runs only in CI, and an unmarked scan adds cost to
every local iteration for a def its author believed was deselected.

## Implementation Intent
The owner fixes the boundary in one sentence, then the markers follow it:
- Option A: the marker means "runs a `tools/check_*.py` (or `tools/*.py` checker) entry point over
  the repository". The 7 entry-point defs gain the marker; the 10 enumerating defs stay unmarked and
  the rule text names that distinction.
- Option B: the marker means "reads repository-wide state". All 17 gain the marker.
Keep marking at def level (the existing precedent), keep `pytestmark` usage for a whole module, and
record the chosen boundary in `rules/toolchain.md` so the six-checker sentence and the marker
description agree.

## Target Files or Areas
- `rules/toolchain.md` (section 6 `repo_scan` note)
- `pyproject.toml` (marker declaration, line 150)
- `tests/tools/test_audit_plan_target_paths.py`, `tests/tools/test_check_compat_shims.py`,
  `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`,
  `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/tools/test_inprocess_checks.py`,
  `tests/tools/test_no_compatibility_policy_gate.py`,
  `tests/mcp_servers/test_mcp_server_base.py`, `tests/rag/test_fts_sync.py`,
  `tests/rag/test_removed_rag_config_fields.py`, `tests/shared/test_mcp_dedup_identity.py`,
  `tests/shared/test_runtime_tool.py`

## Required Changes
- Record the owner's boundary decision for the marker.
- Apply `@pytest.mark.repo_scan` to the defs the decision covers, per def.
- State the boundary in `rules/toolchain.md` section 6 so the rule and the marker set agree.
- Keep the six-checker list in the same sentence accurate to the checkers whose tests are marked.

## Constraints
- Marking a def removes it from every documented local run and from the `run_validation_gates.py`
  full-suite selection; a def that is the only pin of a production boundary must not lose local
  coverage without the rule saying where it runs instead.
- CI runs every test, so CI coverage does not change in either option.
- `tools/check_test_taxonomy.py` governs only the `characterization` and `contract` markers
  (`TAXONOMY_MARKERS` at `tools/check_test_taxonomy.py:76`), so no gate enforces this marker today;
  adding one is out of scope here.
- Do not change what any checker checks, and do not change the filter strings (that is
  issues/20261224-111434_taudit003_benchmark-group-filter.md's territory).

## Acceptance Criteria
- The written boundary in `rules/toolchain.md` classifies each of the 17 named defs one way, and the
  markers match it.
- `uv run pytest tests/ -m repo_scan --collect-only -q` reports the new selected count, and the
  count is recorded in the change summary.
- The full filtered run and `-m repo_scan` run both pass.
- `uv run python tools/check_test_taxonomy.py` reports no findings.

## Testing Expectations
- Regression: `uv run pytest tests/tools/test_no_compatibility_policy_gate.py tests/rag/test_fts_sync.py
  tests/mcp_servers/test_mcp_server_base.py -q` (the added-marker cases) run once.
- Selection check: `uv run pytest tests/ -m repo_scan --collect-only -q` before and after.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"` plus `-m repo_scan`, per `rules/toolchain.md` section 6.
- No production code changes, so no new unit tests are required; marker changes are covered by the
  existing pins running.

## Documentation Impact
`rules/toolchain.md` section 6 gains the marker boundary sentence and, if the marked set changes,
an updated selected-test count. `pyproject.toml`'s marker description text is updated only if the
boundary wording changes. No `docs/*.md` change is implied: `docs/00_index.md` has no task-scope row
for `rules/` edits.

## Out of Scope
- Changing checker behavior or checker tests' assertions.
- Adding a taxonomy rule that enforces the marker.
- Editing `-m` filter strings in `rules/toolchain.md`, `tox.ini`, the `tools/` marker constants, or
  skill files.
- Renaming the marker.

## Dependencies
Sequenced with issues/20261224-111434_taudit003_benchmark-group-filter.md: both issues edit `rules/toolchain.md` section 6 and `tox.ini`.
Land one before the other to avoid a rebase conflict on the same lines. No functional dependency.

## Unresolved Questions
- Owner decision: does a def that enumerates a fixed set of source files count as a repository
  scan? Option A and Option B above are both consistent with the current rule text.
- Whether the 7 entry-point defs belong in the six-checker sentence of `rules/toolchain.md:120`,
  which currently names `check_compat_shims`, `_compat_leftover_phrases`, `check_docs_quality`,
  `check_workitem_structure`, `generate_reference_table`, and `check_db_separation`.

## AI Implementation Instruction
Verify each def's current marker status with `rg -n -B 2 "def <name>" <file>` before editing; do not
trust the lists in this issue. Apply the owner's decision mechanically and consistently; no
assertions, fixtures, or checker logic change. Re-run the selection count after the change and
report it.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111432
- **Related target files**: `rules/toolchain.md`, `pyproject.toml`, `tests/tools/test_audit_plan_target_paths.py`, `tests/tools/test_check_compat_shims.py`, `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/tools/test_inprocess_checks.py`, `tests/tools/test_no_compatibility_policy_gate.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/rag/test_fts_sync.py`, `tests/rag/test_removed_rag_config_fields.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_runtime_tool.py`
