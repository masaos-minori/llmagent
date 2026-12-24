# The `repo_scan` marker covers only part of the repository-reading tests the rule describes

## Priority
Medium

## Summary
Make the `repo_scan` marker and the written rule agree in both directions: write one testable boundary in
`rules/toolchain.md` section 6, mark the 27 collected defs that read the live repository under that
boundary, and move the one decorator that gates no test at all onto the def it was meant for.

## Background
`rules/toolchain.md:120` states the rule: "The `repo_scan` marker labels tests that scan the whole
repository with a checker", deselects them in local full-suite runs (the filter at
`rules/toolchain.md:98`), and names six checkers whose changes require running `-m repo_scan`
(`check_compat_shims`, `_compat_leftover_phrases`, `check_docs_quality`, `check_workitem_structure`,
`generate_reference_table`, `check_db_separation`). `pyproject.toml:149` declares the marker. Counts
at HEAD `7eae6d016`:

- `rg -c "^\s*@pytest\.mark\.repo_scan" tests/` → 29 decorator lines across 19 files
  (`rg -l "^\s*@pytest\.mark\.repo_scan" tests/ | wc -l` → 19); one additional `pytestmark` list at
  `tests/mcp_servers/mdq/test_mdq_rag_boundary.py:34`.
- `uv run pytest tests/ -m repo_scan --collect-only -q` → `42/20785 tests collected (20743
  deselected)`. 28 of the 29 decorators sit on collected defs (the class decorator at
  `tests/tools/test_check_docs_quality.py:397` yields two collected defs; the decorator at
  `tests/tools/test_check_skill_size.py:189` sits on a private helper and yields none).
- `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan"
  --collect-only -q` → `20624/20785 tests collected (161 deselected)`.

All 27 unmarked defs named below were re-derived at this HEAD by an AST pass over every collected
test def (`/tmp/opencode/taudit001_final_marks.py`, list at `/tmp/opencode/taudit001_final_marks.txt`),
and each still carries no `repo_scan` decorator, class decorator, or module `pytestmark`. They yield 36
tests, of which 10 come from the one parametrized def.

## Problem
1. 27 unmarked defs read live repository files, so they run in every local full run and are invisible to
   the "run `-m repo_scan` when a checker changes" rule. Verified groups:
   - 7 defs run an inline AST/text scan over real production packages or shipped sources:
     `tests/audit_store/test_package_contract.py::TestPackageImports::test_no_module_imports_a_forbidden_package`
     (`:104`), `tests/eventbus/test_eventbus_route_registry.py::test_registered_route_function_names_are_unique_in_package`
     (`:80`), `tests/mcp_servers/test_config_isolation_import.py::test_mcp_servers_never_reference_the_removed_dedup_loader`
     (`:328`), `tests/mcp_servers/test_input_schema_source.py::test_shipped_tools_modules_follow_the_rule`
     (`:150`), `tests/mcp_servers/test_input_schema_source.py::test_scan_imports_no_server_module`
     (`:166`), `tests/mcp_servers/test_mcp_server_base.py::TestAppModuleImportability::test_all_server_app_modules_are_importable`
     (`:387`), `tests/shared/test_runtime_tool.py::test_scripts_do_not_import_the_fixture_builder` (`:305`).
   - 1 parametrized def reads the tree during collection:
     `tests/mcp_servers/test_require_auth_token.py::test_every_server_routes_through_shared_enforcement_point`
     (`:180`; `@pytest.mark.parametrize` evaluates `glob.glob(_SERVER_SOURCE_GLOB)` at `:176-179`, so the
     def yields 10 tests).
   - 10 defs invoke a `tools/` checker or checker component with no path argument, or with a
     repository-root argument built from `__file__`, so the checker resolves the live tree:
     `tests/tools/test_adr_authority.py::test_live_status_validation_passes` (`:353`),
     `::test_live_eventbus_assertion_passes` (`:607`),
     `tests/tools/test_check_canonical_document_prose.py::test_current_docs_have_no_benign_false_positives`
     (`:337`), `tests/tools/test_check_docs_consistency_checks.py::test_the_extractor_agrees_with_the_real_owner`
     (`:123`, `repo_root = Path(__file__).resolve().parents[2]`),
     `tests/tools/test_generate_reference_table.py::test_existing_generators_unaffected` (`:120`),
     `tests/tools/test_inprocess_checks.py::test_a_passing_document_and_a_missing_procedure_exit_like_the_subprocess`
     (`:29`), `tests/tools/test_check_skills_references.py::test_repository_tree_has_no_reference_issue`
     (`:166`) and `::test_repository_cards_have_no_card_finding` (`:248`; both call `collect_issues()`,
     which globs `REPO_ROOT` at `tools/check_skills_references.py:110-114`),
     `tests/tools/test_check_tool_descriptions_sync.py::test_repository_configuration_has_no_dangling_references`
     (`:48`, `find_dangling_config_references()` defaults to `REPO_ROOT` at
     `tools/check_tool_descriptions_sync.py:75-82`) and
     `::test_every_current_tool_passes_the_naming_check` (`:80`, `_live_tool_files()` globs `TOOLS_DIR` at
     `tools/check_tool_descriptions_sync.py:66-67`).
   - 9 defs enumerate a live repository directory or fixed subtree:
     `tests/rag/test_removed_rag_config_fields.py::TestNoPackagedVecPathInProductionSources::test_no_packaged_sqlite_vec_path_in_scripts_or_tools`
     (`:76`), `tests/rag/test_fts_sync.py::TestFtsTriggerSync::test_no_unsanctioned_direct_chunks_fts_write`
     (`:344`), `tests/shared/test_mcp_dedup_identity.py::TestOperatorResolution::test_resolve_lost_store_and_touch_are_removed`
     (`:298`, scans the installed `mcp_dedup` package directory),
     `tests/tools/test_no_compatibility_policy_gate.py::TestAuthzGenerationOnly::test_no_legacy_auth_state_in_eventbus`
     (`:121`), `tests/tools/test_check_adr_structure.py::TestAdrFileNamePattern::test_every_real_adr_file_matches`
     (`:305`) and `::TestDecisionIdentifiers::test_current_repository_has_no_identifier_and_no_finding`
     (`:764`, `discover_md_files(adr_dir)` over `docs/10_adr`),
     `tests/tools/test_check_docs_structure.py::TestCheckUniqueAdrIds::test_real_adr_files_give_unique_ids`
     (`:343`), `tests/tools/test_check_needs_confirmation_inventory.py::TestGovernanceMetaDocsCurrency::test_current_governance_filenames_are_covered`
     (`:61`), and `tests/tools/test_memory_package_surface_scan.py::test_docstring_sub_module_list_matches_the_directory`
     (`:46`, `PACKAGE_DIR.glob("*.py")` at `:20`). The module-level counts also confirm this module carries
     no marker at all: `rg -c "repo_scan" tests/tools/test_memory_package_surface_scan.py` reports no match.
2. One decorator does not gate a test. In `tests/tools/test_check_skill_size.py` the
   `@pytest.mark.repo_scan` at `:189` sits on the private helper `_headroom`, which pytest never
   collects; the def that actually runs the live scan, `test_live_repository_passes_with_the_recorded_baseline`
   (`:287`, `cs.main([])`), is unmarked and runs in every local full run. The module docstring
   (`:5-6`, "The live repository is checked exactly once, as a `repo_scan` test.") is therefore
   false at this HEAD.
3. The six-checker sentence is narrower than the marked set, and its "same checkers run as pre-commit
   hooks or gates" claim holds only for part of the set. Marked defs also exist for at least seven
   checkers the sentence does not name, including `check_skill_size`, `check_docs_consistency`,
   `workitem_markdown`, `removed_memory_surface_scan`, `command_error_kind_scan`,
   `no_eventbus_jsonl_paths`, and `check_config_comment_length`. The named six are covered as hooks
   (`.pre-commit-config.yaml:26,38,75,123,129`) or gates (`tools/_validation_gate_defs.py:89,112,236`),
   and so are most checkers behind the 27 unmarked defs: `check_skill_size` gate at
   `tools/_validation_gate_defs.py:446`, `check_adr_authority` gate at `:608`, `check_adr_structure` gate
   at `:640`, `check_docs_structure` gate at `:96`, `check_docs_consistency` gate at `:169`,
   `check_needs_confirmation_inventory` gate at `:185`, plus the hooks `check_tool_descriptions_sync` at
   `.pre-commit-config.yaml:32` and `check_skills_references` at `.pre-commit-config.yaml:81`. Four
   checkers in the list have neither a hook nor a gate: `check_canonical_document_prose`,
   `memory_package_surface_scan`, `no_compatibility_policy_gate`, and the in-process runner exercised by
   `tests/tools/test_inprocess_checks.py`. An agent following the sentence will not know to run
   `-m repo_scan` when one of the unnamed checkers changes.
4. Correction of the earlier version of this issue, and the candidate accounting behind the list above.
   The AST candidate pass (`/tmp/opencode/taudit001_scan5.py`) flagged 101 unmarked defs as tree-reading
   candidates. 78 of them were rejected after reading each def's fixtures and arguments, leaving 23 live
   defs; reading the modules directly found 4 more live defs the pass missed
   (`tests/mcp_servers/test_input_schema_source.py:150` and `:166`,
   `tests/mcp_servers/test_require_auth_token.py:180`, `tests/tools/test_inprocess_checks.py:29`), so the
   verified set is 27. Rejection breakdown (`/tmp/opencode/taudit001_rejected.txt`): 39 `build_parser`-only defs in `tests/tools/test_manage_workitem_stage.py`, 16 defs in
   `tests/tools/test_check_docs_quality.py` that build their own document content
   (`:140,149,157,164,171,178,190,199,210,217,227,248,276,282,290,298`), 13 defs in
   `tests/tools/test_run_validation_gates.py` whose only repository dependency is reading one named file
   as text (`ROUTING_MD` / `PRECOMMIT_CONFIG` at `:257,327,395,554,669,935,1646`) or building a parser
   (`:788,793,1086,1368,1549,1655`), 5 defs in `tests/tools/test_check_canonical_document_prose.py` that
   read the single registry file through `load_registry()` (`tools/check_canonical_document_prose.py:252-255`)
   while asserting on synthetic claims (`:57,66,73,80,86`), 2 defs in
   `tests/tools/test_generate_procedures_from_spec.py` that read a fixed list of named template files
   through `load_template_specs()` (`tools/check_workitem_structure.py:153-159`, defs `:561,585`),
   `tests/tools/test_check_docs_structure.py:761` (`tmp_path`), `tests/tools/test_propose_step_mapping.py:404`
   (reads `templates/plan.md` as text), and `tests/tools/test_finish_plan_procedures.py:212` (fixture-built
   plan plus `build_parser`). Separately, the 7 "entry-point" defs the earlier version of this issue named
   as scans (`tests/tools/test_audit_plan_target_paths.py::test_main_returns_1_with_findings_and_prints_summary`,
   `::test_main_returns_0_without_findings`,
   `::test_main_without_arguments_reads_plans_directory_in_sorted_order`, and the four
   `tests/tools/test_check_compat_shims.py` directory-positional defs
   `test_directory_with_violation_is_expanded_and_flagged`,
   `test_directory_with_no_violations_returns_clean_without_crashing`,
   `test_relative_directory_argument_does_not_crash`, `test_worker_failure_exits_one_and_prints_the_failure_in_process`)
   are false positives: each passes a `tmp_path` (directly, via `sys.argv`, or under
   `monkeypatch.chdir(tmp_path)`), so nothing walks the real tree.
5. The enumeration is not mechanically complete, and that limits any rule written as "reads live
   repository files". A body-walk scan keyed on `glob`/`rglob`/`iterdir` receivers finds only 8 defs
   (`/tmp/opencode/taudit001_walk_all.py`) because most scans reach the tree through a checker or helper,
   and a name-keyed scan over `live`/`real`/`current`/`repository` finds 502 candidates, 492 unmarked
   (`/tmp/opencode/taudit001_name_net.py`), almost all of them unit tests whose names use repository
   vocabulary rather than reading repository files. The boundary this issue recommends is the narrow one
   that a checker can test; the enforcement rule itself is out of scope here.

## Reason for Change
Measured at this HEAD (same command, same machine, `-n logical`): the prescribed filtered run
`uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"
--durations=40` finished in 305.55 s (`17 failed, 20606 passed, 1 skipped, 52 warnings`; the 17
failures are the known `tests/deploy/` HEAD-red set); the same run without the `not repo_scan` term
finished in 358.17 s (`17 failed, 20648 passed, 1 skipped, 52 warnings`), and the deselected set
alone `uv run pytest tests/ -n logical -m repo_scan --durations=10` finished in 70.35 s (`42 passed,
4 warnings`). The marker is the only signal the documented rules give an agent for deciding when
repository-scanning tests must run, and deselecting the marked set removes roughly 70 s of scan cost
from every local full run. A scan the marker does not cover is a scan the rule cannot gate: a change
to a checker can pass every local run while its whole-tree pin runs only in CI, and the 36 tests behind
the 27 unmarked live reads stay in every local iteration even though the rule implies scans are
deselected.

## Implementation Intent
One boundary, written so that a checker can test it, then the markers follow it:
- The marker labels a collected test def that reads the repository as its subject by either (a) walking a
  repository directory (`glob`, `rglob`, `iterdir`, directly or through a helper) or (b) invoking a
  `tools/` checker or checker component with no fixture-supplied root, so the checker's own repository
  root is used.
- The marker does not label a def whose only repository dependency is reading one named repository file
  as input data (a template, a registry file), and does not label a def whose inputs a fixture builds
  (`tmp_path`, inline content), even when the def passes a repository directory path to a helper.
- The decorator sits on a collected test def, on the test class, or in `pytestmark`. A decorator on a
  helper is a defect.

Under this boundary all 27 defs above gain the marker, the `test_check_skill_size.py` decorator moves from
`_headroom` (`:189`) to `test_live_repository_passes_with_the_recorded_baseline` (`:287`), and the 78
rejected candidates and 7 false positives stay unmarked. Marking is safe for local coverage because
`.github/workflows/ci.yml:95` runs `uv run pytest -v -n logical --cov=scripts --cov-report=
--junitxml=report.xml tests/` with no `-m` filter, so CI runs every test in either reading of the rule.

## Target Files or Areas
- `rules/toolchain.md` (section 6 `repo_scan` note, `:120`)
- `pyproject.toml` (marker declaration comment, `:149`)
- `tests/tools/test_check_skill_size.py` (decorator from `_headroom` `:189` to the live def `:287`)
- The 22 files holding the 27 unmarked defs: `tests/audit_store/test_package_contract.py`,
  `tests/eventbus/test_eventbus_route_registry.py`, `tests/mcp_servers/test_config_isolation_import.py`,
  `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/test_mcp_server_base.py`,
  `tests/mcp_servers/test_require_auth_token.py`, `tests/shared/test_runtime_tool.py`,
  `tests/rag/test_removed_rag_config_fields.py`, `tests/rag/test_fts_sync.py`,
  `tests/shared/test_mcp_dedup_identity.py`, `tests/tools/test_adr_authority.py`,
  `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_canonical_document_prose.py`,
  `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_docs_structure.py`,
  `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/tools/test_check_skills_references.py`,
  `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_memory_package_surface_scan.py`,
  `tests/tools/test_generate_reference_table.py`, `tests/tools/test_inprocess_checks.py`,
  `tests/tools/test_no_compatibility_policy_gate.py`.

## Required Changes
- Record the boundary written in Implementation Intent in `rules/toolchain.md` section 6, including the
  placement rule and the two exclusions (single named-file reads, fixture-built inputs).
- Apply `@pytest.mark.repo_scan` to the 27 defs, per def, and move the `test_check_skill_size.py`
  decorator onto `test_live_repository_passes_with_the_recorded_baseline`.
- Mirror the boundary in the `pyproject.toml` marker comment.
- Keep the checker list in the same sentence accurate to the checkers whose tests are marked: either name
  every such checker or reword the list as illustrative and point at the marker as the source of truth.

## Constraints
- Marking a def removes it from every documented local run and from the `run_validation_gates.py`
  full-suite selection; CI coverage does not change, because `.github/workflows/ci.yml:95` runs the suite
  with no `-m` filter.
- For the four checkers with no hook and no gate (Problem 3), the marked def is no longer part of the
  documented local sequence, so the change summary must name them and their replacement coverage
  (`-m repo_scan` on demand, plus CI).
- `tools/check_test_taxonomy.py` governs only the `characterization` and `contract` markers
  (`TAXONOMY_MARKERS` at `tools/check_test_taxonomy.py:77`), so no gate enforces this marker today;
  adding one is out of scope here.
- Do not change what any checker checks, and do not change the filter strings (that is
  issues/20261224-111434_taudit003_benchmark-group-filter.md's territory; its Plan
  `plans/20261224-143410_taudit003_benchmark-group-filter.md` is Frozen and the issue is archived, but its
  code change is not implemented at this HEAD, so no documented filter carries a `benchmark` term yet).

## Acceptance Criteria
- The written boundary in `rules/toolchain.md` classifies each of the 27 named defs one way, and the
  markers match it.
- Every `@pytest.mark.repo_scan` decorator in `tests/` sits on a collected def or class (the
  `test_check_skill_size.py` helper case is gone), verified by comparing
  `rg -c "^\s*@pytest\.mark\.repo_scan" tests/` attribution against
  `uv run pytest tests/ -m repo_scan --collect-only -q`.
- `uv run pytest tests/ -m repo_scan --collect-only -q` reports the enlarged selection: `42/20785 tests
  collected (20743 deselected)` today, `79/20785 tests collected (20706 deselected)` after marking the 27
  unmarked defs, which carry 36 tests, and moving one decorator onto the live def in
  `tests/tools/test_check_skill_size.py`, which carries 1 test. The documented filtered selection moves from
  `20624/20785 (161 deselected)` to `20587/20785 (198 deselected)`.
- The full filtered run and the `-m repo_scan` run both pass (modulo the known `tests/deploy/`
  HEAD-red failures classified by `tools/compare_test_baseline.py`).
- `uv run python tools/check_test_taxonomy.py` reports no findings.

## Testing Expectations
- Selection check: `uv run pytest tests/ -m repo_scan --collect-only -q` before and after.
- Regression: `uv run pytest -m repo_scan -p no:randomly -q` runs the enlarged marked set once.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"` plus `-m repo_scan`, per `rules/toolchain.md` section 6.
- No production code changes, so no new unit tests are required; marker changes are covered by the
  existing pins running.

## Documentation Impact
`rules/toolchain.md` section 6 gains the marker boundary sentence and, if the marked set changes, an
updated selected-test count. `pyproject.toml`'s marker description text is updated only if the
boundary wording changes. No `docs/*.md` change is implied: `docs/00_index.md` has no task-scope row
for `rules/` edits.

## Out of Scope
- Changing checker behavior or checker tests' assertions.
- Adding a taxonomy rule that enforces the marker.
- Editing `-m` filter strings in `rules/toolchain.md`, `tox.ini`, the `tools/` marker constants, or
  skill files.
- Renaming the marker.
- Marker changes to the 7 false-positive defs and the 78 rejected candidates listed in Problem 4.

## Dependencies
Sequenced with issues/20261224-111434_taudit003_benchmark-group-filter.md (its Plan is frozen and
archived): both edit `rules/toolchain.md` section 6 (`:120` vs the benchmark note). taudit003 is done;
this issue's edits land after it. No functional dependency.

## Unresolved Questions
- Owner decision (non-blocking, recommended as written in Implementation Intent): does the marker label a
  def that walks a fixed repository subtree or inline-scans a fixed set of real source files, or only a
  def that invokes a `tools/` checker with no path argument? The recommendation is the wider reading,
  because marked defs already include package-root walks (`tests/agent/repository_context/test_loader.py`
  `:461` and `:473`, `tests/mcp_servers/git/test_git_approval_independence.py:122`,
  `tests/mcp_servers/github/test_service_security.py:491`) and because both readings leave CI coverage
  unchanged.
- Whether the unnamed checkers with marked defs (Problem 3) join the checker sentence, or the sentence is
  reworded to "checkers such as". Recommendation: reword and point at the marker as the source of truth,
  so the sentence cannot go stale when a checker is added.

## AI Implementation Instruction
Verify each def's current marker status before editing: `rg -n -B 4 "def <name>" <file>` plus
`rg -n "pytestmark" <file>`, because a def can inherit the marker from its class or from a module
`pytestmark`. Do not trust the lists in this issue. Apply the boundary mechanically and consistently; no
assertions, fixtures, or checker logic change. Re-run the selection count after the change and report it.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111432
- **Related target files**: `rules/toolchain.md`, `pyproject.toml`, `tests/tools/test_check_skill_size.py`, `tests/tools/test_adr_authority.py`, `tests/tools/test_check_canonical_document_prose.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_generate_reference_table.py`, `tests/tools/test_inprocess_checks.py`, `tests/tools/test_check_skills_references.py`, `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_memory_package_surface_scan.py`, `tests/audit_store/test_package_contract.py`, `tests/eventbus/test_eventbus_route_registry.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_require_auth_token.py`, `tests/shared/test_runtime_tool.py`, `tests/rag/test_removed_rag_config_fields.py`, `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/rag/test_fts_sync.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/tools/test_no_compatibility_policy_gate.py`
