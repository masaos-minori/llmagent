## Goal
- Make the `repo_scan` marker and its written rule agree in both directions: state one testable boundary in
  the `repo_scan` note of `rules/toolchain.md` section 6, add the marker to the 27 collected defs that read
  the live repository under that boundary, and move the one decorator that gates no test at all onto the def
  that actually performs the live scan, so every decorator gates a collected test and every live-tree scan is
  selectable with `-m repo_scan`.

## Priority
Medium

## Scope
- **In-Scope**: the `repo_scan` note in `rules/toolchain.md` section 6 (`:120`) — boundary sentence, placement
  rule, cost sentence, and the checker-name list in the same line; the marker comment at `pyproject.toml:150`;
  `@pytest.mark.repo_scan` added to the 27 defs in the 22 test modules listed in the target table; moving the
  decorator at `tests/tools/test_check_skill_size.py:189-190` from the helper `_headroom` to the live def at
  `:287`; and the before-and-after selection counts and run results recorded in the change summary.
- **Out-of-Scope**: changing what any checker checks, any test body, or any assertion; editing the `-m` filter
  strings in `rules/toolchain.md`, `tox.ini`, the three `tools/` marker constants, or the skill files
  (`taudit003`'s territory, frozen and archived); adding a taxonomy rule that enforces this marker (a follow-up
  Issue, Phase 9); renaming the marker; marking the 78 rejected candidate defs or the 7 false-positive defs
  named in Problem D; and the environment cause recorded in `UNK-03`, which upstream `876b3a668` already
  fixed, so no interpreter install and no `tests/deploy/` repair belongs to this Plan.
- **Dependencies**: Sequenced after the benchmark group filter Plan (`taudit003`): both edit `rules/
  toolchain.md` section 6 — that Plan edits the filter commands at `:98` and `:139` and inserts a benchmark
  note, this Plan edits the `repo_scan` note at `:120`. That Plan is Frozen and archived; this Plan's Phase 1
  re-verifies every line citation at the then-current HEAD, so either landing order is safe. No functional
  dependency.

## Background
The written rule is one line. `rules/toolchain.md:120`: "The `repo_scan` marker labels tests that scan the
whole repository with a checker. Local full-suite runs deselect them (the same checkers run as pre-commit
hooks or gates, and CI runs every test). Run `-m repo_scan` when the change touches one of those checkers",
followed by a list of six checkers. The two documented full-suite commands apply the exclusion at
`rules/toolchain.md:98` and `:139`, and the three constants that copy the filter are
`tools/run_tests_isolated.py:66` (`MARKER_EXPRESSION`), `tools/select_cycle_tests.py:64` (`MARKER_FILTER`),
and `tools/_validation_gate_toolchain.py:19` (`TOOLCHAIN_MARKER`).
`tools/run_tests_isolated.py:119` is where `MARKER_EXPRESSION` is passed into the pytest invocation. No file under `tools/` parses deselected counts: the
word `deselected` appears once, in the comment at `tools/select_cycle_tests.py:32`, so every count in this Plan
comes from run output. The marker is declared at `pyproject.toml:150` as "tests that scan the whole repository".
CI runs everything: the test step at `.github/workflows/ci.yml:95` passes no `-m` filter, under the comment
"All tests run, none deselected" at `:90` (checked in Step 3).

How the marked set came to be is the reason this Plan exists. `b6d11725a` (chore(pytest): register the
repo_scan marker) added the declaration and nothing else — `git show --stat` reports one line in
`pyproject.toml`. `37a44a9bd` (docs(toolchain): exclude repo_scan from local full-suite runs) wrote the rule
and the filter four commits later. `904a534fe` (test: mark whole-repository scan tests with repo_scan) added
the first decorators: 8 lines in 3 test files. Every later mark arrived inside an unrelated feature commit —
`c33ea48b8`, `1e916038e`, `c4ec52349`, `f16ffc975`, `27ef8a914`, and others. The marker therefore grew as a
per-feature habit with no written boundary, and the rule line never said which defs qualify.

Nothing pins the marked set: no test asserts the marker count or the decorated defs. The only pinned reference
to the marker is `tests/tools/test_run_tests_isolated.py:257`, which asserts the string `not repo_scan` appears
in the CI-parity command; the filter strings this Plan does not change.

## Problem
Measured at `7b9016ab3`, the `origin/master` tip the measured tree was based on; that tree additionally
held this Plan's two docs commits, which touch no test. Every count below was re-taken after 19 upstream
commits landed in two batches (`30598669f` and `7b9016ab3`), and the 105-def candidate universe and all 27 def
lines are byte-identical to the `7eae6d016` pass, so only the totals moved. The totals move with every upstream
batch: the tip this Plan is pushed against (`7b19eeabe`) already reports `42/20786 tests collected (20744
deselected)` for `-m repo_scan` and `20625/20786 tests collected (161 deselected)` for the documented filter,
with `118 integration + 42 repo_scan + 1 production_paths_allowed = 161` still exact, so `AC-2` counts are
re-derived in Phase 1 rather than carried forward. Collection counts are from
`uv run pytest tests/ --collect-only -q -p no:cacheprovider` runs (list at
/tmp/opencode/collect_all_7b90.txt, marked selection at
/tmp/opencode/collect_repo_scan.txt); the mark derivation and rejection lists are
/tmp/opencode/taudit001_final_marks.txt and /tmp/opencode/taudit001_rejected.txt.

Inventory of what the marker covers today: `rg -c "^\s*@pytest\.mark\.repo_scan" tests/` reports 29 decorator
lines in 19 files, and one module uses `pytestmark` (`tests/mcp_servers/mdq/test_mdq_rag_boundary.py:34`).
`uv run pytest tests/ -m repo_scan --collect-only -q` collects `42/20781 tests collected (20739 deselected)`:
42 collected defs, one test each, in 19 modules (18 decorator-marked modules plus the `pytestmark` module).
The documented filter collects `20620/20781` with `161 deselected`, and 161 is exactly the 118 `integration`
tests plus the 42 `repo_scan` tests plus the 1 `production_paths_allowed` test.

### A. 27 live-reading collected defs with no marker
27 collected defs in 22 modules read the live repository and carry no `repo_scan` decorator, class decorator,
or module `pytestmark`. They yield 36 tests (10 of them from the one parametrized def). Grouped by the
mechanism that reaches the tree:

1. inline package or shipped-source scans — 7 defs, 7 tests:
   `tests/audit_store/test_package_contract.py:104` (`TestPackageImports::test_no_module_imports_a_forbidden_
   package`, `PACKAGE_DIR.glob("*.py")`),
   `tests/eventbus/test_eventbus_route_registry.py:80` (`test_registered_route_function_names_are_unique_in_
   package`, `_EVENTBUS_DIR.glob("*.py")`),
   `tests/mcp_servers/test_config_isolation_import.py:328` (`test_mcp_servers_never_reference_the_removed_dedup_
   loader`, `rglob` over the `scripts/` tree),
   `tests/mcp_servers/test_input_schema_source.py:150` (`test_shipped_tools_modules_follow_the_rule`) and `:166`
   (`test_scan_imports_no_server_module`), both through a helper that globs the shipped-source root,
   `tests/mcp_servers/test_mcp_server_base.py:356` (`TestAppModuleImportability::test_all_server_app_modules_are_
   importable`), `tests/shared/test_runtime_tool.py:305` (`test_scripts_do_not_import_the_fixture_builder`,
   `rglob`).
2. a scan performed during collection — 1 def, 10 tests:
   `tests/mcp_servers/test_require_auth_token.py:180` (`test_every_server_routes_through_shared_enforcement_
   point`), whose `@pytest.mark.parametrize` evaluates `glob.glob(_SERVER_SOURCE_GLOB)` on the decorator line at `:179`.
3. no-argument checker or checker-component calls, which resolve the checker's own repository root — 10 defs,
   10 tests: `tests/tools/test_adr_authority.py:353` (`test_live_status_validation_passes`) and `:607`
   (`test_live_eventbus_assertion_passes`);
   `tests/tools/test_check_canonical_document_prose.py:337` (`test_current_docs_have_no_benign_false_positives`);
   `tests/tools/test_check_docs_consistency_checks.py:123` (`test_the_extractor_agrees_with_the_real_owner`,
   `repo_root = Path(__file__).resolve().parents[2]`);
   `tests/tools/test_generate_reference_table.py:120` (`test_existing_generators_unaffected`);
   `tests/tools/test_inprocess_checks.py:29` (`test_a_passing_document_and_a_missing_procedure_exit_like_the_
   subprocess`); `tests/tools/test_check_skills_references.py:166` (`test_repository_tree_has_no_reference_
   issue`) and `:248` (`test_repository_cards_have_no_card_finding`), both calling `collect_issues()`
   (`tools/check_skills_references.py:284`). That helper globs the repository root, and the checker globs
   `REPO_ROOT` again at `tools/check_skills_references.py:300` and `:305`.
   `tests/tools/test_check_tool_descriptions_sync.py:48`
   (`test_repository_configuration_has_no_dangling_references`, `find_dangling_config_references()` defaults to
   `REPO_ROOT` at `tools/check_tool_descriptions_sync.py:75-76`) and `:80`
   (`test_every_current_tool_passes_the_naming_check`, which passes `_live_tool_files()`, defined at
   `tools/check_tool_descriptions_sync.py:66-67` as a `TOOLS_DIR.glob("*.py")`).
4. live directory or fixed-subtree enumeration — 9 defs, 9 tests:
   `tests/rag/test_removed_rag_config_fields.py:76` (`test_no_packaged_sqlite_vec_path_in_scripts_or_tools`,
   `REPO_ROOT.rglob`), `tests/rag/test_fts_sync.py:344` (`test_no_unsanctioned_direct_chunks_fts_write`, `rglob`
   over the repository root), `tests/shared/test_mcp_dedup_identity.py:298`
   (`test_resolve_lost_store_and_touch_are_removed`, globs the installed `mcp_dedup` package directory),
   `tests/tools/test_check_adr_structure.py:305` (`test_every_real_adr_file_matches`) and `:764`
   (`test_current_repository_has_no_identifier_and_no_finding`, `discover_md_files(adr_dir)`),
   `tests/tools/test_check_docs_structure.py:343` (`test_real_adr_files_give_unique_ids`),
   `tests/tools/test_check_needs_confirmation_inventory.py:61` (`test_current_governance_filenames_are_covered`),
   `tests/tools/test_memory_package_surface_scan.py:46` (`test_docstring_sub_module_list_matches_the_directory`,
   `PACKAGE_DIR.glob("*.py")` inside the def, with `PACKAGE_DIR` defined at `:20`; the whole module carries
   no marker —
   `rg -c "repo_scan" tests/tools/test_memory_package_surface_scan.py` reports no match), and
   `tests/tools/test_no_compatibility_policy_gate.py:121` (`test_no_legacy_auth_state_in_eventbus`,
   `REPO_ROOT.glob("scripts/eventbus/*.py")`); the module's other two live defs are already marked, so the
   module holds marked and unmarked live reads at the same time.

Consequence: those 36 tests are invisible to `-m repo_scan`. A contributor verifying a repository-tree move
gets a selection that omits them, and a change to a checker whose live pin is unmarked passes every local run
while its whole-tree pin runs only in CI.

Measured cost (`-n logical`, same session, logs at /tmp/opencode/taudit001_filtered.log,
/tmp/opencode/taudit001_full.log, /tmp/opencode/taudit001_marked.log): the documented filtered run finished
in `307.42s` (`20619 passed, 1 skipped, 52 warnings`, no failure); the same command without the `not
repo_scan` term finished in `348.44s` (`20769 passed, 12 skipped, 52 warnings`, i.e. 42 more tests); and the
selected set alone, `uv run pytest tests/ -n logical -m repo_scan --durations=10`, finished in `43.26s`
(`42 passed, 4 warnings`). The marked scans therefore cost about 41 s of wall time in the filtered run, and the
36 newly marked tests currently sit inside the 307.42 s run this Plan measures against.

### B. One decorator gates no test
`tests/tools/test_check_skill_size.py:189-190` places the decorator on the private helper `_headroom`,
which pytest does not collect. The module collects 27 tests, none of them marked: `uv run pytest -m repo_scan
tests/tools/test_check_skill_size.py --collect-only -q` reports `no tests ran`, while
`rg -c "^\s*@pytest\.mark\.repo_scan" tests/tools/test_check_skill_size.py` reports 1 line. The live-tree def
`test_live_repository_passes_with_the_recorded_baseline` (`:287`) carries no decorator. The module docstring
records the intent — the live repository is checked "exactly once, as a `repo_scan` test"
(`tests/tools/test_check_skill_size.py:5-6`) — and the decorator as written implements neither the marker nor
the docstring: the live check runs in the documented filtered run, unmarked, while the marker sits on a
helper. The defect is placement, not intent. The def the docstring names is itself a boundary-clause (b) live
read — `assert cs.main([]) == 0` at `:288` passes no root, so the checker resolves the live repository — so
the boundary that marks the 27 defs in Problem A also requires marking it, and no module-level exception is
needed.

### C. The rule sentence cannot be applied as written, and its checker list is narrower than the marked set
"tests that scan the whole repository with a checker" does not say what a test that reads a fixture-built copy
of the repository is, and `rg -l "def test_.*tmp_path" tests | wc -l` reports 506 test defs taking a `tmp_path`
parameter. 16 defs in `tests/tools/test_check_docs_quality.py` and 39 in `tests/tools/test_manage_workitem_
stage.py` read only synthetic trees; marking on the literal sentence would deselect hundreds of tests whose
deselection means nothing, and not marking them leaves the 27 defs above outside the rule they appear to fall
under. The boundary has to be written so it selects exactly the 27 and excludes those.

The same line's checker list names six checkers (`check_compat_shims`, `_compat_leftover_phrases`,
`check_docs_quality`, `check_workitem_structure`, `generate_reference_table`, `check_db_separation`) and claims
"the same checkers run as pre-commit hooks or gates". Marked defs exist for at least seven more the list does
not name: `check_skill_size`, `check_docs_consistency`, `workitem_markdown`, `removed_memory_surface_scan`,
`command_error_kind_scan`, `no_eventbus_jsonl_paths`, and `check_config_comment_length`. The named six are
covered as hooks (`.pre-commit-config.yaml:26`, `:38`, `:75`, `:123`, `:129`) or gates
(`tools/_validation_gate_defs.py:89`, `:112`, `:236`), and so are most of the checkers behind the 27 unmarked
defs: gates at `tools/_validation_gate_defs.py:446` (`check_skill_size`), `:608` (`check_adr_authority`), `:640`
(`check_adr_structure`), `:96` (`check_docs_structure`), `:169` (`check_docs_consistency`), `:185`
(`check_needs_confirmation_inventory`), and hooks at
`.pre-commit-config.yaml:32` (`check_tool_descriptions_sync`) and `:81` (`check_skills_references`). Four have neither a hook nor a gate:
`check_canonical_document_prose`, `memory_package_surface_scan`, `no_compatibility_policy_gate`, and the
in-process runner exercised by `tests/tools/test_inprocess_checks.py` — `rg -n` for each name in
`.pre-commit-config.yaml` and `tools/_validation_gate_defs.py` reports no match. So the sentence is
simultaneously too narrow (seven named checkers missing), too broad (it promises hook or gate coverage that
four of the listed checkers do not have), and unusable as a marking rule.

### D. Candidate accounting: 78 rejected candidates and 7 false positives
The AST candidate pass (/tmp/opencode/taudit001_scan5.py, status per def in
/tmp/opencode/taudit001_mark_status.txt) flagged 101 unmarked defs as tree-reading candidates. 78 were
rejected after reading each def's fixtures and arguments, leaving 23 live defs; reading the modules directly
found 4 live defs the pass missed (`tests/mcp_servers/test_input_schema_source.py:150` and `:166`,
`tests/mcp_servers/test_require_auth_token.py:180`, `tests/tools/test_inprocess_checks.py:29`), giving the 27
in Problem A. Rejection breakdown: 39 defs in `tests/tools/test_manage_workitem_stage.py` that only build a
parser (all 39 call `build_parser`, verified by AST); 16 defs in `tests/tools/test_check_docs_quality.py`
(`:140,149,157,164,171,178,190,199,210,217,227,248,276,282,290,298`) that build their own document content; 13
defs in `tests/tools/test_run_validation_gates.py` — 7 whose only repository dependency is reading one named
file as text (`:257,327,395,554,669,935,1646`) and 6 that only build a parser (`:788,793,1086,1368,1549,1655`);
5 defs in `tests/tools/test_check_canonical_document_prose.py` (`:57,66,73,80,86`) that read the single registry
file through `load_registry()` (`tools/check_canonical_document_prose.py:252-254`) while asserting on synthetic
claims; 2 defs in `tests/tools/test_generate_procedures_from_spec.py` (`:561,585`) that read a fixed list of
named template files through `load_template_specs()` (`tools/check_workitem_structure.py:153-159`); and
`tests/tools/test_check_docs_structure.py:761`, `tests/tools/test_propose_step_mapping.py:404` (reads
`templates/plan.md` as text), `tests/tools/test_finish_plan_procedures.py:212`.

Separately, 7 defs that an earlier version of the Issue named as scans are false positives: the main-invoking
defs in `tests/tools/test_audit_plan_target_paths.py` and the four directory-positional defs in
`tests/tools/test_check_compat_shims.py` (`test_directory_with_violation_is_expanded_and_flagged`,
`test_directory_with_no_violations_returns_clean_without_crashing`,
`test_relative_directory_argument_does_not_crash`, `test_worker_failure_exits_one_and_prints_the_failure_in_
process`). Each passes a `tmp_path` — directly, via `sys.argv`, or under `monkeypatch.chdir(tmp_path)` — so
nothing walks the real tree. All 85 stay unmarked, and this Plan writes the boundary that says why.

## Reason for Change
`repo_scan` is the only signal the documented rules give for deciding when repository-reading tests must run.
Deselecting the marked set removes about 41 s of scan cost from every documented local full run (307.42 s
filtered versus 348.44 s unfiltered for repo_scan, both at HEAD), and that benefit only holds if the marker
covers the scans. Today it does not: 36 live-reading tests sit in the fast run, and the whole-tree pins of
`check_skills_references`, `check_tool_descriptions_sync`, `check_adr_authority`, `check_adr_structure`,
`memory_package_surface_scan`, and `no_compatibility_policy_gate` are not selectable as a group when those
checkers change. The mismatch also makes the rule unenforceable: the sentence selects 27 defs and rejects 85,
and a future gate cannot be written against it until the boundary is written down.

## Implementation Intent
Write one boundary the marker can be tested against, then let the markers follow it.

- A collected test def carries `repo_scan` when it does either of two things: (a) it enumerates a repository
  directory — `glob`, `rglob`, or `iterdir`, directly or through a helper or a checker — against a live root
  derived from `Path(__file__)`, `Path.cwd()`, or a bare relative path; or (b) it calls a `tools/` checker or
  checker component with no fixture-supplied root, so the checker's own repository root is used, and asserts
  that the live repository produces no findings or matches a recorded baseline.
- The marker does not label a def whose only repository dependency is reading one named repository file as
  input data (a template, a registry file), and does not label a def whose inputs a fixture builds
  (`tmp_path`, `monkeypatch.chdir` onto a built tree), even when the def passes a repository-shaped directory
  path to a helper.
- The decorator sits on a collected test def, on the test class, or in `pytestmark`. A decorator on a helper,
  fixture, or private function is a defect.
- The boundary applies uniformly: no module is exempted. `tests/tools/test_check_skill_size.py:5-6` already
  declares its live check a `repo_scan` test, and the decorator's placement is what makes that claim false,
  so the fix is placement. Local coverage of that checker does not depend on the def: `check_skill_size` runs
  as a gate (`tools/_validation_gate_defs.py:446`) in the same documented local sequence.
- Under this boundary all 27 defs in Problem A gain the decorator, the decorator line at
  `tests/tools/test_check_skill_size.py:189` moves to the def the module docstring names at `:287`, and the 85
  defs in Problem D stay exactly as they are.
  The checker list in the same sentence is reworded to illustrative, pointing at the marker as the source of
  truth, so it cannot go stale when a checker is added.

## Requirements
- `REQ-001`: Rewrite the `repo_scan` note at `rules/toolchain.md:120` so it states the boundary in
  Implementation Intent (the two inclusion clauses and the two exclusions), the placement rule, the cost of a
  mark, and a checker list worded as illustrative with the marker as the source of truth.
- `REQ-002`: Mirror the boundary in the marker comment at `pyproject.toml:150`, which today says only "tests
  that scan the whole repository".
- `REQ-003`: Add `@pytest.mark.repo_scan` to the 7 inline package or shipped-source scan defs in 6 modules:
  `tests/audit_store/test_package_contract.py:104`, `tests/eventbus/test_eventbus_route_registry.py:80`,
  `tests/mcp_servers/test_config_isolation_import.py:328`, `tests/mcp_servers/test_input_schema_source.py:150`
  and `:166`, `tests/mcp_servers/test_mcp_server_base.py:387`, `tests/shared/test_runtime_tool.py:305`.
- `REQ-004`: Add the marker to `tests/mcp_servers/test_require_auth_token.py:179-180`, whose `parametrize`
  decorator globs the live tree during collection, so the module's 10 live tests move with it.
- `REQ-005`: Add the marker to the 10 no-argument checker or checker-component invocation defs in 7 modules:
  `tests/tools/test_adr_authority.py:353` and `:607`,
  `tests/tools/test_check_canonical_document_prose.py:337`,
  `tests/tools/test_check_docs_consistency_checks.py:123`, `tests/tools/test_check_skills_references.py:166` and
  `:248`, `tests/tools/test_check_tool_descriptions_sync.py:48` and `:80`,
  `tests/tools/test_generate_reference_table.py:120`, `tests/tools/test_inprocess_checks.py:29`.
- `REQ-006`: Add the marker to the 7 live directory or governance-inventory enumeration defs in 6 modules:
  `tests/rag/test_removed_rag_config_fields.py:76`, `tests/tools/test_check_adr_structure.py:305` and `:764`,
  `tests/tools/test_check_docs_structure.py:343`,
  `tests/tools/test_check_needs_confirmation_inventory.py:61`,
  `tests/tools/test_memory_package_surface_scan.py:46`, `tests/tools/test_no_compatibility_policy_gate.py:121`.
- `REQ-007`: Add the marker to the 2 fixed-subtree scans that resolve their root through an import or a
  repository root: `tests/rag/test_fts_sync.py:344` and `tests/shared/test_mcp_dedup_identity.py:298` (the
  latter globs `scripts/shared` through `mcp_dedup.__file__`, reachable because `tests/conftest.py:39` puts
  `scripts/` on `sys.path`).
- `REQ-008`: Move the decorator at `tests/tools/test_check_skill_size.py:189`, which gates the helper
  `_headroom` at `:190` and no collected def, onto
  `tests/tools/test_check_skill_size.py::test_live_repository_passes_with_the_recorded_baseline` (`:287`), the
  def the module docstring at `:5-6` already names as the module's one `repo_scan` test.
- `REQ-009`: Record the before-and-after selection counts, decorator counts, and both measured run results in
  the change summary.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify: rewrite the section 6 `repo_scan` note with the boundary, placement, and cost sentences, and reword its checker list as illustrative. | It is the only written statement of what the marker labels, and today its sentence selects 27 defs and rejects 85 while naming six checkers that the marked set does not match. | REQ-001, REQ-009; AC-1, AC-3 | `rules/toolchain.md:120`; the filter commands at `:98` and `:139` (checked in Step 3) | `tests/tools/test_run_tests_isolated.py` | Verified |
| `pyproject.toml` | Modify: extend the `repo_scan` marker comment with the boundary so a contributor who reads the config gets the same rule. | The declaration at `pyproject.toml:150` says "tests that scan the whole repository", the wording Problem C shows cannot be applied. | REQ-002; AC-1 | `pyproject.toml:146` (`addopts`) carries no `-m` filter; the comment text this row quotes is at `:150` (checked in Step 3) | N/A: no test asserts this comment text | Verified |
| `tests/audit_store/test_package_contract.py` | Modify: add `@pytest.mark.repo_scan` to `test_no_module_imports_a_forbidden_package` in `TestPackageImports`. | The def globs `PACKAGE_DIR` over the live `scripts/` tree with no marker. | REQ-003; AC-2 | `tests/audit_store/test_package_contract.py:104` (checked in Step 3) | itself | Verified |
| `tests/eventbus/test_eventbus_route_registry.py` | Modify: add the decorator to `test_registered_route_function_names_are_unique_in_package`. | The def globs `_EVENTBUS_DIR` over the live `scripts/eventbus` tree with no marker. | REQ-003; AC-2 | `tests/eventbus/test_eventbus_route_registry.py:80` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify: add the decorator to `test_mcp_servers_never_reference_the_removed_dedup_loader`. | The def rglobs the live `scripts/` tree for MCP-server imports with no marker. | REQ-003; AC-2 | `tests/mcp_servers/test_config_isolation_import.py:328` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_input_schema_source.py` | Modify: add the decorator to `test_shipped_tools_modules_follow_the_rule` and `test_scan_imports_no_server_module`. | Both defs enumerate the shipped-source root through a helper with no marker. | REQ-003; AC-2 | `tests/mcp_servers/test_input_schema_source.py:150` and `:166` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify: add the decorator to `test_all_server_app_modules_are_importable` in `TestAppModuleImportability`. | The def globs the live server-app module directory with no marker. | REQ-003; AC-2 | `tests/mcp_servers/test_mcp_server_base.py:356` (checked in Step 3) | itself | Verified |
| `tests/shared/test_runtime_tool.py` | Modify: add the decorator to `test_scripts_do_not_import_the_fixture_builder`. | The def rglobs the live `scripts/` tree with no marker. | REQ-003; AC-2 | `tests/shared/test_runtime_tool.py:305` (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/test_require_auth_token.py` | Modify: add the decorator to `test_every_server_routes_through_shared_enforcement_point`. | Its `parametrize` decorator evaluates `glob.glob(_SERVER_SOURCE_GLOB)` at collection time, so the module reads the live tree for 10 tests with no marker. | REQ-004; AC-2 | `tests/mcp_servers/test_require_auth_token.py:179` and `:180` (checked in Step 3) | itself | Verified |
| `tests/tools/test_adr_authority.py` | Modify: add the decorator to `test_live_status_validation_passes` and `test_live_eventbus_assertion_passes`. | Both call the ADR loader with no path argument, so it resolves the live repository corpus. | REQ-005; AC-2 | `tests/tools/test_adr_authority.py:353` and `:607` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_canonical_document_prose.py` | Modify: add the decorator to `test_current_docs_have_no_benign_false_positives`. | The def runs the checker over `Path("docs")`, a live repository root, with no marker. | REQ-005; AC-2 | `tests/tools/test_check_canonical_document_prose.py:337` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify: add the decorator to `test_the_extractor_agrees_with_the_real_owner`. | The def builds `repo_root` from `__file__` and extracts from the live owner document with no marker; the module already marks a different def, so the boundary must be applied per def. | REQ-005; AC-2, AC-6 | `tests/tools/test_check_docs_consistency_checks.py:123` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_skills_references.py` | Modify: add the decorator to `test_repository_tree_has_no_reference_issue` and `test_repository_cards_have_no_card_finding`. | Both assert `collect_issues()` is empty, and that helper globs `REPO_ROOT` three times, so the live pin of a hook-registered checker is unmarked. | REQ-005; AC-2 | `tests/tools/test_check_skills_references.py:166` and `:248`; `tools/check_skills_references.py:113`, `:300`, `:305` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_tool_descriptions_sync.py` | Modify: add the decorator to `test_repository_configuration_has_no_dangling_references` and `test_every_current_tool_passes_the_naming_check`. | The first calls `find_dangling_config_references()` with its default `REPO_ROOT`; the second passes `_live_tool_files()`, a `TOOLS_DIR.glob`. | REQ-005; AC-2 | `tests/tools/test_check_tool_descriptions_sync.py:48` and `:80`; `tools/check_tool_descriptions_sync.py:66-67`, `:75-76` (checked in Step 3) | itself | Verified |
| `tests/tools/test_generate_reference_table.py` | Modify: add the decorator to `test_existing_generators_unaffected`. | The def invokes the generators with no fixture-supplied root, so they read the live tree; two other defs in the module are already marked. | REQ-005; AC-2, AC-6 | `tests/tools/test_generate_reference_table.py:120` (checked in Step 3) | itself | Verified |
| `tests/tools/test_inprocess_checks.py` | Modify: add the decorator to `test_a_passing_document_and_a_missing_procedure_exit_like_the_subprocess`. | The def drives the in-process checker with its own repository root and no hook or gate covers that checker. | REQ-005; AC-2 | `tests/tools/test_inprocess_checks.py:29` (checked in Step 3) | itself | Verified |
| `tests/rag/test_removed_rag_config_fields.py` | Modify: add the decorator to `test_no_packaged_sqlite_vec_path_in_scripts_or_tools`. | The def rglobs `scripts/` and `tools/` from `REPO_ROOT` with no marker. | REQ-006; AC-2 | `tests/rag/test_removed_rag_config_fields.py:76` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_adr_structure.py` | Modify: add the decorator to `test_every_real_adr_file_matches` and `test_current_repository_has_no_identifier_and_no_finding`. | The first globs the live `docs/10_adr` directory; the second calls `discover_md_files(adr_dir)` over the same tree, both with no marker. | REQ-006; AC-2 | `tests/tools/test_check_adr_structure.py:305` and `:764` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_docs_structure.py` | Modify: add the decorator to `test_real_adr_files_give_unique_ids`. | The def globs the live ADR directory with no marker; the `tmp_path` def at `:761` stays unmarked. | REQ-006; AC-2, AC-6 | `tests/tools/test_check_docs_structure.py:343` and `:761` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_needs_confirmation_inventory.py` | Modify: add the decorator to `test_current_governance_filenames_are_covered`. | The def globs the live governance documents against the recorded inventory with no marker. | REQ-006; AC-2 | `tests/tools/test_check_needs_confirmation_inventory.py:61` (checked in Step 3) | itself | Verified |
| `tests/tools/test_memory_package_surface_scan.py` | Modify: add the decorator to `test_docstring_sub_module_list_matches_the_directory`. | The def globs `PACKAGE_DIR` (`:20`) against the live package directory, and the module carries no marker at all. | REQ-006; AC-2 | `tests/tools/test_memory_package_surface_scan.py:20` and `:46` (checked in Step 3) | itself | Verified |
| `tests/tools/test_no_compatibility_policy_gate.py` | Modify: add the decorator to `test_no_legacy_auth_state_in_eventbus`. | The def globs `scripts/eventbus/*.py` from `REPO_ROOT` with no marker, while two other defs in the same module are marked. | REQ-006; AC-2, AC-6 | `tests/tools/test_no_compatibility_policy_gate.py:121` (checked in Step 3) | itself | Verified |
| `tests/rag/test_fts_sync.py` | Modify: add the decorator to `test_no_unsanctioned_direct_chunks_fts_write`. | The def rglobs the repository root for `chunks_fts` write sites against a named allowlist with no marker. | REQ-007; AC-2 | `tests/rag/test_fts_sync.py:344` (checked in Step 3) | itself | Verified |
| `tests/shared/test_mcp_dedup_identity.py` | Modify: add the decorator to `test_resolve_lost_store_and_touch_are_removed`. | The def globs the `mcp_dedup` package directory, which is the live `scripts/shared` directory because `tests/conftest.py:39` puts `scripts/` on `sys.path`. | REQ-007; AC-2 | `tests/shared/test_mcp_dedup_identity.py:298`; `tests/conftest.py:39` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_skill_size.py` | Modify: move the decorator line from the helper `_headroom` to `test_live_repository_passes_with_the_recorded_baseline`, and leave the docstring unchanged. | The decorator gates no collected test, so the module contributes 0 tests to the marker selection while its docstring names a `repo_scan` test that runs unmarked in the filtered run. | REQ-008; AC-3, AC-4 | `tests/tools/test_check_skill_size.py:5-6`, `:189`, `:190`, `:287`, `:288` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.github/workflows/ci.yml` | The unfiltered test step at `:95` and the "All tests run, none deselected" comment at `:90` are the reason marking cannot lose CI coverage. | REQ-003 to REQ-007; AC-5 |
| `tools/run_tests_isolated.py` | `MARKER_EXPRESSION` at `:66` copies the filter string and `:119` passes it into the pytest invocation; both must stay untouched, and the new deselected counts appear only in run output because no `tools/` file parses them. | REQ-001; AC-2 |
| `tools/select_cycle_tests.py` | `MARKER_FILTER` at `:64` is the cycle-scope copy of the same string, and its `:96` comment states that work-item documents are read only by `repo_scan` tests. | REQ-001 |
| `tools/_validation_gate_toolchain.py` | `TOOLCHAIN_MARKER` at `:19` feeds the full-mode pytest gate at `:121`, so the deselected count the gate reports changes without any edit to this file. | REQ-009; AC-7 |
| `tests/tools/test_run_tests_isolated.py` | `:257` asserts `not repo_scan` appears in the CI-parity command — the only pinned reference to the marker — so it must pass unchanged. | REQ-001; AC-7 |
| `tools/check_test_taxonomy.py` | `TAXONOMY_MARKERS` at `:77` shows the taxonomy gate covers `characterization` and `contract` only, which is why no gate enforces this marker and why Phase 9 files the follow-up. | REQ-001; AC-7 |
| `.pre-commit-config.yaml` | Hook entries at `:26`, `:32`, `:38`, `:75`, `:81`, `:123`, `:129` decide which of the named checkers already run outside pytest, the claim the rewritten note must keep true. | REQ-001 |
| `tools/_validation_gate_defs.py` | Gate entries at `:89`, `:96`, `:112`, `:169`, `:185`, `:236`, `:446`, `:608`, `:640` show which checkers run as gates and which four run as neither. | REQ-001 |
| `tools/check_skill_size.py` | `COVERED_PATTERNS` at `:53-55` includes `rules/*.md`, so the rewritten note must stay under the size ceiling it enforces. | REQ-001; AC-1 |
| `tests/tools/test_check_docs_quality.py` | Its 16 synthetic-content defs (`:140-:298`) and its 2 already-marked defs are the exclusion case the boundary must not swallow. | REQ-001; AC-6 |
| `tests/tools/test_manage_workitem_stage.py` | Its 39 `build_parser` defs are the largest rejected group and must stay unmarked. | REQ-001; AC-6 |
| `tests/tools/test_run_validation_gates.py` | Its 13 rejected defs read single named files or build parsers; the file is also the gate-machinery test suite run in Phase 9. | REQ-001; AC-6 |
| `tests/tools/test_check_compat_shims.py` | Its 4 directory-positional defs are the named false positives, and its 2 marked defs (`test_jobs_one_and_two_agree_on_live_corpus`, `test_real_repo_manifest_passes`) show the boundary applied to a checker whose directory is supplied. | REQ-001; AC-6 |
| `tests/tools/test_audit_plan_target_paths.py` | Its main-invoking defs are the other named false positives, each running under a `tmp_path`. | REQ-001; AC-6 |
| `docs/test_audit_report.md` | It quotes the filtered command from a past audit pass and records no marker counts, so it is history this Plan does not rewrite. | REQ-009 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): the `repo_scan` note states the boundary, the placement rule, and the cost
  of a mark, and its checker sentence is illustrative rather than closed; the marker comment at `pyproject.toml:150` says the same;
  and `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` still reports the file under its
  ceiling (HEAD: `11421 B, ceiling 20480 B, headroom 9059 B`).
- `AC-2` (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`): `uv run pytest tests/ -m repo_scan --collect-only -q` reports
  `79/20664 tests collected (20585 deselected)` — the HEAD `42` plus the 36 tests counted in Problem A plus the
  one test `AC-4` moves onto the marked def — and `uv run pytest tests/ -m "not integration and not
  production_paths_allowed and not repo_scan" --collect-only -q` reports
  `20466/20664 tests collected (198 deselected)`. Counts re-derived at `3a32eb083` during the verification pass
  (total 20781 to 20664; the `42` marked selection and the `118 + 42 + 1 = 161` deselection identity unchanged).
- `AC-3` (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`): `rg -c "^\s*@pytest\.mark\.repo_scan" tests/` totals 56 decorator lines in 38
  files (HEAD: 29 lines in 19 files) — 29 plus 27 new marks, with the `tests/tools/test_check_skill_size.py` line
  moved rather than added — and an AST pass over `tests/` finds no decorator on a def that is not a collected test
  def or a test class, and no collected def named in Problem A or Problem B that lacks the marker.
- `AC-4` (`REQ-008`): `uv run pytest tests/tools/test_check_skill_size.py -m repo_scan --collect-only -q`
  reports 1 test collected — `test_live_repository_passes_with_the_recorded_baseline`, the other 26 deselected —
  `uv run pytest tests/tools/test_check_skill_size.py -m "not repo_scan" -q` passes 26 tests, the module's helper
  `_headroom` carries no decorator, and the module docstring quoted in Problem B needs no edit because the marker
  now sits on the def it describes.
- `AC-5` (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`): `uv run pytest tests/ -m repo_scan -p no:randomly -q` passes 79 tests, and the
  documented filtered run reports no failure at all, as it does at HEAD (`20619 passed, 1 skipped, 52 warnings`
  in `307.42s`; see `UNK-03`).
- `AC-6` (`REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`): the excluded defs stay unmarked — the marked counts in
  `tests/tools/test_check_docs_quality.py` (1 class decorator at `:397`, 2 tests),
  `tests/tools/test_check_compat_shims.py` (2 defs), `tests/tools/test_manage_workitem_stage.py` (0), and
  `tests/tools/test_run_validation_gates.py` (0) are unchanged from HEAD, and no def named in Problem D gains a
  decorator.
- `AC-7` (`all`): `uv run python tools/run_validation_gates.py` adds no failure beyond those 17, `uv run python
  tools/check_test_taxonomy.py` reports no findings, and no file under `scripts/` or any `tools/` Python file
  appears in the diff, so `--cov` and `diff-cover` stay skipped and no module-size baseline row moves.
- `AC-8` (`REQ-009`): the change summary records the before-and-after selection counts (`42` to `79` marked
  collected, `161` to `198` deselected in the documented filtered selection), the decorator inventory (`29`
  decorator lines in `19` files to `56` in `38`), and both measured run summaries, including the four checkers
  that have neither a pre-commit hook nor a gate and the coverage that replaces their local run.

## Tests
- `REQ-003` to `REQ-007` — selection contract: the before-and-after counts of
  `uv run pytest tests/ -m repo_scan --collect-only -q` and of the documented filter command, recorded in the
  change summary; no new test file is required because no assertion changes.
- `REQ-003` to `REQ-007` — the marked set runs green in its own selection:
  `uv run pytest tests/ -m repo_scan -p no:randomly -q`.
- `REQ-008` — the relocated marker case: `uv run pytest tests/tools/test_check_skill_size.py -m "not repo_scan"
  -q` (26 tests) and the two collect-only checks in `AC-4`.
- `REQ-001`, `REQ-002` — rule and config text: `uv run python tools/check_skill_size.py`, `uv run python
  tools/check_skills_references.py`, and `uv run python tools/detect_stale_references.py`.
- Exclusion guard (`AC-6`): `uv run pytest tests/tools/test_check_docs_quality.py
  tests/tools/test_manage_workitem_stage.py tests/tools/test_run_validation_gates.py
  tests/tools/test_check_compat_shims.py -q` passes inside the filtered run, proving those defs were not marked.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"`
  plus `-m repo_scan`, per `rules/toolchain.md` section 6, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`rules/toolchain.md` section 6 is the documentation surface: the rewritten `repo_scan` note (`REQ-001`) is the
boundary record, and the measured counts land in the change summary. `pyproject.toml`'s marker comment
(`REQ-002`) is the config mirror of the same sentence. No `docs/*.md` update is implied: `docs/00_index.md` has
no task-scope row mapping a `rules/toolchain.md` edit to a document, and `docs/test_audit_report.md` records a
past audit pass whose filter string this Plan does not change. `skills/` files quote only the filter strings,
not the `repo_scan` boundary sentence, so they stay untouched (`Out-of-Scope`).

## Assumptions
- The boundary in Implementation Intent is the recommended option for `UNK-01`, adopted per `memo1.md`'s
  instruction to proceed with the recommended option; the narrower reading and the evidence that would support
  it are recorded in Design, so the decision stays reviewable.
- Marking is coverage-neutral: `.github/workflows/ci.yml:95` runs every test with no `-m` filter, and the 36
  tests remain locally runnable through `-m repo_scan` or a direct path selection.
- The 42 already-marked tests are the precedent that a whole-package inline scan qualifies; the 27 new marks
  extend that precedent rather than inventing a new class of test.
- Recorded history stays literal: `issues/`, `plans/`, `implementations/`, and `docs/test_audit_report.md` keep
  the pre-change counts and quotes because they reproduce runs as executed.
- `tools/known_test_failures_baseline.txt` holds no entry for any of the 27 defs, so no baseline row moves
  (verified by `rg -c` in Step 3).
- Every count in this Plan was re-taken at `7b9016ab3`, after 19 upstream commits landed in two batches
  (`30598669f` and `7b9016ab3`) between the Issue's correction pass and this freeze. Two of them change the
  baseline: the suite total moved from 20785 to 20781 tests, and `876b3a668` pinned `.python-version` at 3.14,
  which is what closed `UNK-03`. Unchanged under the same re-measurement: the 105-def candidate universe, the
  27 def lines, the 36 tests they yield, the 42 marked nodeids, the 29 decorator lines in 19 files, the
  `118 + 42 + 1 = 161` deselection identity, the `rules/toolchain.md` size-gate figures, and
  `Contracts: 10 kept, 0 broken`.
- The `check_plan_target_overlaps.py` finding on `rules/toolchain.md` (this Plan and the benchmark group filter
  Plan, `taudit003`, both Frozen) is compatible, matching that Plan's own judgement: `taudit003` owns the three
  documented `-m` filter strings and adds a benchmark note, while this Plan edits only the `repo_scan` note
  sentence in the same section and names no filter string as a target row. No ordering is needed for
  correctness. If `taudit003` lands first, its added lines shift every `rules/toolchain.md` citation in this Plan
  and its `and not benchmark` term deselects 45 more tests, so the `AC-2` selection counts and the
  `rules/toolchain.md` line numbers are re-derived in Phase 1 rather than carried from this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Needs confirmation: how wide the marker boundary is. The Issue's written rule ("scan the whole repository with a checker") reads both as "invokes a `tools/` checker with no path argument" and as "reads the live repository tree, checker or not". The two readings mark 10 defs versus 27. | No ADR, governance record, or `rules/` sentence states the intended scope; `b6d11725a`, `37a44a9bd`, and `904a534fe` each record only what they added, never the rule behind it. | Proceed with the recommended option — the wider boundary in Implementation Intent — and state it in `rules/toolchain.md` (`REQ-001`). Reasons: the marked set already contains whole-package walks that call no checker (`tests/agent/repository_context/test_loader.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `tests/mcp_servers/github/test_service_security.py`), the exclusions are written down so the 85 rejected defs are governed rather than ignored, and CI coverage is identical under both readings. If the owner chooses the narrow reading, `REQ-006` and `REQ-007` are dropped, `REQ-003` shrinks to the checker-invocation group, and the note records the narrower clause; the decorator relocation (`REQ-008`) stands either way. | False |
| UNK-02 | Needs confirmation: whether the checker list in the same sentence should name every checker with marked defs or become illustrative. The named six omit at least seven checkers that have marked defs, and four checkers the Problem A defs exercise have neither a hook nor a gate. | No repository record states which checkers the sentence is meant to enumerate; `tools/_validation_gate_defs.py` and `.pre-commit-config.yaml` record coverage, not intent. | Proceed with the recommended option — reword the list as illustrative and name the marker as the source of truth (`REQ-001`) — because an exhaustive list is stale the moment a checker is added, which is how Problem C arose. The four uncovered checkers are named in the Problem C text and handed to the Phase 9 follow-up Issue as coverage evidence. | False |
| UNK-03 | Resolved upstream, not by this Plan: `aab8774d2` added `.python-version` containing `3.13` while this host resolves 3.14, so 17 `tests/deploy/` tests failed at HEAD `7eae6d016` because the curated child environment at `tests/deploy/test_setup_services_eventbus.py:146-147` passes only `PATH` and `HOME` and `uv run` inside them reported `error: No interpreter found for Python 3.13 in search path or managed installations`. Upstream 876b3a668 moved both pins (`.python-version`, and `requires-python` and `python_version` in `pyproject.toml`) to 3.14, and the filtered run at `7b9016ab3` reports no failure, so no Issue and no baseline entry is needed. | None left: the failure mode no longer reproduces at HEAD, and the 12 skipped tests in the unfiltered run belong to the deselected groups, not to this cause. | Record the resolution here and in the cycle report; `AC-5` and `AC-7` now read as "no failure", and no command in this Plan needs a `UV_PYTHON` override. | False |
| UNK-04 | Needs confirmation: whether a gate should enforce the boundary. Nothing pins the marked set today, so the corrected set can drift again. | `tools/check_test_taxonomy.py`'s `TAXONOMY_MARKERS` at `:77` governs `characterization` and `contract` only, and `tools/test_taxonomy_baseline.txt` records counts for those two markers, not for `repo_scan`. | Proceed with the recommended option — file one follow-up Issue in Phase 9 for a `tools/check_test_taxonomy.py` rule that reports an unmarked live-reading def and a decorator that gates no collected def — and keep enforcement out of this Plan, which changes markers and rule text only. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Medium: it is the only written statement of the marker boundary, and every documented local run and the full-mode gate interpret it | 21 | High (98% single author) | not applicable (not rsynced) |
| `pyproject.toml` | Modify | Medium: it is the config-level statement of the marker, and `deploy/deploy.sh:71` copies the file to /opt/llm/pyproject.toml | 13 | High (96% single author) | not applicable (not rsynced) |
| `tests/audit_store/test_package_contract.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_route_registry.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_input_schema_source.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_runtime_tool.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_require_auth_token.py` | Modify | Low: one decorator line on a def whose parametrize globs the live tree at collection time, so the module's 10 tests leave the documented filtered run | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_adr_authority.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_canonical_document_prose.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_skills_references.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_tool_descriptions_sync.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_generate_reference_table.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_inprocess_checks.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_removed_rag_config_fields.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_adr_structure.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_docs_structure.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_needs_confirmation_inventory.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_memory_package_surface_scan.py` | Modify | Low: one decorator line on the module's only live def; the module gains its first marked test | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_no_compatibility_policy_gate.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_fts_sync.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup_identity.py` | Modify | Low: one decorator line per marked def in one test module; no assertion, fixture, or production change | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_skill_size.py` | Modify | Low: one decorator line moves, so 1 of the module's 27 tests leaves the documented filtered run and 26 stay | 2 | High (100% single author) | not applicable (rsynced) |

## Design
Path B analyses (all re-measured at `7b9016ab3`).

- Architecture analysis. The change set is 2 rule or config line edits, 28 added decorator lines, and 1
  deleted decorator line in 23 test modules; no file under `scripts/` and no `tools/` Python file is edited, so no import edge is added, removed,
  or redirected. `uv run lint-imports` at HEAD reports `Contracts: 10 kept, 0 broken`, and the import-layer
  contract in `skills/DESIGN.md` is untouched. The 23 modules already import the checkers and the `scripts/`
  packages they scan (for example `tests/shared/test_mcp_dedup_identity.py:31-32` imports the `mcp_dedup` store
  family that `tests/conftest.py:39` makes importable by putting `scripts/` on `sys.path`), so a decorator adds
  no import and no new import cycle is possible. Decision: mark per def, never per module, because 6 of the 23
  modules contain marked defs, newly marked defs, and permanently unmarked defs at the same time
  (`tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_generate_reference_table.py`,
  `tests/tools/test_check_docs_structure.py`, `tests/tools/test_no_compatibility_policy_gate.py`,
  `tests/tools/test_check_skill_size.py`, `tests/tools/test_check_canonical_document_prose.py`); a module
  `pytestmark` would mark defs the boundary rejects. `tests/mcp_servers/mdq/test_mdq_rag_boundary.py:34` shows
  `pytestmark` is legal where every def qualifies, which is not the case in this Plan's targets.
- Dependency graphing. Four filter holders and one unfiltered consumer read the marked set: the two documented
  commands at `rules/toolchain.md:98` and `:139`, the coverage command at `tox.ini:26`, the three constants
  (`tools/run_tests_isolated.py:66`, `tools/select_cycle_tests.py:64`,
  `tools/_validation_gate_toolchain.py:19`, the last feeding the pytest gate at
  `tools/_validation_gate_toolchain.py:121`), and the CI test step at `.github/workflows/ci.yml:95`, which
  applies no filter. Marking 27 defs changes the numbers those five consumers report without editing any of them,
  No `tools/` file parses the deselected counts, so the new counts must be recorded in the change summary rather
  than pinned in code. Nothing in the repository asserts the marked set:
  `tests/tools/test_run_tests_isolated.py:257` asserts only that the string `not repo_scan` appears in the
  CI-parity command, which this Plan leaves intact. Decision: no new pinning test in this Plan — pinning a count
  in a test would create the stale-claim failure mode this repository's rules name, so enforcement is filed as
  the `UNK-04` follow-up Issue instead.
- Historical analysis. The marker and its rule were introduced by three commits that never wrote the boundary:
  `b6d11725a` (chore(pytest): register the repo_scan marker) is one added line in `pyproject.toml`;
  `904a534fe` (test: mark whole-repository scan tests with repo_scan) is 8 decorator lines in
  `tests/tools/test_check_compat_shims.py`, `tests/tools/test_check_docs_quality.py`, and
  `tests/tools/test_no_compatibility_policy_gate.py`; `37a44a9bd` (docs(toolchain): exclude repo_scan from local
  full-suite runs) wrote the rule sentence four commits later and edited `rules/toolchain.md` plus three skill
  files. Every later mark rode along in an unrelated feature commit — `c33ea48b8`, `1e916038e`, `c4ec52349`,
  `f16ffc975`, `27ef8a914`, `5d6f80e09`, `dadec5300`, `b3966d3ed`, `fb3821f95`, `a0fe39b21`, `e8e03201f` — so no
  commit records a marking decision. That is the root cause of Problem A and Problem C: membership was decided
  per feature, and the rule sentence was written after the fact as a description rather than a boundary. The same
  history explains Problem B: `1e916038e` (feat(tools): add the pipeline instruction size budget) introduced
  `tests/tools/test_check_skill_size.py` and placed the decorator on the helper it was thinking about.
  `Churn (30d)` and `Bus Factor` come from `uv run python tools/fill_affected_areas.py` on this Plan;
  `rules/toolchain.md` is the highest-churn target at 21 commits in 30 days and `pyproject.toml` at 13, which is
  why Phase 1 re-verifies their citations at implementation time.
- Operational dependency inspection. No dependency is added or upgraded, so `pip-audit`: N/A. No service, port,
   or DB file is touched: the change edits test decorators and rule text only. `deploy.sh` rsyncs `tests/`
   (`deploy/deploy.sh:204-209`) and copies `pyproject.toml` (`deploy/deploy.sh:71`), so the 23 decorated
   modules and the marker comment reach /opt/llm/ as files, while `rules/` is not copied and the rewritten
   note stays repository-side. No service restart is implied. Every command in this Plan runs with
  `.python-version` pins 3.14 at HEAD, so no `UV_PYTHON` override is needed (`UNK-03` resolved).
  `tools/check_skill_size.py`'s `COVERED_PATTERNS` (`tools/check_skill_size.py:53-55`) includes `rules/*.md`, so
  the rewritten note is size-gated: HEAD reports `11421 B, ceiling 20480 B (limit), headroom 9059 B` for
  `rules/toolchain.md`, which bounds the note's growth. No `tests/` size gate exists —
  `tools/check_module_size.py` covers no `tests/` path — so 28 added decorator lines cannot trip a size gate.
  `.benchmarks/` and `tools/known_test_failures_baseline.txt` are outside the change (no baseline row names any of
  the 27 defs, verified in Phase 1).
- Persisted schema check: N/A — no DDL, schema version, or migration is touched.
- Decision analysis for `UNK-01` (boundary width), with the recommended option adopted. Option (a), chosen: the
  two-clause boundary in Implementation Intent, which marks 27 defs. Option (b): the narrow reading that only a
  no-argument `tools/` checker call qualifies, which marks 10. Evidence for (a): the already-marked set contains
  whole-package walks that call no checker — `tests/agent/repository_context/test_loader.py` (2 tests),
  `tests/agent/workflow/test_no_workflow_bypass.py`, `tests/mcp_servers/github/test_service_security.py`,
  `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (13 tests), `tests/shared/test_route_resolver.py` — so the
  existing precedent is tree access, not checker invocation; the 27 defs are the same shape as that precedent;
  and CI coverage is identical under both readings (`.github/workflows/ci.yml:95` runs everything), so the choice
  only decides what a contributor can select locally. Evidence for (b): the rule sentence says "with a checker",
  and a narrower marker is easier for a future gate to test. Cost of (a) that (b) avoids: 36 more tests leave the
  documented local run, adding 36 tests to `-m repo_scan` runs, and the boundary must state its exclusions
  precisely or the next contributor marks the 85 rejected defs. If the owner chooses (b), `REQ-006` and `REQ-007`
  drop, `REQ-003` shrinks to the checker-invocation group, and `REQ-004` stays because collection-time `glob`
  evaluation is a checker-free live read that (b) cannot select; `REQ-008` and `REQ-001`'s boundary structure
  stand either way.
- Decision analysis for `UNK-02` (the checker list), with the recommended option adopted. Option (a), chosen:
  reword the list as illustrative and name the marker as the source of truth. Option (b): enumerate every checker
  that has a marked def. Evidence for (a): the current six-name list already omits at least seven checkers with
  marked defs (`check_skill_size`, `check_docs_consistency`, `workitem_markdown`, `removed_memory_surface_scan`,
  `command_error_kind_scan`, `no_eventbus_jsonl_paths`, `check_config_comment_length`), and the repository grows
  new checkers (`check_canonical_document_prose`, `check_adr_authority`, and `check_adr_structure` all have live
  defs and are absent from the list), so an exhaustive list is stale at the next addition. Evidence for (b): the
  sentence's claim that "the same checkers run as pre-commit hooks or gates" is checkable only against a closed
  list. Cost of (a) that (b) avoids: the sentence loses its enumeration as a coverage check, so the four checkers
  with neither a hook nor a gate — `check_canonical_document_prose`, `memory_package_surface_scan`,
  `no_compatibility_policy_gate`, and the in-process runner exercised by `tests/tools/test_inprocess_checks.py`
  (no `rg -n` match for any of the four names in `.pre-commit-config.yaml` or `tools/_validation_gate_defs.py`) —
  must be handed to the Phase 9 follow-up Issue as coverage evidence instead of being caught by the note. The
  rewritten sentence keeps the hook-or-gate claim only for the illustrative names it keeps, so it stays true.
- Decision analysis for `UNK-04` (enforcement), with the recommended option adopted: file one follow-up Issue for
  a `tools/check_test_taxonomy.py` rule and keep this Plan free of gate code. Evidence: `TAXONOMY_MARKERS`
  (`tools/check_test_taxonomy.py:77`) governs `characterization` and `contract` only, and
  `tools/test_taxonomy_baseline.txt` records counts for those two markers, so a `repo_scan` rule is new gate
  surface that needs its own baseline and CI-parity design. Cost of deferring: the corrected set can drift again,
  which is exactly how Problem A grew.
- Rule-text placement. The boundary replaces the current sentence inside the existing `repo_scan` note at
  `rules/toolchain.md:120`, keeping the note's existing order — what the marker labels, who deselects it, who
  runs it anyway, when to select it, the illustrative checker names — and adding the placement rule, the
  documented-exception clause naming `tests/tools/test_check_skill_size.py`, and the measured cost of a mark in
  the same note. The two documented commands at `:98` and `:139` keep their `-m` strings, which this Plan does
  not edit. Correction from the verification pass at `3a32eb083`: the `taudit003` benchmark group filter Plan is
  Frozen and archived but not yet landed — neither command carries an `and not benchmark` term at that HEAD — so
  if `taudit003` lands first, its added lines shift every `rules/toolchain.md` citation in this Plan and its
  `and not benchmark` term deselects more tests; Phase 1 re-derives the AC-2 counts either way.

## Implementation steps
1. **Phase 1: Baseline and decision capture**
   - [x] Re-verify every line citation in this Plan against the then-current HEAD (`git rev-parse --short HEAD`),
      starting with the `repo_scan` note and the two documented commands in `rules/toolchain.md` because that file
      is the highest-churn target in this Plan (all target rows; REQ-001).
   - [x] Re-record the four HEAD measurements this Plan quotes — the full collect total, the `-m repo_scan`
      selection, the documented filtered selection, and the decorator-line inventory — against that HEAD, and
      re-run the candidate pass that produced the 27-def list to confirm no new live-reading def appeared
      (all target rows; REQ-009).
   - [x] Confirm `tools/known_test_failures_baseline.txt` names none of the 27 defs, and confirm the recorded
      recommended options for `UNK-01`, `UNK-02`, and `UNK-04` are still the ones the owner accepts before editing
      any rule text (all target rows; REQ-001).
2. **Phase 2: Boundary rule text and marker comment**
   - [x] Rewrite the section 6 `repo_scan` note with the two inclusion clauses, the two exclusions, the placement
      rule, the measured cost of a mark, and an illustrative checker list (REQ-001; `rules/toolchain.md`).
   - [x] Extend the `repo_scan` marker comment so the config states the same boundary as the rule (REQ-002;
      `pyproject.toml`).
   - [x] Confirm the rewritten `rules/toolchain.md` stays under the `check_skill_size` ceiling and that the two
      documented commands keep their `-m` strings byte-identical (REQ-001; `rules/toolchain.md`).
3. **Phase 3: Inline package and shipped-source scan markers**
   - [x] Add the decorator to `test_no_module_imports_a_forbidden_package` in `TestPackageImports` (REQ-003;
      `tests/audit_store/test_package_contract.py`).
   - [x] Add the decorator to `test_registered_route_function_names_are_unique_in_package` (REQ-003;
      `tests/eventbus/test_eventbus_route_registry.py`).
   - [x] Add the decorator to `test_mcp_servers_never_reference_the_removed_dedup_loader` (REQ-003;
      `tests/mcp_servers/test_config_isolation_import.py`).
   - [x] Add the decorator to `test_shipped_tools_modules_follow_the_rule` and `test_scan_imports_no_server_module`
      (REQ-003; `tests/mcp_servers/test_input_schema_source.py`).
   - [x] Add the decorator to `test_all_server_app_modules_are_importable` in `TestAppModuleImportability`
      (REQ-003; `tests/mcp_servers/test_mcp_server_base.py`).
   - [x] Add the decorator to `test_scripts_do_not_import_the_fixture_builder` (REQ-003;
      `tests/shared/test_runtime_tool.py`).
4. **Phase 4: Collection-time parametrized scan marker**
   - [x] Add the decorator to `test_every_server_routes_through_shared_enforcement_point`, whose `parametrize`
      decorator evaluates a `glob.glob` of the live tree, and confirm the module contributes 10 tests to the marked
      selection and none to the filtered run (REQ-004; `tests/mcp_servers/test_require_auth_token.py`).
5. **Phase 5: No-argument checker and checker-component invocation markers**
   - [x] Add the decorator to `test_live_status_validation_passes` and `test_live_eventbus_assertion_passes`
      (REQ-005; `tests/tools/test_adr_authority.py`).
   - [x] Add the decorator to `test_current_docs_have_no_benign_false_positives`, leaving the five
      `load_registry()` defs unmarked (REQ-005; `tests/tools/test_check_canonical_document_prose.py`).
   - [x] Add the decorator to `test_the_extractor_agrees_with_the_real_owner` without touching the defs the module
      already marks (REQ-005; `tests/tools/test_check_docs_consistency_checks.py`).
   - [x] Add the decorator to `test_repository_tree_has_no_reference_issue` and
      `test_repository_cards_have_no_card_finding` (REQ-005; `tests/tools/test_check_skills_references.py`).
   - [x] Add the decorator to `test_repository_configuration_has_no_dangling_references` and
      `test_every_current_tool_passes_the_naming_check` (REQ-005;
      `tests/tools/test_check_tool_descriptions_sync.py`).
   - [x] Add the decorator to `test_existing_generators_unaffected` (REQ-005;
      `tests/tools/test_generate_reference_table.py`).
   - [x] Add the decorator to `test_a_passing_document_and_a_missing_procedure_exit_like_the_subprocess`
      (REQ-005; `tests/tools/test_inprocess_checks.py`).
6. **Phase 6: Live directory and governance enumeration markers**
   - [x] Add the decorator to `test_no_packaged_sqlite_vec_path_in_scripts_or_tools` (REQ-006;
      `tests/rag/test_removed_rag_config_fields.py`).
   - [x] Add the decorator to `test_every_real_adr_file_matches` and
      `test_current_repository_has_no_identifier_and_no_finding` (REQ-006;
      `tests/tools/test_check_adr_structure.py`).
   - [x] Add the decorator to `test_real_adr_files_give_unique_ids`, leaving the `tmp_path` def at `:761` unmarked
      (REQ-006; `tests/tools/test_check_docs_structure.py`).
   - [x] Add the decorator to `test_current_governance_filenames_are_covered` (REQ-006;
      `tests/tools/test_check_needs_confirmation_inventory.py`).
   - [x] Add the decorator to `test_docstring_sub_module_list_matches_the_directory`, the module's only live def
      (REQ-006; `tests/tools/test_memory_package_surface_scan.py`).
   - [x] Add the decorator to `test_no_legacy_auth_state_in_eventbus`, leaving the two already-marked defs as they
      are (REQ-006; `tests/tools/test_no_compatibility_policy_gate.py`).
7. **Phase 7: Import-resolved fixed-subtree markers**
   - [x] Add the decorator to `test_no_unsanctioned_direct_chunks_fts_write` (REQ-007; `tests/rag/test_fts_sync.py`).
   - [x] Add the decorator to `test_resolve_lost_store_and_touch_are_removed`, which reaches the live `scripts/shared`
      directory through the imported package's own file path (REQ-007; `tests/shared/test_mcp_dedup_identity.py`).
8. **Phase 8: Misplaced decorator relocation**
   - [x] Remove the decorator line that gates the private helper `_headroom` and add the decorator to the live
      scan def the module docstring names, leaving the docstring and the helper text unchanged (REQ-008;
      `tests/tools/test_check_skill_size.py`).
   - [x] Confirm the module now contributes exactly 1 marked test and 26 unmarked tests, which is the check in
      `AC-4` (REQ-008; `tests/tools/test_check_skill_size.py`).
9. **Phase 9: Measurement, exclusion guard, and follow-up**
   - [x] Run the two selection commands and the marked-selection run named in Validation plan, and record the
      before-and-after counts, the decorator inventory, and both run summaries in the change summary (REQ-009;
      `rules/toolchain.md`).
   - [x] Run the four exclusion-guard modules named in Tests and confirm their marked counts are unchanged from
      HEAD — 2 tests, 2 defs, 0, and 0 — so no def named in Problem D gained a decorator (REQ-001 to REQ-008;
      `tests/tools/test_check_skill_size.py`).
   - [x] Run the documented filtered full suite and `uv run python tools/run_validation_gates.py --full`, and
      confirm no failure at all (HEAD baseline `20619 passed, 1 skipped, 52 warnings` in `307.42s`; all target
      rows; `tests/tools/test_check_skill_size.py`).
   - [x] File one follow-up Issue for a `repo_scan` rule in `tools/check_test_taxonomy.py` — an unmarked
      live-reading def and a decorator that gates no collected def — carrying the four hook-and-gate-uncovered
      checkers named in Problem C as its coverage evidence, and record it in Work Items Created (`UNK-04`;
      `tests/tools/test_check_skill_size.py`).

### Release units
**Unit**: marker-boundary set | **Phases**: 2, 3, 4, 5, 6, 7, 8 | **Reason**: the note rewritten in Phase 2 states a boundary every marked def satisfies and every excluded def fails, and AC-2 and AC-3 measure the marked set as a whole (79 collected, 56 decorator lines in 38 files), so a partial landing leaves the rule describing a set the tree does not have; Phases 1 and 9 validate alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/toolchain.md` | Rule text: selection counts before and after, and the size gate on the rewritten note | `uv run pytest tests/ -m repo_scan --collect-only -q`; `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" --collect-only -q`; `uv run python tools/check_skill_size.py` | `42/20664 (20622 deselected)` becomes `79/20664 (20585 deselected)`; `20503/20664 (161 deselected)` becomes `20466/20664 (198 deselected)`; the size gate reports no finding | at plan time (`7b9016ab3`): `42/20781 (20739 deselected)`; `20620/20781 (161 deselected)`; re-measured at `3a32eb083`: `42/20664 (20622 deselected)`; `20503/20664 (161 deselected)`; `rules/toolchain.md: 11421 B, ceiling 20480 B, headroom 9059 B` (unchanged at both) |
| `pyproject.toml` | Config text parity with the rule, and no `addopts` change | `rg -n "repo_scan" pyproject.toml`; `rg -n "^addopts" pyproject.toml` | the marker comment states the boundary; `addopts` stays `--tb=short` with no `-m` filter | `pyproject.toml:150` comment "tests that scan the whole repository"; `addopts = "--tb=short"` at `:146` (verified at `3a32eb083`; plan-time citations were `:149`/`:145`) |
| 22 marked test modules | Selection contract per module: the newly marked def appears in the marked selection and disappears from the filtered selection | `uv run pytest tests/ -m repo_scan --collect-only -q` compared with /tmp/opencode/taudit001_final_marks.txt | all 27 defs appear, yielding 36 additional nodeids and no other change | 42 collected nodeids in /tmp/opencode/collect_repo_scan.txt |
| `tests/tools/test_check_skill_size.py` | Decorator relocation: the module splits 1 marked and 26 unmarked tests | `uv run pytest tests/tools/test_check_skill_size.py -m "not repo_scan" -q`; `uv run pytest tests/tools/test_check_skill_size.py -m repo_scan --collect-only -q` | 26 tests pass unmarked; the marked selection reports 1 collected and 26 deselected | 27 collected tests; `-m repo_scan --collect-only` reports 0 collected and 27 deselected while 1 decorator line exists |
| Exclusion-guard modules | Negative guard: the rejected defs stay unmarked | `uv run pytest tests/tools/test_check_docs_quality.py tests/tools/test_manage_workitem_stage.py tests/tools/test_run_validation_gates.py tests/tools/test_check_compat_shims.py -q -m repo_scan --collect-only -q` | the four modules contribute 4 marked nodeids total, the same as at HEAD, and 0 from the rejected-def modules | 2 marked defs each in the two guard modules, 0 in the other two |
| whole suite | Full gate mode once at the end of the Plan's diff | `uv run python tools/run_validation_gates.py --full`; `uv run python tools/check_test_taxonomy.py`; `uv run lint-imports` | no failure; no taxonomy finding; `Contracts: 10 kept, 0 broken` | HEAD gate run reports no failure; taxonomy check reports no findings; `Contracts: 10 kept, 0 broken` |
| whole suite | Wall-time cost of the newly marked 36 tests inside the documented run | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` before and after the diff, same session | the post-change run deselects 37 more tests; the wall-time change is recorded, not asserted | filtered: `20619 passed, 1 skipped, 52 warnings in 307.42s`; unfiltered: `20769 passed, 12 skipped, 52 warnings in 348.44s`; `-m repo_scan` alone: `42 passed, 4 warnings in 43.26s` |

## Risks
- **Risk**: marking 36 live-reading tests removes them from every documented local full run, so a contributor
  editing a checker could stop running the tests that pin its live behavior. → **Mitigation**: `AC-5` runs the
  marked selection green as its own step, the rewritten note names `-m repo_scan` as the selection to run when a
  checker changes, and `.github/workflows/ci.yml:95` keeps running every test unfiltered.
- **Risk**: over-marking. The boundary's wording could sweep in a def whose tree is fixture-built — the 16 synthetic
  defs in `tests/tools/test_check_docs_quality.py`, the 39 `build_parser` defs in
  `tests/tools/test_manage_workitem_stage.py`, the 13 rejected defs in `tests/tools/test_run_validation_gates.py`,
  and the 7 named false positives. → **Mitigation**: `AC-6` is written as a count guard on those four modules
  (2 tests, 2 defs, 0, and 0 unchanged) and the exclusion clauses are part of the rule text, so a later reader can
  see why each stays unmarked.
- **Risk**: line citations in this Plan shift before the change lands, because `rules/toolchain.md` is the
  highest-churn target (21 commits in 30 days) and the frozen `taudit003` Plan edits the same section's commands. →
  **Mitigation**: Phase 1 re-verifies every citation at the then-current HEAD; the two Plans edit different lines
  (`:120` versus `:98` and `:139`), and if the note has already moved the implementation stops and reports before
  editing.
- **Risk**: decorator placement could mark more than intended if a target def sits inside a class that already
  carries a class-level decorator, or if a module-level `pytestmark` is added instead of per-def decorators. →
  **Mitigation**: `AC-3` asserts the exact totals (56 decorator lines in 38 files) and an AST pass that finds no
  decorator on a non-collected def, and the Design records per-def placement as the rule because 6 target modules
  mix marked and permanently unmarked defs.
- **Risk**: the rewritten note could push `rules/toolchain.md` past the size ceiling the `check_skill_size` gate
  enforces, which would fail the gate that this Plan must report as passing. → **Mitigation**: the note replaces one
  sentence rather than appending a section, the headroom at HEAD is `9059 B`, and Phase 2 runs the size gate before
  Phase 3 starts.
- **Risk**: the corrected set can drift back, because nothing pins it: `tools/check_test_taxonomy.py`'s
  `TAXONOMY_MARKERS` governs only `characterization` and `contract`. → **Mitigation**: Phase 9 files the `UNK-04`
  follow-up Issue with the four hook-and-gate-uncovered checkers as evidence, and this Plan's change summary records
  the counts the follow-up gate will assert.

## Execution Status

### Verification Record
Adversarial verification pass at `3a32eb083` (2026-12-25), one day after freeze:

- All 29 def citations re-checked against the tree: 28 exact, 1 shifted —
  `tests/mcp_servers/test_mcp_server_base.py` `test_all_server_app_modules_are_importable` moved `:387` to `:356`
  (upstream batch; the def body, the live `scripts/mcp_servers/**/*server.py` glob, and the absence of any marker
  are unchanged). Citations corrected inline in Problem A and the target table.
- `pyproject.toml` marker comment moved `:149` to `:150` (`addopts` `:145` to `:146`); corrected in Scope,
  Background, REQ-002, AC-1, the target table, and the Validation plan.
- Decorator inventory re-measured: 29 decorator lines in 19 files — identical to plan time. The misplaced
  decorator state is unchanged: `@pytest.mark.repo_scan` on `_headroom` at `tests/tools/test_check_skill_size.py:189`,
  the live def `test_live_repository_passes_with_the_recorded_baseline` at `:287` unmarked; the module collects 27
  tests and `-m repo_scan --collect-only` reports 0 collected / 27 deselected.
- Selection counts re-derived at `3a32eb083`: total 20664 (plan time 20781); `-m repo_scan` collects 42
  (unchanged); documented filter deselects 161 (`118 integration + 42 repo_scan + 1 production_paths_allowed`,
  identity holds). AC-2 and the Validation plan updated to the re-derived post-change expectations
  (`79/20664` marked; `20466/20664 (198 deselected)` filtered).
- Exclusion guards re-measured: `test_check_docs_quality.py` class decorator at `:397` (2 tests),
  `test_check_compat_shims.py` 2 defs (`:925`, `:1707`), `test_manage_workitem_stage.py` 0,
  `test_run_validation_gates.py` 0 — all unchanged from plan time.
- `tools/known_test_failures_baseline.txt` holds zero entries (comments only) — the Assumption holds.
- All Reference File citations re-checked: `rules/toolchain.md:98/:120/:139` unchanged; the three filter
  constants, `tests/conftest.py:39`, `tools/check_skills_references.py:113/:300/:305`,
  `tools/check_tool_descriptions_sync.py:66-67/:75-76`, `.github/workflows/ci.yml` (no `-m` filter; the
  "All tests run, none deselected" comment), and `check_skill_size --headroom rules/toolchain.md`
  (`11421 B, ceiling 20480 B, headroom 9059 B`) all match the plan text.
- One claim corrected: the Design section stated the `taudit003` benchmark Plan "has already extended" the two
  documented commands with `and not benchmark`. At `3a32eb083` that Plan is Frozen and archived but not landed —
  neither command carries the term. Recorded in Design; no ordering impact because this Plan edits neither line.

No blocking factors found. The plan remains valid as frozen, with the citation and count corrections above.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Baseline and decision capture | Completed | — | 20261225-123350 | Baseline re-derived at 3a32eb083: total 20664, marked 42/20664, filtered 20466/20664 at pre-change tree; decorator inventory 29 lines / 19 files; UNK-01/02/04 recommended options adopted (Verification Record) |
| 2 | Phase 2: Boundary rule text and marker comment | Completed | — | 20261225-123042 |  |
| 3 | Phase 3: Inline package and shipped-source scan markers | Completed | — | 20261225-123042 |  |
| 4 | Phase 4: Collection-time parametrized scan marker | Completed | — | 20261225-123042 |  |
| 5 | Phase 5: No-argument checker and checker-component invocation markers | Completed | — | 20261225-123042 |  |
| 6 | Phase 6: Live directory and governance enumeration markers | Completed | — | 20261225-123042 |  |
| 7 | Phase 7: Import-resolved fixed-subtree markers | Completed | — | 20261225-123042 |  |
| 8 | Phase 8: Misplaced decorator relocation | Completed | — | 20261225-123042 |  |
| 9 | Phase 9: Measurement, exclusion guard, and follow-up | Completed | — | 20261225-123350 | Marked 79/20664 (20585 deselected); filtered 20466/20664 (198 deselected); inventory 56 lines / 38 files; exclusion guards 4 marked nodeids (2+2+0+0) unchanged; filtered suite 20455 passed, 10 failed, 1 skipped in 291.98s — the 10 failures are the recorded pre-existing baseline (7 tests/deploy database_unavailable env + 3 tests/agent/test_tool_runner, same database_unavailable mode; none in changed modules; owner decision from mcpsrv007: env/upstream failures are warnings, no /opt/llm redeploy); follow-up Issue filed: issues/20261225-123350_taxyrule001_repo-scan-taxonomy-rule.md |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-112050_01_rules_toolchain.md.md | 1,2,9 | Procedure | Completed | — | — |
| implementations/20261225-112050_02_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-112050_03_tests_audit_store_test_package_contract.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-112050_04_tests_eventbus_test_eventbus_route_registry.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-112050_05_tests_mcp_servers_test_config_isolation_import.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-112050_06_tests_mcp_servers_test_input_schema_source.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-112050_07_tests_mcp_servers_test_mcp_server_base.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-112050_08_tests_shared_test_runtime_tool.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-112050_09_tests_mcp_servers_test_require_auth_token.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-112050_10_tests_tools_test_adr_authority.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_11_tests_tools_test_check_canonical_document_prose.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_12_tests_tools_test_check_docs_consistency_checks.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_13_tests_tools_test_check_skills_references.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_14_tests_tools_test_check_tool_descriptions_sync.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_15_tests_tools_test_generate_reference_table.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_16_tests_tools_test_inprocess_checks.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-112050_17_tests_rag_test_removed_rag_config_fields.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-112050_18_tests_tools_test_check_adr_structure.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-112050_19_tests_tools_test_check_docs_structure.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-112050_20_tests_tools_test_check_needs_confirmation_inventory.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-112050_21_tests_tools_test_memory_package_surface_scan.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-112050_22_tests_tools_test_no_compatibility_policy_gate.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-112050_23_tests_rag_test_fts_sync.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-112050_24_tests_shared_test_mcp_dedup_identity.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-112050_25_tests_tools_test_check_skill_size.py.md | 8,9 | Procedure | Completed | — | — |
| issues/20261225-123350_taxyrule001_repo-scan-taxonomy-rule.md | 9 | Issue | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111432_taudit001_repo-scan-marker-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-154209
- **Evidence revision**: 3a32eb08334913cf3de9b5bbe7e0e69c26b2a867
- **Related target files**: `rules/toolchain.md`, `pyproject.toml`, `tests/audit_store/test_package_contract.py`, `tests/eventbus/test_eventbus_route_registry.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/shared/test_runtime_tool.py`, `tests/mcp_servers/test_require_auth_token.py`, `tests/tools/test_adr_authority.py`, `tests/tools/test_check_canonical_document_prose.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tests/tools/test_check_skills_references.py`, `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_generate_reference_table.py`, `tests/tools/test_inprocess_checks.py`, `tests/rag/test_removed_rag_config_fields.py`, `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_docs_structure.py`, `tests/tools/test_check_needs_confirmation_inventory.py`, `tests/tools/test_memory_package_surface_scan.py`, `tests/tools/test_no_compatibility_policy_gate.py`, `tests/rag/test_fts_sync.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/tools/test_check_skill_size.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (first and fourth bullets); Implementation Intent; Problem 3 | `rules/toolchain.md` | 1, 2, 9 | AC-1, AC-3 | `tests/tools/test_run_tests_isolated.py` | Explicit in issue |
| REQ-009 | Constraints (first and second bullets); Acceptance Criteria (third and fourth bullets) | `rules/toolchain.md` | 1, 2, 9 | AC-8 | `tests/tools/test_run_tests_isolated.py` | Explicit in issue |
| REQ-002 | Required Changes (third bullet); Target Files or Areas (`pyproject.toml`) | `pyproject.toml` | 2 | AC-1 | rg -n "repo_scan" pyproject.toml | Explicit in issue |
| REQ-003 | Problem 1 (first group); Target Files or Areas (22-file list) | `tests/audit_store/test_package_contract.py` | 3 | AC-2 | `tests/audit_store/test_package_contract.py` | Explicit in issue |
| REQ-003 | Problem 1 (first group); Target Files or Areas (22-file list) | `tests/eventbus/test_eventbus_route_registry.py` | 3 | AC-2 | `tests/eventbus/test_eventbus_route_registry.py` | Explicit in issue |
| REQ-003 | Problem 1 (first group); Target Files or Areas (22-file list) | `tests/mcp_servers/test_config_isolation_import.py` | 3 | AC-2 | `tests/mcp_servers/test_config_isolation_import.py` | Explicit in issue |
| REQ-003 | Problem 1 (first group); Target Files or Areas (22-file list) | `tests/mcp_servers/test_input_schema_source.py` | 3 | AC-2 | `tests/mcp_servers/test_input_schema_source.py` | Explicit in issue |
| REQ-003 | Problem 1 (first group); Target Files or Areas (22-file list) | `tests/mcp_servers/test_mcp_server_base.py` | 3 | AC-2 | `tests/mcp_servers/test_mcp_server_base.py` | Explicit in issue |
| REQ-003 | Problem 1 (first group); Target Files or Areas (22-file list) | `tests/shared/test_runtime_tool.py` | 3 | AC-2 | `tests/shared/test_runtime_tool.py` | Explicit in issue |
| REQ-004 | Problem 1 (second group) | `tests/mcp_servers/test_require_auth_token.py` | 4 | AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_adr_authority.py` | 5 | AC-2 | `tests/tools/test_adr_authority.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_check_canonical_document_prose.py` | 5 | AC-2 | `tests/tools/test_check_canonical_document_prose.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_check_docs_consistency_checks.py` | 5 | AC-2, AC-6 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_check_skills_references.py` | 5 | AC-2 | `tests/tools/test_check_skills_references.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_check_tool_descriptions_sync.py` | 5 | AC-2 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_generate_reference_table.py` | 5 | AC-2, AC-6 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-005 | Problem 1 (third group) | `tests/tools/test_inprocess_checks.py` | 5 | AC-2 | `tests/tools/test_inprocess_checks.py` | Explicit in issue |
| REQ-006 | Problem 1 (fourth group) | `tests/rag/test_removed_rag_config_fields.py` | 6 | AC-2 | `tests/rag/test_removed_rag_config_fields.py` | Explicit in issue |
| REQ-006 | Problem 1 (fourth group) | `tests/tools/test_check_adr_structure.py` | 6 | AC-2 | `tests/tools/test_check_adr_structure.py` | Explicit in issue |
| REQ-006 | Problem 1 (fourth group) | `tests/tools/test_check_docs_structure.py` | 6 | AC-2, AC-6 | `tests/tools/test_check_docs_structure.py` | Explicit in issue |
| REQ-006 | Problem 1 (fourth group) | `tests/tools/test_check_needs_confirmation_inventory.py` | 6 | AC-2 | `tests/tools/test_check_needs_confirmation_inventory.py` | Explicit in issue |
| REQ-006 | Problem 1 (fourth group) | `tests/tools/test_memory_package_surface_scan.py` | 6 | AC-2 | `tests/tools/test_memory_package_surface_scan.py` | Explicit in issue |
| REQ-006 | Problem 1 (fourth group) | `tests/tools/test_no_compatibility_policy_gate.py` | 6 | AC-2, AC-6 | `tests/tools/test_no_compatibility_policy_gate.py` | Explicit in issue |
| REQ-007 | Problem 1 (fourth group, fixed-subtree scans) | `tests/rag/test_fts_sync.py` | 7 | AC-2 | `tests/rag/test_fts_sync.py` | Explicit in issue |
| REQ-007 | Problem 1 (fourth group, fixed-subtree scans) | `tests/shared/test_mcp_dedup_identity.py` | 7 | AC-2 | `tests/shared/test_mcp_dedup_identity.py` | Explicit in issue |
| REQ-008 | Problem 2; Implementation Intent (placement bullets); Required Changes (second bullet) | `tests/tools/test_check_skill_size.py` | 8, 9 | AC-3, AC-4 | `tests/tools/test_check_skill_size.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-112050 -->
