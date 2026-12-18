## Goal
- Make the `check_docs_content_policy` gate of `tools/run_validation_gates.py` run `tools/check_docs_content_policy.py --strict`, as the CI workflow does, so a docs policy warning fails locally before the push; keep the drift check green by changing the `rules/tool-gates.md` row's `Run` cell with it.

## Priority
Medium

## Scope
- **In-Scope**: the gate command in `tools/_validation_gate_defs.py`; a test that pins the gate command; the `Run` cell and the prose of the `check_docs_content_policy.py` row in `rules/tool-gates.md`.
- **Out-of-Scope**: fixing the current warning (the Plan for the fusion-stage default restatement, govdocs001); the detector's rules; a pre-commit hook; extending the CI parity test to the governance workflow or to other workflows (recorded as a follow-up question under Assumptions).
- **Dependencies**: the current warning must be gone first, otherwise the strict gate fails every docs change.
  - **Depends on**: plans/20261218-152113_govdocs001_fusion-stage-default-restatement.md | phase all | the strict gate exits 1 on the one warning that Plan removes

## Background
- Explicit in code: `tools/_validation_gate_defs.py` (the `check_docs_content_policy` `Gate`, lines 156-162) runs `("uv", "run", "python", "tools/check_docs_content_policy.py")` without `--strict`, mode fast, pattern `docs/**`. The CI step `Run docs content policy check (blocking)` of `.github/workflows/governance-docs-consistency.yml` (line 116) runs the same tool with `--strict`. The tool exits 0 on a warning unless `--strict` is given (`tests/tools/test_check_docs_content_policy.py` pins both exits).
- Explicit in documentation: the row of `rules/tool-gates.md` (line 23) says `--strict` "exits 1 on any warning and is what CI runs, so a finding blocks the PR", while its `Run` cell is the command without the flag.
- **Found in Step 3 (not in the Issue)**: the drift check derives a checker id from the command's argv, and `--strict` changes it (`check_docs_content_policy` becomes `check_docs_content_policy:--strict`, measured with `_checker_id_from_command`). `drift_report` (`tools/_validation_gate_drift.py`) compares the ids of the `rules/tool-gates.md` `Run` cells with the ids of the gates, and `test_checker_id_matches_across_sources` and `test_drift_all_routing_checkers_mapped` in `tests/tools/test_run_validation_gates.py` enforce it. Changing only the gate would make the drift check, the `gates-hook-parity` gate, and those tests fail; the `Run` cell of the rules row must change in the same commit.
- `tests/tools/test_run_validation_gates.py` compares CI commands with gates only for the `lint` job of `.github/workflows/ci.yml` (`test_every_ci_lint_command_has_a_gate_or_a_reviewed_exception`, line 951 region); the governance workflow has no parity test. `.pre-commit-config.yaml` has no hook for this tool.
- The `docs/00_governance/governance_04_documentation-checks.md` text for this check says `--strict` exits 1 on any warning (CI); it stays accurate and is not edited.

## Problem
- A docs policy warning passes the local gate and fails CI, so it is first seen on `master`.

## Reason for Change
- The gap let 14 consecutive pushes (per the Issue) land with a red workflow; using the same flag locally closes it.

## Implementation Intent
- Append `"--strict"` to the gate's command, change the `Run` cell of the rules row to the same command so the checker ids match, update the row's prose to say the gate runs it, and add a test that pins the command. The wider parity test is not added (Assumptions).

## Requirements
- `REQ-001`: The `check_docs_content_policy` gate command is `uv run python tools/check_docs_content_policy.py --strict`; with a docs default-value restatement present, `uv run python tools/run_validation_gates.py` reports `Fail` for it, and with none it reports `Pass`.
- `REQ-002`: The `rules/tool-gates.md` row's `Run` cell is the same command and its prose states that the local gate runs it too; `uv run python tools/run_validation_gates.py drift` and the drift tests pass.
- `REQ-003`: A test pins the gate command including `--strict` and fails on the previous command; `uv run pytest tests/tools/test_run_validation_gates.py -v` passes.
- `REQ-004`: `uv run python tools/check_tool_descriptions_sync.py` passes (no `tools/TOOL_DESCRIPTIONS.md` row changes).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_validation_gate_defs.py` | Modify: add `--strict` to the `check_docs_content_policy` gate command | The gate runs the tool without the flag CI uses | `REQ-001`; AC-1, AC-2 | `Gate(name="check_docs_content_policy", command=(("uv", "run", "python", "tools/check_docs_content_policy.py"),), ...)` at lines 156-162; `checker_id` derives from the argv (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tests/tools/test_run_validation_gates.py` | Modify: add a test pinning the gate command and its id | No test pins this gate's command; the drift tests read the real rules file | `REQ-003`; AC-3 | `test_checker_id_matches_across_sources` (line 85) and `test_drift_all_routing_checkers_mapped` (line 364); the `next(g for g in ROUTING_GATES if g.name == ...)` pattern at lines 128 and 138 (checked in Step 3) | itself | Verified |
| `rules/tool-gates.md` | Modify: the `Run` cell of the row at line 23 to the `--strict` command, and the prose to say the gate runs it | The id of the `Run` cell must equal the gate's id; the prose says only CI runs `--strict` | `REQ-002`; AC-2, AC-4 | Row at line 23; `drift_report` compares ids (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_validation_gate_drift.py` | `drift_report` and the id derivation decide why the rules row must change with the gate; not modified | `REQ-002` |
| `.github/workflows/governance-docs-consistency.yml` | The CI command the gate must match (line 116); not modified | `REQ-001` |
| `tools/check_docs_content_policy.py` | `--strict` exit rule; not modified | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): With a docs default-value restatement present (a scratch edit, reverted), `uv run python tools/run_validation_gates.py` reports `Fail` for `check_docs_content_policy`; with the tree unchanged it reports `Pass`.
- AC-2 (`REQ-001`, `REQ-002`): `uv run python tools/run_validation_gates.py drift` exits 0.
- AC-3 (`REQ-003`): The new test fails against the unchanged gate and `uv run pytest tests/tools/test_run_validation_gates.py -v` passes.
- AC-4 (`REQ-002`, `REQ-004`): The rules row names the strict command and the gate; `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`/`REQ-003`: a test selects the gate by name from `ROUTING_GATES` and asserts its command ends with `--strict`, and that its `checker_id` equals the id derived from the corresponding `rules/tool-gates.md` cell text.
- `REQ-002`: the existing drift tests read the real rules file and fail if the cell and the gate disagree.

## Documentation Impact
- `rules/tool-gates.md` row for `check_docs_content_policy.py` (`REQ-002`). `N/A: no docs/*.md change`; `docs/00_governance/governance_04_documentation-checks.md` stays accurate.

## Assumptions
- Owner decision on the Issue's first open question (should the parity test also read the governance workflow?): taken as the recommended option, no. It widens the test beyond this Issue, needs a decision on how to match a flag-bearing command across workflows, and the gate change alone closes the observed gap; a follow-up Issue can propose a parity test for `.github/workflows/governance-docs-consistency.yml`.
- The second open question (whether other CI workflows run a tool with a stricter flag than its local gate) is not decidable here and stays open; only this tool was checked. It belongs to the follow-up Issue.
- Overlap judgment (Step 8b): other Frozen Plans do not target these three files.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether other CI workflows run a tool with a stricter flag than its local gate | Only this tool was checked | A follow-up Issue lists each workflow step against the gates; not part of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_validation_gate_defs.py` | Modify | Medium: every fast-mode run selects this gate for a `docs/**` change | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_run_validation_gates.py` | Modify | Low: one test module | N/A | N/A | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Medium: read by the drift check and by every workflow that loads the table | N/A | N/A | not applicable (not rsynced) |

## Design
- Path A: three target rows, no interface change: the gate keeps its name, mode, and patterns; only its argv gains `--strict`.
- The `Run` cell becomes `uv run python tools/check_docs_content_policy.py --strict`, and the prose says: `--strict` exits 1 on any warning, and both CI and the local gate run it, so a finding blocks the commit and the PR.
- Alternatives not chosen: leave the gate lenient and warn only (keeps the gap); a pre-commit hook (out of scope, changes commit latency); a separate gate name for the strict run (duplicates the tool run in fast mode).
- Predictable fallout check (checked in Step 3): the drift check and its tests are the fallout (the id changes); `tools/TOOL_DESCRIPTIONS.md` row 300 does not mention the flag; `rules/tool-gates.md` is 20914 B and not size-baselined; no test pins a count of gates.
- Validation baseline: `radon`, `vulture`, and `bandit` are not needed for a one-token command change (`N/A: no logic added`); the test addition is run under `ruff`, `mypy`.

## Implementation steps
1. **Phase 1: Gate and rules row**
   - [ ] In `tools/_validation_gate_defs.py`, add `--strict` to the gate command, and in `rules/tool-gates.md` change the row's `Run` cell and prose (`REQ-001`, `REQ-002`; `tools/_validation_gate_defs.py`, `rules/tool-gates.md`)
2. **Phase 2: Test**
   - [ ] In `tests/tools/test_run_validation_gates.py`, add the test and confirm it fails against the unchanged gate (`REQ-003`; `tests/tools/test_run_validation_gates.py`)
3. **Phase 3: Verification**
   - [ ] Run the validation plan commands, including the scratch-warning run (`REQ-001`, `REQ-004`); no deploy step: no `scripts/` or `config/` file changes

### Release units
**Unit**: strict-gate-and-rules-row | **Phases**: 1, 2 | **Reason**: the drift check and its tests fail when the gate command and the rules `Run` cell differ, so the gate change, its test, and the rules row land together

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_run_validation_gates.py` | Unit | `uv run pytest tests/tools/test_run_validation_gates.py -v` | All pass; the new test fails on the unchanged gate |
| `tools/_validation_gate_defs.py` | Static | `uv run ruff format` and `uv run ruff check` on both Python files, `uv run mypy tools/_validation_gate_defs.py` | No findings |
| `rules/tool-gates.md` | Drift and consistency | `uv run python tools/run_validation_gates.py drift`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skills_references.py` | Exit 0 |
| the gate | Manual run with a temporary warning | Add one line containing `x` defaults to `y` (with `x` in backticks, outside a table) to a document, run `uv run python tools/run_validation_gates.py`, then remove the line and run it again | `Fail` with the line, `Pass` without; `git diff --stat` of that document is empty afterwards |

## Risks
- **Risk**: The strict gate fails every docs change while the govdocs001 warning exists → **Mitigation**: the `Depends on` bullet; the Plan is implemented after govdocs001 lands.
- **Risk**: The scratch warning is left in a document → **Mitigation**: the manual run removes the line it added and ends with `git diff --stat` empty for that document; the line is added to a file the working tree has no other change in.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `--strict` to the gate and change the rules row | Completed | — | 20261218-160106 |  |
| 2 | Add the test and confirm it fails on the old gate | Completed | — | 20261218-160106 |  |
| 3 | Run the validation plan commands | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-153031_1_tools__validation_gate_defs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-153031_2_tests_tools_test_run_validation_gates.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-153031_3_rules_tool-gates.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261218-094122_govdocs002_strict-docs-policy-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-152232
- **Evidence revision**: f82c04f3db04ce0921af33017b8cda4a736f0677
- **Related target files**: `tools/_validation_gate_defs.py`, `tests/tools/test_run_validation_gates.py`, `rules/tool-gates.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes, Acceptance Criteria; gate at `tools/_validation_gate_defs.py:156-162`, CI step `.github/workflows/governance-docs-consistency.yml:116` | `tools/_validation_gate_defs.py` | 1 | AC-1, AC-2 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-003 | Issue: Required Changes (pin the command), Acceptance Criteria | `tests/tools/test_run_validation_gates.py` | 2 | AC-3 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-002 | Issue: Required Changes, Documentation Impact; found in Step 3: `drift_report` compares checker ids (`tools/_validation_gate_drift.py`) | `rules/tool-gates.md` | 1 | AC-2, AC-4 | `tests/tools/test_run_validation_gates.py` | Derived from confirmed evidence |
| REQ-004 | Issue: Acceptance Criteria (tool description sync passes) | N/A: verification only, no file row | 3 | AC-4 |  | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-153031 -->
