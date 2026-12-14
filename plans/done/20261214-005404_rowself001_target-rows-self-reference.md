## Goal
- Make `tools/check_plan_target_rows.py` count companions the way `skills/plan-to-implementation-procedure/SKILL.md` defines them: a test row is a companion when exactly one *other* row names it, and a row that names its own path in its `Related Tests` cell is never its own companion. Today the tool counts a self-naming row as a companion of itself, so a Plan whose test rows name themselves loses one document per row from its reported document count. The `itself` marker the tool already ignores gets a written convention in `templates/plan.md`, the one place the Issue's `Documentation Impact` names.

## Priority
Medium

## Scope
- **In-Scope**: excluding a row's own path from the companion references in `tools/check_plan_target_rows.py`; the module docstring line that states the exclusion; the three new test nodes in `tests/tools/test_check_plan_target_rows.py`; the one bullet in the `Implementation Target Files` rules list of `templates/plan.md` that states the `itself` convention.
- **Out-of-Scope**: the companion rule itself in `skills/plan-to-implementation-procedure/` (the tool is made to follow it); regenerating existing implementation procedures; rewriting the `Related Tests` cells of archived Plans; a warning in `tools/finalize_plan.py`; the other tools of this batch.
- **Dependencies**: N/A: none. The issue's own sibling scan and this cycle's re-scan found no open Issue or active Plan that names `tools/check_plan_target_rows.py` as a target row, and `templates/plan.md` is shared with one active Frozen Plan whose edit lands in a different rule bullet (recorded in `Assumptions`). No ordering between Plans or Issues is required.

## Background
- The Issue's claims hold at HEAD `d1e25aa34`. `main` collects names in `named_by` (`tools/check_plan_target_rows.py:43`) from every row's `Related Tests` cell, skipping only the literal `itself` (`:45-47`), and declares a `tests/` row a companion when `len(refs) == 1` (`:60-63`) — `refs` includes the row's own name. A scratch Plan (`/tmp/opencode/rowself001_probe.md`) reproduced the gap: row 1 `tests/tools/test_a.py` with its own path in the cell printed `companion: seq 1 tests/tools/test_a.py <- row 1` and `documents to generate: 3` for four rows (checked in Step 2).
- The rule the tool must follow is already written in the skill: a test file is a companion only when "exactly one other row names it in its `Related Tests` cell" (`skills/plan-to-implementation-procedure/SKILL.md`, Core Execution Rules, companion exception, condition (2)); `tools/TOOL_DESCRIPTIONS.md:178` and `:404` repeat the same wording ("named by exactly one other row"), so both stay correct once the tool follows the rule and neither needs an edit (checked in Step 2).
- The reliance search the Issue asks for (`AI Implementation Instruction` row 2) is empty at HEAD. A scan of every file in `plans/` and `plans/done/` for a `tests/` row named only by its own cell found no match (the scans printed `SELF-ONLY: 0` and `RELIES: 0` lines for `plans/done/`, and no line for `plans/`), and the captured companion output reports `companion test rows: 0` for three of the five active Plans (`/tmp/opencode/rowself001/pre_*.txt`, captured at HEAD before the change). Corrected at procedure time: this Plan and `20261214-072327_testsel001_impact-selected-cycle-tests` each report 1, because their test row uses the `itself` marker and is named by exactly one other row, so the current counting already agrees with the rule for them; the self-only scan itself (`SELF-ONLY rows: 0`) holds as claimed.
- The `itself` marker is today defined only in code: `tools/check_plan_target_rows.py:45` skips it, `tests/tools/test_check_plan_target_rows.py:99-105` (`test_the_itself_marker_is_ignored`) pins the skip, and `templates/plan.md` carries no `itself` text (`rg -n '\bitself\b' templates/plan.md` is empty), while its rules list states that a test file gets its own row (`:154-156`) and that `Related Tests` paths are written in backticks (`:165-169`) — a rule a bare `itself` marker does not conflict with, because `itself` is not a path (checked in Step 2).
- The consumer set is the tool's own test module and its two description rows: `uv run python tools/scan_change_consumers.py --seed tools/check_plan_target_rows.py` returns `tests/tools/test_check_plan_target_rows.py` (import at `:13`), the `tools/TOOL_DESCRIPTIONS.md:178` and `:404` rows, and a testmon line naming 2 recorded executions; `tools/finalize_plan.py` does not spawn the tool, and `rg -rn "check_plan_target_rows" docs/ scripts/ .github/ deploy/` finds nothing (checked in Step 2).
- Validation quality baseline (Step 5): `uv run radon cc` reports `main` at complexity `C` (`:41`) and `parse_rows` at `A`; `uv run vulture --min-confidence 80` reports nothing; `uv run bandit -q -c pyproject.toml` reports no issue. The module is 2400 B against the 32,768 B tools gate (`rules/tool-gates.md:21-22`) and holds no baseline row. `templates/plan.md` is 14351 B against its baselined ceiling 20480 B (`tools/check_skill_size.py --headroom`: headroom 6129 B), the same file `plans/20261213-184402_planbase001_baseline-row-shrinking-tool.md` adds one rule bullet to (checked in Step 5).

## Problem
The tool contradicts the rule its own description quotes: a test row that names only itself is reported as that row's companion, and one document per such row disappears from the `documents to generate:` count that `plan-to-implementation-procedure` Step 3 audits against. The `itself` marker that avoids the bug is understood by no document — only by the tool's skip and one test — so a Plan author who does not know it writes the buggy self-naming cell.

## Reason for Change
Every Plan cycle runs this tool (or its Step 3 audit) before generating procedure documents, and the Plans of this batch already write self-naming `Related Tests` cells: `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md` and `plans/20261214-002207_basecmp001_baseline-rerun-classify.md` each hold a test row naming its own path, and both currently report `companion test rows: 0` because the self-name inflates the count to two references. Following the rule makes those rows companions of their code row, which is what the companion rule intends.

## Implementation Intent
Add one condition to the name collection in `tools/check_plan_target_rows.py`: a token equal to the row's own `File Path` is not recorded as a reference. Keep the literal `itself` skip, the printed line formats, the duplicate detection, and exit 0 exactly as they are. Add the three test nodes the Issue names, and state in one new bullet of the `Implementation Target Files` rules list of `templates/plan.md` that a test file which is its own target is written as `itself` and is never its own companion.

## Requirements
- `REQ-001`: `tools/check_plan_target_rows.py` excludes a row's own `File Path` from the `Related Tests` references that can make it a companion, so a Plan whose `tests/` rows name their own path reports no companion and one document per row.
- `REQ-002`: a `tests/` row named by exactly one other row is still reported as a companion of that row (`companion: seq {n} {path} <- row {m}` with the other row's seq) and is subtracted from the document count, whether or not its own cell also names itself.
- `REQ-003`: the literal `itself` keeps its current behavior — skipped when collecting names, never a companion reference — and the printed output formats (`rows:`, `row {seq} {path} | tests:`, `companion:`, `companion test rows:`, `documents to generate:`, `duplicate rows:`) and the exit code `0` are unchanged.
- `REQ-004`: the `Implementation Target Files` rules list of `templates/plan.md` states the convention in one new bullet: a test file that is its own target writes `itself` in its `Related Tests` cell and is never its own companion; the file stays at or under its baselined 20480 B ceiling and `tools/check_workitem_structure.py --file templates/plan.md` still reports no finding.
- `REQ-005`: `tests/tools/test_check_plan_target_rows.py` covers the self-naming Plan, the real companion with a self-naming cell, and the `itself` case, while its seven existing test functions keep their assertions unchanged.

## Implementation Target Files
**Freeze status**: Frozen (`rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze) — Initial validation ran on every row at Step 8b; the pre-freeze checks
(`tools/finalize_plan.py --apply`) passed, and the overlap report
(`tools/check_plan_target_overlaps.py`: one finding on `templates/plan.md`, shared with
`plans/20261213-184402_planbase001_baseline-row-shrinking-tool.md`, judged compatible in
`Assumptions`; the report's `tools/TOOL_DESCRIPTIONS.md` finding names four sibling Plans and
does not include this Plan, which does not target that file).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_plan_target_rows.py` | Modify | the tool whose counting contradicts the rule it quotes: it records a row's own path as a reference and counts a self-named row as its own companion | `REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3 | `:43` builds `named_by` and `:45-47` skip only the literal `itself`; `:60-63` report a companion when `len(refs) == 1`, with `refs` read at `:60`; the probe printed `companion: seq 1 tests/tools/test_a.py <- row 1`; 2400 B, no row in `tools/check_module_size_tools_baseline.txt` against the 32,768 B gate (`rules/tool-gates.md:21-22`); `main` at radon `C` | `tests/tools/test_check_plan_target_rows.py` | Verified |
| `tests/tools/test_check_plan_target_rows.py` | Modify | companion of row 1: the self-naming Plan, the companion-with-self-name, and the unchanged `itself` behavior have no test beyond the marker skip today | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; AC-1, AC-2, AC-3, AC-5 | seven test functions (`:42-131`); `test_the_itself_marker_is_ignored` (`:99-105`) pins the current `itself` skip; the `_row` helper defaults `Related Tests` to `N/A: none` (`:21-23`), so no existing fixture names a test row through itself | `itself` | Verified |
| `templates/plan.md` | Modify | the rules list is the one place the Issue's `Documentation Impact` names, and it states the own-row rule and the backtick rule while carrying no `itself` text at all | `REQ-004`; AC-4 | `:154-156` "Record a test, configuration, schema, migration, deployment, or documentation file as its own row"; `:165-169` the backtick rule for `Related Tests` paths; `rg -n '\bitself\b' templates/plan.md` is empty; 14351 B against the 20480 B ceiling, headroom 6129 B (`tools/check_skill_size.py --headroom templates/plan.md`) | `tests/tools/test_check_skill_size.py`, `tests/tools/test_generate_workitem.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/plan-to-implementation-procedure/SKILL.md` | the Core Execution Rules companion exception whose condition (2) ("exactly one other row names it") the tool must follow; read, never edited (Issue `Constraints` row 2) | `REQ-001`, `REQ-002` |
| `skills/plan-to-implementation-procedure/workflow.md` | Step 3's companion audit runs this tool's counts against the generated documents, so its meaning of a companion is the contract the fix restores; read, never edited | `REQ-001` |
| `tools/TOOL_DESCRIPTIONS.md` | `:178` and `:404` already describe the tool with the rule's wording ("named by exactly one other row"), which is why this Plan changes neither row; read, never edited | `REQ-002` |
| `tools/_workitem_markdown.py` | `target_rows` (`:256-307`) is the shared parser the tool reads rows through; the fix adds no parser; read, never edited | `REQ-001`, `REQ-003` |
| `plans/20261213-184402_planbase001_baseline-row-shrinking-tool.md` | the active Frozen Plan that adds one rule bullet to the same `templates/plan.md` rules list (`Implementation steps` Phase 1, after the bullet at `:154`); its bullet ("MUST tighten the row") and this Plan's bullet must not collide; read, never edited | `REQ-004` |
| `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md` | an active Plan whose row 2 names its own test module in its `Related Tests` cell: the reproduced case whose companion report changes when the tool follows the rule (`/tmp/opencode/rowself001/pre_20261214-003839_reqtrace001_traceability-verification-reqs.txt` records the pre-change output) | `REQ-001`, `REQ-002` |
| `plans/20261213-215340_doc003_eventbus-audit-record-wording.md` | the active Plan that uses `itself` today (rows 2-3); its companion output must stay identical (Issue `Constraints` row 1) | `REQ-003` |
| `tests/tools/test_check_plan_target_rows.py` | its seven functions and the `_row`/`_run` helpers (`:21-37`) define the fixtures the new nodes reuse and the assertions that must not change; it is also target row 2 | `REQ-005` |

## Acceptance Criteria
- AC-1 (`REQ-001`): for a Plan whose target rows are all `tests/` files naming their own path, the tool prints `companion test rows: 0` and `documents to generate:` equal to the row count.
- AC-2 (`REQ-002`): a `tests/` row named by exactly one other row prints `companion: seq {its seq} {path} <- row {other row's seq}` and is subtracted from the document count, also when its own cell names its own path next to the other row's name.
- AC-3 (`REQ-003`): a cell holding only `itself` contributes no name and no companion (the existing `test_the_itself_marker_is_ignored` still passes), the printed line formats stay identical, and the exit code stays `0`.
- AC-4 (`REQ-004`): `templates/plan.md` holds one new bullet in its `Implementation Target Files` rules list stating that a test file which is its own target writes `itself` and is never its own companion; `uv run python tools/check_skill_size.py --headroom templates/plan.md` reports a non-negative headroom against 20480 B and `uv run python tools/check_workitem_structure.py --file templates/plan.md` prints `No findings.`
- AC-5 (`REQ-005`): `uv run pytest tests/tools/test_check_plan_target_rows.py -q -p no:randomly` exits 0 with the seven existing functions unedited and the three new nodes passing; `uv run ruff format --check`, `uv run ruff check`, and `uv run mypy --no-namespace-packages` on the changed Python files exit 0.

## Tests
- T-001 (`REQ-001`): a fixture Plan whose rows are two `tests/` files, one naming its own path in backticks and one naming `itself`; assert `companion test rows: 0` and `documents to generate: 2` (AC-1).
- T-002 (`REQ-001`, `REQ-002`): a fixture Plan with a tool row naming `tests/tools/test_x.py` and a test row naming `` `tests/tools/test_x.py` `` itself in its own cell; assert `companion: seq 2 tests/tools/test_x.py <- row 1` and `documents to generate: 1` (AC-2).
- T-003 (`REQ-003`): a fixture Plan mixing `itself` with a real companion name (one tool row naming the test row, the test row's cell holding only `itself`) asserting the companion still counts the other row and `itself` adds nothing, alongside the unchanged `test_the_itself_marker_is_ignored` (AC-3).
- T-004 (`REQ-005`): the seven existing functions run unedited (their fixtures never name a test row through itself, so every assertion holds before and after the counting change), and the new nodes join the same `_run` helper (AC-5).
- T-005 (`REQ-001` to `REQ-003`): run the changed tool over the five active Plans and the scratch probe and compare against the captured pre-change outputs (`/tmp/opencode/rowself001/pre_*.txt`, all currently `companion test rows: 0`): `plans/20261213-215340_doc003_eventbus-audit-record-wording.md` (`itself` user) and `plans/20261213-184402_planbase001_baseline-row-shrinking-tool.md` must be identical, and the rows of `plans/20261214-003839_reqtrace001_traceability-verification-reqs.md` and `plans/20261214-002207_basecmp001_baseline-rerun-classify.md` that name their own test module must become companions of their code row; record both diffs in the procedure Notes (AC-1 to AC-3).
- T-006 (`REQ-004`, `REQ-005`): `uv run python tools/check_skill_size.py --headroom templates/plan.md` then `uv run python tools/check_skill_size.py`, `uv run python tools/check_workitem_structure.py --file templates/plan.md`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`N/A: no docs/*.md change` drives this Plan: `rg -rn "check_plan_target_rows" docs/` returns no file, so no `docs/` page describes the tool. The documentation place the Issue names is `templates/plan.md`, which is a modification target here (row 3). The two description rows of the tool in `tools/TOOL_DESCRIPTIONS.md` (`:178`, `:404`) already state the rule's wording ("named by exactly one other row") and become accurate rather than stale when the tool follows it, so this Plan changes neither row.

## Assumptions
- The owner accepts the recommended answer to the Issue's first `Unresolved Question` (document in `templates/plan.md`, not warn in `tools/finalize_plan.py`), per this batch's instruction to proceed with the recommended option: the convention is a rule an author must apply *before* running any check, and `tools/finalize_plan.py` does not even spawn this tool today, so a warning there would need a new spawn plus a second documentation place (`REQ-004`; Design decision `D3`).
- No archived or active Plan relies on the current counting: the Issue's second `Unresolved Question` is resolved by the measured scans — no `tests/` row in `plans/` or `plans/done/` is named only by its own cell, and three of the five active Plans report `companion test rows: 0`; this Plan and `20261214-072327_testsel001_impact-selected-cycle-tests` report 1, recorded as a correction at procedure time (`/tmp/opencode/rowself001/pre_*.txt`). The change therefore moves Plans toward the rule instead of breaking a stored expectation.
- The companion status of the two Plans of this batch whose test rows name their own module changes in the intended direction: their test rows become companions of their code rows, which satisfies `skills/plan-to-implementation-procedure/SKILL.md` companion condition (2) and lowers their future document counts by one. Neither Plan has a generated procedure document yet, so no existing procedure needs regeneration (Issue `Out-of-Scope` row 1 is not violated).
- `templates/plan.md` is also a target row of `plans/20261213-184402_planbase001_baseline-row-shrinking-tool.md`, an active Frozen Plan. That Plan inserts its bullet after the `Record a test, configuration, …` bullet (`:154-156`); this Plan appends its bullet at the end of the same rules list, after the `Order rows by implementation sequence` bullet (`:170-173`). No bullet is edited by both Plans and neither behavior claim overlaps, so the overlap report's finding on `templates/plan.md` is judged compatible and the two edits are applied one after the other with `tools/check_skill_size.py` re-run after each.
- `tools/TOOL_DESCRIPTIONS.md` stays out of this Plan's targets for the same reason: its rows quote the skill rule's wording, which this Plan makes true of the tool rather than falsifying.
- `templates/` and `tools/` are not rsynced by `deploy/deploy.sh` (it syncs `scripts/`, `registry/`, `tests/`, `docs/` at `:76-85` and `:204-212`), so no deployment change is needed.

- Step 3a finding (procedure cycle): the recorded `Evidence revision` is not resolvable in this repository (`git cat-file` fails for `6791522e395f49911626fb98fd74a12a15d8f2bb`, so `tools/check_evidence_freshness.py check` exits 2), so every claim was re-verified at the current HEAD. `tools/check_plan_target_rows.py` still measures 2400 B over 73 lines with `main` at radon `C` and `parse_rows` at `A`; `templates/plan.md` measures 14351 B against the 20480 B ceiling, leaving 6129 B of headroom, and the rules-list bullets sit at `:154-156`, `:165-169`, and `:170-173`, which the cites above now carry. The 4-row probe reproduces the bug (`companion: seq 1 tests/tools/test_a.py <- row 1`, `companion test rows: 2`, `documents to generate: 2`), and the post-change expectation matches the fix.
- Step 3a finding (procedure cycle): the companion classification this Plan documents is what its own rows produce under `skills/plan-to-implementation-procedure/SKILL.md` condition (2), so this cycle generates 2 documents (rows 1 and 3), with row 2 covered as row 1's companion. Condition (3) holds for row 2, which is named in row 1's `Related Tests` cell. The tool's current output agrees for this Plan only because its row 2 uses `itself`; for the two batch Plans whose test rows name their own path it reports 0, and after the fix it reports 1 for them, giving 4 documents for `20261214-002207_basecmp001_baseline-rerun-classify` and 3 for `20261214-003839_reqtrace001_traceability-verification-reqs`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/TOOL_DESCRIPTIONS.md:178` and `:404` need wording that mentions the self-name exclusion explicitly | Their current text is the skill rule's wording, and no artifact states that a tool description must restate each counting detail | Resolved as Design decision `D5`: leave both rows unchanged (`REQ-002`); if the implementer finds the text misleading after the change, refreshing it is a `check_tool_descriptions_sync.py`-verified text-only addition outside the frozen table | False |
| UNK-02 | How many future procedure documents each affected Plan will generate once its self-naming test rows become companions | `plan-to-implementation-procedure` Step 3 recomputes the count at procedure time; no artifact records a fixed count for the affected Plans | Not blocking: T-005 records the measured document-count change per Plan in the procedure Notes; the affected Plans generate their procedures after this Plan lands | False |
| UNK-03 | The exact wording of the new `templates/plan.md` bullet, given the backtick rule at `:165-169` requires `Related Tests` paths in backticks while `itself` is a marker, not a path | No artifact fixes marker phrasing | Resolved at implementation: state `itself` in backticks as a marker and keep it out of the `tests/...py` path list the `:165` rule governs, then re-run `uv run python tools/check_workitem_structure.py --file templates/plan.md` (no `plain-path-citation` finding) and `uv run python tools/check_skill_size.py --headroom templates/plan.md` (AC-4) | False |
| UNK-04 | Whether `main`'s radon complexity `C` needs a split while implementing | The current grade is `C`, and no artifact fixes a complexity ceiling per function | Not blocking: `rules/toolchain.md` runs `radon cc` with grade thresholds in CI; the change adds one comparison condition, and the gate re-runs in T-006 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_plan_target_rows.py` | Modify | Low (only its own test module imports it; no CI, hook, script, or Plan cycle consumes its stdout programmatically) | 3 | maintainer | not applicable (not rsynced) |
| `tests/tools/test_check_plan_target_rows.py` | Modify | Low | 1 | maintainer | not applicable (rsynced with `tests/`, no new path) |
| `templates/plan.md` | Modify | Medium (the Plan skeleton every issue-to-plan cycle generates from, and a file shared with one active Frozen Plan of this batch) | 11 | maintainer | not applicable (not rsynced) |

## Design
- `D1` — Fix the collection, not the decision. Exclusion happens where names are recorded: a token equal to the row's own `File Path` is not appended to `named_by` (`:45-47`), so `refs` holds only other rows and the existing `len(refs) == 1` test (`:61`) becomes the rule's condition unchanged. Rejected: filtering own refs at the companion decision (`:60`), which leaves a self-name inflating any other use of `named_by` and splits the same rule across two places.
- `D2` — `itself` keeps its meaning of "a self-reference that is not a companion". The literal skip at `:45` stays, `test_the_itself_marker_is_ignored` stays unedited, and a self-reference written as a path is now skipped by the same reasoning (Design decision `D1`), which is what `REQ-004` states in prose. Constraint check: a Plan using `itself` today keeps an identical report, because `itself` contributes to no `named_by` entry before or after.
- `D3` — One documentation place, the Plan template. The new bullet goes into the `Implementation Target Files` rules list of `templates/plan.md`, after the `Order rows by implementation sequence` bullet (`:170-173`), stating the `itself` marker and the never-own-companion rule. Rejected: the `tools/finalize_plan.py` warning option — it would add a spawn of this tool to a freeze gate, a warning contract, its tests, and a second description row, exceeding this Issue's `AI Implementation Instruction` row 3 bound of "the tool, its tests, and one documentation place". Rejected: `skills/plan-to-implementation-procedure/SKILL.md` — the skill rule is correct already and the Issue's `Constraints` row 2 forbids touching it.
- `D4` — Tests reuse the existing helpers and pin the counts, not the whole stdout. The new nodes build fixtures through `_row`/`_run` (`tests/tools/test_check_plan_target_rows.py:21-37`) and assert the `companion test rows:` and `documents to generate:` lines, the same assertions the existing nodes use; `test_a_backticked_plan_reports_its_companion`, `test_a_test_row_named_by_two_rows_is_not_a_companion`, `test_a_semicolon_list_names_both_tests`, and the others keep their assertions because none of their fixtures names a test row through itself (the `_row` default is `N/A: none`).
- `D5` — Description rows follow the rule, so they stay. `tools/TOOL_DESCRIPTIONS.md:178` and `:404` already phrase the companion as "named by exactly one other row"; making the tool follow that sentence removes the only inconsistency and requires no text change (UNK-01). `check_tool_descriptions_sync.py` still exits 0 because no tool is added or removed and no usage line changes.
- `D6` — Output contract untouched. Every printed prefix (`rows:`, `row {seq} {path} | tests:`, `companion:`, `companion test rows:`, `documents to generate:`, `duplicate rows:`), the `,`/`;` cell split, and exit `0` stay; the fix is one added condition inside the existing loop, keeping `main`'s radon grade unchanged at `C` (measured before the change).
- Consumer scan (`tools/scan_change_consumers.py`, Step 2): `--seed tools/check_plan_target_rows.py` returns the test module importer (`tests/tools/test_check_plan_target_rows.py:13`), the two `tools/TOOL_DESCRIPTIONS.md` rows (`:178`, `:404`), the tool's own usage line, and a testmon line naming 2 recorded executions; no `scripts/` module, CI workflow, or hook imports or spawns the tool, and `rg -rn "check_plan_target_rows" docs/ scripts/ .github/ deploy/` is empty, so no additional row is created.
- Predictable fallout check (`skills/issue-to-plan/workflow.md` Step 3): module size — 2400 B against the 32,768 B tools gate (`rules/tool-gates.md:21-22`), not baselined, so no split row and no baseline row; instruction-file size — `templates/plan.md` is baselined at 20480 B with 6129 B headroom measured at HEAD, and one bullet fits; `tools/check_plan_target_rows.py` is not an instruction file; pinned counts — `tests/tools/test_check_plan_target_rows.py` pins companion and document counts for its own fixtures only (its fixtures use `N/A: none` defaults, so no fixture self-names a test row and no assertion changes), and no test outside that module reads the tool's counts; tool inventory — no tool is added or removed, so `tools/check_tool_descriptions_sync.py` and its `ALLOWED_VERBS`/`WEAK_VERB_TOOLS` lists (`tools/check_tool_descriptions_sync.py:47-65`) are untouched; generated blocks — no `scripts/` module, no `registry/manifests/` entry, and no reference-table generator touches these paths, so no manifest or generated row changes (checked in Step 3).
- Path A classification (Step 3): three modification targets, at the `skills/issue-to-plan/SKILL.md` Routing Path A limit; no public or runtime-facing interface changes (the tool's stdout prefixes and exit code are unchanged, `REQ-003`), and no database schema is touched. Step 3's direct-verification inspection ran (the probe reproduction, the reliance scans of `plans/` and `plans/done/`, the consumer scan above, and the pre-change companion captures), and Step 5's validation quality baseline is recorded in `Background`. No Path B criterion was found at Step 3 or Step 5, so no reclassification is recorded.

## Implementation steps
1. **Phase 1: the companion counting (row 1)**
   - [ ] Skip a token equal to the row's own `File Path` when recording `Related Tests` names, keep the literal `itself` skip, and keep every printed prefix, the cell split, the duplicate detection, and exit `0` unchanged (`REQ-001`, `REQ-002`, `REQ-003`; `tools/check_plan_target_rows.py`)
   - [ ] Update the module docstring's companion bullet so it states that a row's own path never makes it a companion (`REQ-001`, `REQ-002`, `REQ-003`; `tools/check_plan_target_rows.py`)
2. **Phase 2: tests (row 2)**
   - [ ] Add the three nodes of `T-001` to `T-003` through the existing `_row`/`_run` helpers, keeping the seven existing functions unedited (`REQ-001` to `REQ-003`, `REQ-005`; `tests/tools/test_check_plan_target_rows.py`)
3. **Phase 3: the convention bullet (row 3)**
   - [ ] Append one bullet to the `Implementation Target Files` rules list of `templates/plan.md`, after the `Order rows by implementation sequence` bullet, stating that a test file which is its own target writes `itself` in its `Related Tests` cell and is never its own companion (`REQ-004`; `templates/plan.md`)
4. **Phase 4: verification (no target row)**
   - [ ] Run `uv run pytest tests/tools/test_check_plan_target_rows.py tests/tools/test_check_skill_size.py tests/tools/test_generate_workitem.py -q -p no:randomly`, `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed Python files, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, `uv run python tools/check_skill_size.py --headroom templates/plan.md`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_workitem_structure.py --file templates/plan.md`, `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py` (`REQ-003` to `REQ-005`; `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`, `templates/plan.md`)
   - [ ] Re-run the tool over the five active Plans and the scratch probe, diff each output against its `/tmp/opencode/rowself001/pre_*.txt` capture, and record in the procedure Notes which Plans stayed identical and which test rows became companions (`T-005`; `REQ-001` to `REQ-003`)
   - [ ] Check whether `deploy/deploy.sh` or `deploy/build_binaries.sh` needs a change: it does not, because `deploy.sh` syncs `scripts/`, `registry/`, `tests/`, and `docs/` only, and no file under `scripts/` or `config/` is touched (mandatory deployment check; `REQ-004`; `rules/skill-runtime.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_plan_target_rows.py` | Unit suite for the tool | `uv run pytest tests/tools/test_check_plan_target_rows.py -q -p no:randomly` | exit 0, the seven existing functions unedited plus the three new nodes (AC-1 to AC-3, AC-5) |
| `tools/check_plan_target_rows.py` | Characterization of the active Plans | `uv run python tools/check_plan_target_rows.py <plan>` for the five active Plans, diffed against `/tmp/opencode/rowself001/pre_*.txt` | `itself`-using and companion-free Plans identical; the self-naming test rows of the two Plans of this batch become companions (AC-1 to AC-3) |
| `tools/check_plan_target_rows.py` | Scratch reproduction | `uv run python tools/check_plan_target_rows.py /tmp/opencode/rowself001_probe.md` after the change | row 1 no longer a companion of itself, `companion test rows: 1` (row 4 <- row 3), `documents to generate: 3` (AC-1, AC-2) |
| `tools/check_plan_target_rows.py` | Lint, typing, size gate | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | all exit 0; the module stays at 2400 B plus a few bytes under the 32,768 B gate (AC-5) |
| `templates/plan.md` | Instruction-file size gate | `uv run python tools/check_skill_size.py --headroom templates/plan.md` then `uv run python tools/check_skill_size.py` | headroom stays non-negative against the 20480 B ceiling and the gate exits 0 (AC-4) |
| `templates/plan.md` | Structure | `uv run python tools/check_workitem_structure.py --file templates/plan.md` | `No findings.` (AC-4) |
| `templates/plan.md` | Skeleton stability | `uv run pytest tests/tools/test_generate_workitem.py -q -p no:randomly` | exit 0: the Plan skeleton the generator emits is unchanged (the bullet lands outside the fenced skeleton) |
| repository | Gates for the changed files | `uv run python tools/run_validation_gates.py` | all selected gates Pass |
| repository | diff-cover baseline | `uv run python tools/run_validation_gates.py` | `N/A: no scripts/ Python file changes, so `rules/toolchain.md` section 7 measures nothing and the 90 % threshold is unchanged |

## Risks
- **Risk**: a Plan or procedure cycle relied on a self-named row being counted as a companion, and the change silently lowers its document count → **Mitigation**: the Issue's reliance search ran against `plans/` and `plans/done/` with no match, all five active Plans report `companion test rows: 0` at HEAD (`/tmp/opencode/rowself001/pre_*.txt`), and T-005 records the post-change diff per Plan (AC-1).
- **Risk**: the new `templates/plan.md` bullet collides with the bullet the active Frozen `planbase001` Plan inserts in the same rules list → **Mitigation**: `D3` fixes this Plan's position at the end of the list (after `:170-173`) while that Plan inserts after `:154-156`; the overlap finding is judged compatible in `Assumptions`, and both Plans re-run `tools/check_skill_size.py` after their edit (AC-4).
- **Risk**: the counting change reclassifies a real companion (a row named by exactly one other row) and breaks the constraint that such Plans keep their result → **Mitigation**: `REQ-002` and T-002 pin the other-row reference, the existing `test_a_backticked_plan_reports_its_companion` and `test_a_semicolon_list_names_both_tests` fixtures contain no self-name and must pass unedited, and `doc003` (`itself` user) is diffed byte-identical in T-005 (AC-2, AC-3).
- **Risk**: a new fixture accidentally encodes the buggy counting (a self-named row expected as a companion) → **Mitigation**: `D4` requires the three nodes to assert only the rule's two outcomes (companion with one other name, none with only own names), and the module's existing default cell `N/A: none` keeps old fixtures self-free (AC-1, AC-2).
- **Risk**: the template edit grows `templates/plan.md` past its baselined ceiling or trips the structure checker's path rules → **Mitigation**: 6129 B headroom measured at HEAD, the bullet states `itself` as a marker rather than a `tests/...py` path (UNK-03), and the `Validation plan` re-runs both gates after the edit (AC-4).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. The phase-to-step mapping follows
`rules/workflow-lifecycle.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: companion counting and docstring in `tools/check_plan_target_rows.py` (row 1) | In Progress | — | — | own-path skip only |
| 2 | Phase 2: tests in `tests/tools/test_check_plan_target_rows.py` (row 2) | In Progress | — | — | seven existing functions unedited |
| 3 | Phase 3: convention bullet in `templates/plan.md` (row 3) | In Progress | — | — | appended after the order-rows bullet |
| 4 | Phase 4: verification (no target row) | Pending | — | — | no deploy step applies |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-175552_01_tools_check_plan_target_rows.py.md | 1,4 | Procedure | Pending | — | — |
| implementations/20261214-175552_03_templates_plan.md.md | 3,4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261213-170618_rowself001_target-rows-self-reference.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-005404
- **Evidence revision**: 6791522e395f49911626fb98fd74a12a15d8f2bb
- **Related target files**: `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`, `templates/plan.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` row 1 and `Acceptance Criteria` row 1; the `named_by` collection at `tools/check_plan_target_rows.py:43`, `:45-47` and the reproduced probe printing `companion: seq 1 tests/tools/test_a.py <- row 1`; the companion rule condition (2) in `skills/plan-to-implementation-procedure/SKILL.md` | `tools/check_plan_target_rows.py` | 1 | AC-1 | T-001, T-002, T-005, Validation plan rows 2, 3 | Confirmed by repository evidence |
| REQ-001 | Issue `Testing Expectations` row 1; no node in `tests/tools/test_check_plan_target_rows.py` (`:42-131`) builds a fixture whose test row names its own path, and the `_row` default is `N/A: none` (`:21-23`) | `tests/tools/test_check_plan_target_rows.py` | 2 | AC-1 | T-001, T-002, T-004, Validation plan rows 1, 3 | Confirmed by repository evidence |
| REQ-002 | Issue `Constraints` row 1 and `Acceptance Criteria` row 2; the `len(refs) == 1` companion test at `tools/check_plan_target_rows.py:60-63` and the identical wording of `tools/TOOL_DESCRIPTIONS.md:178`, `:404` | `tools/check_plan_target_rows.py` | 1 | AC-2 | T-002, T-005, Validation plan rows 2, 3 | Confirmed by repository evidence |
| REQ-002 | Issue `Acceptance Criteria` row 2; `test_a_backticked_plan_reports_its_companion` (`tests/tools/test_check_plan_target_rows.py:42-56`) and `test_a_semicolon_list_names_both_tests` (`:109-122`) pin companion counting only for self-free fixtures | `tests/tools/test_check_plan_target_rows.py` | 2 | AC-2 | T-002, T-004, Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Issue `Acceptance Criteria` row 3 and `Constraints` row 1; the literal skip at `tools/check_plan_target_rows.py:45` and `test_the_itself_marker_is_ignored` (`tests/tools/test_check_plan_target_rows.py:99-105`); the `itself` cells of `plans/20261213-215340_doc003_eventbus-audit-record-wording.md` rows 2-3 | `tools/check_plan_target_rows.py` | 1 | AC-3 | T-003, T-005, Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Issue `Acceptance Criteria` row 3; the only `itself` node in `tests/tools/test_check_plan_target_rows.py` (`:99-105`) asserts the skip for a lone `itself` cell, not a mix with a real companion name | `tests/tools/test_check_plan_target_rows.py` | 2 | AC-3 | T-003, T-004, Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Issue `Required Changes` row 3, `Documentation Impact`, and `Acceptance Criteria` row 4; `templates/plan.md:154-156`, `:165-169` with the empty `rg -n '\bitself\b' templates/plan.md`, and the 6129 B headroom measured against the 20480 B ceiling | `templates/plan.md` | 3 | AC-4 | T-006, Validation plan rows 5, 6, 7 | Explicit in issue |
| REQ-005 | Issue `Required Changes` row 2 and `Testing Expectations` row 1; the seven test functions at `tests/tools/test_check_plan_target_rows.py:42-131` and the `N/A: none` fixture default at `:21-23` | `tests/tools/test_check_plan_target_rows.py` | 2 | AC-5 | T-001, T-002, T-003, T-004, T-006, Validation plan rows 1, 4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-175552 -->
