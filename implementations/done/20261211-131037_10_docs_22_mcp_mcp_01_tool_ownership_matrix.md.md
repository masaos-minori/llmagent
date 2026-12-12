## Goal
Regenerate the tool-ownership matrix through its generator only when the drift check reports drift after the sibling plans land (REQ-008; AC-8).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the matrix cells read the constants the sibling plans change, so the drift gate is meaningful only after those plans land.

## Assumptions
- UNK-01 recommended option carried into this document: `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD `31b542d65`; run the check after the six sibling plans land and regenerate only on reported drift.
  Resolved at implementation time: the check was run with rows 1-9 landed (HEAD `0a7b61bc0` plus the working-tree changes of rows 2-9) and reports "No drift found", so no regeneration was needed and no hand edit was made.
- The generated block counts ten Git tools and the tool names do not change in any sibling plan; the cells could read changed constants (tiers, mode), so drift is possible but not expected, and no hand edit is permitted either way.
- The file is generator-owned; the guard blocks are not edited by hand (AC-8).
- Documentation is current-specification-only English.

## Design decisions
- This row is the drift gate itself: if the check reports no drift after the sibling plans land, the expected outcome is no file change, and the row completes with the recorded check result rather than an edit.

## Alternatives considered
- Editing the matrix cell text to pre-apply the sibling plans' constants: rejected — REQ-008 admits changes only through the generator, and a hand edit would create the drift the gate is meant to detect.

## Implementation
### Target file
`docs/22_mcp/mcp_01_tool_ownership_matrix.md`
### Procedure
After the six sibling plans land, run `uv run python tools/generate_reference_table.py --check`. If it reports drift, regenerate the matrix through `uv run python tools/generate_reference_table.py` only; if it reports no drift, record the result and change nothing.
### Method
Generator run; no hand edits to generated guard blocks; no other file is touched by this row.
### Details
Sites at HEAD `31b542d65`: `--check` reports no drift; the generated block counts ten Git tools. Measured at implementation time against HEAD `0a7b61bc0` with the sibling rows landed in the working tree: `uv run python tools/generate_reference_table.py --check` reports "No drift found", so the row completes with no file change.

## Compatibility considerations
Read the landed sibling constants before interpreting the check result: the sibling plans change tiers, mode, and condition-code values the cells may read, while tool names stay unchanged, so a drift report is checked against those rows rather than against this Plan's wording.

## Security considerations
None added: the change runs a generator.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Generator drift | `uv run python tools/generate_reference_table.py --check` | No drift after the sibling plans land; any reported drift is cleared by a generator run, not by hand edits (AC-8) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass |

## Completion criteria
The matrix is changed only through its generator, and the post-landing drift check reports no drift.

## Out of Scope
The sibling plans' constant changes themselves; every other document in the generated-reference set; the test modules, which are other rows of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | No file change: the post-landing `--check` reports "No drift found", which is this row's expected outcome. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | The drift check is the test; it passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | No file changed by this row; the batch gate run covers the unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-12 | 2026-12-12 | This document is the documentation row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | UNK-01: matrix drift after the six sibling plans land pending the post-landing `--check` run — recommended option: run the check, regenerate only on reported drift | yes | 2026-12-12 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-008`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `docs/22_mcp/mcp_01_tool_ownership_matrix.md`
