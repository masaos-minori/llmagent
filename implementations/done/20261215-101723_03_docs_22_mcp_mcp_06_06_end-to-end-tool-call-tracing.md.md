## Goal
Correct the stale pointer in `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` so it names the real owner of the logical call id: generation in `tool_preparation._new_logical_call_id`, reading in `tool_call_identity._logical_call_id` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the sentence at `mcp_06_06_end-to-end-tool-call-tracing.md` line 43 ("generated once at tool-call preparation (`tool_runner._logical_call_id`)"). Not in scope: any other section of the chapter. English only.

## Assumptions
- The generator is renamed to `_new_logical_call_id` by the first document of this Plan; the accessor `tool_call_identity._logical_call_id` keeps its name (Plan Step 2: the move option would create an import cycle).
- This is a documentation-only row, so the lightweight form applies; edit through `skills/python-documentation/SKILL.md` and verify each claim with `rg` in the same pass.
- Overlap with the single canonical args hash Plan on `scripts/agent/tool_preparation.py` and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` was judged compatible: disjoint hunks (generator and call-id pointer here; `_canonical_args_hash` and the `args_hash` join paragraph there); this Plan lands first.

## Design decisions
- Replace only the module pointer: `tool_runner._logical_call_id` becomes `scripts/agent/tool_preparation.py` `_new_logical_call_id`.
- Keep surrounding wording, links, and front matter unchanged.

## Alternatives considered
N/A: a one-sentence pointer correction.

## Implementation
### Target file
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Procedure
1. Locate the sentence with `rg -n "tool_runner._logical_call_id" docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`. 2. Replace the stale owner. 3. Run the doc gates.

### Method
Edit with the smallest possible diff; no new claims beyond the module and function names verified against `scripts/agent/tool_preparation.py` and `scripts/agent/tool_call_identity.py`.

### Details
Stale text: `mcp_06_06_end-to-end-tool-call-tracing.md` line 43 ("generated once at tool-call preparation (`tool_runner._logical_call_id`)"). Required result: the sentence names `scripts/agent/tool_call_identity.py` for the reader and `scripts/agent/tool_preparation.py` for the generator, as applicable to the sentence's meaning.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (doc gates of `rules/tool-gates.md`: `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain agent`)
- `rg -n "tool_runner\._logical_call_id|tool_runner\.py::_logical_call_id" docs` shows no stale owner pointer for the edited file
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The stale pointer is gone and the sentence names the real module and function (`REQ-003`).
- The doc gates pass.

## Out of Scope
- The accessor `tool_call_identity._logical_call_id` and its four `tool_runner.py` call sites, the uuid7 fallback body, the empty-id sentinel, and the args-hash consolidation.
- Moving the generator into `tool_call_identity.py` (it would create an import cycle).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the stale pointer in the chapter | Completed | 20261215-192000 | 20261215 | sentence now names generation in tool_preparation._new_logical_call_id and reading in tool_call_identity._logical_call_id; verified with rg in the same pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261215-192000 | 20261215 | check_docstrings.py OK; detect_stale_references reports one pre-existing source_missing false positive (/mcp status, a backticked URL-path citation, verified identical at HEAD), recorded per the owner-confirmed policy |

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
- **Requirement ID**: `REQ-003` (correct the logical call id owner pointer)
- **Source issue**: issues/20261214-141006_mcprev006_own-logical-call-id.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095828_mcprev006_own-logical-call-id.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101723
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
