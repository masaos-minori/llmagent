## Goal
- Replace the "Known implementation deviation" paragraph in `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` with the finalized status-versus-reason contract wording, so the document no longer documents the fallback defect this batch fixes (REQ-003; AC-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The sibling procedure `20261221-203846_01` lands the code side (closed disablement-status-vocabulary fallback) in the same change, so the paragraph may state the corrected contract as fact (Plan Risk mitigation: rewritten in the same change).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: the deviation paragraph is at `:65` and the preceding contract sentence ("A status value is never a disabled reason") is unchanged.

## Design decisions
- Contract-level wording only (Issue Documentation Impact: no implementation table): fallback limited to the disablement vocabulary, maturity labels never a reason, disablement expressed only through `disabled_reason`.

## Alternatives considered
- N/A: the Plan fixes the paragraph's content, not its location; no alternative was recorded.

## Implementation
### Target file
`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`

### Procedure
1. Replace the paragraph beginning "Known implementation deviation:" (`:65`) with a short contract paragraph: `RuntimeToolRegistry.diagnostics()` takes a server-sent `disabled_reason` when one is present and otherwise falls back to the status string only for the registry's disablement vocabulary (`inactive`); a maturity label (`production` and future labels) is never a disabled reason, and genuine disablement is expressed only through `disabled_reason` (`enabled_for_llm` remains taken from the entry's `enabled` field) (REQ-003).

### Method
- One-paragraph replacement in place; keep the surrounding sentences and section structure.

### Details
- Net effect is a shrink (Plan size record: 13282 B file, shorter wording); `tools/check_docs_structure.py` file-size check applies. The invariant sentence "A status value is never a disabled reason..." stays as written.

## Compatibility considerations
- The paragraph is the only "deviation" mention of this defect in the docs (Background fact); no other doc file needs the same edit. `docs/00_index.md` task-scope mapping for `runtime_tool_registry.py` matches the row's Reference docs — this file is itself the docs target.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- Revert the single commit; the paragraph text is recoverable from git history.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict` — pass (REQ-007; AC-003).
- `grep -rn "docs/04_mcp_03_06" scripts/ tests/ tools/` empty together with the code-side docstring fix (AC-003).

## Completion criteria
- The deviation paragraph no longer exists; the replacement states the disablement-vocabulary fallback and the never-a-reason contract; docs gates pass; the file stays within the structure checks (AC-003).

## Out of Scope
- The status-vocabulary section above the paragraph and the "Production status criteria" section below it (unchanged).
- Server-side metadata and the code side (covered by the sibling procedure `20261221-203846_01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:10 | 2026-12-21 21:12 | Replaced the "Known implementation deviation" paragraph with the finalized contract wording (closed disablement vocabulary, maturity labels never a reason, `enabled_for_llm` from the entry); file list: `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:12 | 2026-12-21 21:15 | Documentation-only cycle: `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict` pass; `run_validation_gates.py` fast pass incl. `check_known_deviation_sync`; `grep -rn docs/04_mcp_03_06 scripts/ tests/ tools/` empty (text sources) |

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
- **Requirement ID**: REQ-003, REQ-007
- **Source issue**: `issues/20261220-133550_mcpstat001_mcp-status-disabled-mislabel.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-084035_mcpstat001_mcp-status-disabled-mislabel.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-203846
- **Related target files**: `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`
