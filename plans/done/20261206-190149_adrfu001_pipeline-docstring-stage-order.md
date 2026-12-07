## Goal
- Make the `WriteProtectionPipeline` class docstring state the executed stage order — Stages 1 and 2
  run before the Stage 4 snapshot, Stage 3 runs first inside `run()` because authorization evaluates
  the snapshot — so it agrees with ADR-012 Decision Detail 9 and INV-09. Documentation-only; no
  behavior change.

## Priority
Medium

## Scope
- **In-Scope**: the class docstring of `WriteProtectionPipeline` in row 1; the re-search of that module
  and `scripts/mcp_servers/git/git_service.py` for any comment that repeats the old order; the
  line-length, docstring-format and module-size gates; the git MCP test regression run.
- **Out-of-Scope**: reordering the pipeline stages or changing which stage authorizes a request;
  editing ADR-012, its Approval Record, or the authority model; renumbering the stage labels recorded in
  `rejected_at_stage`; any `docs/*.md` change.
- **Dependencies**: `N/A: none`. The open audit plan (id `auditsql004`) lists the target file only as a
  read-only consumer of the outcome constants, so it has no ordering dependency on this Plan and this
  Plan has none on it; that plan's row is `Reference Files`, not a modification target, so no
  `Implementation Target Files` overlap exists. Re-read the target file before editing, because that
  plan is still open.

## Background
Source: the ADR consistency review of 2026-12-06 (handoff note, no separate file). Evidence labels
follow `skills/DESIGN.md`. Verified against current source at HEAD `dd1f2260f` (Steps 2 and 3):

- `Confirmed by repository evidence`: `GitService._run_tool` in `scripts/mcp_servers/git/git_service.py`
  validates the repository path, then opens the snapshot with `RepositoryState.snapshot(...)` (lines
  166-173), and only then builds `WriteProtectionPipeline(state)` and runs it (line 176).
  `Confirmed by repository evidence`: `scripts/mcp_servers/git/repository_state.py`
  `verify_authorization()` (lines 136-142) is documented as Stage 3 and reads state taken from the
  snapshot, so Stage 3 cannot run before the snapshot.
- `Confirmed by repository evidence`: `WriteProtectionPipeline.run()` in
  `scripts/mcp_servers/git/write_protection_pipeline.py` starts with Stage 3 (`_record_or_reject("Stage 3", 3, ...)`,
  line 172), then Stage 5, Stage 5b, Stage 6, Stage 7.
- `Confirmed by repository evidence`: the class docstring (lines 148-151) states that Stages 1-3 are
  handled before pipeline construction. That holds for Stages 1 and 2 only.
- `Confirmed by repository evidence`: the module docstring (lines 2-9) does not repeat the old order, so
  the class docstring is the only stale statement in the module. `grep` for `Stages 1-3` and
  `before pipeline construction` over `scripts/mcp_servers/git/` returns only lines 148-149; no comment
  in `scripts/mcp_servers/git/git_service.py` names a stage number at all. This narrows the issue's
  second required change to a no-op unless a new statement is introduced by the rewrite.
- `Confirmed by repository evidence`: `TestCompletePipelineCoverage` in
  `tests/mcp_servers/git/test_git_security_compliance.py` passes (3 passed, 75 deselected) and asserts
  `Stage 3 < Stage 5 < Stage 6 < Stage 7` (lines 990-992, re-measured 2026-12-06; the issue cited
  984-986, which is off by six lines). No test pins the Stage 3 / Stage 4 relation, as the issue states.
- `Confirmed by repository evidence`: ADR-012 states the executed order in INV-09 (line 139) and records
  the owner approval of 2026-12-06 that the stage numbers are labels (line 204). No `docs/*.md` file
  repeats the old order (`grep` over `docs/22_mcp/` returns no match), so the docstring is the only
  remaining statement of it.

## Problem
The class docstring contradicts the approved ADR and the implementation about where the authorization
stage runs. A maintainer reading it could move authorization ahead of the snapshot, which the data
dependency in `scripts/mcp_servers/git/repository_state.py` does not allow, or conclude that
authorization is outside the pipeline.

## Reason for Change
ADR-012 was corrected on 2026-12-06 and the docstring is now the only remaining statement of the old
order. There is no operational trigger, so this is a non-critical code-comment and documentation
mismatch: Medium.

## Implementation Intent
Reword the class docstring so it states the responsibility split: the caller validates the path and the
write guard and takes the snapshot, the pipeline runs authorization first and then the remaining
stages, and audit and structured result are produced after the pipeline completes. Keep the stage
numbers as labels, as ADR-012 Decision Detail 9 does. Change only the docstring.

## Requirements
- `REQ-001`: The class docstring states that Stages 1 and 2 run before the Stage 4 snapshot and that
  Stage 3 runs first inside `run()` because it evaluates the snapshot.
- `REQ-002`: No comment in `scripts/mcp_servers/git/write_protection_pipeline.py` or
  `scripts/mcp_servers/git/git_service.py` states that authorization runs before the pipeline is
  constructed.
- `REQ-003`: The change is docstring-only: no stage is reordered, no stage name or label recorded in
  `rejected_at_stage` changes, and the text stays inside the 88-character line-length, docstring-format
  and module-size gates, in English.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation
passed for the single row: path exists, requires modification, cites a checkable location, and
links to `REQ-001` and `AC-1`/`AC-2`/`AC-3`/`AC-4` — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify (class docstring of `WriteProtectionPipeline` only) | The docstring states Stages 1-3 are handled before pipeline construction, which contradicts `run()` where Stage 3 is the first recorded stage; the sentence must state the executed order instead | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3, AC-4 | `scripts/mcp_servers/git/write_protection_pipeline.py` lines 148-151 (the stale sentence) and line 172 (`_record_or_reject("Stage 3", 3, ...)` is the first stage in `run()`), checked in Steps 2 and 3 | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |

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
| `scripts/mcp_servers/git/git_service.py` | The caller side of the responsibility split the docstring must state: `_run_tool` validates the path, takes the snapshot, then constructs the pipeline (lines 166-176). It was searched for a comment repeating the old order and none was found, so it is read only | REQ-002; checked in Step 3 |
| `scripts/mcp_servers/git/repository_state.py` | `verify_authorization()` (lines 136-142) is Stage 3 and reads state from the snapshot, which is the data dependency that forbids running Stage 3 before the snapshot | REQ-001; checked in Step 2 |
| `tests/mcp_servers/git/test_git_security_compliance.py` | The behavior that must not regress; `TestCompletePipelineCoverage` asserts the recorded order from Stage 3 onward (lines 990-992, re-measured 2026-12-06) and pins nothing about Stage 4 | REQ-003; AC-4 |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | INV-09 (line 139) and the 2026-12-06 approval record (line 204) are the authority the reworded docstring must agree with | REQ-001; AC-3 |
| `tools/check_docstrings_baseline.txt` | Confirms the target file has no grandfathered docstring entry, so the docstring gate applies to the rewritten text | REQ-003; AC-4 |
| `tools/check_module_size_baseline.txt` | Confirms the target file is not grandfathered in the module-size gate, so the 32768 B limit applies after the rewrite | REQ-003; AC-4 |

## Acceptance Criteria
- `AC-1`: The class docstring states that Stages 1 and 2 run before the Stage 4 snapshot and that Stage 3
  runs first inside the pipeline because it evaluates the snapshot (REQ-001).
- `AC-2`: No comment in `scripts/mcp_servers/git/write_protection_pipeline.py` or
  `scripts/mcp_servers/git/git_service.py` states that authorization runs before the pipeline is
  constructed (REQ-002).
- `AC-3`: The docstring agrees with ADR-012 Decision Detail 9 and INV-09, including that the stage
  numbers are labels (REQ-001).
- `AC-4`: The git MCP tests still pass and the line-length, docstring-format, type, and module-size
  checks pass (REQ-003).

## Tests
- Regression run for `REQ-003` on row 1: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k TestCompletePipelineCoverage`
  (3 passed at HEAD `dd1f2260f`), then the whole `tests/mcp_servers/git/` directory.
- Static gates for `REQ-003` on row 1: `uv run ruff format --check`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`,
  `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`.
- Report the exact commands run and any check that could not run (`REQ-003`).

## Documentation Impact
`N/A: no docs change` — ADR-012 already states the executed order, and no `docs/*.md` file repeats the
old order, so only the code comment changes (`REQ-001`, `REQ-002`).

## Assumptions
- The stage numbers stay as labels; the docstring is corrected to the executed order rather than the
  stages being renumbered, per the issue's Out of Scope and ADR-012's 2026-12-06 approval.
- Stages 1 and 2 (repository path validation, the write guard) remain outside the pipeline in the
  caller; the issue names them from ADR-012 Decision Detail 9 rather than from a stage-number comment in
  `scripts/mcp_servers/git/git_service.py`, which has none.

## Unknowns
`N/A: none` — every claim of the issue was checked against current source in Steps 2 and 3, including the
module docstring, the caller, the test, and ADR-012; no unconfirmed item remains.

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Low (Path A, judged from Step 3's direct verification: one docstring sentence; the only importer in `scripts/` is `scripts/mcp_servers/git/git_service.py`, and no recorded stage label changes) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
- The docstring describes the responsibility split rather than a single linear order: caller (Stages 1, 2,
  then the Stage 4 snapshot) and pipeline (Stage 3 first, then 5, 5b, 6, 7), with audit and structured
  result after pipeline completion. This is the only wording that is both true at the call site and true in
  `run()`, and it is the wording ADR-012 Decision Detail 9 records.
- No test is added: the relation between Stage 3 and Stage 4 is a data dependency the issue does not ask to
  pin, and pinning it would be a behavior test for code this Plan does not change.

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

1. **Phase 1: Docstring correction**
   - [ ] Replace the "Stages 1-3 ... handled before pipeline construction" sentence with the executed
     order, in `scripts/mcp_servers/git/write_protection_pipeline.py` (REQ-001, REQ-003; row 1).
   - [ ] Re-search `scripts/mcp_servers/git/write_protection_pipeline.py` and
     `scripts/mcp_servers/git/git_service.py` for any comment that repeats the old order and align it;
     at HEAD `dd1f2260f` no such comment exists outside the class docstring, so this item is a
     confirmation that the rewrite does not reintroduce one (REQ-002; row 1).

2. **Phase 2: Verification and deployment**
   - [ ] Run the git MCP regression tests and the docstring, module-size, format, lint, and type gates for
     `scripts/mcp_servers/git/write_protection_pipeline.py` and report the exact commands and results
     (REQ-003; row 1).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/` sync: the change must be committed and
     pushed first, and deploying is the user's decision (approval gate). `deploy.sh` rsyncs `scripts/`, so
     no `cp` line change is needed (REQ-003; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Integration (HTTP tool call through the MCP server with mocked state) | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k TestCompletePipelineCoverage` | 3 passed, unchanged from the baseline measured at HEAD `dd1f2260f` |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Regression (whole git MCP directory) | `uv run pytest tests/mcp_servers/git/ -q` | No failure; the docstring change cannot alter behavior |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Static gate | `uv run ruff format --check scripts/mcp_servers/git/write_protection_pipeline.py` and `uv run ruff check scripts/mcp_servers/git/write_protection_pipeline.py` | Clean; every docstring line at most 88 characters |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Static type gate | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean, same as CI |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Docstring gate | `uv run python tools/check_docstrings.py` | `OK - no new violations`; the file is not grandfathered in `tools/check_docstrings_baseline.txt` |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Module-size gate | `uv run python tools/check_module_size.py` | Every `scripts/` module at most 32768 B; no baseline entry exists for this file |
| Quality baseline on the target file (measured at HEAD `dd1f2260f`) | Static analysis | `uv run radon cc scripts/mcp_servers/git/write_protection_pipeline.py -s`, `uv run vulture scripts/mcp_servers/git/write_protection_pipeline.py --min-confidence 80`, `uv run bandit -c pyproject.toml scripts/mcp_servers/git/write_protection_pipeline.py` | radon: no F or D grade, highest block B (10) at `WriteProtectionPipeline.run`; vulture: 0 findings at 80% confidence; bandit: 0 findings at every severity |
| Diff coverage | Coverage gate | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Baseline measured 2026-12-06 at HEAD `dd1f2260f`: 17636 passed, 2 failed, 4 skipped, and diff-cover reports "No lines with coverage information in this diff" (no percentage). The implementation MUST reach the 90% threshold on changed lines (`rules/toolchain.md` section 7); a docstring-only change adds no executable line, so the gate is reported as executed rather than as a coverage gain |
| Suite baseline (pre-existing failure) | Regression | `uv run pytest tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` | Fails at HEAD `dd1f2260f` for a reason this change does not cause: `/memory` is not in the registered command set. Recorded, not fixed (out of scope, `AGENTS.md` Global Rule 5). The other failure in the coverage run, `tests/tools/test_check_workitem_structure.py::test_the_live_active_documents_hold_no_template_leftover`, passed on re-run after this Plan was filled, so it was a read of the Plan skeleton mid-run, not a defect |
| Import-layer contract | Static | `PYTHONPATH=scripts uv run lint-imports` | No new import is introduced; the existing contracts stay satisfied |
| Documentation | Docs gate | `git add -N` the changed file, then `uv run python tools/run_validation_gates.py` | No stale claim, no doc-tool drift; no `docs/` file changes |

## Risks
- **Risk**: the corrected order is not machine-checked, because no test pins the relation between Stage 3 and
  Stage 4, so a later edit can reintroduce the old statement. → **Mitigation**: ADR-012 Decision Detail 9 and
  INV-09 are the authority; the reviewer compares the reworded docstring with them, and
  `tests/mcp_servers/git/test_git_security_compliance.py` keeps the recorded order from Stage 3 onward.
- **Risk**: the rewrite can break the 88-character line-length gate or the docstring-format gate. →
  **Mitigation**: run `uv run ruff format --check` and `uv run python tools/check_docstrings.py` after the
  change; the target file has no grandfathered entry in either baseline.
- **Risk**: the open audit plan (`auditsql004`) reads this file, so a change made in the same window could
  collide. → **Mitigation**: this Plan changes only a docstring and that plan lists the file in its
  `Reference Files`, not as a modification target; `uv run python tools/finalize_plan.py {plan_path} --stage
  post-freeze` reports no overlap after the freeze.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Docstring correction | Completed | — | 20261207-101244 | `scripts/mcp_servers/git/write_protection_pipeline.py` |
| 2 | Phase 2: Verification and deployment | Pending | — | — | `scripts/mcp_servers/git/write_protection_pipeline.py`; deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; every issue claim was verified against current source | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261206-200136_01_scripts_mcp_servers_git_write_protection_pipeline.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261206-115659_adrfu001_pipeline-docstring-stage-order.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-190149
- **Evidence revision**: dd1f2260f3c941002c9d69457858dc369647d08d
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background and Required Changes; `scripts/mcp_servers/git/write_protection_pipeline.py` lines 148-151 versus `WriteProtectionPipeline.run()` line 172, and `scripts/mcp_servers/git/repository_state.py` `verify_authorization()` lines 136-142 (checked in Step 2) | `scripts/mcp_servers/git/write_protection_pipeline.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/git/test_git_security_compliance.py` (Validation plan, regression row) | Confirmed by repository evidence |
| REQ-002 | Required Changes (search for another comment that repeats the old order); `grep` over `scripts/mcp_servers/git/` returns only lines 148-149, and `scripts/mcp_servers/git/git_service.py` has no stage-number comment (checked in Step 3) | `scripts/mcp_servers/git/write_protection_pipeline.py` | 1 | AC-2 | `uv run python tools/check_docstrings.py` (Validation plan, docstring gate row) | Confirmed by repository evidence |
| REQ-003 | Constraints and Testing Expectations; gates measured at HEAD `dd1f2260f`: `tools/check_docstrings.py` OK, `tools/check_module_size.py` OK, radon no F or D grade, vulture 0 findings at 80%, bandit 0 findings | `scripts/mcp_servers/git/write_protection_pipeline.py` | 2 | AC-4 | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k TestCompletePipelineCoverage` (3 passed) | Confirmed by repository evidence |
