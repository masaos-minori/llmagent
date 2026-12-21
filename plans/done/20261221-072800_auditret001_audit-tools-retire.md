## Goal
- Retire the five audit test-conversion tools and the four private helper modules built solely for them, with their `tools/TOOL_DESCRIPTIONS.md` rows removed in the same change, closing the retirement question both earlier Plans deferred to a maintainer statement.

## Priority
Low

## Scope
- **In-Scope**: delete nine `tools/` files (five public tools, four `_`-prefixed helpers); delete their nine `tools/TOOL_DESCRIPTIONS.md` rows in the same change; re-run the unreferenced-tool inventory and append a new run record to the `Tool lifecycle` section; run the retirement validation sequence
- **Out-of-Scope**: the kept procedure-cycle aids (issue `procaid001`); any change to the converted tests themselves; rewriting the historical inventory-run records in `tools/TOOL_DESCRIPTIONS.md`
- **Dependencies**: N/A: none (the maintainer statement this Issue waited for was given on 2026-12-21 and is recorded under Requirements)

## Background
- Decision `D3` of the triage Plan toolinv001 (archived) retired the six-member conversion cluster and kept the driver and decision tools because the cycle state lived outside the repository (its `UNK-02`).
- The retirement Plan toolretire001 (archived) kept the same five again (disposition table, its `UNK-04`) and said a separate Issue should follow "after the maintainer states the cycle is closed". This Issue is that follow-up.
- The audit emission migration itself is closed: its two Plans (`auditsql003` and its follow-up) are archived. The conversion pass those Plans ran rewrote audit-capture tests into the shared audit-client fixture; its driver and rules tools stayed behind.
- Maintainer statement (2026-12-21, this cycle): the hand-decision conversion cycle is closed, the five tools are approved for retirement, and — asked because deleting the five orphans the helpers built for them — the four helper modules are approved for the same retirement, making the approved file list nine files.

## Problem
Nine tool-family files (about 133 KB of source) stay in the inventory only because the retirement question was open, and the `Tool lifecycle` run record in `tools/TOOL_DESCRIPTIONS.md` keeps listing the driver. With the maintainer's answer in hand, keeping them has no remaining reason.

## Reason for Change
Both earlier Plans set a single maintainer statement as the retirement condition. That statement now exists. Recording it and executing the deletion closes the question for good, per the `Tool lifecycle` rule that cycle-scoped tools are retired in the close-out of the cycle whose Plan is archived.

## Implementation Intent
Execute the maintainer-approved retirement under `rules/pipeline.md` "Retiring a tool": remove the nine scripts together with their nine description rows in one release unit, verify no live reference remains with a whole-word search, and re-run the recorded inventory command and record its run in the `Tool lifecycle` section. No helper-module rewrite is needed because the helper files themselves are retired.

## Requirements
- `REQ-001`: Record the maintainer's answer (cycle closed; nine-file list approved) in this Plan. Satisfied by the Background and Requirements sections of this Plan at freeze.
- `REQ-002`: Remove the five public audit conversion tools from `tools/`.
- `REQ-003`: Remove the four private helper modules that only the conversion family imports from `tools/`.
- `REQ-004`: Remove all nine corresponding rows from `tools/TOOL_DESCRIPTIONS.md` in the same change as the file deletions, so the tool-description sync check never sees a tool without its row.
- `REQ-005`: Verify the removed state: whole-word search finds no live reference; the sync check, the drift gate, and the default test selection show no new failure compared with the pre-change baseline; a new inventory run record is appended to the `Tool lifecycle` section.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/apply_audit_test_conversion_loop.py` | Delete | Driver of the conversion cycle the maintainer closed; no consumer outside the retired family | REQ-002, AC-002 | Sole consumer scan candidate is its own docstring usage lines (`tools/apply_audit_test_conversion_loop.py:14-17`); named by no other live file except its `TOOL_DESCRIPTIONS.md` row (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (repo-level row sync after deletion) | Verified |
| `tools/apply_audit_hand_decisions.py` | Delete | Applies cycle-specific decisions JSON; imported only by the retired driver | REQ-002, AC-002 | Invoked by the driver at `tools/apply_audit_test_conversion_loop.py:94`; consumer scan seeds found only family candidates (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/write_audit_hand_decisions.py` | Delete | Records cycle-specific decisions JSON; no consumer | REQ-002, AC-002 | Consumer scan candidates are its own docstring usage lines only (`tools/write_audit_hand_decisions.py:17`) (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/rename_audit_slot_tests.py` | Delete | Test-side slot rename for the closed conversion pass; invoked only by the retired driver | REQ-002, AC-002 | Invoked by the driver at `tools/apply_audit_test_conversion_loop.py:73`; no test names it (`rg` over `tests/` found no file) (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/normalize_audit_capture_tests.py` | Delete | Mechanical conversion rules for the closed pass; sole importer is the retired family | REQ-002, AC-002 | Invoked by the driver at `tools/apply_audit_test_conversion_loop.py:74,110`; imports the four helpers (`tools/normalize_audit_capture_tests.py:88`); named in three helper docstrings, which are retired too (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/_mcp_capture_shapes.py` | Delete | MCP capture-shape rewrite functions used only by the retired normalizer and helper family | REQ-003, AC-002 | Imports `_mcp_capture_rules` and `_audit_capture_views` (`tools/_mcp_capture_shapes.py:25`); no importer outside the retired family (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/_mcp_capture_rules.py` | Delete | MCP pattern constants read only by the retired normalizer and shapes module | REQ-003, AC-002 | Imported only by `tools/normalize_audit_capture_tests.py` and `tools/_mcp_capture_shapes.py`; docstring line 3 names the retired normalizer (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/_audit_capture_views.py` | Delete | Dict-view rules read only by the retired family | REQ-003, AC-002 | Imported only by `tools/normalize_audit_capture_tests.py:88` and `tools/_mcp_capture_shapes.py:25`; no test names it (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/_audit_capture_rules.py` | Delete | Base pattern constants imported by the other three helpers; last importee, deleted last | REQ-003, AC-002 | Imported by `_audit_capture_views.py`, `_mcp_capture_rules.py`, `_mcp_capture_shapes.py` per their import blocks; docstring line 3 names the retired normalizer (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py` (row sync) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Remove the nine rows for the retired files and append the new inventory run record | REQ-004, REQ-005, AC-003, AC-005 | Rows `336-340` (the five public tools) and rows `84-85, 98-99` (the four helpers); the `Tool lifecycle` run record at line 75 lists the driver (checked in Step 3) | `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_find_tool.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/pipeline.md` | "Retiring a tool": remove script, tests, row, and any gate mapping together; record non-use evidence; run the sync check and the drift gate | REQ-002, REQ-003, REQ-004 |
| `plans/done/20261213-104306_toolinv001_triage-unreferenced-tools.md` | Disposition `D3` and `UNK-02`: the original keep-reason and its open question | REQ-001 |
| `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` | Second keep disposition and `UNK-04`: defines the retirement condition this Plan now answers | REQ-001 |
| `tools/check_tool_descriptions_sync.py` | The sync checker run after the deletion; its `WEAK_VERB_TOOLS` allow-list (`tools/check_tool_descriptions_sync.py:54-63`) names none of the nine files, so no allow-list edit is needed | REQ-004 |

## Acceptance Criteria
- `AC-001` (REQ-001): This Plan records the maintainer's answer of 2026-12-21 (cycle closed; nine-file list approved), verifiable from the Background section.
- `AC-002` (REQ-002, REQ-003): after the change the nine files do not exist, and a whole-word search for the nine names finds no reference outside historical records (`plans/done/`, `issues/done/`, and the historical run records of the `Tool lifecycle` section of `tools/TOOL_DESCRIPTIONS.md`).
- `AC-003` (REQ-004): `uv run python tools/check_tool_descriptions_sync.py` exits `0` after the deletion and row removal.
- `AC-004` (REQ-005): `uv run python tools/run_validation_gates.py drift` exits `0`, and the default test selection shows no new failure compared with the pre-change baseline.
- `AC-005` (REQ-005): the `Tool lifecycle` section carries a new run record with the post-retirement stage counts.

## Tests
- `REQ-002`, `REQ-003`: whole-word `rg -w` search for each of the nine names over `tools/`, `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, `docs/`, `AGENTS.md`, `routing.md`, `CLAUDE.md` — no hit outside historical records.
- `REQ-004`: `uv run python tools/check_tool_descriptions_sync.py` — exit `0`.
- `REQ-005`: `uv run python tools/run_validation_gates.py drift` — exit `0`; the default suite selection `uv run pytest -m "not integration and not production_paths_allowed"` run before and after shows no new failure; the two-stage inventory command of the `Tool lifecycle` section re-run reports the new counts.
- No companion test exists for any of the nine files (`rg` over `tests/` found no naming test, checked in Step 3), so no test deletion is part of this Plan.

## Documentation Impact
N/A: no `docs/*.md` document requires updating; the affected inventory file is `tools/TOOL_DESCRIPTIONS.md` under `tools/` (REQ-004, REQ-005).

## Assumptions
- The maintainer statement of 2026-12-21 closes the hand-decision conversion cycle permanently, so no future conversion pass needs the driver.
- The historical inventory-run records in the `Tool lifecycle` section stay as written: whole-word searches may hit them, and such hits are records, not live references (toolretire001 set this precedent).
- `deploy/deploy.sh` copies or rsyncs `pyproject.toml`, `uv.lock`, `scripts/`, `registry/`, `tests/`, and `docs/`, but never `tools/` (`deploy/deploy.sh:71-85, 203-212`), so no deployment step is required for this change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is the hand-decision conversion cycle of the audit emission migration closed, and does its end event matter? (the Issue's two Unresolved Questions) | None remaining: the maintainer answered 2026-12-21 | Resolved by the maintainer statement recorded in Background (cycle closed; nine-file retirement approved) | False |
| UNK-02 | Whether the cycle's working directory (under the system temporary directory) is absent on this host because the cycle ran on another host | Host history of the cycle runs | Not material: the maintainer statement answers the cycle state directly; no further investigation needed | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/apply_audit_test_conversion_loop.py` | Delete | Low: no consumer outside the retired family | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/apply_audit_hand_decisions.py` | Delete | Low: one consumer (the driver) | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/write_audit_hand_decisions.py` | Delete | Low: no consumer | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/rename_audit_slot_tests.py` | Delete | Low: one consumer (the driver) | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/normalize_audit_capture_tests.py` | Delete | Low: one consumer (the driver) | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/_mcp_capture_shapes.py` | Delete | Low: one consumer (the normalizer) | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/_mcp_capture_rules.py` | Delete | Low: consumers are retired helpers only | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/_audit_capture_views.py` | Delete | Low: consumers are retired family members only | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/_audit_capture_rules.py` | Delete | Low: consumers are retired family members only | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: row removal matching file deletion | 143 | High (100% single author) | not applicable (not rsynced) |

## Design
Path B classification: ten target rows, nine of them deletions, exceeding the Path A sizing limit; the rationale is row count, not architectural complexity.

- Architecture analysis: `rg "^from|^import"` over the nine files shows the import direction is tools-internal. `tools/normalize_audit_capture_tests.py:88` imports `tools._audit_capture_views`; `tools/_mcp_capture_shapes.py:25` imports `tools._audit_capture_views` and `tools._mcp_capture_rules`; `tools/_audit_capture_views.py` and `tools/_mcp_capture_rules.py` import `tools._audit_capture_rules`. Nothing under `scripts/` imports any of the nine, and `.importlinter` contracts cover the `scripts/` layers only, so the import-layer contract is `not affected: no scripts/ import`. `tools/find_tool.py` cannot select a deleted file; with the maintainer statement ruling out future use, the "use cannot be ruled out" keep condition of `rules/pipeline.md` "Retiring a tool" does not apply.
- Consumer scan (Step 3, `tools/scan_change_consumers.py` one run per seed for all five public tools): candidates for each seed are the retired family itself and its own docstring usage lines. Whole-word `rg` additionally found the three helper docstrings (`tools/_mcp_capture_shapes.py:3`, `tools/_audit_capture_rules.py:3`, `tools/_mcp_capture_rules.py:3`), all comment mentions of the normalizer, not imports — resolved by retiring those files too (maintainer-approved).
- Dependency graphing: the concrete change list is the ten `Implementation Target Files` rows; deletion order follows import direction (importers first: driver; then `apply_audit_hand_decisions.py`, `write_audit_hand_decisions.py`, `rename_audit_slot_tests.py`, `normalize_audit_capture_tests.py`; then `_mcp_capture_shapes.py`, `_mcp_capture_rules.py`, `_audit_capture_views.py`; `tools/_audit_capture_rules.py` last as the base importee), with the row removal in the same change.
- Historical analysis: each of the nine files has exactly one commit, `80e35a511` (2026-12-06, "feat(audit): route audit emission through the contract client"), inside neither the 30-day window nor any later change; `git log -S` evidence of non-use since then is recorded in the triage and retirement Plans. Single author across all nine commits.
- Operational dependency inspection: the change deletes inert files; no MCP server, port, or DB path is touched, so `ss` and lock checks are `not affected: file deletion only`; no dependency changes, so `pip-audit` is not applicable. Persisted schema check: not applicable (no DDL, schema version, or migration).
- Predictable fallout check (Step 3): module size `not affected: no file gains code`; skill size `not affected: no covered instruction file gains text`; pinned counts — `tests/tools/test_check_tool_descriptions_sync.py` and `tests/tools/test_find_tool.py` build `TOOL_DESCRIPTIONS.md` fixtures in `tmp_path` and pin no repo-wide tool count, so no test pins the old inventory; tool inventory — the nine row removals are required and planned (rows `84-85, 98-99, 336-340`); generated reference blocks `not affected: tools/ is not a generated-reference domain`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).

## Implementation steps
1. **Phase 1: Baseline capture**
   - [ ] Confirm the maintainer answer of 2026-12-21 (cycle closed; nine-file list approved) is recorded in the Background section of this Plan before any deletion in Phase 2 (REQ-001; N/A: no target file, verification against the Plan document itself)
   - [ ] Run `uv run pytest -m "not integration and not production_paths_allowed" --randomly-seed=1234` once and record pass/fail counts as the pre-change baseline (REQ-005)
   - [ ] Run `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py drift` to confirm a clean starting point (REQ-004, REQ-005)
2. **Phase 2: Retire the nine tools and their rows** (release unit RU-01)
   - [ ] Delete `tools/apply_audit_test_conversion_loop.py`, `tools/apply_audit_hand_decisions.py`, `tools/write_audit_hand_decisions.py`, `tools/rename_audit_slot_tests.py`, and `tools/normalize_audit_capture_tests.py` in the importer-before-importee order of the Design section (REQ-002)
   - [ ] Delete `tools/_mcp_capture_shapes.py`, `tools/_mcp_capture_rules.py`, `tools/_audit_capture_views.py`, and `tools/_audit_capture_rules.py` (REQ-003)
   - [ ] Remove rows `336-340` (five public tools) and rows `84-85, 98-99` (four helpers) from `tools/TOOL_DESCRIPTIONS.md` in the same change as the deletions (REQ-004)
   - [ ] Run `uv run python tools/check_tool_descriptions_sync.py` and confirm exit `0` (REQ-004, AC-003)
3. **Phase 3: Verification and inventory record**
   - [ ] Whole-word search for the nine names over `tools/`, `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, `docs/`, `AGENTS.md`, `routing.md`, `CLAUDE.md`; confirm every hit is a historical record (REQ-002, REQ-003, AC-002)
   - [ ] Run `uv run python tools/run_validation_gates.py drift` (exit `0`) and re-run the default suite selection; compare with the Phase 1 baseline and confirm no new failure (REQ-005, AC-004)
   - [ ] Re-run the two-stage inventory command recorded in the `Tool lifecycle` section and append a new dated run record with the post-retirement counts to `tools/TOOL_DESCRIPTIONS.md` (REQ-005, AC-005)

### Release units
**Unit**: RU-01 | **Phases**: 2 | **Reason**: the nine `tools/` file deletions and the nine row removals in `tools/TOOL_DESCRIPTIONS.md` land together; `check_tool_descriptions_sync.py` fails between a script deletion and its row removal, so the phase cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| The nine deleted files | Static search | `rg -w <name>` per name over `tools/`, `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, `docs/`, `AGENTS.md`, `routing.md`, `CLAUDE.md` | No hit outside historical records (`plans/done/`, `issues/done/`, historical run records) |
| `tools/TOOL_DESCRIPTIONS.md` | Automated sync check | `uv run python tools/check_tool_descriptions_sync.py` | Exit `0`; no row without a file and no file without a row |
| `tools/TOOL_DESCRIPTIONS.md` | Drift gate | `uv run python tools/run_validation_gates.py drift` | Exit `0` |
| Whole suite (default selection) | Regression run against baseline | `uv run pytest -m "not integration and not production_paths_allowed"` before and after | No new failure compared with the Phase 1 baseline |
| `Tool lifecycle` inventory record | Recorded command re-run | the two-stage inventory command of the `Tool lifecycle` section | New dated run record with post-retirement counts (121 public tools once the five public tools are gone, four fewer than the 126 recorded for toolretire001) |

## Risks
- **Risk**: the re-runnable conversion pass (the AGENTS.md Global Rule 7 extraction) is lost and a future cycle would have to be rebuilt → **Mitigation**: the maintainer stated the cycle is closed (2026-12-21); the restore path is `git revert` of the removal commit, which restores the scripts together with their rows, per the `Tool lifecycle` section.
- **Risk**: files outside the approved list get deleted (the 13 kept aids sit in the same directory) → **Mitigation**: the maintainer approved the exact nine-file list (2026-12-21); Phase 2 lists the paths individually; the Phase 3 whole-word search confirms the kept aids are still referenced.
- **Risk**: a surviving `tools/TOOL_DESCRIPTIONS.md` row or run record keeps naming a deleted helper → **Mitigation**: the Phase 3 whole-word search covers `tools/` itself, and `check_tool_descriptions_sync.py` plus the drift gate run on the changed file; historical records are exempt by the Assumptions definition of a live reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Baseline capture: maintainer-answer check, default suite selection, sync check, drift gate | Completed | — | — |  |
| 2 | Retire the nine tools and their rows (release unit RU-01) | Completed | — | 20261221-163711 |  |
| 3 | Verification and inventory record | Completed | — | 20261221-163711 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-111251_01_tools_apply_audit_test_conversion_loop.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_02_tools_apply_audit_hand_decisions.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_03_tools_write_audit_hand_decisions.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_04_tools_rename_audit_slot_tests.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_05_tools_normalize_audit_capture_tests.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_06_tools__mcp_capture_shapes.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_07_tools__mcp_capture_rules.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_08_tools__audit_capture_views.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_09_tools__audit_capture_rules.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-111251_10_tools_TOOL_DESCRIPTIONS.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-122354_auditret001_audit-tools-retire.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-072800
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: `tools/apply_audit_test_conversion_loop.py`, `tools/apply_audit_hand_decisions.py`, `tools/write_audit_hand_decisions.py`, `tools/rename_audit_slot_tests.py`, `tools/normalize_audit_capture_tests.py`, `tools/_mcp_capture_shapes.py`, `tools/_mcp_capture_rules.py`, `tools/_audit_capture_views.py`, `tools/_audit_capture_rules.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Summary and Required Changes (retire the five tools) | `tools/apply_audit_test_conversion_loop.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-002 | Issue Summary and Required Changes (retire the five tools) | `tools/apply_audit_hand_decisions.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-002 | Issue Summary and Required Changes (retire the five tools) | `tools/write_audit_hand_decisions.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-002 | Issue Summary and Required Changes (retire the five tools) | `tools/rename_audit_slot_tests.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-002 | Issue Summary and Required Changes (retire the five tools) | `tools/normalize_audit_capture_tests.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Explicit in issue |
| REQ-003 | Maintainer approval 2026-12-21 (Design: consumer scan found no consumer outside the family) | `tools/_mcp_capture_shapes.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-003 | Maintainer approval 2026-12-21 (Design: consumer scan found no consumer outside the family) | `tools/_mcp_capture_rules.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-003 | Maintainer approval 2026-12-21 (Design: consumer scan found no consumer outside the family) | `tools/_audit_capture_views.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-003 | Maintainer approval 2026-12-21 (Design: consumer scan found no consumer outside the family) | `tools/_audit_capture_rules.py` | 2 | AC-002 | `tests/tools/test_check_tool_descriptions_sync.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (the tools and their description rows are one release unit) | `tools/TOOL_DESCRIPTIONS.md` | 2, 3 | AC-003, AC-005 | `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_find_tool.py` | Explicit in issue |
| REQ-005 | Issue Testing Expectations | `tools/TOOL_DESCRIPTIONS.md` | 2, 3 | AC-003, AC-005 | `tests/tools/test_check_tool_descriptions_sync.py`, `tests/tools/test_find_tool.py` | Explicit in issue |
| REQ-001 | Issue Unresolved Questions; maintainer answer recorded in Background | N/A: verification only, no file row | 1 | AC-001 | AC-001 check of the Background record before Phase 2 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-111251 -->
