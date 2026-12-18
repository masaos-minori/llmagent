## Goal
- Record, once and in the template, which tool or step reads each column of the `Implementation Target Files` table, and add a size guideline for the long free-text cells, so authors stop restating Background and Requirements in the table, with no change to the column set or to what any checker detects.

## Priority
Low

## Scope
- **In-Scope**: the reader inventory of the seven columns (done in Step 3 of this cycle and recorded in Design); one guidance block in `templates/plan.md` under `### Implementation Target Files` that lists the readers per column and gives the cell-size guideline; the check that every existing Plan, archived and open, still passes the plan structure check.
- **Out-of-Scope**: removing, merging, or renaming a column (the owner's decision, see UNK-01); editing existing Plans; editing any tool; editing `skills/issue-to-plan/workflow.md` (baselined at 39977 B and no step needs the text); changing the fenced skeleton of the template.
- **Dependencies**: N/A: none. The Plan for wfimp009 (section-limited Plan read) is related by title only: it reads this table as is.

## Background
- `templates/plan.md` is 14883 B. The target table of a Plan is the largest part of its orientation read.
- Measured on 78 Plans of `plans/` and `plans/done/` (2026-12-16 to 2026-12-18 batch plus open Plans), the table rows are 8.3% of the Plan bytes (224121 of 2690108 B); by column: `Repository Evidence` 3.0%, `Change Responsibility` 1.5%, `Reason for Modification` 1.4%, `Related Tests` 0.8%, `Related Requirement / Acceptance Criterion` 0.4%. Per-cell length over 446 rows of the 2026-12-16 to 12-18 Plans: Change Responsibility median 64 B, p90 241 B, max 1027 B; Repository Evidence median 145 B, p90 353 B, max 1266 B; Reason for Modification median 79 B, p90 164 B, max 357 B. The Issue's premise that the table is where Background is restated is true only for the long tail: even halving every cell saves about 3% of a Plan.
- Reader inventory (Step 3, `rg` over `tools/`, `skills/`, `rules/`): `tools/_workitem_markdown.py` `target_rows` reads the five columns `File Path`, `Change Responsibility`, `Related Requirement`, `Related Tests`, `Reason for Modification` (header lookup by name) and no other; `Repository Evidence` and `Validation Status` are read by no tool through `target_rows`.
- The Issue's named tool `tools/fill_plan_traceability_columns.py` reads the `### Requirement Traceability` table (its docstring: "Fill the two author columns of a Plan's `### Requirement Traceability` table"), not the target-file table, so it is not a reader of this table.

## Problem
- The table's contract with tools is implicit: an author cannot tell which cell a tool parses and which cell is free text, so long cells are written to be safe.

## Reason for Change
- A documented reader list lets authors shorten the cells that no tool parses, and protects the cells that tools parse.

## Implementation Intent
- Apply the recommended option of the Issue's proposal: no column change; add the reader list and a size guideline as guidance text outside the template's fenced skeleton, so the skeleton, the scaffold generator, and the structure checker see the same template as before. A column merge or removal stays an owner decision (UNK-01).

## Requirements
- `REQ-001`: `templates/plan.md` states, under `### Implementation Target Files`, the readers of each of the seven columns (tool or workflow step, or "no tool reads this cell"), consistent with the inventory in Design.
- `REQ-002`: The same guidance gives a cell-size guideline: `Change Responsibility` and `Reason for Modification` one sentence each naming the code location, not the Background; `Repository Evidence` a list of citations (path, line, symbol) and not narrative; the Requirement and Acceptance Criterion text stays only in the Requirements section.
- `REQ-003`: The fenced skeleton, the 22 `##` headings, and the column set are unchanged: `tools/generate_workitem.py` produces the same Plan scaffold and `tools/check_workitem_structure.py` reports no new finding on any Plan under `plans/` or `plans/done/`.
- `REQ-004`: The template stays under its 20480 B size limit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `templates/plan.md` | Modify: add the reader list and the cell-size guideline under `### Implementation Target Files` of the guidance part | The guidance at lines 138-177 (after the fence closing at line 131) states the rules of the rows but not which cell a tool parses | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; AC-1 to AC-4 | `### Implementation Target Files` at line 138; the fenced skeleton ends at line 131 and the guidance follows; `extract_fenced_skeleton` at `tools/generate_workitem.py:136` and the heading set of `tools/check_workitem_structure.py` read only the fenced block (checked in Step 3); `target_rows` in `tools/_workitem_markdown.py` reads five columns by header (checked in Step 3) | `tools/check_workitem_structure.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_workitem_markdown.py` | `target_rows` and `parse_table` define which columns are read by name; not modified | `REQ-001` |
| `tools/amend_plan.py` | Reads the reason, evidence, requirement, and responsibility of an amended row; not modified | `REQ-001` |
| `tools/fill_affected_areas.py` | Reads `Change Responsibility` (leading word) to fill `Affected areas`; not modified | `REQ-001` |
| `tools/check_plan_target_overlaps.py` | `--show-rows` prints the responsibility and reason cells; not modified | `REQ-001` |
| `tools/generate_repeated_procedures.py` | Compares `Change Responsibility` texts across rows; not modified | `REQ-001` |
| `tools/check_plan_citations.py` | Reads citations in the evidence text for drift; not modified | `REQ-001` |
| `rules/workflow-lifecycle.md` | The four Freeze criteria read Reason, Evidence, Requirement, and Validation Status; not modified | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): The guidance lists the seven columns with their readers, and each reader named exists (`tools/_workitem_markdown.py`, `tools/amend_plan.py`, `tools/fill_affected_areas.py`, `tools/check_plan_target_overlaps.py`, `tools/generate_repeated_procedures.py`, `tools/check_plan_citations.py`, `rules/workflow-lifecycle.md`).
- AC-2 (`REQ-002`): The guidance states the size guideline for the three free-text columns in at most four sentences.
- AC-3 (`REQ-003`): `uv run python tools/check_workitem_structure.py` over `plans/` and `plans/done/` reports the same findings as before the edit, and `generate_workitem.py --kind plan` on a scratch copy yields the same skeleton.
- AC-4 (`REQ-004`): `uv run python tools/check_skill_size.py` exits 0 and `templates/plan.md` is below 20480 B.

## Tests
- `REQ-001`: `rg` for each named reader in the guidance confirms the file exists and reads the column.
- `REQ-002`: read-through of the guidance against the measured cell lengths in Background.
- `REQ-003`: structure check before and after, and a diff of the fenced skeleton (`git diff` shows no line within the fence).
- `REQ-004`: the size checker. No Python changes, so no new unit test.

## Documentation Impact
- `N/A: the change is the template guidance itself`; no `docs/*.md` names the column readers (`rg` over `docs/` for "Change Responsibility" finds nothing).

## Assumptions
- Owner decision (recorded as a default, not a consultation): the Issue asks the owner to decide shorter evidence cells. The measured saving of a full cell cut is about 3% of a Plan, so the recommended option applied here is the guideline only; no column is merged or removed. A later removal is a separate Issue that starts from the inventory in Design (UNK-01).
- "No tool reads this cell" for `Repository Evidence` and `Validation Status` means no tool parses the cell through the table reader; the Freeze criteria and Step 3a of `plan-to-implementation-procedure` read them as text, and `tools/check_evidence_freshness.py` reads the backticked paths of the whole Plan, so the evidence cell must keep its backticked paths.
- The Issue's named reader `tools/fill_plan_traceability_columns.py` does not read this table (see Background); the guidance therefore does not name it.
- Step 3a finding (plan-to-implementation-procedure, 2026-12-18): `skills/issue-to-plan/workflow.md` (Step 5, line 374) requires every `Repository Evidence` entry to cite what the inspection found and to end with the step tag `(checked in Step N)`; the evidence guideline therefore keeps that tag and the backticked paths and shortens only narrative. `rules/workflow-lifecycle.md` lines 81-84 (Freeze criteria) and `rules/tool-gates.md` line 65 also name the columns and are named in the reader list as non-tool readers. `tools/generate_requirement_traceability.py` changed after planning (a root-file regex fix); the claim that it reads the requirement and tests cells still holds, and the evidence revision was re-recorded.
- Overlap judgment (Step 8b): no other open Plan targets `templates/plan.md` (checked by `check_plan_target_overlaps.py` at Freeze).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants a column merged or removed instead of the guideline | The owner's decision; the measured saving is about 3% of a Plan | Open a separate Issue from the inventory in Design if the owner wants it | False |
| UNK-02 | Whether readers outside `tools/`, `skills/`, and `rules/` (for example hooks or CI workflow files) parse the table | `rg` was run over those three trees and `tests/` only | The implementation step repeats the `rg` over the whole repository before writing the reader list | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `templates/plan.md` | Modify | Medium: read by every issue-to-plan cycle; the fenced skeleton is unchanged | 15 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A: 1 target row, no public interface change, no schema change.
- Reader inventory (the Step 3 result, to be re-run in the implementation):
  - `File Path`: `tools/_workitem_markdown.py` `target_rows` (every Plan and procedure tool), `tools/check_plan_target_rows.py`, `tools/audit_plan_target_paths.py`, `tools/check_plan_target_overlaps.py`, `tools/generate_workitem.py`.
  - `Change Responsibility`: `tools/fill_affected_areas.py` (leading `Create`, `Delete`, `Modify`), `tools/audit_plan_target_paths.py` (a missing path must say create or new), `tools/generate_repeated_procedures.py` (texts of repeated rows), `tools/check_plan_target_overlaps.py --show-rows`, `tools/amend_plan.py`.
  - `Reason for Modification`: `tools/amend_plan.py` (non-empty), `tools/check_plan_target_overlaps.py --show-rows`, Freeze criterion "requires modification".
  - `Related Requirement / Acceptance Criterion`: `tools/check_plan_target_rows.py`, `tools/generate_requirement_traceability.py`, `tools/amend_plan.py`, Freeze criterion "linked to a requirement".
  - `Repository Evidence`: `tools/amend_plan.py` (non-empty), `tools/check_plan_citations.py` and `tools/check_evidence_freshness.py` (citations and backticked paths in the text), Freeze criterion "supporting evidence".
  - `Related Tests`: `tools/_workitem_citation_check.py`, `tools/check_workitem_traceability.py`, `tools/backtick_plan_related_tests.py`, `tools/propose_step_mapping.py`, `tools/generate_requirement_traceability.py` (companion rules, the `itself` literal).
  - `Validation Status`: Freeze criteria only (no tool).
- Chosen approach: a guidance block (not in the fence) with a three-column list and a four-sentence guideline. Alternatives not chosen: (a) merging `Change Responsibility` and `Reason for Modification`: breaks `target_rows` and four readers for about 1.4% of Plan bytes; (b) a checker for cell length: changes what a gate detects, which the Issue forbids; (c) shortening existing Plans: out of scope.
- Predictable fallout check (checked in Step 3): the template is 14883 B against the 20480 B limit, so a block of about 1.5 KB fits; the template is not a baselined file; no tool or test pins the guidance text (`tests/tools/test_validation_gate_coverage.py` only lists the path as a trigger); consumer scan: not applicable.
- Validation baseline: `N/A: no Python target`.

## Implementation steps
1. **Phase 1: Template guidance**
   - [ ] Repeat the `rg` inventory over the whole repository, then add the reader list and the cell-size guideline under `### Implementation Target Files` of the guidance part (`REQ-001`, `REQ-002`; `templates/plan.md`)
2. **Phase 2: Verification**
   - [ ] Run the structure check on `plans/` and `plans/done/`, confirm the fenced skeleton is untouched, run `uv run python tools/check_skill_size.py` and `uv run python tools/run_validation_gates.py`; no deploy step: no `scripts/` or `config/` file changes (`REQ-003`, `REQ-004`; `templates/plan.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `templates/plan.md` | Integration | `uv run python tools/check_workitem_structure.py` before and after the edit | Same findings as before |
| `templates/plan.md` | Static | `uv run python tools/check_skill_size.py`; `git diff -U0 templates/plan.md` shows no changed line inside the fenced block | Exit 0; no fenced-block change |
| `templates/plan.md` | Gates | `uv run python tools/run_validation_gates.py` | Exit 0 |

## Risks
- **Risk**: The reader list goes stale when a tool starts reading another column → **Mitigation**: the guidance names the reader tools, so a tool change shows up in review; no gate is added (it would change what a checker detects).
- **Risk**: The guideline is read as a rule and a needed citation is dropped → **Mitigation**: the guidance says the evidence cell keeps the backticked paths that `check_evidence_freshness.py` reads.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reader list and size guideline in `templates/plan.md` | Completed | — | 20261218-141623 |  |
| 2 | Structure, size, and gate verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-133059_01_templates_plan.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195121_wfimp010_plan-template-redundancy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-130923
- **Evidence revision**: 15181bf0244a1f66d3f4e804f4fc1fbc9008f1dc
- **Related target files**: `templates/plan.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes (reader inventory), Acceptance Criteria (inventory complete); `tools/_workitem_markdown.py` target_rows | `templates/plan.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Implementation Intent (propose a size guideline); measured cell lengths over 446 rows | `templates/plan.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue: Constraints, Acceptance Criteria (existing plans pass the structure checks); `tools/generate_workitem.py:136` | `templates/plan.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Background (template 14.6 KB); `templates/plan.md` size 14883 B vs the 20480 B limit | `templates/plan.md` | 1, 2 | AC-1, AC-2, AC-3, AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-133059 -->
