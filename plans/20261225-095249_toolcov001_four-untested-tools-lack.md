# Four untested tools lack documented status cells

## Goal
- Close the last four unaccounted public `tools/` modules — `compare_worktree_with_remote.py`, `fix_rebase_notes_union.py`, `generate_mcp_inventory.py`, `scan_legacy_test_references.py` — each with a same-named `tests/tools/` companion test module, and record a status row with measured evidence for each in the `tools/TOOL_DESCRIPTIONS.md` triage section, so every public tool is either tested or carries a `no test: <reason>` cell.

## Priority
Low

## Scope
- **In-Scope**: four new companion test modules under `tests/tools/`; a new four-row triage table in `tools/TOOL_DESCRIPTIONS.md`; the zero-companion scan and per-name reference re-verification at the implementation HEAD; mutation proofs for each companion; gate runs (`tools/check_tool_descriptions_sync.py`, `tools/check_test_taxonomy.py`, `tools/check_mock_patch_targets.py`, `tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md`).
- **Out-of-Scope**: `check_import_cycles.py` and `check_procedure_mutations.py` (owned by the frozen `plans/20261224-182309_toolcheck001_checker-companion-tests.md`); the eight tools already carrying `no test: <reason>` cells; any change to the four tool files themselves (read-only unless a pin exposes a defect, which is recorded as a finding, not fixed); tool retirement triage.
- **Dependencies**: `plans/20261224-182309_toolcheck001_checker-companion-tests.md` (frozen, open) — coordination only to avoid its two tool targets and its `TOOL_DESCRIPTIONS.md` edit region; no shared target file otherwise.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-004; Task T-004) and re-verified at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` in this cycle (checked in Step 2). The zero-companion scan `ls tools/*.py | while no tests/tools/test_<name>.py exists` reports exactly 18 public (non-`_`-prefixed) modules at the current HEAD: `apply_procedure_corrections`, `check_adr_authority`, `check_docs_consistency`, `check_import_cycles`, `check_procedure_mutations`, `check_procedures`, `compare_worktree_with_remote`, `fix_procedure_decision_notes`, `fix_procedure_status_cells`, `fix_rebase_notes_union`, `generate_mcp_inventory`, `generate_nuitka_helpers_header`, `normalize_execution_status_sections`, `replace_procedure_batch_notes`, `scan_import_graph`, `scan_legacy_test_references`, `set_cycle_rows`, `summarize_pytest_failures`. Of these 18: eight carry a `no test: <reason>` cell in the triage table (`tools/TOOL_DESCRIPTIONS.md:85-91` for the six status writers, `:102` `scan_import_graph.py` "no test: read-only planning aid over the live import graph", `:103` `summarize_pytest_failures.py` "no test: read-only summary" — note `:103` also lists `check_import_cycles.py` with "no test: read-only scan", the cell the `toolcheck001` Plan will replace); `check_import_cycles.py` and `check_procedure_mutations.py` are the frozen `toolcheck001` Plan's targets; four are covered under different test-file names (`check_adr_authority` 2 test references, `check_docs_consistency` 5, `check_procedures` 1 via `tests/tools/test_procedure_checks.py`, `generate_nuitka_helpers_header` 1 via `tests/tools/test_build_binaries_script.py`). The remaining four are unaccounted and each measures zero test references (`rg -l <name> tests/` → 0 for all four, checked in Step 2): `compare_worktree_with_remote.py` (143 lines, description row `tools/TOOL_DESCRIPTIONS.md:252`), `fix_rebase_notes_union.py` (126 lines, row `:260`), `generate_mcp_inventory.py` (59 lines, rows `:224` and `:333`), `scan_legacy_test_references.py` (104 lines, row `:207`). The Issue's three first-suspected names stay disproved at the current HEAD; `check_docs_consistency` measures 5 test references, one more accounted name than the audit listed, so the audit's conclusion ("these four are the only unaccounted ones") holds unchanged. `tools/check_tool_descriptions_sync.py` reports "No issues found." at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` (checked in Step 2). `tools/check_test_taxonomy.py` reports "test taxonomy: no findings"; `tests/tools/` is not a classified taxonomy area (`tools/check_test_taxonomy.py:14-15`: "a module outside those areas is checked only when it carries a taxonomy marker", and `tools/test_taxonomy_baseline.txt` has zero `tests/tools/` entries), so new unmarked companions in `tests/tools/` introduce no finding and need no baseline entry (checked in Step 2). The `tests/tools/` companion idiom for CLI tools is subprocess execution of the tool against `tmp_path` fixtures (`tests/tools/test_fix_rebase_conflicts.py:9-36`: `TOOL = .../tools/fix_rebase_conflicts.py`, `[sys.executable, str(TOOL), ...]` via `subprocess.run`); module-namespace import is also established (`tests/tools/test_check_adr_preservation.py:10` `import tools.check_adr_preservation as adr`); git-dependent modules use a `skipif` gate (for example `tests/tools/test_fill_affected_areas.py:18` `pytestmark = pytest.mark.skipif(shutil.which("git") is None, ...)`). `tests/tools/` collects 3889 tests today.

## Problem
The recorded convention is that every public tool is either tested or carries a `no test: <reason>` triage cell. These four sit in neither category, so a later tool-inventory run cannot tell whether their missing tests are an oversight or a deliberate decision, and `fix_rebase_notes_union.py`'s file-mutating union rules are unpinned.

## Reason for Change
Closing the last four unaccounted modules finishes the 2026-12-23 triage policy (Plan wfeff008 kept 30 unreferenced tools; `tools/TOOL_DESCRIPTIONS.md:75` records the keep decisions) rather than starting a new one, and each module is small (59-143 lines).

## Implementation Intent
Give all four tools companion tests (the Issue's AI Implementation Instruction prefers tests for three of them; the `generate_mcp_inventory.py` decision is an owner-confirmation item proceeded with the recommended test option, recorded in Assumptions): a subprocess-fixture module for `fix_rebase_notes_union.py` mirroring `tests/tools/test_fix_rebase_conflicts.py`; a scratch-git-repo module for `compare_worktree_with_remote.py` with `REPO_ROOT` monkeypatched so no pin touches this repository's worktree; an in-process module for `generate_mcp_inventory.py` with `build_agent_config` monkeypatched to a fixture config; an in-process module for `scan_legacy_test_references.py` driven through `main(argv)` over `tmp_path` fixture files. Record four status rows in a new triage sub-table of `tools/TOOL_DESCRIPTIONS.md`. No tool file is edited.

## Requirements
- `REQ-001`: At the implementation HEAD, re-verify before any edit that each of the four tools has zero test references (`rg -l <name> tests/`) and record the 18-module zero-companion scan; record both in the Execution Status Notes.
- `REQ-002`: Add `tests/tools/test_fix_rebase_notes_union.py` pinning, over `tmp_path` conflict fixtures: a single-row conflict resolves with Status preserved, the non-empty (larger when both stamped) Started/Completed stamp kept, and Notes joined remote-first with " | " (the module docstring at `tools/fix_rebase_notes_union.py:9-12`); a Status mismatch refuses with the measured `refused <path>: status differs` line; a multi-line or non-row conflict block refuses with the measured `refused <path>: non-row or non-single-line conflict block` line; a file without conflicts is left untouched with the measured `left untouched <path>` line; exit codes 0 (all resolved), 1 (any refused), 2 (`no files given`) via the `tests/tools/test_fix_rebase_conflicts.py` subprocess idiom.
- `REQ-003`: Add `tests/tools/test_compare_worktree_with_remote.py` with the git `skipif` gate idiom, building a scratch git repository under `tmp_path` and monkeypatching the module's `REPO_ROOT` (`tools/compare_worktree_with_remote.py:27`), never this repository's worktree: exit 2 when `REPO_ROOT` is not a git repository (`:115-117` "not a git repository"); exit 2 when `--ref` does not resolve (`:118-120` "ref not found"); exit 1 with a `worktree_only=<n>` line when the working tree holds lines the ref lacks (`:89-95`); exit 0 when the worktree text is a subset of the ref text; exit 0 with "no uncommitted paths" when nothing is uncommitted (`:132-134`); an `implementations/<name>` path compared against its archived `implementations/done/<name>` counterpart (`:42-52`).
- `REQ-004`: Add `tests/tools/test_generate_mcp_inventory.py` pinning `generate_inventory()` (`tools/generate_mcp_inventory.py:12-26`) with `build_agent_config` monkeypatched in the tool module's namespace to a fixture whose `mcp.mcp_servers` maps keys to `shared.mcp_config.McpServerConfig` instances (`scripts/shared/mcp_config.py:101-133`): `url` populated only for HTTP transport, `cmd` joined with "; " or empty, `status` `disabled` for `StartupMode.NONE` and `enabled` otherwise; and pin `output_json`/`output_csv` (`:29-41`) through `capsys`: JSON array with `indent=2` and a trailing newline, CSV header from the entry keys, and CSV printing nothing for an empty inventory.
- `REQ-005`: Add `tests/tools/test_scan_legacy_test_references.py` driving `main(argv)` (`tools/scan_legacy_test_references.py:73-100`) with explicit `tmp_path` fixture-file arguments (never the default whole-`tests/` walk): exit 1 with the usage line when no `--names` is given (`:75-81`); `classify` counting import/patch hits against `agent.memory` (`:31-32`) separately from executable name hits and comment-or-docstring prose hits (`:62-70`); a `NOT-A-FILE <path>` line for a missing argument (`:86-88`); the `files_with_executable_reference=<total>` summary (`:99`); exit 0 when counts are printed.
- `REQ-006`: Prove each companion's core assertions by local mutation of the pinned tool file (for example flip a refusal return, change a separator, swap the prose/executable classification branch), confirm the matching defs fail, revert each mutation with `git checkout -- <file>` before the next phase, and record each mutation/failure/revert triple in the Execution Status Notes.
- `REQ-007`: Add a new sub-table to the `tools/TOOL_DESCRIPTIONS.md` triage section with one row per tool in the existing five-column style (`Group | Member | Decision | Evidence | Test or reason`, as at `:82-107`), each Evidence cell carrying the measured strings from `REQ-001` (zero test references, the 18-module scan at the recorded HEAD) and each Test-or-reason cell naming the new companion; keep `tools/check_tool_descriptions_sync.py` green ("No issues found"), `tools/check_test_taxonomy.py` green, `uv run python tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md` within its limit, `uv run pytest tests/tools -q` green with no new failure against `tools/known_test_failures_baseline.txt`, and `git status --porcelain` listing only the five intended files.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_fix_rebase_notes_union.py` | Create: companion pins for row-union resolution, the two refusal rules, untouched files, and exit codes 0/1/2. | Zero test references (`rg -l` 0) and a `TOOL_DESCRIPTIONS.md` row (`:260`) with no status cell. | `REQ-002`, `REQ-006`; `AC-1`, `AC-3` | `tools/fix_rebase_notes_union.py:32-122` refusal and union rules with the measured printed strings (checked in Step 2) | `tests/tools/test_fix_rebase_conflicts.py` (companion idiom) | Verified |
| `tests/tools/test_compare_worktree_with_remote.py` | Create: companion pins against a scratch git repo under `tmp_path` with `REPO_ROOT` monkeypatched; exit codes 0/1/2 and the archived-procedure mapping. | Zero test references and row `:252` with no status cell. | `REQ-003`, `REQ-006`; `AC-1`, `AC-3` | `tools/compare_worktree_with_remote.py:27,42-52,115-134` (checked in Step 2) | `tests/tools/test_fill_affected_areas.py:18` (git gate idiom) | Verified |
| `tests/tools/test_generate_mcp_inventory.py` | Create: companion pins of the config-to-inventory mapping and the JSON/CSV output shapes over a monkeypatched fixture config. | Zero test references and rows `:224`/`:333` with no status cell. | `REQ-004`, `REQ-006`; `AC-1`, `AC-3` | `tools/generate_mcp_inventory.py:12-41`; `scripts/shared/mcp_config.py:101-133` fixture classes (checked in Step 2) | `tests/tools/test_check_adr_preservation.py:10` (module-import idiom) | Verified |
| `tests/tools/test_scan_legacy_test_references.py` | Create: companion pins of `main(argv)`, the prose-versus-executable classification, `NOT-A-FILE`, and the total line over `tmp_path` fixtures. | Zero test references and row `:207` with no status cell. | `REQ-005`, `REQ-006`; `AC-1`, `AC-3` | `tools/scan_legacy_test_references.py:31-32,62-70,75-100` (checked in Step 2) | `tests/tools/test_legacy_memory_surface_inventory.py` (the fence the tool must not trip) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: append a four-row triage sub-table recording each tool's tested status with measured evidence strings. | The Issue requires the inventory to record the decision; the four tools' description rows carry no coverage note. | `REQ-007`; `AC-2`, `AC-4` | `tools/TOOL_DESCRIPTIONS.md:82-107` five-column triage style; rows `:207,:224,:252,:260,:333` without status cells (checked in Step 2) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/fix_rebase_notes_union.py` | The pinned contract: `ROW` regex at `:32-34`, `pick()` at `:37-43`, the refusal rules at `:76-95`, exit codes at `:118-122`. Read-only. | `REQ-002` |
| `tools/compare_worktree_with_remote.py` | The pinned contract: `REPO_ROOT` at `:27` (the monkeypatch point), `_ref_path` at `:42-52`, the guard exits at `:115-120`, the report line at `:89-95`. Read-only. | `REQ-003` |
| `tools/generate_mcp_inventory.py` | The pinned contract: `generate_inventory` at `:12-26`, `output_json`/`output_csv` at `:29-41`. Read-only. | `REQ-004` |
| `tools/scan_legacy_test_references.py` | The pinned contract: `parse_args` at `:35-50`, `classify` at `:53-70`, `main(argv)` at `:73-100`. Read-only. | `REQ-005` |
| `scripts/shared/mcp_config.py` | `TransportType` (`:79`), `StartupMode` (`:85`), and `McpServerConfig` (`:101-133`) supply the real fixture types for the inventory pins; `is_disabled` (`:130-132`) fixes the enabled/disabled rule. | `REQ-004` |
| `tests/tools/test_fix_rebase_conflicts.py` | `:9-36` is the companion idiom for a same-family CLI tool: tool path constant, conflict-hunk fixture builder, `[sys.executable, str(TOOL), ...]` subprocess run. | `REQ-002` |
| `tests/tools/test_fill_affected_areas.py` | `:18` is the `skipif(shutil.which("git") is None)` gate idiom the git-dependent companion copies. | `REQ-003` |
| `tests/tools/test_check_adr_preservation.py` | `:10` `import tools.check_adr_preservation as adr` is the module-namespace import idiom for in-process pins and monkeypatch targets. | `REQ-004`, `REQ-005` |
| `tools/check_tool_descriptions_sync.py` | The gate `REQ-007` must keep green; it cross-checks backticked tool names against `tools/*.py`. | `REQ-007` |
| `tools/check_test_taxonomy.py` | `:14-15` records that `tests/tools/` is outside the classified areas, so unmarked companions need no marker or baseline entry. | `REQ-007` |
| `plans/20261224-182309_toolcheck001_checker-companion-tests.md` | Its target rows own `check_import_cycles.py`, `check_procedure_mutations.py`, and the `TOOL_DESCRIPTIONS.md` rows at `:103`/`:211` and the deviation table at `:21-26`; this Plan must not touch them. | Constraints; `REQ-007` |
| `tools/TOOL_DESCRIPTIONS.md` | `:82-107` is the triage table whose five-column style the new sub-table copies; `:75` records the wfeff008 keep decisions this Plan completes. | `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`): each of the four tools has a same-named `tests/tools/` companion with passing defs covering the pins each Requirement names.
- `AC-2` (`REQ-007`): the `tools/TOOL_DESCRIPTIONS.md` triage section contains one row per tool with a `tested` Test-or-reason cell naming the companion and an Evidence cell carrying the measured `REQ-001` strings.
- `AC-3` (`REQ-006`): the Execution Status Notes record, for each companion, the mutation applied, the observed failing defs, and the revert.
- `AC-4` (`REQ-001`, `REQ-007`): `uv run python tools/check_tool_descriptions_sync.py` reports "No issues found", `uv run python tools/check_test_taxonomy.py` reports no findings, `uv run pytest tests/tools -q` is green with no new failure against `tools/known_test_failures_baseline.txt`, the re-run zero-companion scan shows the four tools no longer in its list, and `git status --porcelain` lists only the five intended files.

## Tests
- `REQ-002`-`REQ-005`: the four new companions are the tests; regression is `uv run pytest tests/tools -q` before and after.
- `REQ-006`: local mutation of each pinned tool file, reverted by `git checkout -- <file>`.
- `REQ-001`, `REQ-007`: the zero-companion scan command of Background, `tools/check_tool_descriptions_sync.py`, `tools/check_test_taxonomy.py`, `tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md`: one new triage sub-table with four rows. No `docs/` change. The four description rows (`:207`, `:224`, `:252`, `:260`, `:333`) keep their current wording; the status record lands in the triage sub-table, matching how the eight `no test` cells are recorded separately from the description table.

## Assumptions
- Owner-confirmation item, proceeded with the recommended option: `generate_mcp_inventory.py` gets a companion test over a fixture config rather than a `no test: <reason>` cell citing the config-test population. Reasons: the Issue's AI Implementation Instruction already prefers tests for the other three, and this tool's logic (`url` only for HTTP, `cmd` join, enabled/disabled) is exactly the kind of mapping a reason cell cannot re-check; the fixture pins replace `build_agent_config` in the module namespace, so no production config or `/opt/llm` path is read; the whole module is 59 lines, so the companion is cheap. If the owner instead wants a `no test` cell, `REQ-004` and its target row drop and the triage row records the reason — recorded as UNK-01.
- Companion tests for all four (no reason cells): the Issue's Implementation Intent names companion tests as "the natural landing" for three tools and `AC-3`'s re-run scan reads most truthfully when all four are tested; a reason cell would re-open the oversight question the Issue exists to close.
- `fix_rebase_notes_union.py`'s `--conflicted` mode is pinned by monkeypatching `subprocess.run` in the tool module's namespace (returning a fixture `CompletedProcess` with an unmerged-file list), not by building a real conflicted git index. Reasons: `tools/fix_rebase_notes_union.py:112-117` calls `git diff --diff-filter=U` with no other git dependency, the patch target exists in the module namespace (what `tools/check_mock_patch_targets.py` checks), and fabricating a conflicted index would duplicate what the `resolve_file` pins already cover.
- The new `TOOL_DESCRIPTIONS.md` record is a new sub-table after the existing triage table rather than edits to the four description-table rows, because the existing pattern records coverage status only in the triage table (`:85-107`) and the description rows carry semantics, not status.
- Overlap judgment for `tools/TOOL_DESCRIPTIONS.md` against the frozen `toolcheck001` Plan (Step 8b post-Freeze check): compatible. That Plan edits the status cell at `:103`, the semantics row at `:211`, and the deviation table at `:21-26` (`plans/20261224-182309_toolcheck001_checker-companion-tests.md` target row, quoted there as "`:103` states \"no test: read-only scan\""); this Plan appends a new sub-table after the triage table and edits no row that Plan touches. Either order of landing leaves both edits intact.
- Overlap judgment against the other open Plans: none of them targets `tests/tools/test_<tool>` modules or the four tool files (a `rg` over `plans/*.md` target tables finds `toolcheck001` as the only Plan naming these tool names as targets, checked in Step 2); `taudit001` marks existing test modules, none of the four.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers a `no test: <reason>` cell over a companion test for `generate_mcp_inventory.py`, as the Issue's Unresolved Questions invites asking. | No owner decision exists. | This Plan proceeds with the companion-test option per Assumptions; if the owner objects, drop `REQ-004` and its target row and record the reason cell in the same triage sub-table. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_fix_rebase_notes_union.py` | Create | Low | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_compare_worktree_with_remote.py` | Create | Low | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_generate_mcp_inventory.py` | Create | Low | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tests/tools/test_scan_legacy_test_references.py` | Create | Low | N/A: new file | N/A: new file | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Medium | 149 | High (100% single author) | not applicable (not rsynced) |

## Design
Path B classification rationale: five target files, all inside the tools-and-tool-tests subsystem (four new companion modules plus the tool registry document), no production code touched, and one frozen neighbor Plan (`toolcheck001`) coordinated only by a disjoint edit region. The provisional classification holds.

- Design decision D1 (four companions vs reason cells). Alternatives: `no test: <reason>` cells for the two analyzers (cheaper, but leaves behavior unpinned and re-opens the oversight question) or tests for some and cells for others (mixed inventory). Chosen: four companions per Implementation Intent and Assumptions. Compatibility impact: four new test files in `tests/tools/`; the 3889 existing defs unchanged.
- Design decision D2 (how to pin `compare_worktree_with_remote`). Alternatives: run it against this repository's real worktree (rejected outright by the Issue's Constraints: pins must not touch the repository worktree, and the result would drift with every uncommitted file) or a scratch git repo under `tmp_path` with `REPO_ROOT` monkeypatched. Chosen: scratch repo plus `REPO_ROOT` patch, with the git `skipif` gate. Compatibility impact: the companion is git-dependent and skips cleanly where git is absent, per `tests/tools/test_fill_affected_areas.py:18` precedent.
- Design decision D3 (how to pin `generate_mcp_inventory`). Alternatives: drive `main()` in-process through `sys.argv` patching against the real shipped config (couples the pins to production config contents) or monkeypatch `build_agent_config` in the tool module namespace and drive `generate_inventory`/`output_*` directly. Chosen: monkeypatched fixture config with real `McpServerConfig` instances. Compatibility impact: none; the patch target exists in the module's namespace, so `tools/check_mock_patch_targets.py` accepts it.
- Architecture analysis: N/A at module-boundary level — the change adds leaf test modules importing only the four tool modules, `shared.mcp_config`, `pytest`, and the standard library, plus a documentation edit; no production import graph changes. `lint-imports` and the heavier graph tools (`grimp`, `pyan3`, `networkx`, `pydeps`) were not run: leaf test files cannot add a contract violation to contracts whose `source_modules` cover `scripts/` packages only (checked in Step 2), so the lightweight `rg` fallback was used per `rules/skill-runtime.md` Tool availability guard.
- Dependency graphing: consumers of the pinned behavior are operator CLI use only (no `scripts/` module imports these four tools); `tests/tools/test_legacy_memory_surface_inventory.py` fences retired-name ownership and the new fixtures keep names under `tmp_path`, so it is unaffected. Exactly one non-test file (`tools/TOOL_DESCRIPTIONS.md`) requires changes.
- Historical analysis: churn (30 days) is 1 commit each for `compare_worktree_with_remote.py`, `fix_rebase_notes_union.py`, and `generate_mcp_inventory.py`, 2 for `scan_legacy_test_references.py`, and 149 for `tools/TOOL_DESCRIPTIONS.md` (checked in Step 2). The low tool churn means the cited line numbers and printed strings are stable; the governance-heavy registry row is high-churn, so its citations carry quoted content. `git-fame`, `git bisect`, `grimp`, and `pydeps` not used (no regression, no authorship dispute, no graph question).
- Operational dependency inspection: N/A: the pins touch no port, socket, or production database path; the only external process dependency is `git` (scratch repo, gated by `skipif`). `pip-audit` not applicable (no dependency change); `ss` checks not run (no runtime target).
- Consumer scan: N/A: no persisted schema, public API, shared constant, mocked method, or symbol removal; `tools/scan_change_consumers.py` not run. The scan is inverted here: `rg -l <name> tests/` already reports zero consumers for all four tools, which is the Issue's premise and `REQ-001`'s re-verification.
- Predictable fallout check: module size — not affected: no `scripts/` or `tools/` file gains code (`tools/check_module_size.py` does not gate test modules); `tools/TOOL_DESCRIPTIONS.md` gains a four-row table, gated by `tools/check_skill_size.py --headroom` in Phase 4. Skill size — not affected: no `rules/` or `skills/` file changes. Pinned counts — `tools/test_taxonomy_baseline.txt` (236 lines, zero `tests/tools/` entries) needs no mutation because `tests/tools/` is outside the classified areas; `tools/known_test_failures_baseline.txt` (7 entries) names none of the four new module names (checked in Step 2); `tools/check_docstrings_baseline.txt` covers `scripts/` modules and is unaffected. Tool inventory — `tools/TOOL_DESCRIPTIONS.md` gains four triage rows; `tools/check_tool_descriptions_sync.py` stays green because every backticked tool name in the new rows is a real `tools/*.py` file. Generated blocks — not affected: neither the new test modules nor the triage sub-table is a generated-reference output.
- Validation quality analysis: the four tool modules are `tools/` code, and the new companions are the validation deliverable; `REQ-006`'s mutation proofs pin each refusal rule, exit code, separator, and classification branch so no pin passes vacuously. `tools/check_mock_patch_targets.py` gates the two monkeypatch designs (`REPO_ROOT` at `REQ-003`, `build_agent_config` at `REQ-004`, `subprocess.run` for `--conflicted` at `REQ-002`); all three targets exist in the tool modules' namespaces (checked in Step 2).

## Implementation steps
1. **Phase 1: Re-verification at the implementation HEAD**
   - [ ] Re-run `rg -l <name> tests/` for each of the four tool names and the 18-module zero-companion scan of Background; record both in the Execution Status Notes (`REQ-001`)
   - [ ] Confirm neither `tools/check_import_cycles.py` nor `tools/check_procedure_mutations.py` appears in this Plan's target rows (`Constraints`; `plans/20261224-182309_toolcheck001_checker-companion-tests.md`)
2. **Phase 2: The two work-item companions**
   - [ ] Add `tests/tools/test_fix_rebase_notes_union.py`: union-resolution, refusal, untouched-file, and exit-code pins over `tmp_path` conflict fixtures, with the `--conflicted` mode pinned through a namespaced `subprocess.run` patch (`REQ-002`; `tests/tools/test_fix_rebase_notes_union.py`)
   - [ ] Add `tests/tools/test_scan_legacy_test_references.py`: `main(argv)` pins over `tmp_path` fixture files covering usage exit 1, classification split, `NOT-A-FILE`, and the total line (`REQ-005`; `tests/tools/test_scan_legacy_test_references.py`)
3. **Phase 3: The two remaining companions**
   - [ ] Add `tests/tools/test_compare_worktree_with_remote.py` with the git `skipif` gate, scratch-repo fixtures, `REPO_ROOT` monkeypatching, the guard exits, the diff and identical cases, and the archived-procedure mapping (`REQ-003`; `tests/tools/test_compare_worktree_with_remote.py`)
   - [ ] Add `tests/tools/test_generate_mcp_inventory.py` with the fixture-config mapping pins and the `capsys` JSON/CSV pins (`REQ-004`; `tests/tools/test_generate_mcp_inventory.py`)
4. **Phase 4: Mutation proofs**
   - [ ] For each companion, mutate the pinned rule in the tool file, confirm the matching defs fail, revert with `git checkout -- <file>`, and record each triple in the Execution Status Notes (`REQ-006`, `AC-3`)
5. **Phase 5: Registry rows and gates**
   - [ ] Append the four-row triage sub-table to `tools/TOOL_DESCRIPTIONS.md` in the `:82-107` five-column style with the Phase 1 measured strings (`REQ-007`; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run `uv run pytest tests/tools -q`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_mock_patch_targets.py`, and `uv run python tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md`; confirm green and record output (`REQ-007`, `AC-4`)
   - [ ] Re-run the zero-companion scan and confirm the four tools no longer appear; confirm `git status --porcelain` lists only the five intended files (`REQ-001`, `REQ-007`; `AC-4`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| The four tools | Regression (inventory scan) | `ls tools/*.py` name scan against existing `tests/tools/test_<name>.py` companions, plus `rg -l <name> tests/` per tool | Four names leave the 18-module list; each becomes tested | 18 zero-companion modules; 0 test references for each of the four names at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/tools/` | Regression (unit) | `uv run pytest tests/tools -q` | All defs green, no new failure against `tools/known_test_failures_baseline.txt` | `3889 tests collected in 1.78s` for `tests/tools` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| Mutation proofs | Mutation testing | Local edit of each pinned rule in the four tool files with `uv run pytest tests/tools/test_<name>.py -q`, each reverted by `git checkout --` | Each mutation makes its companion's matching defs fail | The measured printed strings and exit rules quoted in the target-row evidence column |
| `tools/TOOL_DESCRIPTIONS.md` | Regression (gate) | `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md` | "No issues found"; headroom within limit after the four rows | `No issues found.` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| Taxonomy and mock-patch gates | Regression (gate) | `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_mock_patch_targets.py` | No findings | `test taxonomy: no findings`; `check_mock_patch_targets` clean at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |

## Risks
- **Risk**: the `compare_worktree_with_remote` companion drives real `git` subprocesses and could fail on a host without git or with a different default branch behavior → **Mitigation**: the module carries the `skipif(shutil.which("git") is None)` gate (`tests/tools/test_fill_affected_areas.py:18` precedent) and creates its scratch repo with an explicit `git init` and named local commits, never `origin/master` (the `--ref` argument is always a local ref in the pins).
- **Risk**: an unreverted mutation from Phase 4 leaks into the commit → **Mitigation**: each mutation is reverted with `git checkout -- <file>` immediately after its failure is recorded, and Phase 5 confirms `git status --porcelain` lists only the five intended files.
- **Risk**: the `TOOL_DESCRIPTIONS.md` triage sub-table grows a high-churn governance file and trips `check_skill_size` or the sync checker → **Mitigation**: the four rows reuse the existing five-column table, add no new tool names beyond the four real files, and Phase 5 runs both checkers before the Plan is considered done.
- **Risk**: pinning exact printed strings (`refused …`, `NOT-A-FILE …`, `files_with_executable_reference=…`) makes the companions brittle to message rewording → **Mitigation**: the pins assert the strings the tools actually print today (quoted in Background and the target-row evidence), which is the point of the pin; a deliberate rewording then lands as an expected companion failure, and `REQ-006` proves each string is really asserted.
- **Risk**: a companion exposes a real defect in a tool (for example `scan_legacy_test_references.classify` counting an import line that is also a name literal twice) → **Mitigation**: the Issue's Constraints keep the four tools read-only — the Plan records the defect as a new finding (Issue per `skills/issue-creator`) and pins the observed behavior, not the intended one.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verification at the implementation HEAD | Pending | — | — | |
| 2 | The two work-item companions | Pending | — | — | |
| 3 | The two remaining companions | Pending | — | — | |
| 4 | Mutation proofs | Pending | — | — | |
| 5 | Registry rows and gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-072843_toolcov001_four-untested-tools-lack.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-095249
- **Evidence revision**: daebd8cdcb0e3063cbf72c5e401afc84f51b0c05
- **Related target files**: `tests/tools/`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes bullet 1; Implementation Intent bullet 1; AI Implementation Instruction | `tests/tools/test_fix_rebase_notes_union.py` | 2 | AC-1, AC-3 | `tests/tools/test_fix_rebase_conflicts.py` | Explicit in issue |
| REQ-006 | AI Implementation Instruction; `rules/toolchain.md` mutation practice | `tests/tools/test_fix_rebase_notes_union.py` | 2 | AC-1, AC-3 | Validation plan Mutation proofs row | Confirmed by repository convention |
| REQ-003 | Required Changes bullet 1; Implementation Intent bullet 1; Constraints bullet 3 | `tests/tools/test_compare_worktree_with_remote.py` | 3 | AC-1, AC-3 | `tests/tools/test_fill_affected_areas.py:18` | Explicit in issue |
| REQ-006 | AI Implementation Instruction; `rules/toolchain.md` mutation practice | `tests/tools/test_compare_worktree_with_remote.py` | 3 | AC-1, AC-3 | Validation plan Mutation proofs row | Confirmed by repository convention |
| REQ-004 | Required Changes bullet 1; Implementation Intent bullet 2; Unresolved Questions bullet 1 | `tests/tools/test_generate_mcp_inventory.py` | 3 | AC-1, AC-3 | `tests/tools/test_check_adr_preservation.py:10` | Explicit in issue |
| REQ-006 | AI Implementation Instruction; `rules/toolchain.md` mutation practice | `tests/tools/test_generate_mcp_inventory.py` | 3 | AC-1, AC-3 | Validation plan Mutation proofs row | Confirmed by repository convention |
| REQ-005 | Required Changes bullet 1; Implementation Intent bullet 1 | `tests/tools/test_scan_legacy_test_references.py` | 2 | AC-1, AC-3 | `tests/tools/test_legacy_memory_surface_inventory.py` | Explicit in issue |
| REQ-006 | AI Implementation Instruction; `rules/toolchain.md` mutation practice | `tests/tools/test_scan_legacy_test_references.py` | 2 | AC-1, AC-3 | Validation plan Mutation proofs row | Confirmed by repository convention |
| REQ-007 | Required Changes bullet 3; Documentation Impact; Acceptance Criteria bullet 2 | `tools/TOOL_DESCRIPTIONS.md` | 5 | AC-2, AC-4 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 2; AI Implementation Instruction | N/A: verification only, no file row | 1, 5 | AC-2, AC-4 | Validation plan inventory-scan row | Explicit in issue |
