# Implementation Procedure: docs/22_mcp/mcp_03_01_dispatch-and-routing.md

## Goal
- Correct the tool-resolution paragraph so it states the no-fallback behavior that `scripts/agent/llm_turn_runner.py` implements instead of a configuration fallback (`REQ-008`: no-fallback statement). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md` on this file: compatible, sequencing dependency — that plan's row on this file (`:158`, stale configuration-key wording) is a different row; this document changes only the fallback claim at `:106`.
- The code-verified fact: `scripts/agent/llm_turn_runner.py` raises `RuntimeError` and names no config-driven fallback (re-verified 2026-12-02 at `:113`, `:364-366`).

## Design decisions
- Replace only the fallback sentence with the current no-fallback contract; keep the rest of the paragraph (Stage 1 filtering statement) unchanged.

## Alternatives considered
N/A: factual correction; no design alternative.

## Implementation
### Target file
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

### Procedure
- State that no configuration fallback exists when no registry is available; the runner raises `RuntimeError`.

### Method
- Evidence location in the current file: `:106` (re-verified 2026-12-02).

### Details
- N/A: no additional detail beyond the Plan's Requirement text.

## Compatibility considerations
- This file is the largest MCP reference surface in the Plan (230 referencing files); the corrected sentence must not contradict the routing-authority wording established by the Plan's Design section.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` — pass with no warning (Validation plan row for this file).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py` (`rules/tool-gates.md` docs rows).
- Word search: `fallback` must return no current-section occurrence in the changed rows (AC-008, AC-010).
- Impact-based run of `tests/agent/test_llm_turn_runner.py` (row's Related Tests) — pass unchanged.

## Completion criteria
- The document states the no-fallback behavior that `scripts/agent/llm_turn_runner.py` implements (AC-008).
- All validation commands pass.

## Out of Scope
- The stale configuration-key wording at `:158` (issue `stalekeydocs001`).
- Any other paragraph of the document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-008` (no-fallback behavior statement)
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-153418
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
