## Goal
- Make `tools/generate_issue_batch.py` fill the Traceability `Generated at` field that `templates/issue.md` defines, without adding a non-template line, and make the structure checker reject an active issue whose `Generated at` value is not a timestamp (or differs from its filename) or whose first line is not a heading.

## Priority
Medium

## Scope
- **In-Scope**: change the `Generated at` contract of the batch generator and its tests; add two header findings for active issues to the structure checker with their own tests; document the contract in the issue-creator batch-path paragraph and in the tool description rows.
- **Out-of-Scope**: filename and timestamp allocation, the collision check, the spec grammar, `tools/generate_workitem.py` scaffold content, the template fields other than `Generated at`, and repairing archived issue files.
- **Dependencies**: N/A: none. The Plan for the skill-citation issue (pipeaudit001) also edits `tools/TOOL_DESCRIPTIONS.md`, in a different row; the overlap is compatible and sequencing-only.

## Background
Verified against master on 2026-12-02 (checked in Step 2 and Step 3):
- `set_generated_at` in `tools/generate_issue_batch.py` has three branches: rewrite a line that starts with `Generated at:`; else replace every literal `{{Generated at}}` in the body; else prepend `Generated at: <timestamp>` and a blank line. The prepend branch is intentional: the archived Plan wftool005 (Decision 4) and `tests/tools/test_generate_issue_batch.py` (the "line absent is added" test) record it.
- No file under `skills/`, `templates/`, `rules/`, `prompts/`, or `tools/TOOL_DESCRIPTIONS.md` documents the `{{Generated at}}` token. `templates/issue.md` gives the Traceability field the placeholder `{timestamp from date +%Y%m%d-%H%M%S}`, and the issue-creator workflow (Step 10.3) says to fill `Generated at` from the filename timestamp.
- Operationally observed on 2026-12-02: a six-issue batch whose Traceability field held other text produced files with a leading `Generated at:` line and an unchanged Traceability field, and `tools/check_workitem_structure.py` reported no findings. A later batch that quoted the token in prose had the quotation overwritten, because the replacement applies to the whole body.
- `tools/view_workitem.py` takes the title from the first line that starts with `# `, not from the first line, so the leading line does not break it; `skills/issue-to-plan` reads the issue in full.
- Measured over the repository: all 39 open issues have a `- **Generated at**:` field that is a `YYYYMMDD-HHmmss` timestamp equal to the filename timestamp, and every open issue starts with a `# ` heading. `issues/done/` holds legacy exceptions (791 files without the field, 39 with a different or annotated value, 61 not starting with a heading), so a new check must not apply to archived files.
- `tools/check_workitem_structure.py` (17668 B) already has an active-only branch (`_is_archived`) and a verbatim leftover rule for issues; `tools/_workitem_leftover_rules.py` (6042 B) holds the leftover finders. `set_generated_at` has no caller outside the module and its tests.
- `skills/issue-creator/workflow.md` has zero headroom against its ceiling in `tools/check_skill_size_baseline.txt`; `tools/` files are not covered by the skill-size gate and are far below the 24576 B module-size gate.

## Problem
The documented contract ("the `Generated at` field is set") and the behavior differ: the template's own field is never set, a hidden token decides the outcome, and a quoted token elsewhere in the document is rewritten. The failure is silent because no check validates the field.

## Reason for Change
The batch path is the default way to file several issues and feeds `issue-to-plan`. Each affected batch costs manual repair, and an unrepaired batch is inconsistent. Medium priority: tool behavior that misleads an AI author and passes validation.

## Implementation Intent
- One documented way: the tool overwrites the value of every `Generated at` record in the block with the allocated timestamp — the Traceability field (always expected) and a legacy leading `Generated at:` line (rewritten only when present) — and never adds a line; it fails with a message naming the block when neither exists.
- Text elsewhere in the document that quotes the token is left untouched, so documentation can describe it.
- The checker validates the header of an active issue: a `Generated at` value that is a timestamp and equals the filename timestamp, and a first line that is a heading. Archived files are skipped, so no baseline is needed.

## Requirements
- `REQ-001`: `set_generated_at` overwrites the value of the Traceability `- **Generated at**:` line and of a present leading `Generated at:` line, never prepends, replaces the token only on those two line forms, and raises `GenerationError` naming the issue id when neither form exists; the module docstring states this contract.
- `REQ-002`: The tests of the generator cover the field overwritten with arbitrary text and with the template placeholder, a quoted token in prose left untouched, the legacy leading line rewritten, the absent-field error with no file written, and the unchanged remainder of the document.
- `REQ-003`: A new finder reports, for an active issue only, `generated-at-invalid` when the Traceability `Generated at` value is not `YYYYMMDD-HHmmss` or (when the filename starts with a timestamp) differs from it, and `first-line-not-heading` when the first line does not start with `# `.
- `REQ-004`: The checker calls the finder for single-file and directory runs of non-archived issues, and a new test module covers both findings, the clean case, the archived skip, and the filename-without-timestamp case.
- `REQ-005`: The issue-creator batch-path paragraph states the `Generated at` contract with a net size of zero or less, and the tool description rows of the generator and the checker describe the new behavior.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`; every row is `Verified`).
Amended 2026-12-02 (fallout): added tests/tools/test_check_workitem_structure.py — The new issue header findings fail two existing tests whose fixture has no title line and a Generated at that differs from the filename

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_issue_batch.py` | Modify: new `set_generated_at` contract and module docstring | The field the template defines is not set and the token is undocumented | REQ-001 / AC-1, AC-2 | `set_generated_at` has the prepend branch; no caller outside the module and its tests; 9271 B (checked in Step 3) | `tests/tools/test_generate_issue_batch.py` | Verified |
| `tests/tools/test_generate_issue_batch.py` | Modify: replace the prepend test and add the new cases | Existing tests assert the prepend behavior | REQ-002 / AC-1, AC-2 | Tests at the "line absent is added" case and the replacement case assert the old behavior; fixture `_BODY` starts with a leading `Generated at:` line (checked in Step 3) | N/A: companion test of the generator row; exercised by that row's validation | Verified |
| `tools/_workitem_leftover_rules.py` | Modify: add `find_issue_header_findings` | Issue header rules belong with the scaffold and leftover finders shared by the checker | REQ-003 / AC-3, AC-4 | Holds `find_issue_leftover_findings` and the plan and procedure finders; 6042 B (checked in Step 3) | `tests/tools/test_workitem_issue_header.py` | Verified |
| `tools/check_workitem_structure.py` | Modify: call the finder for non-archived issues in both collection paths | The checker must report the findings | REQ-004 / AC-3, AC-4 | `collect_single_file_findings` and `collect_findings` have an issue branch and `_is_archived`; 17668 B (checked in Step 3) | `tests/tools/test_workitem_issue_header.py`, `tests/tools/test_check_workitem_structure.py` | Verified |
| `tests/tools/test_workitem_issue_header.py` | Create: tests for both findings and the wiring | No test covers the new rule | REQ-003, REQ-004 / AC-3, AC-4, AC-5 | `ls tests/tools` shows no such file; the directory exists; fixtures can build issue documents in a temporary directory (checked in Step 3) | `tests/tools/test_workitem_issue_header.py` | Verified |
| `skills/issue-creator/workflow.md` | Modify: state the `Generated at` contract in the Batch path paragraph; net size zero or less | The paragraph does not say what the tool sets | REQ-005 / AC-6, AC-7 | Batch path paragraph lists what the tool does and omits `Generated at`; ceiling 22807 B, headroom 0 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skill_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: update the rows of the generator (two) and the checker (two) and the leftover-rules row if its text changes | Rows describe the old behavior | REQ-005 / AC-6 | Rows for `generate_issue_batch.py` and `check_workitem_structure.py` exist in the inventory and reference tables (checked in Step 3) | N/A: tool inventory; checked by `tools/check_tool_descriptions_sync.py` | Verified |
| `tests/tools/test_check_workitem_structure.py` | Modify: make the _filled_issue fixture a realistic issue (a "# " title first line and a Generated at equal to the filename timestamp) | The new issue header findings fail two existing tests whose fixture has no title line and a Generated at that differs from the filename | REQ-004 / AC-3, AC-4, AC-5 | test_filled_issue_has_no_leftover_and_exits_zero and test_braces_in_the_documents_own_content_are_not_reported fail with first-line-not-heading and generated-at-invalid findings (found while implementing the checker document) | N/A: companion test of the checker row; exercised by that row's validation | Verified |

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
| `tools/generate_workitem.py` | Provides `GenerationError`, `check_collision`, and `issue_output_path` used by the generator | REQ-001 |
| `templates/issue.md` | Defines the Traceability `Generated at` field and its placeholder | REQ-001 |
| `tools/view_workitem.py` | Confirms the title is read from the first `# ` line | REQ-003 |
| `tools/check_skill_size_baseline.txt` | Ceiling of `skills/issue-creator/workflow.md` | REQ-005 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): a batch whose Traceability `Generated at` field holds any text ends with the allocated timestamp in that field and a `# ` heading on the first line, with the remainder of the document unchanged.
- AC-2 (REQ-001, REQ-002): a block with neither a Traceability field nor a leading line fails before any file is written, with a message naming the block; a quoted token in prose is unchanged.
- AC-3 (REQ-003, REQ-004): `uv run python tools/check_workitem_structure.py` reports a non-timestamp or mismatching `Generated at` value and a non-heading first line for an active issue, and reports no finding for the current tree.
- AC-4 (REQ-003, REQ-004): the same findings are not reported for a file under `issues/done/`.
- AC-5 (REQ-004): a document whose filename has no timestamp prefix is checked for the value format only.
- AC-6 (REQ-005): the documented behavior in the issue-creator workflow and in the tool rows matches the tested behavior, and `uv run python tools/check_tool_descriptions_sync.py` passes.
- AC-7 (REQ-005): `uv run python tools/check_skill_size.py` passes and no ceiling is raised.

## Tests
- `REQ-001`, `REQ-002`: `tests/tools/test_generate_issue_batch.py` (overwrite with arbitrary text and with the template placeholder, token in prose untouched, legacy leading line, absent field error with no write, remainder unchanged, dry run unchanged).
- `REQ-003`, `REQ-004`: `tests/tools/test_workitem_issue_header.py` (valid header, invalid value, mismatching filename timestamp, first line not a heading, archived skip, filename without timestamp, single-file and directory collection).
- `REQ-005`: instruction and description edits are checked by `tools/check_skill_size.py` and `tools/check_tool_descriptions_sync.py`.

## Documentation Impact
N/A: no `docs/*.md` change. The affected documents are the issue-creator workflow and the tool description rows, listed as target rows.

## Assumptions
- The leading `Generated at:` line stays recognized (rewritten when present) so existing spec files keep working; only the branch that adds a line is removed. This supersedes the "line absent is added" behavior recorded in the archived Plan wftool005, as the Issue requires.
- The template placeholder text in the Traceability field is overwritten like any other text, so authors need no token; the token remains accepted because its value is simply overwritten.
- The new checker rules apply to non-archived issues only, because `issues/done/` holds legacy files that predate the format.
- Overlap judgment (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also a target of the skill-citation Plan (pipeaudit001). That Plan edits the row of the reference checker; this Plan edits the rows of the batch generator and the structure checker. The rows are disjoint, so the overlap is compatible and needs no ordering.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a spec file kept outside the repository relies on the prepend branch and will fail with the new error | No such spec exists in the repository (searched); an external one cannot be seen | The error message names the block and says to add the Traceability `Generated at` field; the tool description states the contract | False |
| UNK-02 | Whether existing issue fixtures in `tests/tools/test_check_workitem_structure.py` (a `Generated at` value with a filename that has no timestamp) fail under the new finder | The result of running that module with the finder wired | Run the module after the wiring; the filename-without-timestamp rule limits the check to the value format; a fallout fix to a fixture is a Fallout amendment | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_issue_batch.py` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_issue_batch.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/_workitem_leftover_rules.py` | Modify | Medium | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_workitem_structure.py` | Modify | Medium | 10 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_workitem_issue_header.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `skills/issue-creator/workflow.md` | Modify | Low | 4 | High (95% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 115 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_workitem_structure.py` | Modify | Not assessed (amendment 2026-12-02) | N/A | N/A | Not assessed (amendment 2026-12-02) |

## Design
Path B (more than three files). Analysis recorded in this cycle:
- Architecture: `tools/generate_issue_batch.py` imports `tools._atomic_write` and `tools.generate_workitem`; the checker imports its finders from `tools/_workitem_leftover_rules.py`. The new finder follows the existing finder signature `(doc_path, root) -> list[dict[str, str]]` with `category`, `file`, `detail`. No import cycle is introduced, and `.importlinter` has no contract over `tools/`.
- Dependency graph: `set_generated_at` and `render_document` are used only inside the generator and its tests. The checker is run by the generator after writing (a subprocess over the created paths), by `tools/run_validation_gates.py`, and by the `workitem-structure` hook; none pins a finding count.
- `set_generated_at` design: process the block line by line; a line that starts with `Generated at:` has its value replaced (legacy); a line that matches the Traceability bullet `- **Generated at**:` has its value replaced; no other line changes. Count the replaced lines per block; zero raises `GenerationError` naming the issue id. This removes the whole-body token replacement.
- Finder design (`find_issue_header_findings`): read the first line (finding `first-line-not-heading` when it does not start with `# `); read the Traceability bullet value (finding `generated-at-invalid` when it is not `YYYYMMDD-HHmmss`, or, when the filename starts with that pattern, differs from it); a document without the bullet is not reported by this finder, so the narrower unknown and risk follow-up templates (which use a different, unbolded form) are untouched.
- Wiring: call the finder in both collection paths for `kind == "issue"` when the document is not archived (`_is_archived`), mirroring the plan and procedure branches.
- Predictable fallout check (recorded per `workflow-edge.md`): module size 9271 B, 6042 B, and 17668 B against the 24576 B gate with growth well under 2 KB each, no split needed; skill-size headroom: `skills/issue-creator/workflow.md` 0 B, so the paragraph edit must net zero or less (for example by dropping the parenthetical "(non-zero exit, no write)" and the clause "honors `--dry-run`," to pay for one sentence stating that the tool sets the Traceability `Generated at` value); pinned counts: none found in `tests/` for the generator or finder; tool inventory: no tool added or removed, rows updated; generated blocks: none.
- Persisted schema check: not applicable.
- Historical analysis (30 days): `tools/TOOL_DESCRIPTIONS.md` 115 commits, `tools/check_workitem_structure.py` 10, `skills/issue-creator/workflow.md` 4, `tools/generate_issue_batch.py` 1, `tools/_workitem_leftover_rules.py` 1, `tests/tools/test_generate_issue_batch.py` 1. The high churn of the description file means the row edits must be rebased on current content.
- Operational dependency inspection: no MCP server, port, or database is touched.
- Validation quality baseline (before the change): `radon cc` highest complexity B (7) in `parse_spec` of the generator, A (5) in the leftover rules, B (10) in `main` of the checker; `vulture --min-confidence 80` no findings for the three modules; `bandit` no issues. Diff coverage: N/A: `[tool.coverage.run] source` is `scripts` and no target row is under `scripts/`.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Change the generator contract**
   - [ ] In `tools/generate_issue_batch.py`, rewrite `set_generated_at` and the module docstring (REQ-001)
   - [ ] In `tests/tools/test_generate_issue_batch.py`, replace the prepend test and add the new cases (REQ-002)
2. **Phase 2: Add the header findings to the checker**
   - [ ] In `tools/_workitem_leftover_rules.py`, add `find_issue_header_findings` (REQ-003)
   - [ ] In `tools/check_workitem_structure.py`, call it for non-archived issues in both collection paths (REQ-004)
   - [ ] Create `tests/tools/test_workitem_issue_header.py` (REQ-004)
3. **Phase 3: Document the contract**
   - [ ] In `skills/issue-creator/workflow.md`, state the `Generated at` contract in the Batch path paragraph with a net size of zero or less (REQ-005)
   - [ ] In `tools/TOOL_DESCRIPTIONS.md`, update the generator and checker rows (REQ-005)
   - [ ] Modify: make the _filled_issue fixture a realistic issue (a "# " title first line and a Generated at equal to the filename timestamp) (REQ-004; `tests/tools/test_check_workitem_structure.py`) — amendment 2026-12-02
4. **Phase 4: Verification** (no deployment: no `scripts/` or `config/` file changes; hand-off to `git-commit-and-sync`)
   - [ ] Run the targeted tests, `tests/tools/test_check_workitem_structure.py`, ruff, mypy, bandit on the three modules, `uv run python tools/check_workitem_structure.py`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_tool_descriptions_sync.py`, a smoke batch in a scratch directory, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-005)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/generate_issue_batch.py` | Unit | `uv run pytest tests/tools/test_generate_issue_batch.py -v` | All pass, including the new cases |
| `tools/_workitem_leftover_rules.py`, `tools/check_workitem_structure.py` | Unit | `uv run pytest tests/tools/test_workitem_issue_header.py tests/tools/test_check_workitem_structure.py -v` | All pass |
| Three Python modules | Static | `uv run ruff format --check tools/generate_issue_batch.py tools/_workitem_leftover_rules.py tools/check_workitem_structure.py`; `uv run ruff check <same>`; `uv run mypy --no-namespace-packages tools`; `uv run bandit <same> -c pyproject.toml` | Clean; no new findings against the recorded baseline |
| Repository issues | Tree run | `uv run python tools/check_workitem_structure.py` | `No findings.` for the 39 open issues |
| `skills/issue-creator/workflow.md` | Size | `uv run python tools/check_skill_size.py --headroom skills/issue-creator/workflow.md` | Size at or below the recorded ceiling |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory | `uv run python tools/check_tool_descriptions_sync.py` | Passes |
| Generator end to end | Smoke | `uv run python tools/generate_issue_batch.py --dry-run <two-block spec>` | Planned paths printed, nothing written |
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No `Fail` or `Blocked` |

## Risks
- **Risk**: a spec kept outside the repository relies on the prepend branch and fails after the change → **Mitigation**: the error names the block and states the required field, the legacy leading line stays supported, and the tool description states the contract.
- **Risk**: the new checker findings fail on an existing issue or fixture → **Mitigation**: apply them to non-archived issues only (all 39 open issues were measured to pass), skip the timestamp comparison when the filename has no timestamp, and run `tests/tools/test_check_workitem_structure.py` before committing.
- **Risk**: `skills/issue-creator/workflow.md` grows past its ceiling → **Mitigation**: the Plan fixes the byte accounting (net zero or less) and Phase 4 re-checks `--headroom`.
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` has the highest churn, so a concurrent edit conflicts → **Mitigation**: edit only the named rows and re-read the file immediately before the edit.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the generator contract | Completed | — | 20261202-165447 |  |
| 2 | Add the header findings to the checker | Completed | — | 20261202-165447 |  |
| 3 | Document the contract | Completed | — | 20261202-165447 |  |
| 4 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-161351_01_tools_generate_issue_batch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-161351_03_tools__workitem_leftover_rules.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161351_04_tools_check_workitem_structure.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161351_05_tests_tools_test_workitem_issue_header.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161351_06_skills_issue-creator_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-161351_07_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261202-153146_pipeaudit002_issue-batch-generated-at.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-154626
- **Evidence revision**: e611c12eb5826cef9b701f29ad33a339dea1fc3b
- **Related target files**: `tools/generate_issue_batch.py`, `tests/tools/test_generate_issue_batch.py`, `tools/_workitem_leftover_rules.py`, `tools/check_workitem_structure.py`, `tests/tools/test_workitem_issue_header.py`, `skills/issue-creator/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_check_workitem_structure.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (Generated at contract) and Background (observed batch) | `tools/generate_issue_batch.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_issue_batch.py` | Confirmed by repository evidence |
| REQ-002 | Issue Testing Expectations and Acceptance Criteria | `tests/tools/test_generate_issue_batch.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_issue_batch.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (checker findings) and Implementation Intent | `tools/_workitem_leftover_rules.py` | 2 | AC-3, AC-4 | `tests/tools/test_workitem_issue_header.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints (archived files untouched) | `tools/check_workitem_structure.py` | 2 | AC-3, AC-4 | `tests/tools/test_workitem_issue_header.py` | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes (checker findings) and Implementation Intent | `tests/tools/test_workitem_issue_header.py` | 2 | AC-3, AC-4, AC-5 | `tests/tools/test_workitem_issue_header.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Constraints (archived files untouched) | `tests/tools/test_workitem_issue_header.py` | 2 | AC-3, AC-4, AC-5 | `tests/tools/test_workitem_issue_header.py` | Derived from confirmed evidence |
| REQ-005 | Issue Documentation Impact and Required Changes (documentation places) | `skills/issue-creator/workflow.md` | 3 | AC-6, AC-7 | Validation plan: size and inventory rows | Explicit in issue |
| REQ-005 | Issue Documentation Impact and Required Changes (documentation places) | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-6 | Validation plan: size and inventory rows | Explicit in issue |
| REQ-004 | Amendment 2026-12-02: The new issue header findings fail two existing tests whose fixture has no title line and a Generated at that differs from the filename | tests/tools/test_check_workitem_structure.py | Phase 3 | AC-3, AC-4, AC-5 | tests/tools/test_check_workitem_structure.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-161351 -->
