# Implementation Procedure: docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md

## Goal
- Receive the serialization statistics block moved out of the health document, adding only what this document does not already state (`REQ-005`: moved counters and interpretation guidance). Documentation only, minimal receiving edit.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- No cross-plan overlap names this file.
- This document is already the canonical serialization reference (triggers, `ROUND_SERIALIZATION` format, `/mcp` statistics mention at `:129`, re-verified 2026-12-02); the receiving edit adds counters and interpretation guidance only, not duplicate content (Plan Risk).
- Adversarial verification 2026-12-02: the `:129` mention resolves (the `Log Format` line states that `/mcp` shows cumulative serialization statistics), and `scripts/agent/tool_run_recorder.py` (`_serialization_stats`, `get_serialization_stats()`) matches the moved content. `tools/detect_stale_references.py` reports no stale reference.
- The moved block as it read in the health document carried a stale `/mcp status` output sample; the receiving text states the shape the code produces (`scripts/agent/commands/cmd_mcp.py`, `_write_serialization_stats()`), which is new content this document did not already state, so no duplication was introduced.
- The health document's pre-existing audit `jq` examples in this file were not changed: the Plan treats them as the runbook-owned content and the procedure's Out of Scope excludes any wording change beyond the receiving edit.

## Design decisions
- Add only the content `mcp_06_06` lacks; keep the health document's pointer as the single cross-reference.

## Alternatives considered
N/A: the receiving location is fixed by the Plan's Step 2 resolution; no alternative.

## Implementation
### Target file
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Procedure
- Append the moved serialization statistics content (the serialization counters and their interpretation guidance) to the serialization section near `:129`.

### Method
- Counter definitions come from `scripts/agent/tool_run_recorder.py` (`_serialization_stats`, `get_serialization_stats()`, re-verified 2026-12-02); do not restate content already present in this document.

### Details
- Keep identifiers in code formatting; preserve front matter and generated guard blocks (`REQ-007`).

## Compatibility considerations
- Cross-document link rules per `docs/00_governance/governance_02_documentation-metadata.md` apply to the pointer left in the health document.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass on the changed file (Validation plan row for this file).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py` (`rules/tool-gates.md` docs rows).
- Impact-based reference: `tests/agent/test_tool_run_recorder.py` (row's Related Tests) — pass unchanged, no test additions.

## Completion criteria
- The moved content appears here once, without duplication of existing statements (AC-005); no documentation outside the two target files is changed.
- Front matter, guard blocks, and anchors are preserved (AC-006); all validation commands pass (AC-007).

## Out of Scope
- Any wording change elsewhere in this document beyond the receiving edit.
- The health document itself (its pointer is another row of the Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-172000 | 20261202-172500 | Receiving edit added in the serialization section: the three counters from tool_run_recorder.py and the interpretation guidance, plus the shape /mcp actually prints. No existing statement restated. |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | 20261202-172500 | 20261202-173000 | check_docs_structure.py, check_docs_quality.py, check_docs_content_policy.py pass for the file; tests/agent/test_tool_run_recorder.py 21 passed unchanged. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation change |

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
- **Requirement ID**: `REQ-005` (receiving location for the moved serialization statistics)
- **Source issue**: `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-142205_healthdocs003_mcp-health-doc-rebuild.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-154421
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
