## Goal

Update `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`: replace the `ToolSpec` field-level list with a pointer to its owner, keep the routing and scheduling boundaries, add the verification-outcome caution, and update the canonical ownership links (REQ-009, REQ-011, AC-09, AC-10, D5).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: section `7a. ToolSpec` (`:38-40`), section `7d. RuntimeToolRegistry` (`:52-58`), and section `7e. ToolDefinition` (`:62-70`) of the owned shared page.
- Out of scope: `docs/22_mcp/mcp_03_02_tool-registry.md` and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` (their `ToolSpec` prose field lists are a recorded handoff); `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` (unchanged per `UNK-04`); every code file.

## Assumptions

- The page is the shared DTO page this issue owns, reached through `docs/00_index.md` "Document References by Task" (Shared infra spec row and the `ToolSpec / tool_spec.py` row), as recorded in the Plan's Documentation Impact.
- The page has no generated block, so no generated block is hand-edited here (AC-10); `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD.
- Field-level detail for `ToolSpec` is owned by `scripts/shared/tool_spec.py`, and all its fields have consumers (`agent/tool_scheduler.py`, `agent/tool_run_recorder.py` per the Plan Assumptions), so the pointer replaces the list without losing any information path.

## Design decisions

- Replace the field enumeration in `:40` (call identity, arguments, kind-prefixed `resource_scopes` semantics, `requires_serial`, `is_write` provenance) with one pointer sentence to `scripts/shared/tool_spec.py` as the field owner, keeping the boundary sentences that the row requires: `ToolSpec` is the per-call scheduler projection of a `RuntimeTool` entry, `RuntimeTool` remains the metadata authority for retry policy, reconciliation policy, safety tier and the full tool definition, and the four concepts keep one owner each (`skills/DESIGN.md` "Avoid implementation-reference duplication", REQ-009).
- Add the verification-outcome caution to section `7d` as an operational note: the drift and ownership checks report passed, skipped with a reason, or failed with findings, and a skipped result means the check did not run rather than that it found nothing — stated as behavior, not as a class or signature index (Documentation Impact constraints).
- Update the canonical ownership links in `7d` and `7e`: the routing-authority sentence in `7d` names `RuntimeToolRegistry` as the sole routing authority per ADR-003; the `7e` boundary note points drift validation at `shared/tool_routing_validation.py` including its typed entry points, keeping the existing sentence that live `/v1/tools` responses are used solely for startup drift validation (`:70`).
- Follow `rules/skill-runtime.md` Output language: the page text is English.

## Alternatives considered

- Keep the field list and append the pointer: rejected by AC-09 — the page must carry no field-level list that code owns, and a kept list keeps the duplication the row exists to remove.
- Add the caution to `docs/40_shared/shared_03_02_...-tool-executor-and-infrastructure.md` instead: rejected per `UNK-04` — that page describes the retained functions correctly and its owner decides whether a cross-link is wanted; the caution goes in the page this issue owns.

## Implementation
### Target file
`docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`

### Procedure

- Rewrite section `7a` (`:38-40`): one sentence naming `scripts/shared/tool_spec.py` as the field owner, one sentence keeping the per-call projection and `agent/tool_scheduler.py` as where scheduling logic resides, one sentence keeping the `RuntimeTool` metadata-authority boundary, and the four-concept ownership sentence kept essentially verbatim.
- Add one bolded caution paragraph to section `7d` after `:58` covering the passed/skipped/failed meaning of the routing and safety-tier checks.
- In section `7e` (`:66-68`), extend the existing `shared/tool_routing_validation.py` link sentence to name the typed entry points as the outcome-bearing surface, without enumerating their signatures.
- Touch no other section, the front matter (`:1-13`), the guide link (`:16`) or the Keywords block (`:92-95`) beyond what the cross-links need.

### Method

- Prose constraints (Documentation Impact, `skills/DESIGN.md` Docs content policy): no history, no REQ-style identifiers in the page text, no implementation-location mapping beyond the existing ownership pointers, no class or signature index, no file tree, no port numbers, and no `Needs confirmation` markers (they stay in the governance ledger).
- Page length: the page is 96 lines with a recorded quality profile; the replacement shortens `7a` and adds one short paragraph to `7d`, so the page size stays comparable and `check_docs_quality.py` reports no new finding.

### Details

- The MCP-owned pages `docs/22_mcp/mcp_03_02_tool-registry.md:75` and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:131` keep their prose field lists; the divergence is intentional and recorded as a handoff in the Plan (Risk mitigation), not silently unified here.

## Compatibility considerations

- The page is cross-linked from `shared_02_01`, `shared_02_03` and the shared guide (`check_docs_structure.py` cross-link scan); the section headings `7a`, `7c`, `7d`, `7e` are unchanged, so inbound links stay valid (AC-10).
- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48` still describes the retained functions and is not edited (`UNK-04`).

## Security considerations

- The caution makes a skipped safety check legible to a reader of the shared DTO surface, supporting the startup-gate integrity goal of REQ-001 without restating fatal-finding policy (ADR-004 untouched).

## Rollback considerations

- Revert the page alone; it documents row `01`'s outcome, so if row `01` is reverted the caution paragraph becomes stale and should be reverted with it — record the pairing in the commit message.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` of the changed page, which selects the applicable documentation checkers; individually: `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain shared` — all pass, no new finding (AC-10).
- `uv run python tools/generate_reference_table.py --check` — no drift; the page has no generated block.
- The documentation size gate reports only the existing out-of-scope finding for `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`.

## Completion criteria

- The page carries no `ToolSpec` field-level list that code owns and keeps the routing and scheduling boundaries with the four-concept ownership statement (AC-09).
- The passed/skipped/failed caution is present on the owned page, and the canonical ownership links name the code owners (AC-09, AC-10).
- All documentation gates and the reference-table check pass, and the MCP-page duplication remains a recorded handoff rather than a silent divergence (AC-10).

## Out of Scope

- Editing the MCP-owned pages' `ToolSpec` field lists (handoff).
- Editing `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`.
- Any change to code files, generated blocks, or the governance ledger.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | No code tests; run the documentation gates in Validation plan | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-009` (scheduling projection boundary and pointer-instead-of-list), `REQ-011` (conflicts reported, no generated block edited)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`
