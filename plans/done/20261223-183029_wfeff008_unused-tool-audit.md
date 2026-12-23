## Goal
- The 36 unreferenced tools each have recorded evidence and a decision, and the six the owner approved are retired.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Deleting any other tool, merging tools, changing tool behavior, filing merge issues (no merge is proposed).
- **Dependencies**: N/A: none. `tools/TOOL_DESCRIPTIONS.md` is also a row of the wfeff004, wfeff005 and wfeff006 Plans; apply this record after them.

## Background
`tools/TOOL_DESCRIPTIONS.md` holds the earlier inventory records. `rules/pipeline.md` requires owner approval to retire a tool and says to keep one when use cannot be ruled out.

## Problem
Zero references in instruction files does not show whether a tool is unused.

## Reason for Change
Without a record the same inventory is repeated from scratch.

## Implementation Intent
Record the inventory result and retire the six candidates the owner approved on 2026-12-23.

## Requirements
- `REQ-001`: The inventory record states the date, the counts, the decision, and the removal candidates.
- `REQ-002`: Only the six approved tools are removed, with their tests and description rows (owner approval, 2026-12-23).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Modify the inventory record paragraph. | It ends at the previous inventory. | REQ-001, REQ-002; AC-1, AC-2 | `tools/TOOL_DESCRIPTIONS.md` inventory paragraph starting `Stage 1 lists public tools` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174407_wfeff008_unused-tool-audit.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The record names the 36 count, the keep decision, and the six retired tools, and `check_tool_descriptions_sync.py` passes.
- `AC-2` (`REQ-002`): No file names a retired tool outside work items.

## Tests
- `REQ-001`: `uv run python tools/check_tool_descriptions_sync.py`.
- `REQ-002`: a search for the six names, and the `tests/tools` run.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.
- Overlap judged compatible: the wfeff004, wfeff005 and wfeff006 Plans edit other rows of `tools/TOOL_DESCRIPTIONS.md`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 141 | High (100% single author) | not applicable (not rsynced) |

## Design
Search: the tool name (with or without `.py`) in `skills/`, `rules/`, `prompts/`, `templates/`, `.github/`, `AGENTS.md`, `routing.md`, `CLAUDE.md`, the config files, and other tools. Candidates are tools at least 30 days old, except `summarize_pytest_failures.py` and `complete_doc_procedure.py`. The owner approved removing the six candidates on 2026-12-23; the Decision column shows the state before that approval.

| Tool | Last commit | Age (days) | Work-item files naming it | Other areas naming it | Test file | Decision |
|---|---|---|---|---|---|---|
| amend_plan_batch | 2026-11-30 | 23 | 5 | tests | yes | keep: commit under 30 days old |
| apply_procedure_corrections | 2026-12-09 | 13 | 4 | none | no | keep: commit under 30 days old |
| check_component_mandatoriness | 2026-11-01 | 52 | 14 | tests | yes | keep; removal candidate for the owner |
| check_db_config_call_sites | 2026-11-22 | 31 | 6 | none | no | keep; removal candidate for the owner |
| check_glossary_term_classification | 2026-10-19 | 65 | 12 | tests | yes | keep; removal candidate for the owner |
| check_import_cycles | 2026-12-17 | 6 | 16 | none | no | keep: commit under 30 days old |
| check_procedure_mutations | 2026-12-09 | 14 | 4 | none | no | keep: commit under 30 days old |
| clear_gated_markers | 2026-11-30 | 23 | 4 | tests | yes | keep: commit under 30 days old |
| compare_worktree_with_remote | 2026-12-09 | 14 | 4 | none | no | keep: commit under 30 days old |
| complete_doc_procedure | 2026-11-18 | 35 | 27 | tests | yes | keep: named in many work items |
| compute_procedure_test_counts | 2026-12-06 | 17 | 1 | tests | yes | keep: commit under 30 days old |
| fill_plan_traceability_columns | 2026-12-07 | 16 | 6 | tests | yes | keep: commit under 30 days old |
| fix_citation_drift | 2026-11-30 | 23 | 9 | tests | yes | keep: commit under 30 days old |
| fix_docs_section_marks | 2026-11-06 | 47 | 13 | tests | yes | keep; removal candidate for the owner |
| fix_docstring_blank_line | 2026-11-06 | 47 | 7 | tests | yes | keep; removal candidate for the owner |
| fix_execution_status_rows | 2026-12-22 | 1 | 0 | none | no | keep: commit under 30 days old |
| fix_procedure_decision_notes | 2026-12-02 | 20 | 3 | none | no | keep: commit under 30 days old |
| fix_procedure_line_citations | 2026-12-09 | 13 | 12 | tests | yes | keep: commit under 30 days old |
| fix_procedure_status_cells | 2026-12-03 | 19 | 5 | none | no | keep: commit under 30 days old |
| fix_rebase_conflicts | 2026-12-06 | 16 | 4 | tests | yes | keep: commit under 30 days old |
| fix_rebase_notes_union | 2026-12-18 | 4 | 6 | none | no | keep: commit under 30 days old |
| generate_nuitka_helpers_header | 2026-11-30 | 23 | 1 | deploy,tests | no | keep: commit under 30 days old |
| move_markdown_section | 2026-11-29 | 24 | 9 | tests | yes | keep: commit under 30 days old |
| remove_list_lines | 2026-12-21 | 2 | 10 | tests | yes | keep: commit under 30 days old |
| remove_memo_lines | 2026-11-27 | 26 | 6 | tests | yes | keep: commit under 30 days old |
| replace_procedure_batch_notes | 2026-12-04 | 18 | 3 | none | no | keep: commit under 30 days old |
| scan_blast_radius | 2026-12-03 | 20 | 7 | tests | yes | keep: commit under 30 days old |
| scan_import_graph | 2026-12-03 | 19 | 89 | docs | no | keep: commit under 30 days old |
| scan_legacy_test_references | 2026-12-04 | 18 | 3 | none | no | keep: commit under 30 days old |
| scan_reexport_usage | 2026-12-10 | 13 | 12 | tests | yes | keep: commit under 30 days old |
| scan_test_assert_shapes | 2026-12-12 | 11 | 4 | tests | yes | keep: commit under 30 days old |
| set_cycle_rows | 2026-12-05 | 17 | 10 | none | no | keep: commit under 30 days old |
| summarize_pytest_failures | 2026-11-22 | 31 | 5 | none | no | keep: required by wfeff003 |
| sweep_history_comments | 2026-11-14 | 39 | 11 | none | no | keep; removal candidate for the owner |
| verify_plan_symbol_counts | 2026-12-01 | 22 | 7 | tests | yes | keep: commit under 30 days old |
| write_changed_coverage_xml | 2026-11-30 | 23 | 2 | tests | yes | keep: commit under 30 days old |

## Implementation steps
1. **Phase 1: Add the inventory record**
   - [ ] Add the inventory record (REQ-001, REQ-002; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Unit | `uv run python tools/check_tool_descriptions_sync.py` | pass | 36 of 123 public tools unreferenced |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A kept tool is in fact unused and stays. → **Mitigation**: the record lists it for the next inventory; no behavior risk.
- **Risk**: The counts go stale. → **Mitigation**: the record states its date.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the inventory record | Completed | — | — |  |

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
- **Source issue**: issues/20261223-174407_wfeff008_unused-tool-audit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-183029
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Verification Results | `tools/TOOL_DESCRIPTIONS.md` | 1 | AC-1, AC-2 | tool description sync check | Confirmed by repository evidence |
| REQ-002 | Verification Results | `tools/TOOL_DESCRIPTIONS.md` | 1 | AC-1, AC-2 | git diff review | Derived from confirmed evidence |
