## Goal
- Make each tool description that claims a workflow step true: run `tools/check_plan_citations.py` at the plan-to-implementation Step 3a, name the two batch-close tools at the code-implementation end-of-batch step, and state the real status of the three wave tools that no workflow runs. No tool is added, renamed, or removed.

## Priority
Low

## Scope
- **In-Scope**: one sentence in Step 3a of the plan-to-implementation workflow; the end-of-batch paragraph of the code-implementation edge file; the inventory and reference rows of three wave tools in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: new tools, changes to how `tools/check_evidence_freshness.py` works, restructuring Step 3a, wiring the citation tool into the issue-to-plan workflow, and retiring or deleting any tool.
- **Dependencies**: N/A: none. The Plans for the skill-citation issue (pipeaudit001) and the batch-generator issue (pipeaudit002) also edit `tools/TOOL_DESCRIPTIONS.md`, in other rows; the overlap is compatible.

## Background
Verified against master on 2026-12-02 (checked in Step 2 and Step 3):
- `tools/check_plan_citations.py` prints the source lines a Plan cites as `path:LINE`. Its docstring and the reference row in `tools/TOOL_DESCRIPTIONS.md` say it is used at `plan-to-implementation-procedure` Step 3a. Step 3a calls `tools/check_evidence_freshness.py` and tells the AI to verify claims with `rg`/Read; no file under `skills/`, `rules/`, `prompts/`, or `routing.md`, nor `AGENTS.md`, names the citation tool.
- 94 of the 142 Plans archived since 2026-11-20 contain at least one backticked `path:LINE` citation, and the one open Plan at the start of this cycle did too. The tool reads any Markdown file and does not require the `plans/` location.
- The end-of-batch paragraph of "Batch mode (plan batch)" in `skills/code-implementation/workflow-edge.md` says to run the full suite once, then "Step 7 for every completed member with `--stage-only`, then the Plan Execution Status update". `tools/close_procedures_batch.py` refuses a member whose rows are `In Progress`, and a member keeps row 3 `In Progress` until the end-of-batch run passes; the paragraph does not say how those rows become `Completed`. `tools/build_batch_close_records.py` and `tools/set_step_status_batch.py` do exactly that (rows 1 to 3 to `Completed`, the end-of-batch result in the gates row's Notes), and no skill, rule, prompt, routing file, plan, or procedure names either one.
- `tools/apply_phase4_cycle.py` and `tools/close_phase4_cycles.py` were used by the test-taxonomy wave over the mdq tests (the done procedures under `implementations/done/` for the mdq test modules and the done Plan mdqmcp010 cite them). `tools/complete_doc_procedure.py` was used by documentation-wave Plans (done Plans wftool002, wftoolfu002, wkitem002, wkitem003 cite it). None is named by a skill, rule, prompt, routing file, or `docs/`, so their rows do not say which workflow, if any, owns them.
- Measured: 9 of 38 open issues and 21 of 111 issues archived since 2026-11-20 cite a line as `path:LINE`, so the issue-to-plan workflow would benefit only about one cycle in five; its workflow file has zero headroom.
- Size ceilings (`tools/check_skill_size_baseline.txt`): `skills/plan-to-implementation-procedure/workflow.md` 0 B headroom; `skills/code-implementation/workflow-edge.md` 4751 B headroom. `tools/TOOL_DESCRIPTIONS.md` is not covered by the size gate.
- Earlier work wired other tools the same way (`wftool004`, `flowopt003`); these five tools were not covered.

## Problem
The tool exists and its description promises a workflow position, but the workflow does not use it, so the AI repeats mechanically derivable reading on every Plan and relies on remembering to look the tool up. Two batch tools that close a real gap in the end-of-batch step are invisible, and three wave tools do not say they belong to no workflow.

## Reason for Change
Time per Plan in the procedure phase and a mismatch between the tool catalog and the workflows an AI reads first. Low priority: no correctness risk observed; the manual route still works.

## Implementation Intent
- Make each claim true by wiring the tool into the step it belongs to, with the existing fallback wording, or by correcting the description; add no tool.
- Wire `check_plan_citations.py` into Step 3a as the first mechanical pass, keeping the freshness skip rule and keeping the file at or below its ceiling.
- Put the batch-close tools in the edge file, which has room, and leave the base workflows untouched.
- Record the three wave tools' real status in their descriptions, as decided by the owner, without deleting or wiring them.

## Requirements
- `REQ-001`: Step 3a of `skills/plan-to-implementation-procedure/workflow.md` runs `uv run python tools/check_plan_citations.py {plan_path}` after the freshness check and before manual verification of the claims that still need it, states the fallback when the tool is unavailable, keeps the freshness skip rule, and does not increase the file size.
- `REQ-002`: The end-of-batch paragraph of "Batch mode (plan batch)" in `skills/code-implementation/workflow-edge.md` names `tools/build_batch_close_records.py` and `tools/set_step_status_batch.py`, in order, between the end-of-batch run and Step 7, with the close tool that gates the archive.
- `REQ-003`: The inventory row and the reference row of `apply_phase4_cycle.py`, `close_phase4_cycles.py`, and `complete_doc_procedure.py` in `tools/TOOL_DESCRIPTIONS.md` each state that the tool is not a step of any skill workflow and name the wave that used it.
- `REQ-004`: `tools/check_skill_size.py`, `tools/check_skills_references.py`, and `tools/check_tool_descriptions_sync.py` pass, and no ceiling is raised.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`; every row is `Verified`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: add the citation-tool pass to Step 3a; net size zero or less | Step 3a does not run the tool whose description claims it | REQ-001, REQ-004 / AC-1, AC-4 | Step 3a text calls the freshness tool and manual `rg`/Read; ceiling 33732 B, headroom 0 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skill_size.py` | Verified |
| `skills/code-implementation/workflow-edge.md` | Modify: add the two batch-close tools to the end-of-batch paragraph | The paragraph omits how members' rows become `Completed` | REQ-002, REQ-004 / AC-2, AC-4 | End-of-batch paragraph reads in "Batch mode (plan batch)"; `close_procedures_batch.py` refuses `In Progress` rows; headroom 4751 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: six rows (inventory and reference rows of three tools) | Rows do not say the tools belong to no workflow | REQ-003, REQ-004 / AC-3, AC-4 | Two rows each exist for `apply_phase4_cycle.py`, `close_phase4_cycles.py`, `complete_doc_procedure.py`; no skill, rule, prompt, routing, or docs file names them (checked in Step 3) | N/A: tool inventory; checked by `tools/check_tool_descriptions_sync.py` | Verified |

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
| `tools/check_plan_citations.py` | Confirms what the tool prints, its exit codes, and that it accepts any Markdown path | REQ-001 |
| `tools/build_batch_close_records.py` | Usage line and record format for the end-of-batch close | REQ-002 |
| `tools/set_step_status_batch.py` | Usage line applying the records file | REQ-002 |
| `tools/close_procedures_batch.py` | The tool that gates the archive on the rows after they are `Completed` | REQ-002 |
| `tools/check_skill_size_baseline.txt` | Ceilings of the two skill files | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): Step 3a names `tools/check_plan_citations.py`, gives the fallback, keeps the freshness skip, and the file size does not exceed its ceiling.
- AC-2 (REQ-002): the end-of-batch paragraph names the two batch tools in order, followed by the archive-gating tool.
- AC-3 (REQ-003): the six rows state that the tool is not a step of any skill workflow and name the wave that used it.
- AC-4 (REQ-004): `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, and `uv run python tools/check_tool_descriptions_sync.py` pass and no ceiling in `tools/check_skill_size_baseline.txt` is raised.
- AC-5 (REQ-001): running the citation tool on one real Plan prints its cited lines (a manual run recorded in the cycle report).

## Tests
- `REQ-001`: a manual run of `uv run python tools/check_plan_citations.py` on one real Plan; the tool's own behavior is unchanged.
- `REQ-002`, `REQ-003`: no unit test applies to instruction text and descriptions.
- `REQ-004`: `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_tool_descriptions_sync.py`.

## Documentation Impact
N/A: no `docs/*.md` change. The affected documents are two skill files and the tool descriptions, all listed as target rows.

## Assumptions
- The citation tool is wired into Step 3a only; the issue-to-plan workflow is not changed because only about one issue in five cites a line and its workflow file has no headroom.
- The three wave tools stay in the inventory unchanged apart from their rows; the owner decided to record their status in the description rows rather than wire or retire them.
- The two batch tools are described in the edge file, not the base workflow, because the base workflow file sits at its ceiling and the batch mode already lives in the edge file.
- Overlap judgment (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also a target of the skill-citation Plan (pipeaudit001) and the batch-generator Plan (pipeaudit002). They edit the rows of the reference checker, the batch generator, and the structure checker; this Plan edits the rows of three other tools. The rows are disjoint, so the overlap is compatible and needs no ordering.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the description wording "used by the mdq test-taxonomy wave" and "used by documentation-wave Plans" is complete | The full list of past users of the three tools | State the wave by the evidence found (the done procedures and Plans named in Background) and say "not a step of any skill workflow"; do not claim an exhaustive list | False |
| UNK-02 | Whether Step 3a gains time on a Plan that has no `path:LINE` citation | A run on such a Plan | Word the sentence so the tool is run only when the Plan cites lines; the tool prints nothing otherwise | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `skills/code-implementation/workflow-edge.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A (three files, no public or runtime interface, no schema). Analysis recorded in this cycle:
- Direct verification: the target files are instruction and description text; their references were searched with `rg -n` (no import commands apply to non-Python targets). Zero matches for the tool names in `skills/`, `rules/`, `prompts/`, and `routing.md` mean "none found by this pattern", confirmed by listing the files that do name the neighbouring tools.
- Step 3a sentence: add, after the freshness-skip sentence, an instruction to run `uv run python tools/check_plan_citations.py {plan_path}` when the Plan cites `path:LINE`, then verify the remaining claims by `rg`/Read; state the fallback "if the tool is unavailable, verify by `rg`/Read". The addition is paid for by removing text in the same step so that the net size is zero or less: for example the sentence "See `rules/ai-execution.md`, section "Tool Usage"." and a part of the enumeration of example causes of a stale claim. The executor measures with `tools/check_skill_size.py --headroom` before and after.
- End-of-batch paragraph: after "the full suite with coverage and diff-cover once", insert the order: `build_batch_close_records.py --out {records.json} --suite "{result text}" {procedure paths}`, `set_step_status_batch.py {records.json}`, then Step 7 with `close_procedures_batch.py`. The text uses the usage lines of the two tools as read in this cycle.
- Description rows: append to each of the six rows a sentence of the form "Not a step of any skill workflow; used by {wave}."
- Predictable fallout check (recorded per `workflow-edge.md`): module size: no `scripts/` or `tools/` Python file changes; skill size: `workflow.md` of plan-to-implementation 0 B headroom (net zero or less required), edge file 4751 B headroom (planned growth about 500 B); pinned counts: none (no list or inventory length changes); tool inventory: no tool added or removed, rows edited only, so `check_tool_descriptions_sync.py` applies; generated blocks: none.
- Validation quality baseline: N/A: no Python target.
- Operational dependency inspection and persisted schema check: not applicable.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Wire the citation tool into Step 3a**
   - [ ] In `skills/plan-to-implementation-procedure/workflow.md`, add the citation-tool pass with its fallback and keep the freshness skip, with a net size of zero or less (REQ-001)
2. **Phase 2: Name the batch-close tools**
   - [ ] In `skills/code-implementation/workflow-edge.md`, add the build-records, apply-records, and archive order to the end-of-batch paragraph (REQ-002)
3. **Phase 3: Record the wave tools' status**
   - [ ] In `tools/TOOL_DESCRIPTIONS.md`, update the six rows of the three wave tools (REQ-003)
4. **Phase 4: Verification** (no deployment: no `scripts/` or `config/` file changes; hand-off to `git-commit-and-sync`)
   - [ ] Run `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, `uv run python tools/check_tool_descriptions_sync.py`, a manual `check_plan_citations.py` run on one Plan, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-004)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Size | `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md` | Size at or below 33732 B |
| `skills/code-implementation/workflow-edge.md` | Consistency | `uv run python tools/check_skills_references.py`; `uv run python tools/check_skill_size.py` | No findings |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory | `uv run python tools/check_tool_descriptions_sync.py` | Passes |
| Citation tool | Manual smoke | `uv run python tools/check_plan_citations.py plans/{an open or archived Plan}.md` | Prints the cited lines, exit 0 or a reported finding |
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No `Fail` or `Blocked` |

## Risks
- **Risk**: the Step 3a edit grows the file past its ceiling and fails `check_skill_size.py` → **Mitigation**: the Plan fixes the byte accounting (net zero or less) and Phase 4 re-checks `--headroom`.
- **Risk**: a description of a wave tool is inaccurate or reads as an exhaustive claim → **Mitigation**: state only the evidence found (the named done Plans and procedures) and "not a step of any skill workflow".
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` has the highest churn, so a concurrent edit conflicts → **Mitigation**: edit only the six named rows and re-read the file immediately before the edit.
- **Risk**: adding the tool to Step 3a adds a call that finds nothing on a Plan without line citations → **Mitigation**: word the instruction to run it only when the Plan cites lines.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Wire the citation tool into Step 3a | Completed | — | 20261202-165453 |  |
| 2 | Name the batch-close tools | Completed | — | 20261202-165453 |  |
| 3 | Record the wave tools' status | Completed | — | 20261202-165453 |  |
| 4 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-161627_01_skills_plan-to-implementation-procedure_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-161627_02_skills_code-implementation_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161627_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261202-153147_pipeaudit003_tool-reference-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-154928
- **Evidence revision**: e611c12eb5826cef9b701f29ad33a339dea1fc3b
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow-edge.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (wire the citation tool into Step 3a) | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-4 | Validation plan: size row and manual smoke row | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (ceilings, tool sync) and Acceptance Criteria | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-4 | Validation plan: size, consistency, inventory rows | Explicit in issue |
| REQ-002 | Issue Required Changes (batch-close tools) | `skills/code-implementation/workflow-edge.md` | 2 | AC-2, AC-4 | Validation plan: consistency row | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (ceilings, tool sync) and Acceptance Criteria | `skills/code-implementation/workflow-edge.md` | 2 | AC-2, AC-4 | Validation plan: size, consistency, inventory rows | Explicit in issue |
| REQ-003 | Issue Required Changes (wave tools) and owner decision on their status | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-3, AC-4 | Validation plan: inventory row | Derived from confirmed evidence |
| REQ-004 | Issue Constraints (ceilings, tool sync) and Acceptance Criteria | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-3, AC-4 | Validation plan: size, consistency, inventory rows | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-161627 -->
