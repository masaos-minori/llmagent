## Goal
Retire the finished one-shot `tools/apply_gate_docstring_convergence.py` (`REQ-003`): the docstring convergence it applies is already in the tree.

## Scope
**Release unit**: tool-retirement

In scope: delete this one script. Not in scope: its description rows (document 15) and the ten MCP server modules it rewrote.

## Assumptions
- Release unit `tool-retirement` (Plan `### Release units`): the sync check `tools/check_tool_descriptions_sync.py` reports a description row whose script is gone until document 15 (`tools/TOOL_DESCRIPTIONS.md`) is done, so this document is validated with the whole unit and the pass is committed once.
- Overlap judgment carried from the Plan: the open Frozen Plan `embedw001` adds one new tool's rows to `tools/TOOL_DESCRIPTIONS.md`; the edits touch different rows, so it is compatible.
- Document 01's confirmation gate has passed; if it did not, this document is not executed.
- Closure evidence at plan time: `tools/apply_gate_docstring_convergence.py:3-5` names the archived Plan mcpstartrev002; `--dry-run` over the `scripts/mcp_servers` files that carry the posture-gate wrapper reported `NO-OP` for ten and one finding for `scripts/mcp_servers/server.py` (no wrapper, not one of the ten).

## Design decisions
- Re-run the dry run immediately before the removal so the closure evidence is current, not copied from the Plan.
- Delete with `git rm`; the converged docstrings stay in the ten modules.

## Alternatives considered
N/A: disposition fixed by the Plan (rule R1).

## Implementation
### Target file
`tools/apply_gate_docstring_convergence.py` (delete)

### Procedure
1. Run `uv run python tools/apply_gate_docstring_convergence.py --dry-run` over the files that name the posture-gate wrapper (`rg -l _enforce_posture_gate scripts/mcp_servers --glob '*.py'`) and confirm ten `NO-OP` lines and no line that would change a file.
2. Run `rg -lw apply_gate_docstring_convergence . --glob '!.git' --glob '!**/done/**'` and confirm only `tools/TOOL_DESCRIPTIONS.md`, the Plan, and this pass's procedure documents name it.
3. Run `git rm -- tools/apply_gate_docstring_convergence.py`.

### Method
Removal only. The dry run writes nothing (`git status --short` stays unchanged by it).

### Details
- A `FINDING` line for `scripts/mcp_servers/server.py` is expected and is not a pending change: that file has no wrapper.
- No test names this script, so there is no companion test row.

## Compatibility considerations
One command disappears. No skill, rule, hook, CI job, or other tool names it.

## Security considerations
N/A: deletes a developer script; no input, credential, or runtime path is involved.

## Rollback considerations
Revert the retirement commit: one `git revert` restores the script, its tests, and its description rows together (`Tool lifecycle` of `tools/TOOL_DESCRIPTIONS.md`).

## Validation plan
- `test ! -e tools/apply_gate_docstring_convergence.py` after the removal.
- `git status --short scripts/` shows no change caused by the dry run.
- `uv run pytest tests/tools -n logical` after the whole unit.
- The sync check and the description-file part are validated in document 15; until then `uv run python tools/check_tool_descriptions_sync.py` is expected to name this script's stale description rows.

## Completion criteria
- `tools/apply_gate_docstring_convergence.py` is deleted and the deletion is staged.
- The dry run reported no pending convergence before the deletion.

## Out of Scope
- `tools/TOOL_DESCRIPTIONS.md` rows (document 15).
- Editing any MCP server module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the dry-run evidence over the wrapper modules (`REQ-003`) | Completed | 20261220-115204 | 20261220-115204 | Expect ten NO-OP Dry run over wrapper modules: 10 NO-OP, 1 finding (server.py, no wrapper), nothing written |
| 2 | `git rm` `tools/apply_gate_docstring_convergence.py` (`REQ-003`) | Completed | 20261220-115204 | 20261220-115204 | Files: tools/apply_gate_docstring_convergence.py (deleted) |
| 3 | Run the validation sequence for the release unit (`rules/toolchain.md`) | Completed | 20261220-115204 | 20261220-115732 | Sync check passes only after document 15 Sync check red until document 15: allowed red state of the release unit End-of-unit validation passed: full default selection 7 failed/20148 passed, failing set identical to the baseline (same 7); check_tool_descriptions_sync, run_validation_gates drift, check_skill_size, check_skills_references, check_module_size (tools) clean; AC-7 search: no live reference |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261220-111834_toolretire001_retire-unreferenced-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-112906_toolretire001_retire-unreferenced-tools.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-113807
- **Related target files**: `tools/apply_gate_docstring_convergence.py`
