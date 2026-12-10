## Goal
- Make `tools/check_conftest_integrity.py` verify manifest completeness: every autouse fixture the root conftest defines must also be named by the manifest, and the two fixtures the manifest currently omits are registered.

## Priority
Medium

## Scope
- **In-Scope**: register `_reset_db_write_gate` and `_reset_config_loader_state` in `REQUIRED_AUTOUSE_FIXTURES`; add the reverse comparison (conftest autouse fixture names against the manifest) inside `find_conftest_findings`, reusing `extract_autouse_fixture_names`; add the new finding category to the checker's documented findings list; add pins for the new rule; update the tool's row in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: any change to fixture behavior in `tests/conftest.py`; extending the guard to non-autouse fixtures, module-level state, or conftest files outside the root conftest; the shared resolver stub fixture (issue `test004`); the test-taxonomy skip-marker rule (issue `test003`); a state file, cache, or baseline for the manifest.
- **Dependencies**: N/A: none. Issue `test004` follows this Plan's rule, but its fixture is non-autouse so it needs no registration and no ordering is required; this Plan is not blocked by it.

## Background
- The guard exists because of a recorded incident: `tests/conftest.py` was renamed aside and pytest collected nothing for about a month, producing about 130 order-dependent failures with no import error or collection failure (`tools/check_conftest_integrity.py:5-27`).
- `REQUIRED_AUTOUSE_FIXTURES` names four fixtures (`tools/check_conftest_integrity.py:66-71`). The root conftest defines six autouse fixtures (`tests/conftest.py:405, 423, 440, 469, 504, 542`); the two not in the manifest are `_reset_db_write_gate` (`tests/conftest.py:423`) and `_reset_config_loader_state` (`tests/conftest.py:542`). Confirmed by running `extract_autouse_fixture_names` (`tools/check_conftest_integrity.py:104-133`) against the current conftest: it returns six names against a manifest of four, and `uv run python tools/check_conftest_integrity.py` prints `No findings.` with exit 0.
- Re-verified at `20261210-140344` (`plan-to-implementation-procedure` Step 3a): the fixture names, the six-versus-four count, and the clean tool run are unchanged; the `tests/conftest.py` line numbers this Plan cited (`381, 399, 416, 445, 480, 518`) are all exactly 24 lines low, because `tests/conftest.py` gained fixtures after the Plan was generated, and are corrected here and in the tables below.
- Both unregistered fixtures are state resets: `_reset_db_write_gate` calls `db.write_gate.get_write_gate().reset()` (`tests/conftest.py:423-437`) and `_reset_config_loader_state` clears `ConfigLoader` class state (`tests/conftest.py:542`). The pin that depends on the root-conftest config-loader reset is `tests/agent/test_context.py:58`, which asserts `ConfigLoader._allowed_files` without resetting it. `tests/shared/test_config_loader.py:235` is not such a pin: that module defines its own module-local autouse reset fixture `reset_class_state` (`tests/shared/test_config_loader.py:30-35`), and `tests/agent/test_config_permission_cross_server.py:13-19` defines its own `reset_config_loader` fixture the same way. The failure the new rule prevents is therefore cross-module leakage, not leakage inside a self-resetting module.
- The checker is read-only, AST-based, and never imports a test module (`tools/check_conftest_integrity.py:104-133`); its exit code is gated because all documented categories are definite defects (`tools/TOOL_DESCRIPTIONS.md:321`), and `.pre-commit-config.yaml:110` runs it.
- The docstring records a deliberate trade-off, that the manifest is hardcoded because an auto-derived design would need its own state file (`tools/check_conftest_integrity.py:28-34`). The maintainer's decision of 2026-12-09 replaces that record: the guard owns completeness, so it compares the conftest against the manifest.

## Problem
- The current green run proves the manifest is complete only against itself. `uv run python tools/check_conftest_integrity.py` reports `No findings` today while two of the six autouse fixtures in the root conftest are unregistered, so removing or de-autousing either one produces no finding.
- The documented rule "add its name here too" depends on a human remembering it, and the current state shows the rule did not hold.

## Reason for Change
- The failure class this guard exists to catch is invisible at the moment it happens for those two fixtures; the cost appears later as order-dependent failures across unrelated modules. Making the guard read the conftest and compare it with the manifest turns the rule into an executable check.

## Implementation Intent
- Keep the guard narrow, read-only, and free of any state file. Add one direction to the existing comparison: the manifest names a fixture the conftest lacks (already reported), and the conftest has an autouse fixture the manifest lacks (new). Reuse the AST pass that already runs, so no second parse and no import of a test module.
- Register the two fixtures so the real repository conftest stays clean under the new rule; the repository itself becomes the pin for completeness.
- Report the new finding as a definite defect, consistent with the existing three categories, and keep the output shape and exit-code semantics unchanged.

## Requirements
- `REQ-001`: `REQUIRED_AUTOUSE_FIXTURES` names all six autouse fixtures of the root conftest, including `_reset_db_write_gate` and `_reset_config_loader_state`.
- `REQ-002`: `find_conftest_findings` reports one finding per autouse fixture present in `tests/conftest.py` and absent from the manifest, with a new category `conftest-fixture-not-registered` naming that fixture, read from the AST and without importing a test module.
- `REQ-003`: Pins for the new rule exist in the tool's test module, and the existing pins' asserted behavior is unchanged, including `test_real_conftest_has_no_findings`, which becomes a completeness pin over the real conftest.
- `REQ-004`: The checker's documented findings list states the new category, and the paragraph that recorded the hardcoded-list trade-off states that the guard verifies completeness instead.
- `REQ-005`: `tools/TOOL_DESCRIPTIONS.md` row for the tool matches the tool as run, including the new category.
- `REQ-006`: The output shape (`No findings`, `--format json|csv`) and the gated exit code are unchanged, so the pre-commit hook, the gate row, and the CI step keep working.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_conftest_integrity.py` | Modify | Register the two missing fixtures in `REQUIRED_AUTOUSE_FIXTURES`, add the reverse comparison in `find_conftest_findings`, and rewrite the documented findings list and the trade-off paragraph. | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-006` | `tools/check_conftest_integrity.py:66-71` (four names), `:104-133` (`extract_autouse_fixture_names`), `:136-166` (`find_conftest_findings`), `:28-34` (trade-off paragraph); running the tool on the current repository prints `No findings.` with exit 0 (re-verified at 20261210-140344) | `tests/tools/test_check_conftest_integrity.py` | Verified |
| `tests/tools/test_check_conftest_integrity.py` | Modify | Add pins for the new category: a conftest autouse fixture absent from the manifest produces one finding naming it; a fixture present in the manifest produces none; the real conftest reports no finding after registration. | `REQ-003` | `tests/tools/test_check_conftest_integrity.py:176-181` (`test_real_conftest_has_no_findings`); nine existing pins, none covering the reverse comparison. Re-verified at `20261210-140758`: two of the nine (`test_removed_session_guard_is_reported` `:140-153`, `test_guard_present_but_not_autouse_is_reported` `:155-174`) assert `len(findings) == 1` against the hand-written three-fixture `_OLDER_FIXTURES` block (`:122-133`) while passing the full manifest, so their conftest text MUST be derived from `cci.REQUIRED_AUTOUSE_FIXTURES` for those counts to survive the two added names | `tests/tools/test_check_conftest_integrity.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | The tool's row lists three categories; it must state the fourth. | `REQ-005` | `tools/TOOL_DESCRIPTIONS.md:321` (row states "Verifies three things") | N/A: the sync gate `tools/check_tool_descriptions_sync.py`, not a test module | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/conftest.py` | The comparison reads it; the Plan MUST NOT change it. Six autouse fixtures are the input the manifest must cover (`tests/conftest.py:405, 423, 440, 469, 504, 542`). | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | Confirms the hook runs the tool, so the new category changes the hook's findings, not its invocation (`.pre-commit-config.yaml:110`). | `REQ-006` |
| `tests/tools/test_run_validation_gates.py` | Confirms the gate mapping for `tests/conftest.py` and `tests/agent/conftest.py` already names the tool, so no gate row changes (`tests/tools/test_run_validation_gates.py:185, 208-209`). | `REQ-006` |

## Acceptance Criteria
- AC-001 (REQ-001): the manifest names six fixtures, and the two named in the Issue are among them.
- AC-002 (REQ-002): a conftest containing an autouse fixture the manifest does not name produces exactly one finding naming that fixture, and the real repository conftest produces no finding after registration.
- AC-003 (REQ-003): the new pins run in `tests/tools/test_check_conftest_integrity.py` and all nine existing pins still pass.
- AC-004 (REQ-004): `uv run python tools/check_docstrings.py` reports nothing for the changed tool file, and the documented findings list names four categories.
- AC-005 (REQ-005): `uv run python tools/check_tool_descriptions_sync.py` passes after the row is updated.
- AC-006 (REQ-006): `uv run python tools/check_conftest_integrity.py` prints `No findings.` on the current repository and exits 0; `--format json` and `--format csv` output shapes are unchanged.

## Tests
- `REQ-002`, `REQ-003`: unit pins with a temporary conftest containing an autouse fixture that the passed manifest does not name, asserting one finding naming it; and a pin with the fixture in the manifest, asserting no finding.
- `REQ-001`, `REQ-003`: regression pin over the real `tests/conftest.py`: no finding, and every autouse fixture found in it appears in the manifest.
- `REQ-003`: keep the existing pins for `conftest-missing`, `conftest-suspicious-backup-file`, and `conftest-missing-fixture` passing unchanged.
- `REQ-004`, `REQ-005`: documentation gates — `uv run python tools/check_docstrings.py`, `uv run python tools/check_tool_descriptions_sync.py`.
- `REQ-006`: the tool's own run plus `git add -N` for the new pins and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
- N/A: no `docs/*.md` content change. The records that must change are the tool's docstring (the documented findings list and the trade-off paragraph, `REQ-004`) and the tool's row in `tools/TOOL_DESCRIPTIONS.md` (`REQ-005`). No file list, symbol table, or per-fixture description table is added, per `skills/DESIGN.md` Docs content policy. No new `docs/00_governance/governance_03_issue-and-uncertainty-management.md` entry: the decision is recorded in the Issue and in this Plan.

## Assumptions
- The new category is a definite defect, so it follows the existing gated exit code (`tools/TOOL_DESCRIPTIONS.md` row for the tool states that all categories are definite defects).
- The guard stays scoped to the root conftest path the tool already defines; nested `conftest.py` files are not compared.
- The tool remains read-only: no state file, cache, or self-modifying baseline.
- No open procedure edits `tests/conftest.py`. The two procedures that referenced it are archived and executed under `implementations/done/` (`implementations/done/20261207-191709_14_tests_conftest.py.md`, `implementations/done/20261209-144659_10_tests_conftest.py.md`), and neither names an autouse fixture, so they cannot conflict with this rule; this Plan adds no `tests/conftest.py` row (re-verified at 20261210-140344).
- Overlap judgment: compatible with the test-audit Plan for issue `test004`, which adds a non-autouse fixture and therefore needs no registration; recorded here, not as an ordering dependency. Confirmed against `issues/20261209-180646_test004_shared-stub-fixture.md`, which states the fixture is non-autouse and needs no manifest change.
- Overlap judgment (`tools/TOOL_DESCRIPTIONS.md`, re-run at 20261210-140344 with `tools/check_plan_target_overlaps.py`): two open Frozen Plans target the file. This Plan updates the `check_conftest_integrity.py` row (`tools/TOOL_DESCRIPTIONS.md:321`); `plans/20261210-092043_ci002_reference-table-check-type-rag-keyerror.md` updates the `generate_reference_table.py` row (`tools/TOOL_DESCRIPTIONS.md:294`). The two Plans named by the 20261209-194613 judgment, `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md` and `plans/20261208-110540_memc006_memory-docs-gate-regen.md`, are now archived in `plans/done/`. The rows are disjoint and the designs do not contradict each other: compatible, no sequencing needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether "load-bearing" in the manifest comment needs a definition, since under the completeness rule membership no longer depends on it. | No recorded definition of the term in `rules/` or `docs/`; the docstring uses it as the update rule. | Resolved with the recommended wording at `20261210-140344`: the term is dropped rather than defined. `REQ-004` rewrites the paragraph so the manifest is complete by construction — every autouse fixture defined in `tests/conftest.py` MUST be named by `REQUIRED_AUTOUSE_FIXTURES`, and the checker reports one finding for each autouse fixture the manifest does not name — and the inline comment at `tools/check_conftest_integrity.py:63-65` states the same rule in one sentence. Non-blocking either way; the membership rule does not depend on the answer. | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_conftest_integrity.py` | Modify | Medium — the tool gates every `tests/**` change through `rules/tool-gates.md`, `.pre-commit-config.yaml:110`, and the CI step | N/A | N/A | not applicable (rsynced) |
| `tests/tools/test_check_conftest_integrity.py` | Modify | Low — pins of one tool module | N/A | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low — documentation row checked by the sync gate | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: three target rows, no public or runtime-facing interface change, no schema change.
- One AST pass, two directions. `find_conftest_findings` already calls `extract_autouse_fixture_names`; the new rule reuses that result instead of parsing twice, so the checker keeps its read-only, no-import property (`tools/check_conftest_integrity.py:104-133`).
- Category naming follows the existing vocabulary (`conftest-missing`, `conftest-suspicious-backup-file`, `conftest-missing-fixture`); the new one is `conftest-fixture-not-registered`, so the machine-readable `--format json` rows keep the same three keys and consumers need no change.
- Predictable fallout check (checked in Step 3): module size 8191 B against the 32768 B gate — passes, no split row; no covered instruction file gains text; pinned counts — `tests/tools/test_check_conftest_integrity.py` pins `len(findings)` per scenario and one membership pin, and no pin asserts the manifest length, so registering two names breaks nothing; tool inventory — no tool added or removed, only the existing row's text changes; generated blocks — the tool is not in the generated-reference domain.
- Consumer scan for the changed constant: the only reader outside the tool is `tests/tools/test_check_conftest_integrity.py`, which passes the manifest as an argument; the pre-commit hook and the gate mapping read the tool's exit code, not the constant. No additional row.
- Deterministic emission (recorded at `20261210-140344`): `extract_autouse_fixture_names` returns a `set` (`tools/check_conftest_integrity.py:104-133`), so the new loop MUST iterate `sorted()` over the unregistered names. The existing forward loop iterates the manifest tuple and is already ordered; without sorting, the new findings would appear in an arbitrary order and the pins that assert `findings[0]` would be unstable.
- Docstring wording the `REQ-004` rewrite must fix in the same step: the paragraph at `tools/check_conftest_integrity.py:16-18` says "only two concrete signals" while the list beneath it already has three entries, and `:43` says "all three categories are hard failures". After this Plan both counts are four.
- Validation quality baseline (Path A scope, measured at `20261209-194613`): `radon cc tools/check_conftest_integrity.py -s` — `extract_autouse_fixture_names` C (14), `find_conftest_findings` A (4), others A; `vulture tools/check_conftest_integrity.py --min-confidence 80` — no findings; `bandit tools/check_conftest_integrity.py -c pyproject.toml` — no findings. diff-cover baseline: 100% over the current diff (108 lines) with the `rules/toolchain.md` section 7 sequence run without `--fail-under`; the Plan MUST raise it to the `rules/toolchain.md` section 7 threshold of 90%, which the new pins satisfy from the first run because the new branch is exercised by the pins above.

## Implementation steps

1. **Phase 1: Checker change**
   - [ ] Register `_reset_db_write_gate` and `_reset_config_loader_state` in `REQUIRED_AUTOUSE_FIXTURES` (`REQ-001`; `tools/check_conftest_integrity.py`).
   - [ ] Add the reverse comparison inside `find_conftest_findings`, reusing the names already extracted, and emit `conftest-fixture-not-registered` for each unregistered autouse fixture (`REQ-002`; `tools/check_conftest_integrity.py`).
   - [ ] Rewrite the documented findings list and the trade-off paragraph to state that the guard verifies completeness (`REQ-004`; `tools/check_conftest_integrity.py`).
2. **Phase 2: Pins**
   - [ ] Add the pins for the new category and the completeness pin over the real conftest; keep the nine existing pins' asserted behavior unchanged (`REQ-003`; `tests/tools/test_check_conftest_integrity.py`).
3. **Phase 3: Documentation sync and verification**
   - [ ] Update the tool's row for the fourth category (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`).
   - [ ] Run the tool on the repository, its test module, the docstring and tool-description gates, and `uv run python tools/run_validation_gates.py` after `git add -N` for the new pins (`REQ-006`; `tools/check_conftest_integrity.py`). Deploy step: N/A — no file under `scripts/` or `config/` changes.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_conftest_integrity.py` | Unit + direct run | `uv run ruff format tools/check_conftest_integrity.py`, `uv run ruff check tools/check_conftest_integrity.py`, `uv run mypy tools/check_conftest_integrity.py`, `uv run bandit tools/check_conftest_integrity.py -c pyproject.toml` | Pass, no findings |
| `tests/tools/test_check_conftest_integrity.py` | Unit | `uv run pytest tests/tools/test_check_conftest_integrity.py -q` | All pins pass, including the new category pins and the real-conftest completeness pin |
| `tools/check_conftest_integrity.py` | Gate run on the repository | `uv run python tools/check_conftest_integrity.py` | `No findings.` after registration |
| `tools/TOOL_DESCRIPTIONS.md` | Documentation gate | `uv run python tools/check_tool_descriptions_sync.py` | Pass |
| Changed files | Gates | `git add -N` for the new pins, then `uv run python tools/run_validation_gates.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Pass, no findings |

## Risks
- **Risk**: the new rule can report findings for fixtures in nested `conftest.py` files, which are out of scope → **Mitigation**: the rule reads only the root conftest path the tool already defines; the pins assert the single-file scope.
- **Risk**: the rule and the registration land in the same file, so a partial change makes the tool report findings on the repository → **Mitigation**: both are one step, and the acceptance criterion is a clean run against the real conftest, so the step validates alone.
- **Risk**: a new category changes what a CI or pre-commit run reports even when the tool's exit code is unchanged, so a currently clean pipeline can start failing → **Mitigation**: the category is a definite defect, consistent with the tool's existing gated behavior, and the repository is clean after registration, so no run changes from clean to failing at the moment the change lands.
- **Risk**: the existing `test_real_conftest_has_no_findings` pin becomes a completeness pin, so any future unregistered autouse fixture fails the gate immediately → **Mitigation**: this is the intended effect of the maintainer's decision; the mitigation is the documented rule in the tool's docstring and the tool row.
- **Risk**: the baseline full run showed one pre-existing failure, `tests/audit_store/test_retention.py::TestHoldWrite::test_the_default_stamp_is_the_shared_iso_format`, which passes when run alone and compares two `now_iso()` calls, so it is clock-sensitive → **Mitigation**: unrelated to this change and out of scope; the plan's validation runs the tool's own module, and the flaky pin needs its own Issue.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Checker: manifest registration, reverse comparison, docstring record (`tools/check_conftest_integrity.py`) | Completed | — | 20261210-174407 |  |
| 2 | Pins for the new category and the real-conftest completeness pin (`tests/tools/test_check_conftest_integrity.py`) | Completed | — | 20261210-174407 |  |
| 3 | Tool row update and gate run (`tools/TOOL_DESCRIPTIONS.md`, `tools/check_conftest_integrity.py`) | Completed | — | 20261210-174407 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-140758_01_tools_check_conftest_integrity.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261210-140758_02_tests_tools_test_check_conftest_integrity.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-140758_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-180340_test001_conftest-manifest-coverage.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-194613
- **Evidence revision**: `f331a5731d950bf2eec8c2b54c6488ba1a9397f2`
- **Evidence revision note**: re-verified in full at this HEAD during `plan-to-implementation-procedure` Step 3a at `20261210-140344`; the stale `tests/conftest.py` and `tools/TOOL_DESCRIPTIONS.md` line citations and the archived-procedure references were corrected. The previous value, `7b09b5caf838ea6662fb4d5c819b449eead34f7b`, was HEAD recorded directly because the source Issue was uncommitted (`tools/check_evidence_freshness.py record` refused; fallback per `rules/ai-execution.md` Repository Tool Usage item 9). Re-verified again at `f331a5731d950bf2eec8c2b54c6488ba1a9397f2` after `git rebase` onto `origin/master` brought an upstream row into `tools/TOOL_DESCRIPTIONS.md` (`scan_reexport_usage.py`, inserted at `:163`), which shifts every later row by one line: the tool's Index row is now `:175`, its detail row `:322`, and the guarded-block sentence `:290`. Citations updated to those lines; the Plan's scope is unchanged.
- **Related target files**: `tools/check_conftest_integrity.py`, `tests/tools/test_check_conftest_integrity.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background and Required Changes (manifest lines 66-71 against the six conftest autouse fixtures) | `tools/check_conftest_integrity.py` | 1, 3 | AC-001 | `tests/tools/test_check_conftest_integrity.py` | Confirmed by repository evidence |
| REQ-002 | Implementation Intent and Required Changes (`find_conftest_findings`, `extract_autouse_fixture_names`) | `tools/check_conftest_integrity.py` | 1, 3 | AC-002 | `tests/tools/test_check_conftest_integrity.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact and Background (docstring lines 28-34) | `tools/check_conftest_integrity.py` | 1, 3 | AC-004 | `tests/tools/test_check_conftest_integrity.py` | Explicit in issue |
| REQ-006 | Constraints and Acceptance Criteria, `.pre-commit-config.yaml:110` | `tools/check_conftest_integrity.py` | 1, 3 | AC-006 | `tests/tools/test_check_conftest_integrity.py` | Derived from confirmed evidence |
| REQ-003 | Testing Expectations | `tests/tools/test_check_conftest_integrity.py` | 2 | AC-003 | `tests/tools/test_check_conftest_integrity.py` | Explicit in issue |
| REQ-005 | Documentation Impact and Background (`tools/TOOL_DESCRIPTIONS.md:321`, Index row `:174`) | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-005 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-140758 -->
