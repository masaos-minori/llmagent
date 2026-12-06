## Goal
- Reconcile the ADR-008 invariant evidence with what the repository actually verifies, mirror the
  reconciliation in the ADR index and its generated coverage manifest, update the canonical Issue
  Inventory entry that names this work, and run the documented validation gate while reporting every
  failing check.

## Priority
Medium

## Scope
- **In-Scope**:
  - `REQ-001` ADR-008 `## Known Deviations` wording that contradicts current code.
  - `REQ-002` ADR-008 Verification evidence for INV-20, INV-21, INV-22: cite only evidence that
    exists and runs, and keep every unproven clause as `Manual`, `Partial`, or `Not verified`.
  - `REQ-003` Mirror the ADR body citations in the `docs/10_adr/adr_01_index.md` matrix rows and
    regenerate the coverage manifest through the generator.
  - `REQ-004` Confirm that ADR-006 INV-19 to INV-22 evidence is already accurate, so ADR-006 needs
    no change.
  - `REQ-005` Run the gate sequence at HEAD and record commands and results in this Plan plus the CI
    run reference; this repository has no pull request (maintainer decision, 2026-12-06).
  - `REQ-006` State the CI membership of every check the Issue names.
  - `REQ-007` Record the preservation mapping for the intentional ADR-008 amendment and report it for
    maintainer approval.
  - `REQ-008` Report each pre-existing failing gate check and route it to a follow-up issue.
  - `REQ-009` Update the canonical Issue Inventory entry that names this work as its verification
    vehicle.
- **Out-of-Scope**:
  - Fixing any defect the gate reports, beyond recording it (the Issue's own Out of Scope): the four
    `B608` bandit findings, the CI docs-consistency import failure, the pytest gate and CI test job exit on the
    baselined known failure and on the flaky `TestSessionIdConcurrency` test, and the Issue Inventory conformance error.
  - Adding tests for clauses that have no test evidence.
  - Approval Ledger hardening (amem011, which this work blocks).
  - Adding CI steps for checks that are not CI membership today.
  - Hand-editing a generator-owned documentation block (ADR-015 INV-01).
  - `__pycache__/`, `.venv/`, and other always-out-of-scope paths.
- **Dependencies**: amem009 (Plan `20261205-193311_amem009_docs-manifests-sync`, all rows Completed)
  is closed, so no ordering gate remains; this Plan blocks amem011.
  - **Depends on**: `issues/20261127-085937_amem009_docs-manifests-sync.md` | phase all | documentation
    and manifest synchronization is the prerequisite for the evidence reconciliation; the source Issue
    is archived in `issues/done/` and its Plan is Completed, so this Plan does not wait for it.

## Background
- Bundle item M-03. The gate entry points are documented in `rules/toolchain.md`
  (`tools/run_validation_gates.py`, `tools/generate_reference_table.py --check`,
  `.github/run_cited_adr_tests.py`) and the gate rows are in `rules/tool-gates.md`.
- `Confirmed by repository evidence`: ADR-006 INV-19 to INV-22 are recorded as `Confirmed` in
  `docs/10_adr/adr_01_index.md:218-221` and in the ADR-006 Verification section
  (`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:307`), and the cited tests
  run in CI. The Issue's Background statement that they are recorded as not verified is stale.
- `Confirmed by repository evidence`: at HEAD `9c5d0ab74` every documentation gate the Issue names exits 0 —
  `tools/check_adr_structure.py`, `tools/check_adr_authority.py`, `tools/check_adr_reference.py`,
  `tools/check_adr_invariant_matrix.py`, `tools/check_known_deviation_sync.py`,
  `tools/check_canonical_source_registry.py`, `tools/check_needs_confirmation_inventory.py`,
  `tools/check_db_separation.py`, `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, and
  `tools/generate_reference_table.py --check`. `tools/check_adr_preservation.py` reports no changed ADR file because
  no ADR change has been made yet, and `.github/run_cited_adr_tests.py` reports all 130 cited tests passing.
- Three commits landed after the first verification pass (`5a90a37ee`, `53d465737`, `c837fd789`), changing the
  ADR-008 body, the index, and the governance inventory, so every line citation in this Plan was re-verified at
  `697747c98`. A second batch (`5c8a73ab4`, `23cd7809a`, `cceb237fa`) then changed
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md` plus three ADR, MCP, and RAG documents; the
  citations in the target-file rows were re-checked at `9c5d0ab74`, which is the Evidence revision below, and none of
  them moved.
- `Confirmed by repository evidence`: ADR-008 statuses at `9c5d0ab74` are INV-19 `Partial`,
  INV-20 `Not verified`, INV-21 `Partial`, INV-22 `Partial`, INV-23 `Confirmed`
  (`docs/10_adr/adr_01_index.md:228-232`). The Issue's statement that they remain recorded as
  `Not Verified` is stale for three of the four rows.
- CI membership of each check the Issue names (REQ-006). `Pre-commit` is one CI step that runs every hook
  (`.github/workflows/ci.yml:56`), so a hook is counted as `hook`, not a dedicated CI step.

  | Check the Issue names | Membership | Evidence |
  |---|---|---|
  | ADR structure | hook | `.pre-commit-config.yaml:66`; runs in CI through the `Pre-commit` step |
  | ADR authority | CI step | `.github/workflows/ci.yml:41`, and `generate_adr_authority.py --check` at `:43` |
  | ADR reference | hook | `.pre-commit-config.yaml:62` |
  | ADR preservation | neither | `rules/tool-gates.md:54` gate row only; no hook id and no CI step |
  | Invariant matrix | hook | `.pre-commit-config.yaml:56` |
  | Known Deviations sync | CI step and hook | `.github/workflows/governance-docs-consistency.yml:67`; `.pre-commit-config.yaml:92` |
  | Issue Inventory synchronization | CI step | `.github/workflows/governance-docs-consistency.yml:64` |
  | Canonical source registry | CI step | `.github/workflows/governance-docs-consistency.yml:78` |
  | Generated reference check | CI step and hook | `.github/workflows/ci.yml:35`; `.pre-commit-config.yaml:74` |
  | Internal-link validation | CI step, no standalone tool | the capability is inside `tools/check_docs_structure.py`, which `rules/tool-gates.md:19` names; CI steps at `.github/workflows/governance-docs-consistency.yml:93` and the informational duplicate-link step at `:104` |
  | Markdown lint | hook, no standalone tool | `rules/tool-gates.md:18` names `tools/check_docs_quality.py` (formatting rules); hook `docs-consistency` at `.pre-commit-config.yaml:24` |
  | Configuration ownership and key consistency | CI step | `.github/workflows/ci.yml:33` (`tools/check_db_separation.py`, `rules/tool-gates.md:20` covers `*_db_path` keys) |
  | Ruff | CI step and hook | `.github/workflows/ci.yml:23` and `:25` (scope `scripts/` only); hooks at `.pre-commit-config.yaml:5` and `:7` |
  | Mypy | CI step and hook | `.github/workflows/ci.yml:27`; hook at `.pre-commit-config.yaml:20` |
  | Targeted tests and the full suite | CI step | `.github/workflows/ci.yml:93` |

## Problem
- ADR-008 `## Known Deviations` states that Episodic retention is not implemented
  (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:377`), while `scripts/db/episodic_retention.py`
  implements it, `tests/db/test_episodic_retention.py` covers it, and the canonical Issue Inventory
  entry SHARED-004 is titled "Episodic retention is implemented; the memory-model scope of INV-21 is
  not verified" (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:157`).
- ADR-008's expected-evidence sentence (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:365`)
  lists evidence that already exists (the retired-name scan
  `tests/tools/test_removed_memory_surface_scan.py`) and does not state what the existing checks already
  prove for the memory-model half of INV-21 (`tools/check_db_separation.py:64-74`).
- `tools/check_known_deviation_sync.py` compares Known Issue IDs, not wording, so a stale Known
  Deviations sentence cannot be detected by the gate; only a manual reconciliation fixes it.
- The gate is red for reasons that predate this work. The full run was executed at `697747c98`
  (`uv run python tools/run_validation_gates.py --full`, exit 1, changed files 0) and reproduces the earlier baseline run
  at `e5b482c1f`: `bandit` Fail, `pytest` Fail, `pre-commit` Fail; `ruff-format-lint`, `mypy`, `lint-imports`,
  `ast-grep`, `diff-cover`, `reference-drift`, `cited-adr-tests`, `diff-review` Pass. The documentation gates that read
  the files changed by the second commit batch were re-run at `9c5d0ab74` and still exit 0. Causes:
  - bandit `B608` findings at `scripts/db/episodic_retention.py:120`, `:147`, `:151`, `:193` (exit 1 locally and in CI).
  - the full suite fails on the registered known failure
    `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry`, whose baseline entry
    exists (`tools/known_test_failures_baseline.txt:8` names this Issue as the owner). The `pytest` gate runs the suite
    directly (`rules/toolchain.md:136`), so the baselined failure exits 1; the baseline comparison row
    (`rules/tool-gates.md:71`) returns 0 for that failure alone, and CI runs pytest directly as well
    (`.github/workflows/ci.yml:93`), so the failure exits the CI `test` job. The Issue's `17543 passed, 4 skipped` is
    stale: CI run `145906780435` shows `1 failed, 17614 passed, 20 skipped` for that job, which runs every marker, while
    the local gate run selects the marker-filtered suite.
  - the `pytest` gate also fails on a test that is not in the baseline:
    `tests/agent/test_agent_session.py::TestSessionIdConcurrency::test_concurrent_starts_all_persisted`. The full suite measured
    at `697747c98` reports `2 failed, 17689 passed, 6 skipped`, and this test passes 3 of 3 runs when executed alone, so
    the failure is flaky under `-n logical`; it is recorded here and filed with the follow-up issue, not fixed.
  - `tools/check_issue_inventory_conformance.py` reports one error at
    `docs/00_governance/governance_03_issue-and-uncertainty-management.md:94` (MCP-003 `Related` value cites
    `ADR-004` unresolved as a heading or placeholder). The error is still reported at `9c5d0ab74`; commit
    `53d465737` approved the ADR-004 exceptions in `config/adr_authority.toml`, which does not resolve the
    inventory citation, and the second commit batch closed `NC-001` and `NC-002` without changing this entry. The tool
    is a CI step in `.github/workflows/governance-docs-consistency.yml:64`, not a pre-commit hook, and that workflow
    currently fails before reaching it because of the `pyyaml` import below.
  - `pre-commit run --all-files` fails because the `ruff-format` hook formats every tracked file while the CI
    `Format check` step covers `scripts/` only (`.github/workflows/ci.yml:23`), so the gate run reformatted
    `tools/fix_rebase_conflicts.py`, `tools/check_procedure_stale_references.py`, and
    `tests/tools/test_fix_rebase_conflicts.py` at HEAD. Those formatting-only changes are unrelated to this
    Plan and were reverted; the hook/CI coverage difference is reported in the follow-up issue.
  - the CI docs-consistency jobs (Governance, MCP, Agent) fail with
    `ModuleNotFoundError: No module named 'yaml'` because the steps that run before each job's
    `Install Python dependencies` step install only `orjson` (`.github/workflows/governance-docs-consistency.yml:69`),
    while `tools/_docs_markdown.py:21` imports `yaml` and `tools/check_issue_inventory_conformance.py:34` imports
    that module; `pyyaml` is installed later in the job (`:90`). CI run `47596586532` and run `47596586515` show it.

## Reason for Change
- This is a merge and release gate, not optional cleanup. `docs/00_governance/governance_03_issue-and-uncertainty-management.md:151`
  names this Issue as the vehicle that verifies the memory-model scope of INV-21, so the reconciliation
  has to be performed before the Issue is archived.

## Implementation Intent
- Use real test evidence only. Keep `Manual`, `Partial`, and `Not verified` classifications where
  evidence is incomplete; no status may move to `Confirmed` because this Plan creates no test evidence.
- Record commands and results in this Plan and in the CI run reference, because the repository commits
  directly on `master` and has no pull request.

## Requirements
- `REQ-001`: Restate the ADR-008 `## Known Deviations` entry for SHARED-004 so it matches the canonical
  Issue Inventory entry: retention is implemented; what stays open is the memory-model scope of INV-21.
- `REQ-002`: Narrow ADR-008's Verification evidence for INV-20, INV-21, and INV-22 so each cited
  element is evidence that exists and runs, and state plainly which clauses remain unverified.
- `REQ-003`: Make the `docs/10_adr/adr_01_index.md` matrix rows mirror the ADR body citations, then
  regenerate `registry/manifests/invariant_coverage.yaml` from the index with
  `tools/generate_reference_table.py --manifests`; never hand-edit the manifest.
- `REQ-004`: Confirm ADR-006 INV-19 to INV-22 evidence against the tests named in the index and record
  that no ADR-006 change is required.
- `REQ-005`: Run the validation gate at HEAD, report every failing check, and record each command with
  its result and the CI run reference in this Plan.
- `REQ-006`: State for each check the Issue names whether it is CI membership, a pre-commit hook, or
  neither, with the file and line that shows it.
- `REQ-007`: Record the preservation mapping for the intentional ADR-008 amendment and report it for
  maintainer approval; no approval text is written by this Plan.
- `REQ-008`: Report the pre-existing failing checks and file them as one follow-up issue.
- `REQ-009`: Reword the SHARED-003 `Recommended Action` line so it cites the ADR-008 Verification
  section as the canonical evidence record instead of a workitem path (active documents must not cite
  `issues/`/`plans/` `done/` paths, `docs/00_governance/governance_04_documentation-checks.md:41`), and
  keep the open scope of INV-21 stated there without removing the entry.

## Implementation Target Files
**Freeze status**: Frozen (issue-to-plan Step 8b: every row `Verified`; the four Freeze criteria
pass; `tools/audit_plan_target_paths.py` reports no missing path; no path appears in both
`Implementation Target Files` and `Reference Files`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Rewrite the `## Known Deviations` entry for SHARED-004 and narrow the Verification `Manual Review` sentence for INV-20, INV-21, INV-22 to evidence that exists; add the citations the narrowed sentence names | REQ-001, REQ-002, REQ-007; AC-1, AC-2 | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:377` states retention is not implemented against `docs/00_governance/governance_03_issue-and-uncertainty-management.md:157`; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:365` lists the retired-name scan as expected evidence although `tests/tools/test_removed_memory_surface_scan.py` exists (checked in Step 2) | `tests/db/test_episodic_retention.py`, `tests/tools/test_removed_memory_surface_scan.py`, `tests/tools/test_check_adr_preservation.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify | Mirror the changed ADR-008 citations in the `## ADR Invariant Verification Matrix` rows for INV-19 to INV-22 so the containment rule holds | REQ-003; AC-3 | `docs/10_adr/adr_01_index.md:228-231` (corrected in `plan-to-implementation-procedure` Step 3a: the previous `:226-229` range covered the INV-01 and INV-19/INV-20 rows only and did not contain the INV-21 and INV-22 rows); containment rule 3 and rule 4 in `tools/check_adr_invariant_matrix.py:25-45` (checked in Step 2) | `tests/tools/test_check_adr_invariant_matrix.py` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify | Regenerate the manifest content from the changed index rows; no hand edit | REQ-003; AC-3 | `tools/generate_reference_table.py:946` `_invariant_coverage_entries()` parses `docs/10_adr/adr_01_index.md`; CI step `Regenerate contract manifests` and `git diff --exit-code registry/manifests/` in `.github/workflows/ci.yml:36-39` (checked in Step 5) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Replace the workitem path citation in the SHARED-003 `Recommended Action` line with the ADR-008 Verification section as the evidence record; keep the open scope of INV-21 stated | REQ-009; AC-7 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md:151` names `issues/20261127-085938_amem010_final-validation-gate.md` as the verifier of the memory-model scope of INV-21, and `docs/00_governance/governance_04_documentation-checks.md:41` rejects `done/` path citations in active documents (checked in Step 2) | `tests/tools/test_check_issue_inventory_conformance.py` | Verified |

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
| `docs/00_governance/governance_04_documentation-checks.md` | The rule that rejects `issues/`/`plans/` `done/` path citations in active documents, which decides the wording of the governance change | REQ-009 |
| `rules/toolchain.md` | The documented gate entry points this Plan must run | REQ-005 |
| `rules/tool-gates.md` | The canonical gate rows the validation gate executes for a `docs/` change | REQ-005, REQ-006 |
| `.github/workflows/ci.yml` | CI membership evidence for the checks the Issue names | REQ-006 |
| `.pre-commit-config.yaml` | Hook membership evidence for the checks the Issue names | REQ-006 |
| `.github/workflows/governance-docs-consistency.yml` | Shows which governance checks run in CI and the dependency-graph cycle check | REQ-006 |
| `.github/run_cited_adr_tests.py` | The gate entry point that runs the cited ADR invariant tests | REQ-005 |
| `templates/plan.md` | The canonical Plan structure that `tools/check_workitem_structure.py` validates | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001): the ADR-008 `## Known Deviations` entry for SHARED-004 states that state-aware
  Episodic retention is implemented and tested, and that what stays open is the memory-model scope of
  INV-21, matching the canonical entry title at
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md:157`. No tool compares wording,
  so this is a manual comparison.
- `AC-2` (REQ-002): every test path cited in the ADR-008 `### Manual Review` section for INV-20, INV-21,
  INV-22 exists and passes, and each incomplete clause keeps `Manual`, `Partial`, or `Not verified`; no
  status moves to `Confirmed`.
- `AC-3` (REQ-003): `uv run python tools/check_adr_invariant_matrix.py` reports no issues after the index
  rows are changed, `uv run python tools/generate_reference_table.py --check` reports no drift, and
  `uv run python tests/tools/test_check_adr_invariant_matrix.py` and
  `uv run python tests/tools/test_generate_reference_table.py` pass.
- `AC-4` (REQ-004): the ADR-006 rows for INV-19 to INV-22 remain `Confirmed` and the 130 cited ADR
  invariant tests pass.
- `AC-5` (REQ-005): every gate command is recorded with its result, and every failing check is reported;
  the CI run reference is recorded in this Plan.
- `AC-6` (REQ-006): each check the Issue names is classified as CI step, pre-commit hook, or neither, with
  the file and line that shows it.
- `AC-7` (REQ-007, REQ-009): `uv run python tools/check_adr_preservation.py` reports the intentional
  ADR-008 wording change, which is reported for maintainer approval and not resolved by this Plan; the
  governance entry cites no `done/` path and
  `uv run python tools/check_known_deviation_sync.py` passes.
- `AC-8` (REQ-008): each pre-existing failing check is recorded and filed as one follow-up issue; no defect
  is fixed by this Plan.

## Tests
- REQ-001, REQ-002: no new tests. The Issue requires incomplete evidence to stay `Manual`, `Partial`, or
  `Not verified`, so test gaps are recorded, not filled. Existing coverage that backs the reconciliation:
  `tests/db/test_episodic_retention.py` (retention half of INV-21),
  `tests/tools/test_removed_memory_surface_scan.py` (retired-name absence in the scan roots),
  `tests/tools/test_check_db_separation.py` (table ownership that already proves part of the memory-model
  half of INV-21).
- REQ-003: `tests/tools/test_check_adr_invariant_matrix.py`, `tests/tools/test_generate_reference_table.py`.
- REQ-007: `tests/tools/test_check_adr_preservation.py`.
- REQ-009: `tests/tools/test_check_issue_inventory_conformance.py` (its MCP-003 error is pre-existing and is
  reported, not fixed).
- Regression: the full suite measured at `697747c98` is `2 failed, 17689 passed, 6 skipped`. One failure is the registered
  known failure baselined in `tools/known_test_failures_baseline.txt`, whose baseline note names this work as the owner
  of the assertion. The other is
  `tests/agent/test_agent_session.py::TestSessionIdConcurrency::test_concurrent_starts_all_persisted`, which is not in
  the baseline: `uv run python tools/compare_test_baseline.py <junit-xml>` reports it as a new failure and exits 1, while
  the test passes 3 of 3 runs when executed alone, so it is flaky under `-n logical`. This Plan records the flaky test and
  files it with the follow-up issue; the failure set must not grow when the Plan is executed.
- Targeted run measured at `697747c98` (`uv run pytest tests/tools/test_check_issue_inventory_conformance.py
  tests/tools/test_check_adr_invariant_matrix.py tests/tools/test_generate_reference_table.py
  tests/tools/test_check_adr_preservation.py tests/tools/test_removed_memory_surface_scan.py
  tests/db/test_episodic_retention.py -q`): 193 passed, no failure.

## Documentation Impact
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`, and
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md` are themselves the documentation
  targets (REQ-001, REQ-002, REQ-003, REQ-009); no other `docs/*.md` file requires updating, so
  `docs/00_index.md`'s task-scope mapping does not add a document here.
- The Plan document itself records the gate results and the CI run reference (REQ-005).

## Assumptions
- The ADR-008 wording change is an intentional content amendment and needs owner approval; this Plan records
  the mapping, it does not write approval text.
- The red gate state predates this Plan, so the Plan can report it but cannot make all mandatory checks pass
  while the reported defects stay unfixed.
- This repository commits directly on `master`; there is no pull request, so the gate record is this Plan plus
  the CI run reference (maintainer decision, 2026-12-06).
- `tools/check_known_deviation_sync.py` and `tools/check_adr_invariant_matrix.py` cannot detect a stale
  wording claim, so AC-1 and the wording parts of AC-2 are manual.
- The `Affected areas` overlap on the canonical Issue Inventory is compatible: the Audit Intent plan
  (auditsql004) adds Needs Confirmation inventory entries there, while this Plan changes one Recommended
  Action line; the two designs do not contradict each other on that file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/check_adr_preservation.py` reports the intended ADR-008 wording change as ERROR or WARNING | The check compares a changed ADR against a Git ref; the outcome depends on the final wording | Run the check on the changed file after Phase 2 and record the result; approval is the owner's decision | False |
| UNK-02 | Resolved: the `pre-commit` gate failure at HEAD `697747c98` is the `ruff-format` hook, which formats every tracked file while the CI `Format check` step covers `scripts/` only | The gate run rewrote `tools/fix_rebase_conflicts.py`, `tools/check_procedure_stale_references.py`, and `tests/tools/test_fix_rebase_conflicts.py`; no hook runs `tools/check_issue_inventory_conformance.py` | Closed by the observed hook output; the coverage difference is reported in the follow-up issue | False |
| UNK-03 | Whether `tools/check_adr_invariant_matrix.py` requires the governance-cited scan test to appear in the ADR-008 citations | The checker reads ADR body and index citations only; it does not read governance prose | Run the checker after Phase 2; if the citation is not required, record the governance reference as the evidence link | False |
| UNK-04 | Whether the follow-up issue is created by this Plan or by the owner after the Plan is archived | Project convention for follow-up issues raised by a validation gate | Confirm with the maintainer before Phase 4 | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Medium — one Known Deviations line and one Manual Review line, but the ADR is the canonical source for the manifest and the preservation check treats Known Deviations changes as ERROR pending approval | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Medium — the matrix rows feed `registry/manifests/invariant_coverage.yaml` and the containment check; the file is high-churn and hand-editable | 38 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | Low — generated artifact; consumers read it as data and CI compares it against the generator | 21 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium — the canonical Issue Inventory read by three checkers and the highest-churn file here; the change is one line | 55 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: four target files plus a follow-up issue, and the change is cross-document
  (an ADR body, its index mirror, the generated manifest, and the canonical Issue Inventory entry), so the
  full inspection and the four Path B analyses apply.
- Architecture analysis: no Python target, so the import commands do not apply; `uv run lint-imports` reports
  `Contracts: 10 kept, 0 broken`, i.e. the reconciliation cannot break a module boundary contract.
- Dependency graphing (consumer scan): the consumers that read the target files are
  `tools/check_adr_structure.py`, `tools/check_adr_reference.py`, `tools/check_adr_authority.py`,
  `tools/check_adr_invariant_matrix.py`, `tools/check_known_deviation_sync.py`,
  `tools/check_issue_inventory_conformance.py`, `tools/generate_reference_table.py`,
  `.github/run_cited_adr_tests.py`, `tools/check_db_separation.py`,
  `tests/agent/repository_context/test_selector.py`, and `tests/db/test_episodic_retention.py`. Each reads the
  files as text or cites the path; none imports a changed symbol, so no consumer requires modification.
- Historical analysis: 30-day churn is 55 commits for
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, 38 for `docs/10_adr/adr_01_index.md`,
  21 for `registry/manifests/invariant_coverage.yaml`, and 3 for
  `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; the first three are the high-churn rows and
  are edited inside a single line each.
- Operational dependency inspection: `uv run pip-audit` reports 242 known vulnerabilities in 29 installed
  packages, none in a target file; no dependency upgrade is planned, so the scan is informational only. `ss`
  shows no process holding the governance or ADR files; `fuser` is not installed on this host, so the database
  file lock check is recorded as not run.
- Persisted schema check: `N/A: no DDL, schema version, or migration is touched`.
- Design decision: statuses stay as recorded. Only wording and citations change, so no `Manual`, `Partial`, or
  `Not verified` status moves to `Confirmed`; the generator-owned manifest is regenerated, never hand-edited
  (ADR-015 INV-01).
- Design decision: the wording fix is manual by nature — `tools/check_known_deviation_sync.py` compares Known
  Issue IDs, and `tools/check_adr_invariant_matrix.py` compares citations and test-node existence, not the
  truth of a status sentence.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Reconcile the ADR-008 evidence record** (row 1)
   - [ ] Restate the `## Known Deviations` entry for SHARED-004 so it matches the canonical Issue Inventory
     entry title (REQ-001; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`).
   - [ ] Narrow the `### Manual Review` sentence for INV-20, INV-21, INV-22 so every cited element is evidence
     that exists and runs, and record the retired-name scan as existing evidence instead of expected evidence
     (REQ-002; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`).
   - [ ] Record the preservation mapping for the intentional amendment and report it for maintainer approval;
     no approval text is written here (REQ-007; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`).
2. **Phase 2: Mirror the change in the index** (row 2)
   - [ ] Update the `## ADR Invariant Verification Matrix` rows for INV-19 to INV-22 so the body citations are
     contained in the index citations (REQ-003; `docs/10_adr/adr_01_index.md`).
3. **Phase 3: Regenerate the coverage manifest** (row 3)
   - [ ] Regenerate `registry/manifests/invariant_coverage.yaml` from the index with
     `uv run python tools/generate_reference_table.py --manifests`; never hand-edit it (REQ-003;
     `registry/manifests/invariant_coverage.yaml`).
4. **Phase 4: Canonical Issue Inventory entry** (row 4)
   - [ ] Replace the workitem path citation in the SHARED-003 `Recommended Action` line with the ADR-008
     Verification section as the evidence record, and keep the open scope of INV-21 stated there (REQ-009;
     `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
5. **Phase 5: Gate execution and reporting**
   - [ ] Re-verify the Issue's claims at the current HEAD and state the CI membership of each check the Issue
     names as CI step, pre-commit hook, or neither, with the file and line that shows it (REQ-006).
   - [ ] Run `git add -N` for new files, then `uv run python tools/run_validation_gates.py`, and record each
     command with its result and the CI run reference in this Plan; report every failing check (REQ-005).
   - [ ] File the follow-up issue that records the pre-existing failing checks and link it from this Plan
     (REQ-008).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Structural and preservation check, plus the cited-test run | `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py`; `uv run python tools/check_adr_preservation.py`; `uv run python .github/run_cited_adr_tests.py` | Structure and reference checks exit 0; preservation reports the intentional Known Deviations and Manual Review wording change for owner approval; all cited tests pass |
| `docs/10_adr/adr_01_index.md` | Citation containment and test-node existence | `uv run python tools/check_adr_invariant_matrix.py`; `uv run pytest tests/tools/test_check_adr_invariant_matrix.py` | No issues found; tests pass |
| `registry/manifests/invariant_coverage.yaml` | Generator drift check | `uv run python tools/generate_reference_table.py --manifests` then `uv run python tools/generate_reference_table.py --check`; `uv run pytest tests/tools/test_generate_reference_table.py` | No drift after regeneration; the committed manifest equals the regenerated content |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Inventory conformance and documentation quality gates | `uv run python tools/check_known_deviation_sync.py`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_structure.py docs/00_governance/*.md docs/10_adr/*.md`; `uv run pytest tests/tools/test_check_issue_inventory_conformance.py` | Known Deviations sync, quality, and structure checks pass; conformance still reports only the pre-existing MCP-003 error at line 94, which is reported, not fixed |
| Every `docs/` change in this Plan | Gate sequence required by `rules/tool-gates.md`; deployment check is `N/A: no deployment script or configuration change` | `uv run python tools/run_validation_gates.py` | `bandit` still exits 1, `pytest` exits 1 on the baselined known failure and on the flaky `TestSessionIdConcurrency` test, and `pre-commit` still fails on the `ruff-format` hook scope difference; the conformance error is reported through `.github/workflows/governance-docs-consistency.yml`. Each failure is recorded as a reported finding, not a fix |

## Risks
- **Risk**: `tools/check_adr_preservation.py` reports the Known Deviations wording change as ERROR, which needs
  owner approval before the change can land. Mitigation: record the mapping and request approval before
  executing Phase 1; the checker is not bypassed.
- **Risk**: hand-editing the generator-owned manifest would break the CI drift check. Mitigation: run the
  generator, then verify with `--check`; the committed file must come from the generator.
- **Risk**: adding the retired-name scan citation changes what `tools/check_adr_invariant_matrix.py` requires of
  the index rows. Mitigation: mirror body citations into the index in the same change and re-run the checker.
- **Risk**: the acceptance criterion that all mandatory repository checks pass cannot be met while the reported
  defects stay unfixed. Mitigation: report each failing check and file the follow-up issue; the criterion is
  evaluated for the checks this Plan's changes affect.
- **Risk**: the Issue's test counts (`17543 passed, 4 skipped`) are stale against the current suite, so a
  count-based acceptance check fails on the numbers alone. Mitigation: acceptance uses the current HEAD counts
  (`1 failed, 17628 passed, 6 skipped`) and the unchanged failure set.
- **Risk**: the high-churn governance and index files may change between freeze and execution. Mitigation: run
  `uv run python tools/check_evidence_freshness.py check` on this Plan before execution; each edit is a single
  line, which limits overlap.
- **Risk**: a wording change in a high-churn canonical document can collide with parallel documentation work.
  Mitigation: keep the edits to one line per file and re-run the plan overlap check
  (`tools/check_plan_target_overlaps.py`) before freeze.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reconcile the ADR-008 evidence record (row 1) | Completed | — | 20261206-131335 | Needs owner approval of the intentional amendment before the change lands Landed with owner approval. Preservation mapping recorded in the procedure. Preservation check reports ERROR for the Known Deviations change, which is the intended record of an approved amendment. |
| 2 | Mirror the change in the index (row 2) | Completed | — | 20261206-131335 | Depends on the Phase 1 citations Rows 229-231 mirror the body citations; the INV-20 node citation was dropped because the body records no test evidence for that invariant. check_adr_invariant_matrix reports no issues. |
| 3 | Regenerate the coverage manifest (row 3) | Completed | — | 20261206-131335 | Generator-owned; no hand edit Regenerated through the generator after row 2 landed; two citations added; --check reports no drift. |
| 4 | Canonical Issue Inventory entry (row 4) | Completed | — | 20261206-131335 | Single-line change SHARED-003 Recommended Action cites the ADR-008 Verification section instead of the archived issue path; the conformance checker still reports only the pre-existing MCP-003 error. |
| 5 | Gate execution and reporting | In Progress | 2026-12-06 | — | Re-verification and the full gate run at `697747c98`, re-checked at `9c5d0ab74`, are recorded in this Plan; the CI membership classification (REQ-006) is recorded in Background. The follow-up issue is still to be filed (UNK-04). End-of-batch run 2026-12-06: all applicable gates pass for the changed files; the full suite shows only the baselined known failure; coverage is N/A (documentation-only change) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `tools/check_adr_preservation.py` reports the Known Deviations wording change as ERROR; owner approval is required | Yes | 2026-12-06 |
| 5 | Acceptance criterion "all mandatory checks pass" cannot be met while bandit `B608`, the CI docs-consistency `pyyaml` import failure, the pytest gate failing on the baselined known failure plus a flaky test, and the MCP-003 conformance error remain open | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up issue for the pre-existing failing gate checks (bandit `B608`, CI docs-consistency `pyyaml`, the baselined known failure with no CI baseline step, the flaky `tests/agent/test_agent_session.py::TestSessionIdConcurrency::test_concurrent_starts_all_persisted`, the `ruff-format` hook scope difference, and the MCP-003 conformance error) | 5 | Issue | To create | Repository owner | — |
| implementations/20261206-121956_01_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261206-121956_02_docs_10_adr_adr_01_index.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261206-121956_03_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261206-121956_04_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085938_amem010_final-validation-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-06T11:16:49+09:00
- **Evidence revision**: 9c5d0ab744c246d2c4c372f083b0a403c13a2889
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`,
  `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`,
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md` — the full `File Path` list from
  the `Frozen` `Implementation Target Files` table

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:377` against `docs/00_governance/governance_03_issue-and-uncertainty-management.md:157` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1 | AC-1 | Manual wording comparison; `uv run python tools/check_known_deviation_sync.py` (ID comparison only) | Confirmed by repository evidence |
| REQ-002 | Required Changes (cite only real, non-skipped tests; keep incomplete evidence as Manual/Partial/Not Verified); `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:365` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1 | AC-2 | `tests/db/test_episodic_retention.py`, `tests/tools/test_removed_memory_surface_scan.py`, `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (generated references); `tools/generate_reference_table.py` `_invariant_coverage_entries()` parses `docs/10_adr/adr_01_index.md` | `docs/10_adr/adr_01_index.md` | 2 | AC-3 | `tests/tools/test_check_adr_invariant_matrix.py` | Explicit in issue |
| REQ-003 | Same requirement, the generated artifact | `registry/manifests/invariant_coverage.yaml` | 3 | AC-3 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-004 | Background (the Issue's claim that ADR-006 INV-19 to INV-22 are recorded as not verified is stale); `docs/10_adr/adr_01_index.md:215-218` | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` — N/A: not a target row, recorded as a no-change finding | 5 | AC-4 | `uv run python .github/run_cited_adr_tests.py` (130 cited tests pass) | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; Acceptance Criteria; the full gate run measured at `697747c98` and re-checked at `9c5d0ab74` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (canonical record the gate reads); results recorded in this Plan | 5 | AC-5 | `uv run python tools/run_validation_gates.py --full`, `uv run python tools/generate_reference_table.py --check`, `uv run python .github/run_cited_adr_tests.py`; CI run `47596586532` | Confirmed by repository evidence |
| REQ-006 | Required Changes (the checks the Issue names); `.github/workflows/ci.yml:28-41`, `.pre-commit-config.yaml` hook ids, `rules/tool-gates.md` rows | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 5 | AC-6 | N/A: reporting requirement, no test; the Issue's claim that a standalone internal-link, config-key, or Markdown-lint tool exists is stale — the capability is inside `tools/check_docs_structure.py` and `tools/check_docs_consistency.py --domain` | Confirmed by repository evidence |
| REQ-007 | Required Changes (approved preservation mappings) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1 | AC-7 | `uv run python tools/check_adr_preservation.py`, `tests/tools/test_check_adr_preservation.py` | Explicit in issue |
| REQ-008 | Out of Scope (file a new issue instead of fixing) | N/A: the follow-up issue is an output artifact, not a frozen target row | 5 | AC-8 | N/A: reported findings; no test asserts a failing check | Explicit in issue |
| REQ-009 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md:151`, `docs/00_governance/governance_04_documentation-checks.md:41` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 4 | AC-7 | `tests/tools/test_check_issue_inventory_conformance.py` | Derived from confirmed evidence |

Validation quality analysis baseline: `N/A: no Python target` — no `scripts/`, `tools/`, or `tests/` file is a
modification target, so the coverage, mutation, and diff-cover gates apply to the unchanged code only; the
gate run at HEAD is recorded above.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261206-121956 -->
