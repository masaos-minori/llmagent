## Goal
- Retire the public `tools/` scripts that are finished one-shots, together with their tests and description rows, and record a classification with evidence for every unreferenced public tool, so that the inventory shrinks by decision and not by accident. Eight scripts are retired; every other unreferenced script keeps its recorded or newly recorded reason.

## Priority
Low

## Scope
- **In-Scope**:
  - Classify the 51 unreferenced public tools at HEAD `37b0d1e4c` with the rules of the recorded triage (Design, Dispositions).
  - Retire `tools/close_memo3_docs.py` and `tools/apply_gate_docstring_convergence.py` (finished one-shots, no test).
  - Retire the six-member Phase 4 taxonomy family (`tools/apply_phase4_cycle.py`, `tools/close_phase4_cycles.py`, `tools/fix_procedure_records.py`, `tools/build_taxonomy_records.py`, `tools/apply_test_taxonomy_markers.py`, `tools/render_template.py`) with its six test modules.
  - Remove the matching rows of `tools/TOOL_DESCRIPTIONS.md` and update the recorded inventory run in its `Tool lifecycle` section.
  - Correct the stale reason of `run_refactor_validation.py` in `tools/check_tool_descriptions_sync.py`.
- **Out-of-Scope**:
  - Retiring any tool that an earlier triage already dispositioned `keep` (the 13 tools of the `toolinv001` triage; `fix_citation_drift.py` and `fix_procedure_line_citations.py` of the `citetool001` consolidation), unless this Plan shows a changed fact (none found).
  - Retiring the audit conversion driver and decision tools, or the helper modules `tools/_audit_capture_rules.py`, `tools/_audit_capture_views.py`, `tools/_mcp_capture_rules.py`, and `tools/_mcp_capture_shapes.py` (kept by decision D3 of the `toolinv001` triage; its `UNK-02` is still open).
  - Wiring any kept tool into a skill, gate, or hook, and merging live tools (citation tools, Execution Status writers, `generate_*` batch tools, Markdown heading parsers).
  - Changing the rule texts in `rules/pipeline.md` or `AGENTS.md`, and where future one-off scripts are kept.
  - The two failing test groups of the current full suite (filed as issues `mdqcap001` and `ebhealth001`).
- **Dependencies**: N/A: none. The two open Plans do not name a retired tool (one open Plan names `tools/run_refactor_validation.py`, which is kept).

## Background
- `Confirmed by repository evidence` (re-measured at `37b0d1e4c` over the Issue's own corpus: `skills/`, `rules/`, `routing.md`, `AGENTS.md`, `CLAUDE.md`, `prompts/`, `templates/`, `docs/`, CI, pre-commit, `tox.ini`, `pyproject.toml`, `deploy/`, `scripts/`; archived `done/` directories excluded; whole-word match): 134 public tools, 51 named by none of them; 22 of the 51 are named by no file under `tests/`. The Issue states 133, 50, and about 25; the Plan uses the re-measured numbers (checked in Step 2).
- `Confirmed by repository evidence`: the Issue's claim that no tool has been retired under the retirement rule is too strong. `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` already classified 28 unreferenced tools on 2026-12-13, retired 15 finished one-shot scripts, and kept 13 with a recorded reason each. It also wrote the `Tool lifecycle` section of `tools/TOOL_DESCRIPTIONS.md` with a three-stage inventory command. All 13 kept tools are still unreferenced, so they appear in the 51 (checked in Step 2).
- `Confirmed by repository evidence`: `plans/done/20261213-101650_citetool001_consolidate-citation-tools.md` decided to keep `tools/fix_citation_drift.py` and `tools/fix_procedure_line_citations.py` and gave both a test module (checked in Step 2).
- `Confirmed by repository evidence`: the Issue's proposed Group A is partly contradicted. Three of its five tools were dispositioned `keep` by the `toolinv001` triage with a stated reason: `tools/check_db_config_call_sites.py` (durable contract checker), `tools/summarize_pytest_failures.py` (general reporting aid), `tools/sweep_history_comments.py` (unfinished corpus aid). A fourth, `tools/check_import_cycles.py`, is a read-only scan created after that triage (2026-12-17) from repeated verification runs, which is a general aid by the same rule. Only `tools/close_memo3_docs.py` is a finished one-shot (checked in Step 2).
- `Confirmed by repository evidence`: the tools the Issue called "live through other tools" are not candidates, and the check holds: `tools/check_procedures.py` is imported by `tools/_procedure_checks.py`; `tools/check_procedure_line_citations.py` by `tools/_procedure_checks.py`, `tools/_inprocess_checks.py`, and `tools/check_procedures.py`; `tools/view_docs.py` is named by `tools/_docs_index.py` and `tools/_docs_markdown.py`. `tools/run_tests_at_ref.py`, `tools/run_tests_isolated.py`, and `tools/scan_import_graph.py` are no longer unreferenced: commit `65db5dd16` added a test-tool table to `rules/toolchain.md` that names the first two, and the third is named in `docs/` (checked in Step 2).
- `Confirmed by repository evidence`: `tools/check_tool_descriptions_sync.py` says `run_refactor_validation.py` is "referenced by the skills"; no skill, rule, prompt, or doc names it. One open Plan names it, and two test files name it (checked in Step 3).
- `Confirmed by repository evidence`: the retirement rule is now stated twice: `tools/TOOL_DESCRIPTIONS.md` `Tool lifecycle` (a script leaves `tools/` when the Plan of its cycle is archived and the rewritten tree state is verified; restore by `git revert`) and `rules/pipeline.md` "Retiring a tool" (owner-approved change that removes script, tests, description row, and mappings together). The two agree; this Plan applies both and does not edit either (Out-of-Scope).

## Problem
Each retained script adds a row to `tools/TOOL_DESCRIPTIONS.md` (224 KB) and a hit to `tools/find_tool.py`, and a script written for a finished batch can be picked for the wrong job. Eight scripts of the 51 belong to batches whose Plans are archived and whose results are in the tree, so no rule keeps them.

## Reason for Change
The `toolinv001` triage ended with "a later run of the inventory will list [the kept tools] as unreferenced; ... left to the next triage". Nine tools were added after it (the 2026-12-15 to 2026-12-20 batches) and the earlier kept set was never re-examined; this Plan is that next triage. Nothing is failing and no usage is proven, so the priority stays Low.

## Implementation Intent
Classify first, in this Plan's Design table, with the rules of the recorded triage: `R1` a script whose originating Plan or procedure is archived and whose rewritten tree state is verified is retired; `R2` a script whose operation is cycle-scoped or general is kept with its reason; `R3` a thin wrapper is retired. Apply a disposition only where it needs no new decision: the two finished one-shots and the closed Phase 4 family. Everything else keeps its recorded reason. Before the first deletion the maintainer confirms the table, which is the veto surface. The whole retirement is one release unit and one revertable change that removes scripts, tests, and description rows together; the clusters are executed in order (cluster 1, then cluster 2) but validated and committed once.

## Requirements
- `REQ-001`: Every public tool that no file under the Issue's corpus names has a recorded classification with evidence (Design, Dispositions). The 13 `toolinv001` keeps and the two `citetool001` keeps stand unless a changed fact is recorded.
- `REQ-002`: No script is deleted before the maintainer confirms the Dispositions table. Without confirmation the implementation stops and the rows stay `Pending`.
- `REQ-003`: `tools/close_memo3_docs.py` and `tools/apply_gate_docstring_convergence.py` are removed, each with its `tools/TOOL_DESCRIPTIONS.md` row.
- `REQ-004`: The Phase 4 taxonomy family (six scripts) and its six test modules are removed together, with their description rows, in one change.
- `REQ-005`: `tools/TOOL_DESCRIPTIONS.md` loses exactly the rows of the eight retired tools and records the inventory run after the change in its `Tool lifecycle` section; `check_tool_descriptions_sync.py` reports nothing.
- `REQ-006`: Every kept tool is unchanged in source, command line, and exit codes. The only edit outside the removals is the stale `run_refactor_validation.py` reason in `tools/check_tool_descriptions_sync.py`.
- `REQ-007`: After the change no live file names a retired tool; only archived Plans, procedures, Issues, and commit history do.
- `REQ-008`: The change adds no failing test: the failing set of the full default test selection before and after is identical.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/close_memo3_docs.py` | Delete: the script that closed the doc-procedure rows of the finished memo3 batch | Finished one-shot (`R1`): its hard-coded procedure files are all archived, and no live file or test names it | REQ-003 / AC-3 | `tools/close_memo3_docs.py:2-5` docstring "for the current memo3 batch ... four documentation procedures of Plan mcprev006"; `uv run python tools/close_memo3_docs.py --dry-run` answers `ERROR: source file not found` for each `implementations/20261215-101723_*` document; source Plan `plans/done/20261215-095828_mcprev006_own-logical-call-id.md` is archived; names it only `tools/TOOL_DESCRIPTIONS.md` (checked in Step 3) | none (no test file names it) | Verified |
| `tools/apply_gate_docstring_convergence.py` | Delete: the script that converged the posture-gate wrapper docstrings | Finished one-shot (`R1`): the convergence it applies is already in the tree and its Plan is archived | REQ-003 / AC-3 | `tools/apply_gate_docstring_convergence.py:3-5` names `plans/done/20261220-003309_mcpstartrev002_gate-getattr-contract.md`; `--dry-run` over the 11 `scripts/mcp_servers` files that carry the posture-gate wrapper reports `NO-OP` for ten and one finding for `scripts/mcp_servers/server.py` (no wrapper, not one of the ten); no live file or test names it (checked in Step 3) | none (no test file names it) | Verified |
| `tools/close_phase4_cycles.py` | Delete: the closer of the Phase 4 cycles; it imports the three modules below and is imported by nothing | Closed family (`R1`): the Phase 4 taxonomy pass of the MDQ test modules is finished | REQ-004 / AC-4 | `tools/close_phase4_cycles.py:58` and `:61` import `tools.build_taxonomy_records` and `tools.fix_procedure_records`; `tools/scan_change_consumers.py` run once with the eight seeds lists no consumer outside the family, its tests, and `tools/TOOL_DESCRIPTIONS.md` (checked in Step 3) | `tests/tools/test_close_phase4_cycles.py` | Verified |
| `tests/tools/test_close_phase4_cycles.py` | Delete: the test module of the removed closer | Its only subject is `tools/close_phase4_cycles.py` | REQ-004 / AC-4 | `tests/tools/test_close_phase4_cycles.py:17` `import tools.close_phase4_cycles as closer` (checked in Step 3) | itself | Verified |
| `tools/apply_phase4_cycle.py` | Delete: the driver of one Phase 4 cycle | Closed family (`R1`) | REQ-004 / AC-4 | `tools/apply_phase4_cycle.py:42` and `:44` import `tools.build_taxonomy_records` and `tools.fix_procedure_records`; `:2-4` "writes one module-level taxonomy marker per MDQ test module"; all 53 `tests/mcp_servers/mdq/test_*.py` modules carry `pytestmark` and `uv run python tools/check_test_taxonomy.py` reports `test taxonomy: no findings`; source Plan `plans/done/20261127-203046_mdqmcp010_mdq-release-readiness.md` is archived (checked in Step 3) | `tests/tools/test_apply_phase4_cycle.py` | Verified |
| `tests/tools/test_apply_phase4_cycle.py` | Delete: the test module of the removed driver | Its only subject is `tools/apply_phase4_cycle.py` | REQ-004 / AC-4 | `tests/tools/test_apply_phase4_cycle.py:17` `import tools.apply_phase4_cycle as cycle_tool` (checked in Step 3) | itself | Verified |
| `tools/fix_procedure_records.py` | Delete: the corrector of a procedure's marker record | Closed family (`R1`): consumers are `tools/apply_phase4_cycle.py` and `tools/close_phase4_cycles.py` only | REQ-004 / AC-4 | `tools/apply_phase4_cycle.py:44` and `tools/close_phase4_cycles.py:61` `import tools.fix_procedure_records as finder` (checked in Step 3) | `tests/tools/test_fix_procedure_records.py` | Verified |
| `tests/tools/test_fix_procedure_records.py` | Delete: the test module of the removed corrector | Its only subject is `tools/fix_procedure_records.py` | REQ-004 / AC-4 | `tests/tools/test_fix_procedure_records.py:16` `import tools.fix_procedure_records as fix` (checked in Step 3) | itself | Verified |
| `tools/build_taxonomy_records.py` | Delete: the builder of the records file | Closed family (`R1`): consumers are the three family scripts above | REQ-004 / AC-4 | `tools/apply_phase4_cycle.py:42`, `tools/close_phase4_cycles.py:58`, and `tools/fix_procedure_records.py:26` name it; `tools/build_taxonomy_records.py:22` names `render_template.py` (checked in Step 3) | `tests/tools/test_build_taxonomy_records.py` | Verified |
| `tests/tools/test_build_taxonomy_records.py` | Delete: the test module of the removed builder | Its only subject is `tools/build_taxonomy_records.py`; it also names `apply_test_taxonomy_markers` and `render_template`, which leave in the same change | REQ-004 / AC-4 | `tests/tools/test_build_taxonomy_records.py:18` `import tools.build_taxonomy_records as build` (checked in Step 3) | itself | Verified |
| `tools/apply_test_taxonomy_markers.py` | Delete: the marker writer | Closed family (`R1`): consumers are `tools/apply_phase4_cycle.py`, `tools/build_taxonomy_records.py`, and `tools/fix_procedure_records.py` | REQ-004 / AC-4 | `tools/apply_test_taxonomy_markers.py:2` docstring "Writes the test-taxonomy markers a procedure names"; `tools/fix_procedure_records.py:17` names it (checked in Step 3) | `tests/tools/test_apply_test_taxonomy_markers.py` | Verified |
| `tests/tools/test_apply_test_taxonomy_markers.py` | Delete: the test module of the removed marker writer | Its only subject is `tools/apply_test_taxonomy_markers.py` | REQ-004 / AC-4 | `testmon` lists 9 recorded tests of the family modules; the marker writer is exercised by this module and by `tests/tools/test_build_taxonomy_records.py` (checked in Step 3) | itself | Verified |
| `tools/render_template.py` | Delete: the template renderer | Closed family (`R1`): its only consumer is `tools/build_taxonomy_records.py` | REQ-004 / AC-4 | `tools/build_taxonomy_records.py:22` and the scan's `direct:tools` candidates list no other consumer; its docstring `tools/render_template.py:2-23` is a standalone command with no skill named (checked in Step 3) | `tests/tools/test_render_template.py` | Verified |
| `tests/tools/test_render_template.py` | Delete: the test module of the removed renderer | Its only subject is `tools/render_template.py`; `tests/tools/test_build_taxonomy_records.py` and `tests/tools/test_fix_procedure_records.py` also name it and leave in the same change | REQ-004 / AC-4 | `tests/tools/test_render_template.py:13` `import tools.render_template as rt` (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: remove the Index and detail rows of the eight retired tools, and update the recorded inventory run in `Tool lifecycle` | `check_tool_descriptions_sync.py` requires the description file and the live directory to agree, so each removal lands with its rows (`rules/tool-gates.md`) | REQ-005 / AC-5 | `tools/TOOL_DESCRIPTIONS.md` `Tool lifecycle` section (the recorded three-stage command and the run at `a94145d91`); the name of each retired tool appears there and in no other live file (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |
| `tools/check_tool_descriptions_sync.py` | Modify: replace the reason of `run_refactor_validation.py` in `WEAK_VERB_TOOLS` with a true one | The reason "referenced by the skills" is false; no skill, rule, prompt, or doc names the tool | REQ-006 / AC-6 | `tools/check_tool_descriptions_sync.py:58` reason string; `tests/tools/test_check_tool_descriptions_sync.py:103` pins only the number of entries, not their reasons (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` | Holds the rules `R1` to `R3`, decisions `D3` to `D5`, the 13 kept tools with reasons, and `UNK-02` | REQ-001, REQ-004 |
| `plans/done/20261213-101650_citetool001_consolidate-citation-tools.md` | Records the keep decision for `tools/fix_citation_drift.py` and `tools/fix_procedure_line_citations.py` | REQ-001 |
| `plans/done/20261127-203046_mdqmcp010_mdq-release-readiness.md` | The archived Plan that created the Phase 4 taxonomy family | REQ-004 |
| `plans/done/20261220-003309_mcpstartrev002_gate-getattr-contract.md` | The archived Plan that defines the canonical docstring `tools/apply_gate_docstring_convergence.py` applies | REQ-003 |
| `plans/20261220-100426_wfopt004_plan-baseline-purpose.md` | The one open Plan that names a tool of the unreferenced set (`tools/run_refactor_validation.py`, kept) | REQ-006 |
| `rules/pipeline.md` | "Retiring a tool": what a retirement removes together and the evidence it records | REQ-002, REQ-007 |
| `rules/tool-gates.md` | Requires a description-file fix in the same change as a tool change | REQ-005 |
| `tools/check_test_taxonomy.py` | The checker whose clean result is the closure evidence of the Phase 4 family | REQ-004 |
| `tools/_validation_gate_defs.py` | Gate mapping; confirms no gate names a retired tool | REQ-007 |

## Acceptance Criteria
- `AC-1` (REQ-001): the Design Dispositions table has one entry for each of the 51 tools, and an entry that restates an earlier keep names the Plan that made it.
- `AC-2` (REQ-002): the change log of Phase 1 records the maintainer's confirmation of the Dispositions table before the first `git rm`; if it is absent, no file is removed.
- `AC-3` (REQ-003): `tools/close_memo3_docs.py` and `tools/apply_gate_docstring_convergence.py` do not exist and `check_tool_descriptions_sync.py` passes.
- `AC-4` (REQ-004): the six scripts and six test modules of the family do not exist, and the removal is one commit.
- `AC-5` (REQ-005): `tools/TOOL_DESCRIPTIONS.md` has no row naming a retired tool, its `Tool lifecycle` run line states the new counts, and `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py drift` report nothing.
- `AC-6` (REQ-006): `git diff` of the whole change touches no kept tool other than `tools/check_tool_descriptions_sync.py`, and in that file only the reason string.
- `AC-7` (REQ-007): a whole-word search for each retired name over the repository, excluding `.git`, `issues/done/`, `plans/done/`, `implementations/done/`, and this Plan, finds no match.
- `AC-8` (REQ-008): the set of failing tests of the full default selection is the same before and after the change.

## Tests
- `REQ-003`, `REQ-004`: no new test is added; the removed modules are the tests of the removed scripts. `uv run pytest tests/tools -n logical` passes after each phase (`AC-3`, `AC-4`).
- `REQ-005`: `tests/tools/test_check_tool_descriptions_sync.py` passes (`AC-5`).
- `REQ-006`: `tests/tools/test_check_tool_descriptions_sync.py` still pins the weak-verb count and passes (`AC-6`).
- `REQ-008`: run the full default selection with `--junitxml` before Phase 1 and after Phase 3, and compare with `uv run python tools/compare_test_baseline.py` (`AC-8`). At HEAD `37b0d1e4c` the selection has 31 known failures (filed as issues `mdqcap001` and `ebhealth001`); they must neither grow nor change.

## Documentation Impact
N/A: no `docs/*.md` names a retired tool (a whole-word search of `docs/` found no match). `tools/TOOL_DESCRIPTIONS.md` is the tool inventory and is a target row (REQ-005).

## Assumptions
- Git history is the restore path: a retired script returns with one `git revert` of its removal commit, together with its description rows (the `Tool lifecycle` section states this).
- A script whose originating Plan is archived and whose rewritten or recorded tree state is verified is a finished one-shot (`R1` of the `toolinv001` triage); this Plan applies the same rule and does not redefine it.
- `tools/` is not rsynced by `deploy/deploy.sh` and `tools/` is outside `.importlinter`'s `root_packages`, so no deploy line and no import contract changes (`lint-imports`: 10 kept, 0 broken, checked in Step 5).
- The maintainer's confirmation (REQ-002) is a human step inside the implementation; the Plan does not assume it was given.
- Overlap judgment (Step 8b): the open Frozen Plan `embedw001` (embedding worker count benchmark) adds the Index and detail rows of one new tool to `tools/TOOL_DESCRIPTIONS.md`; this Plan removes the rows of other tools and rewrites the `Tool lifecycle` run line. The edits touch different rows, so the two are compatible in either order. The run line is measured at implementation time, so it counts whichever tools exist then.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Who is the owner that confirms a retirement | `rules/pipeline.md` says "owner-approved" and names nobody | At the start of Phase 1 the implementer asks the maintainer to confirm the Dispositions table; no answer means stop (REQ-002) | False |
| UNK-02 | Whether a taxonomy pass beyond the MDQ test modules is planned (644 of 769 test modules carry no `pytestmark`, so the Phase 4 tools could serve another pass) | No Plan or procedure in `plans/` or `implementations/` names a further pass | The maintainer's answer at the Phase 2 gate; if a further pass is planned, rows 3 to 14 stay unexecuted and the family is kept | False |
| UNK-03 | Whether any retired script is still run by hand outside the repository | Usage is not logged; the search covers tracked files only | Repository evidence is decisive for `R1` (archived Plan, tree state verified, zero consumers); a hand user restores the script with `git revert` | False |
| UNK-04 | Whether the audit conversion driver and decision tools (decision `D3` of the `toolinv001` triage) can now be retired | `UNK-02` of that triage (the conversion cycle's state lives outside the repository) is unresolved | A separate Issue after the maintainer states the cycle is closed; not decided here | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/close_memo3_docs.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/apply_gate_docstring_convergence.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/close_phase4_cycles.py` | Delete | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_close_phase4_cycles.py` | Delete | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/apply_phase4_cycle.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_apply_phase4_cycle.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/fix_procedure_records.py` | Delete | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_fix_procedure_records.py` | Delete | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/build_taxonomy_records.py` | Delete | Low | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_build_taxonomy_records.py` | Delete | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tools/apply_test_taxonomy_markers.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_apply_test_taxonomy_markers.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/render_template.py` | Delete | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_render_template.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium | 144 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_tool_descriptions_sync.py` | Modify | Low | 8 | High (100% single author) | not applicable (not rsynced) |

## Design
Path classification: Path B. The Plan has 16 target rows, removes tools, and edits the tool inventory, so it exceeds the Path A limits (Step 3). The consumer scan, predictable fallout check, and the four Path B analyses ran in Steps 3 and 5 (`workflow-path-b.md`).

### Consumer scan (`tools/scan_change_consumers.py`, one run, eight `--seed` values, checked in Step 3)
- 11 `direct:tests`, 27 `direct:tools`, 5 `patch-or-import`, 9 `testmon` candidates. Every `direct:tools` candidate is the tool's own source line, a line of another family member, or a `tools/TOOL_DESCRIPTIONS.md` row; every test candidate is one of the six family test modules. No `inventory`, `adr-test-citation`, or gate candidate. `testmon` state `used`. The scan lists candidates only; the whole-word search over the repository agrees (the eight names occur in no other live file).
- not affected: `tools/_validation_gate_defs.py`, `.pre-commit-config.yaml`, `.github/workflows/`, `rules/tool-gates.md` (none names a retired tool).

### Predictable fallout check (checked in Step 3)
- Module size: no file gains code; `tools/check_module_size_tools_baseline.txt` has seven rows and none is a retired tool (a retirement only lowers sizes). not affected.
- Skill size: no covered instruction file gains text (`tools/TOOL_DESCRIPTIONS.md` is outside `check_skill_size.py`). not affected.
- Pinned counts: `tests/tools/test_check_tool_descriptions_sync.py:103` pins the number of `WEAK_VERB_TOOLS` entries; the row `tools/check_tool_descriptions_sync.py` changes a reason string only, so the count holds. No test pins the number of public tools or of description rows.
- Tool inventory: each removed script needs its `tools/TOOL_DESCRIPTIONS.md` rows (target row 15).
- Generated blocks: `tools/TOOL_DESCRIPTIONS.md` is not a generated-reference domain. not affected.

### Path B analyses (Step 5)
- Architecture: the eight scripts import the standard library and each other; `tools/` is not in `.importlinter`'s `root_packages` and `uv run lint-imports` reports 10 contracts kept, 0 broken. No contract is touched.
- Dependency graphing: 16 files change (8 scripts, 6 tests, 2 documentation or checker files). The family imports are a closed set: `close_phase4_cycles` and `apply_phase4_cycle` import `build_taxonomy_records` and `fix_procedure_records`; `build_taxonomy_records` and `fix_procedure_records` use `apply_test_taxonomy_markers`; `build_taxonomy_records` uses `render_template`. Removing the whole set at once leaves no dangling import.
- Historical: 30-day churn is one to four commits per file, the highest being `tools/build_taxonomy_records.py` and `tests/tools/test_build_taxonomy_records.py` (4 each). `tools/TOOL_DESCRIPTIONS.md` has 144 commits in 30 days and `tools/check_tool_descriptions_sync.py` has 8, so concurrent edits are likely on those two rows (Risks).
- Operational dependency inspection: `N/A: no service, port, database, or dependency is involved` (a deletion of developer scripts). Validation quality baseline (Step 5): `radon cc -n C` finds C-rank functions only in files that leave (`close_phase4_cycles` 1, `fix_procedure_records` 1, `build_taxonomy_records` 3, `apply_test_taxonomy_markers` 2, `apply_gate_docstring_convergence` 1); `vulture --min-confidence 80` over the eight scripts reports nothing; `bandit -c pyproject.toml` over them reports only the Low `B404` and `B603` subprocess notes. `diff-cover`: `N/A: no scripts/ Python file is a target, so nothing is measured` (`rules/toolchain.md` section 7).

### Design decisions
- `D1` — Retire eight scripts and keep the rest. The examined alternative was the Issue's proposed groups: retire the whole audit family (rejected: decision `D3` of the `toolinv001` triage kept its driver and decision tools deliberately and `UNK-02` is open, and it would orphan the helper modules the Issue puts out of scope) and retire all five of its Group A (rejected: three were kept by that triage with a stated reason, and `tools/check_import_cycles.py` is a general read-only aid). Compatibility impact: eight commands disappear; no surviving command changes.
- `D2` — Re-use the recorded rules, not new ones. `R1` to `R3` of the `toolinv001` triage decide each entry, and a recorded keep is overturned only by a changed fact. No such fact was found, so all 15 earlier keeps stand.
- `D3` — Record the inventory as the existing recorded command, as decision `D4` of that triage did; no inventory tool is added (it would be unreferenced itself). The Dispositions table below is this Plan's inventory output and the `Tool lifecycle` run line is updated with the post-change counts.
- `D4` — Two removal clusters executed in order, landed as one release unit: cluster 1 (rows 1 and 2) and cluster 2 (rows 3 to 14), then the description file (row 15). A script, its tests, and its description rows always land together, because the sync check fails for a deleted script until its rows are gone; a wrong removal is one revert. Corrected at procedure generation: the first draft split the clusters into two changes, which the one-document-per-file order (row 15 last) cannot validate.
- `D5` — The maintainer's confirmation (REQ-002) is a gate inside Phase 1 and a second gate at Phase 2 for `UNK-02`. Without it the Plan stays document-only, which matches the Issue's instruction to delete nothing before approval.

### Dispositions (REQ-001 record; the 51 unreferenced public tools at HEAD `37b0d1e4c`)
Rules applied: `R1` finished one-shot with archived Plan and verified tree state: retire; `R2` cycle-scoped or general tool: keep with reason; `R3` thin wrapper: retire. A script that another tool imports or names is not a candidate for removal alone.

| Tool(s) | Class / rule | Disposition | Evidence |
|---|---|---|---|
| `close_memo3_docs` | finished one-shot, `R1` | retire (row 1) | Plan `mcprev006` archived; dry run: source procedures not found |
| `apply_gate_docstring_convergence` | finished one-shot, `R1` | retire (row 2) | Plan `mcpstartrev002` archived; dry run `NO-OP` for ten of ten target modules |
| `apply_phase4_cycle`, `close_phase4_cycles`, `fix_procedure_records`, `build_taxonomy_records`, `apply_test_taxonomy_markers`, `render_template` | closed family, `R1` | retire as one unit (rows 3 to 14), after the `UNK-02` gate | Plan `mdqmcp010` archived; 53 of 53 MDQ test modules carry `pytestmark`; `check_test_taxonomy.py` clean; consumers only inside the family |
| `check_procedures`, `check_procedure_line_citations` | live through `tools/_procedure_checks.py`, `tools/_inprocess_checks.py` | keep, not a candidate | imported by other tools |
| `view_docs` | named by `tools/_docs_index.py` and `tools/_docs_markdown.py` | keep, not a candidate | named by other tools |
| `fix_citation_drift`, `fix_procedure_line_citations` | kept by the `citetool001` consolidation, with tests | keep | `citetool001` `REQ-001` |
| `check_db_config_call_sites`, `summarize_pytest_failures`, `sweep_history_comments`, `apply_procedure_corrections`, `check_procedure_mutations`, `check_procedure_target_existence`, `compare_worktree_with_remote`, `fix_procedure_decision_notes`, `fix_procedure_status_cells`, `remove_list_lines`, `replace_procedure_batch_notes`, `scan_legacy_test_references`, `set_cycle_rows` | the 13 kept by the `toolinv001` triage, `R2` | keep, reason as recorded there | `toolinv001` Dispositions; decision `D5` keeps them unwired; no changed fact |
| `apply_audit_test_conversion_loop`, `apply_audit_hand_decisions`, `write_audit_hand_decisions`, `rename_audit_slot_tests`, `normalize_audit_capture_tests` | audit conversion driver and decision tools, `R2` | keep | `toolinv001` decision `D3`; `UNK-02` open; `normalize_audit_capture_tests` is named by four helper modules (`UNK-04`) |
| `check_import_cycles`, `check_component_mandatoriness`, `check_glossary_term_classification`, `scan_blast_radius`, `scan_reexport_usage`, `scan_test_assert_shapes`, `verify_plan_symbol_counts`, `compute_procedure_test_counts`, `fill_plan_traceability_columns`, `write_changed_coverage_xml` | general read-only checkers and planning aids, `R2` | keep | each has a purpose that is not tied to a finished batch (docstrings); several have tests; wiring is a separate decision |
| `amend_plan_batch`, `clear_gated_markers`, `complete_doc_procedure`, `move_markdown_section`, `remove_memo_lines`, `fix_docs_section_marks`, `fix_docstring_blank_line`, `fix_rebase_conflicts`, `fix_rebase_notes_union` | cycle maintenance and repair aids, `R2` | keep | operation is cycle-scoped or general, not one finished migration; the cycle flow is live (`toolinv001` `D5`; seven open procedure documents at HEAD) |
| `run_refactor_validation` | general validation runner, `R2` | keep; correct the stale reason (row 16) | two test files and one open Plan name it; no skill names it |

## Implementation steps
1. **Phase 1: Confirm the dispositions and retire the two finished one-shots**
   - [ ] Present the Dispositions table to the maintainer and record the confirmation before any removal; stop if it is not given (`REQ-001`, `REQ-002`; `tools/close_memo3_docs.py`).
   - [ ] Re-run the whole-word search for the two names and the `--dry-run` evidence; `git rm` `tools/close_memo3_docs.py` and `tools/apply_gate_docstring_convergence.py` (`REQ-003`; `tools/close_memo3_docs.py`, `tools/apply_gate_docstring_convergence.py`).
   - [ ] Remove their rows from `tools/TOOL_DESCRIPTIONS.md` in the same change and run `uv run python tools/check_tool_descriptions_sync.py` (`REQ-003`, `REQ-005`; `tools/TOOL_DESCRIPTIONS.md`).
2. **Phase 2: Retire the Phase 4 taxonomy family with its tests**
   - [ ] Ask the maintainer whether a taxonomy pass beyond the MDQ test modules is planned (`UNK-02`); stop this phase if it is (`REQ-002`; `tools/apply_phase4_cycle.py`).
   - [ ] `git rm` the six scripts and six test modules (`REQ-004`; `tools/close_phase4_cycles.py`, `tests/tools/test_close_phase4_cycles.py`, `tools/apply_phase4_cycle.py`, `tests/tools/test_apply_phase4_cycle.py`, `tools/fix_procedure_records.py`, `tests/tools/test_fix_procedure_records.py`, `tools/build_taxonomy_records.py`, `tests/tools/test_build_taxonomy_records.py`, `tools/apply_test_taxonomy_markers.py`, `tests/tools/test_apply_test_taxonomy_markers.py`, `tools/render_template.py`, `tests/tools/test_render_template.py`).
   - [ ] Remove the six scripts' rows from `tools/TOOL_DESCRIPTIONS.md` in the same change and run the sync check, `run_validation_gates.py drift`, and `uv run pytest tests/tools -n logical` (`REQ-004`, `REQ-005`; `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Correct the stale reason, record the new inventory, and verify the whole change**
   - [ ] Replace the `run_refactor_validation.py` reason in `WEAK_VERB_TOOLS` with a statement that matches the repository (`REQ-006`; `tools/check_tool_descriptions_sync.py`).
   - [ ] Re-run the recorded three-stage inventory command, write its new counts into the `Tool lifecycle` run line, and cite this Plan there (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`).
   - [ ] Run the whole-word search for the eight names (`AC-7`), `tools/check_skill_size.py`, `tools/check_skills_references.py`, `run_validation_gates.py` fast mode, and the full default selection compared with the pre-change baseline (`REQ-007`, `REQ-008`; `tools/TOOL_DESCRIPTIONS.md`).

### Release units
**Unit**: tool-retirement | **Phases**: 1, 2, 3 | **Reason**: the one description-file document (row 15) removes the rows of every script deleted in Phases 1 and 2, and `tools/check_tool_descriptions_sync.py` reports a description row whose script is gone (`tools/check_tool_descriptions_sync.py:136` `stale = sorted(documented - live)`), so no deletion phase passes validation before that document is done.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/close_memo3_docs.py`, `tools/apply_gate_docstring_convergence.py` | Unit: inventory sync and tools tests after removal | `uv run python tools/check_tool_descriptions_sync.py`; `uv run pytest tests/tools -n logical` | Sync check reports nothing; tests pass |
| Phase 4 family scripts and tests (rows 3 to 14) | Unit: tools tests after removal; confirm no dangling import | `uv run pytest tests/tools -n logical`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; whole-word search for the six names | Tests pass; mypy clean; no match |
| `tools/TOOL_DESCRIPTIONS.md` | Unit: description-file sync; gate mapping drift | `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py drift` | Both report nothing |
| `tools/check_tool_descriptions_sync.py` | Unit | `uv run ruff format --check tools/check_tool_descriptions_sync.py`; `uv run ruff check tools/check_tool_descriptions_sync.py`; `uv run mypy tools/check_tool_descriptions_sync.py`; `uv run pytest tests/tools/test_check_tool_descriptions_sync.py` | Clean; the pinned weak-verb count still matches |
| Whole change | Gates and full suite | `uv run python tools/run_validation_gates.py`; full default selection with `--junitxml`, then `uv run python tools/compare_test_baseline.py <junit>` | No Fail or Blocked; failing set unchanged (`AC-8`); `diff-cover` has nothing to measure |

## Risks
- **Risk**: A retired script is still used by hand and its removal surprises someone → **Mitigation**: the `toolinv001` rule applies: git history restores it with one `git revert` of the removal commit, the table is confirmed by the maintainer first (REQ-002), and the whole retirement is one commit (a release unit).
- **Risk**: The Phase 4 family is needed for another taxonomy pass (644 test modules carry no marker) → **Mitigation**: `UNK-02` gate before Phase 2; if the answer is yes, rows 3 to 14 are not executed and the Plan completes with Phase 1 and Phase 3 only.
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` has 144 commits in 30 days, so the row removals conflict with a concurrent change → **Mitigation**: edit that file in the same change as the removal, fetch just before the edit, and let `git-commit-and-sync` abort and report on a rebase conflict.
- **Risk**: Another tool or doc names a retired script in a form the search missed (a dynamic name) → **Mitigation**: `tools/scan_change_consumers.py` and a whole-word search ran in Step 3; the implementation repeats the search immediately before each removal (`rules/pipeline.md` "Retiring a tool") and the full-suite comparison (`AC-8`) catches an import error.
- **Risk**: The full default selection is red at HEAD (31 known failures), which could hide a new failure → **Mitigation**: compare the failing sets before and after with `tools/compare_test_baseline.py` (`AC-8`), and run `uv run pytest tests/tools -n logical` after each phase, where the removal can matter.
- **Risk**: The Issue's grouping was wrong in part (Group A, and the "no tool retired so far" statement); following it literally would overturn recorded keep decisions → **Mitigation**: this Plan records the correction in Background and Design `D1` and `D2`, and limits retirements to the eight with positive closure evidence.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: confirm the dispositions, retire the two finished one-shots and their description rows | Completed | — | 20261220-115749 |  |
| 2 | Phase 2: retire the Phase 4 taxonomy family, its six tests, and their description rows | Completed | — | 20261220-115749 |  |
| 3 | Phase 3: correct the stale reason, record the new inventory run, verify the whole change | Completed | — | 20261220-115749 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-113807_01_tools_close_memo3_docs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-113807_02_tools_apply_gate_docstring_convergence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-113807_03_tools_close_phase4_cycles.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-113807_05_tools_apply_phase4_cycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-113807_07_tools_fix_procedure_records.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-113807_09_tools_build_taxonomy_records.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-113807_11_tools_apply_test_taxonomy_markers.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-113807_13_tools_render_template.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-113807_15_tools_TOOL_DESCRIPTIONS.md.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261220-113807_16_tools_check_tool_descriptions_sync.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261220-111834_toolretire001_retire-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-112906
- **Evidence revision**: 37b0d1e4c1530f21a4772ccdaf9c44ad518214ff
- **Related target files**: `tools/close_memo3_docs.py`, `tools/apply_gate_docstring_convergence.py`, `tools/close_phase4_cycles.py`, `tests/tools/test_close_phase4_cycles.py`, `tools/apply_phase4_cycle.py`, `tests/tools/test_apply_phase4_cycle.py`, `tools/fix_procedure_records.py`, `tests/tools/test_fix_procedure_records.py`, `tools/build_taxonomy_records.py`, `tests/tools/test_build_taxonomy_records.py`, `tools/apply_test_taxonomy_markers.py`, `tests/tools/test_apply_test_taxonomy_markers.py`, `tools/render_template.py`, `tests/tools/test_render_template.py`, `tools/TOOL_DESCRIPTIONS.md`, `tools/check_tool_descriptions_sync.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Group A, narrowed to the one finished one-shot and the converged docstring task (Design D1) | `tools/close_memo3_docs.py` | 1 | AC-3 | uv run python tools/check_tool_descriptions_sync.py; uv run pytest tests/tools -n logical | Confirmed by repository evidence |
| REQ-003 | Issue Group A, narrowed to the one finished one-shot and the converged docstring task (Design D1) | `tools/apply_gate_docstring_convergence.py` | 1 | AC-3 | uv run python tools/check_tool_descriptions_sync.py; uv run pytest tests/tools -n logical | Confirmed by repository evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tools/close_phase4_cycles.py` | 2 | AC-4 | `tests/tools/test_close_phase4_cycles.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tests/tools/test_close_phase4_cycles.py` | 2 | AC-4 | `tests/tools/test_close_phase4_cycles.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tools/apply_phase4_cycle.py` | 2 | AC-4 | `tests/tools/test_apply_phase4_cycle.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tests/tools/test_apply_phase4_cycle.py` | 2 | AC-4 | `tests/tools/test_apply_phase4_cycle.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tools/fix_procedure_records.py` | 2 | AC-4 | `tests/tools/test_fix_procedure_records.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tests/tools/test_fix_procedure_records.py` | 2 | AC-4 | `tests/tools/test_fix_procedure_records.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tools/build_taxonomy_records.py` | 2 | AC-4 | `tests/tools/test_build_taxonomy_records.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tests/tools/test_build_taxonomy_records.py` | 2 | AC-4 | `tests/tools/test_build_taxonomy_records.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tools/apply_test_taxonomy_markers.py` | 2 | AC-4 | `tests/tools/test_apply_test_taxonomy_markers.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tests/tools/test_apply_test_taxonomy_markers.py` | 2 | AC-4 | `tests/tools/test_apply_test_taxonomy_markers.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tools/render_template.py` | 2 | AC-4 | `tests/tools/test_render_template.py` | Derived from confirmed evidence |
| REQ-004 | Issue Group C (Phase 4 taxonomy family) | `tests/tools/test_render_template.py` | 2 | AC-4 | `tests/tools/test_render_template.py` | Derived from confirmed evidence |
| REQ-005 | Issue Required Changes and Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 1, 2, 3 | AC-5 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-006 | Issue Target Files (stale reason); Constraint that a kept tool is not removed | `tools/check_tool_descriptions_sync.py` | 3 | AC-6 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (inventory with evidence); `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` rules R1-R3 | N/A: verification only, no file row | 1 | AC-1 | Design Dispositions table covers the 51 tools; whole-word search over the Issue's corpus | Confirmed by repository evidence |
| REQ-002 | Issue Constraints and AI Implementation Instruction (no deletion before owner approval); `rules/pipeline.md` Retiring a tool | N/A: verification only, no file row | 1, 2 | AC-2 | AC-2 review of the Phase 1 record before the first git rm | Explicit in issue |
| REQ-007 | Issue Acceptance Criteria (no remaining file names a removed tool) | N/A: verification only, no file row | 3 | AC-7 | whole-word search for the eight names outside the archive directories | Explicit in issue |
| REQ-008 | Issue Testing Expectations; full default selection red at HEAD | N/A: verification only, no file row | 3 | AC-8 | uv run python tools/compare_test_baseline.py on junit XML before and after | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-113807 -->
