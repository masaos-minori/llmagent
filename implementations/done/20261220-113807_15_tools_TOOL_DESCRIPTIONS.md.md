## Goal
Remove the description rows of every tool actually retired in this pass and update the recorded inventory run in `Tool lifecycle` (`REQ-005`), then run the whole-unit verification (`REQ-007`, `REQ-008`).

## Scope
**Release unit**: tool-retirement

In scope: the rows and prose of `tools/TOOL_DESCRIPTIONS.md` that name a retired tool, the `Tool lifecycle` run line, and the whole-unit verification. Not in scope: any script, any test module, and the rest of the file.

## Assumptions
- Release unit `tool-retirement` (Plan `### Release units`): the sync check `tools/check_tool_descriptions_sync.py` reports a description row whose script is gone until document 15 (`tools/TOOL_DESCRIPTIONS.md`) is done, so this document is validated with the whole unit and the pass is committed once.
- Overlap judgment carried from the Plan: the open Frozen Plan `embedw001` adds one new tool's rows to `tools/TOOL_DESCRIPTIONS.md`; the edits touch different rows, so it is compatible.
- This document runs after documents 01 to 13. If the maintainer stopped the pass at a gate, remove only the rows of the tools that were actually deleted; the sync check decides (it reports both a stale row and an undocumented script).
- Rows measured at plan time in `tools/TOOL_DESCRIPTIONS.md`: Index rows at lines 164, 165, 167, 168, 169, 217, and 246; detail rows at lines 248, 390, 391, 392, 393, and 394; a prose list naming two retired tools at line 58 (the sentence that lists the tools writing through the atomic-write helper). Line numbers shift when the file changes; locate by tool name.

## Design decisions
- Remove rows with an exact-text edit per row (not a pattern delete), then let `tools/check_tool_descriptions_sync.py` prove the result.
- The `Tool lifecycle` run line is rewritten with numbers measured after the deletions, by the recorded three-stage command, and cites Plan toolretire001 next to the earlier triage.

## Alternatives considered
N/A: the description file must change in the same change as the removals (`rules/tool-gates.md`, `check_tool_descriptions_sync.py`).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md` (delete)

### Procedure
1. Remove the Index and detail rows of each deleted tool: `close_memo3_docs.py`, `apply_gate_docstring_convergence.py`, `close_phase4_cycles.py`, `apply_phase4_cycle.py`, `fix_procedure_records.py`, `build_taxonomy_records.py`, `apply_test_taxonomy_markers.py`, `render_template.py`.
2. Edit the prose list that names `apply_test_taxonomy_markers.py` and `apply_gate_docstring_convergence.py` (the `_atomic_write.py` sentence) so it no longer names a deleted tool and still names the others.
3. Run `uv run python tools/check_tool_descriptions_sync.py`; it must report nothing.
4. Re-run the recorded three-stage inventory command from the `Tool lifecycle` section and rewrite its run line: the commit hash of the run, the counts of public tools, of tools unnamed by the instruction files, and of stage 3, and the names it lists. Cite the earlier triage and Plan toolretire001 (by id).
5. Run the whole-unit verification: the whole-word search for the eight names outside the archive directories (`AC-7`), `uv run python tools/run_validation_gates.py drift`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, `uv run python tools/run_validation_gates.py`, then the full default selection into a second junit XML and `uv run python tools/compare_test_baseline.py <second xml>` against the baseline of document 01 (`AC-8`).

### Method
Exact-text edits of Markdown table rows and one paragraph; the sync check and the whole-word search are the proof, not a visual diff.

### Details
- `tools/TOOL_DESCRIPTIONS.md` had 144 commits in 30 days: `git fetch` immediately before editing and re-read the file; a rebase conflict is aborted and reported by `git-commit-and-sync`, never resolved here.
- Do not touch the rows of kept tools, including `run_refactor_validation.py`; its reason string change is document 16.
- Do not add a row for the `embedw001` tool; that Plan owns it.

## Compatibility considerations
The inventory loses eight tools' rows; every command it lists afterwards still exists (the sync check enforces both directions).

## Security considerations
N/A: deletes a developer script; no input, credential, or runtime path is involved.

## Rollback considerations
Revert the retirement commit: one `git revert` restores the script, its tests, and its description rows together (`Tool lifecycle` of `tools/TOOL_DESCRIPTIONS.md`).

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` reports nothing.
- `uv run python tools/run_validation_gates.py drift` reports nothing.
- `rg -lw` for each of the eight names over the repository, excluding `.git`, `issues/done/`, `plans/done/`, `implementations/done/`, the Plan, and this pass's procedures, prints nothing (`AC-7`).
- `uv run python tools/compare_test_baseline.py <second xml>` reports the same failing set as the first (`AC-8`).

## Completion criteria
- The description file names none of the deleted tools and the sync check passes.
- The `Tool lifecycle` run line states the new counts.
- `AC-7` and `AC-8` hold.

## Out of Scope
- Any script or test module.
- `rules/pipeline.md` and `AGENTS.md` (the rule text is not edited).
- The `embedw001` tool rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the description rows and the prose mentions of the deleted tools; run the sync check (`REQ-005`) | Completed | 20261220-115732 | 20261220-115732 | Located by tool name Removed 13 rows (7 Index, 6 detail) and the two prose mentions at the atomic-write list; sync check: no issues. Files: tools/TOOL_DESCRIPTIONS.md |
| 2 | Re-run the three-stage inventory and rewrite the `Tool lifecycle` run line (`REQ-005`) | Completed | 20261220-115732 | 20261220-115732 | Counts measured after the deletions Three-stage inventory re-run: 126 public tools, 45 unnamed by the instruction files, 16 listed by stage 3 (13 kept + apply_audit_test_conversion_loop, check_import_cycles, fix_rebase_notes_union); run line updated |
| 3 | Run the whole-unit verification: whole-word search, drift, skill checks, gates, full-suite comparison (`REQ-007`, `REQ-008`) | Completed | 20261220-115732 | 20261220-115732 | Compare with the baseline of document 01 End-of-unit validation passed: full default selection 7 failed/20148 passed, failing set identical to the baseline (same 7); check_tool_descriptions_sync, run_validation_gates drift, check_skill_size, check_skills_references, check_module_size (tools) clean; AC-7 search: no live reference |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005`, `REQ-007`, `REQ-008`
- **Source issue**: issues/20261220-111834_toolretire001_retire-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-112906_toolretire001_retire-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-113807
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
