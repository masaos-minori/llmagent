# docs(shared): clarify static tool ownership and runtime routing authority

## Priority
High

## Summary
Make the runtime routing authority, startup availability, Dynamic Health, and `ToolSpec` wording unambiguous across the `tool_registry.py` docstring, ADR-003, and the shared and MCP documentation. Documentation and docstring changes only. This issue bundles components 1 (registry wording), 1B (ADR-003 rewrite), 1C (startup exclusion vs. runtime health), and 1D (`ToolSpec.is_write` wording) of the source memo; they are mandatory parts of one change and are not separate issues.

## Background
Evidence (Confirmed, 2026-12-01, from `memo-issue.md` and repository reads):
- `scripts/shared/tool_registry.py` line 5 states that `shared/runtime_tool_registry.py` is the sole runtime routing authority, while line 18 of the same module states "This module is the primary registry of all MCP tools". Two routing authorities are implied.
- `scripts/shared/tool_spec.py` line 25 describes `is_write` as "True when the tool has write/delete side effects".
- The memo reports further defects in `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` (history narrative, pending-amendment text in normative Decision text, Summary vs. Responsibility Boundaries contradiction on Dynamic Health ownership) and a startup-exclusion vs. circuit-state mismatch. These ADR and runtime-registry claims were taken from the memo and were not re-verified line by line; the implementer re-verifies each against current source (see Unresolved Questions).

Implemented responsibility model (per memo, to be confirmed against `runtime_tool_registry.py`, `route_resolver.py`, and `mcp_tool_discovery.py`):
- `RuntimeToolRegistry` is the live runtime ownership and routing authority; discovery builds it at startup and per-call routing uses the in-memory registry without querying `/v1/tools` again.
- `ToolRegistry` is a static ownership reference and drift-validation input, with no runtime fallback.
- Each MCP producer owns its LLM-visible tool schema; configuration `tool_names` values are validation metadata, not routing inputs.

## Problem
- Current documentation can be read as having two routing authorities, and `ToolRegistry` can be read as a runtime fallback.
- `ToolDefinition` documentation carries implementation-history text (unused compatibility fields, future removal, zero-caller searches) that does not define the current contract.
- ADR-003 mixes the current decision with implementation history, dated task names, deleted configuration keys, and pending decisions, and it assigns Dynamic Health ownership inconsistently.
- Static posture failure, registry exclusion, startup unavailability, and post-startup circuit state are described without a clear evaluation order or state/effect distinction.
- `ToolSpec.is_write` is described as filesystem write/delete only, although the runtime metadata classifies tools as `read_only`, `local_write`, or `external_write`.

## Reason for Change
A reader or implementer can take a wrong action from the current text (for example, add a static-registry fallback to routing, or assume a down server stays visible after startup). Routing authority is the foundation that the dedup and health documents refer to, so this issue comes first. No time-sensitive trigger exists beyond that ordering.

## Implementation Intent
- Rewrite wording only; preserve current runtime behavior, approved ADR invariants, and stable error codes.
- Separate four concepts: static ownership (`ToolRegistry`), live runtime routing (`RuntimeToolRegistry`), producer-owned LLM schemas, and per-call scheduler projection (`ToolSpec`). Keep `RuntimeTool` as the metadata authority for retry, reconciliation, approval, and producer metadata.
- Rewrite ADR-003 around one decision: runtime tool ownership and routing are determined exclusively by the startup-discovered `RuntimeToolRegistry`; static registries and configuration tool lists are validation references only. Assign owners explicitly: routing and discovered metadata to `RuntimeToolRegistry`; Dynamic transport health and circuit state to `McpServerHealthRegistry` and `ToolExecutor`; per-call approval to the approval subsystem; execution eligibility to the current policy and runtime gates.
- Add one state/effect table for configured disablement, posture exclusion, discovery or startup unavailability, capability degradation, post-startup circuit state, and restart-required recovery, covering registration, LLM visibility, routability, and execution behavior. Restrict "Dynamic Health does not change LLM visibility" to post-startup circuit state if that is what the implementation supports.
- Remove history, deprecation, future-cleanup, and dated task commentary. Keep alternatives only where needed to understand the current decision.

## Target Files or Areas
- `scripts/shared/tool_registry.py` (module docstring and `ToolDefinition` docs only)
- `scripts/shared/tool_spec.py` (docstring only)
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`
- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
- Related MCP routing, runtime-tool-registry, health, and status-display documentation under `docs/22_mcp/`
- Read-only evidence: `scripts/shared/route_resolver.py`, `scripts/shared/runtime_tool_registry.py`, `scripts/agent/services/mcp_tool_discovery.py`, `McpServerHealthRegistry`, the runtime-registry construction call site, routing drift-validation code, and routing, visibility, and recovery tests

## Required Changes
- In `tool_registry.py` and the shared docs, replace `primary registry` and `owns routing` wording for `ToolRegistry` with `static ownership reference and drift-validation input`; describe `get_server_for_tool()` as a static ownership lookup, not a runtime route resolver.
- State once, in each current document that names routing, that `RuntimeToolRegistry` is the only runtime routing authority, built by live discovery at startup, used in memory per call without re-querying `/v1/tools`, with no runtime fallback to the static registry. Identify producer-owned tool definitions as the authoritative LLM schema source.
- Remove historical explanations of when static routing stopped being used, and remove compatibility-removal plans and future cleanup instructions from `ToolDefinition` documentation. If `description` and `input_schema` remain in the dataclass, document only their current supported purpose; if none can be established, do not document speculative use and file a separate code-cleanup issue instead.
- Rewrite ADR-003 per Implementation Intent: new Summary; explicit owners; no comparison with earlier routing mechanisms; no dates or task names that describe implementation evolution; no deleted configuration keys except a current prohibition stated directly; only the current governance-compliant Approval Record; pending decision changes moved out of normative Decision text unless governance policy permits them; clear order and separate ownership of posture evaluation, registry construction, and startup abort; fewer repeated Decision Detail cross-references; approved invariants and still-valid test evidence preserved.
- Add the state/effect table and per-state restart-versus-dynamic recovery statements; align the ADR, registry documentation, status display, and health documentation.
- Reword `ToolSpec.is_write` to the scheduler's binary projection of "non-read-only and side-effecting" (shell, process, API writes included), explain how it derives from `read_only` / `local_write` / `external_write` metadata, state that `ToolSpec` does not carry retry policy, reconciliation policy, approval tier, or the full tool definition, retain the resource-scope and serialization responsibilities, and drop any introduction history.

## Constraints
- Documentation and docstring text only; no behavior, schema, error-code, or configuration change.
- Preserve ADR invariant IDs, front matter, the approved Approval Record content, and generated guard blocks (do not hand-edit them).
- Follow the current-specification-only rule: no migration narrative, historical issue or plan names, change dates, or internal plan identifiers in current sections.
- English documentation per `skills/DESIGN.md` Output language.
- The ADR approval ledger and pending-amendment policy are governance inputs; do not change an approved decision's meaning.

## Acceptance Criteria
- Every current document that names routing identifies `RuntimeToolRegistry` as the sole runtime routing authority, and none describes `ToolRegistry` as a runtime fallback or primary registry.
- Static ownership, live runtime routing, and producer-owned LLM schemas appear as separate concepts.
- ADR-003 can be understood without knowledge of earlier implementations or deleted configuration; routing, Dynamic Health, approval, visibility, and execution eligibility each have one named owner.
- Pending decisions are not presented as approved normative text, and the Approval Record matches the normative Decision content.
- The posture evaluation, registry construction, and startup-abort order is stated, and the state/effect table states registration, visibility, routability, execution behavior, and restart requirement for each listed state.
- `ToolSpec.is_write` is not limited to filesystem writes; `ToolSpec` is described as a per-call scheduler projection and `RuntimeTool` as the metadata authority.
- No implementation-history or future-removal commentary remains in the changed current sections.
- The ADR structure, preservation, approval, and docs checks pass.

## Testing Expectations
Not required for behavior (documentation and docstring text only). Run the documentation checks:
- `uv run python tools/check_adr_structure.py` and `uv run python tools/check_adr_preservation.py` for ADR-003.
- `uv run python tools/check_docs_consistency.py --domain shared` and `--domain mcp`, plus `uv run python tools/check_docs_content_policy.py`.
- `uv run python tools/run_validation_gates.py` for the changed files (per `AGENTS.md` Global Rule 9 and `rules/tool-gates.md`), including `ruff` and `mypy` on `tool_registry.py` and `tool_spec.py` because docstrings change.
- Search the changed documents for `primary registry`, `fallback`, and `owns routing` to confirm no stale wording remains.

## Documentation Impact
This issue is the documentation change. Information to document: responsibility boundaries and owners, startup-versus-runtime availability behavior, restart requirements, failure behavior, and any item that cannot be confirmed as a Needs Confirmation entry registered per `rules/tool-gates.md`.

## Out of Scope
- Any routing, health, discovery, or `ToolSpec` code behavior change.
- Removing the unused `ToolDefinition` fields (a separate code-cleanup issue if needed).
- Dedup and replay documentation, and `mcp_06_10` health-schema content (other issues).
- Residual Markdown and link cleanup across documents (the cleanup issue that runs last).

## Dependencies
- None for the start. Blocks `issues/20261201-180800_dedupdocs002_dedup-replay-safety-docs.md` (it reuses the metadata terminology settled here) and the final cleanup issue; see those files' own Dependencies.
- Sibling check: no open issue targets ADR-003 or the shared DTO docs. `issues/20261130-093453_filemcp001_file-tool-request-contract.md` reads `runtime_tool_registry.py` but does not edit it; no ordering required.

## Unresolved Questions
- 不明: whether `description` and `input_schema` on `ToolDefinition` still have a current supported purpose. If none, file a separate code-cleanup issue.
- 不明: whether the ADR-003 claims taken from the memo (history text, Summary vs. Responsibility Boundaries contradiction, pending-amendment entries in the approval ledger) hold in the current file; the implementer verifies each against the file and the approval ledger before editing.
- 不明: whether runtime-registry construction excludes unavailable servers and never live-swaps availability afterward (memo claim for the state/effect table); verify in `runtime_tool_registry.py` and the construction call site.
- Assumption: the memo's references to "Issue 2" in component 1C mean the ADR-003 rewrite (component 1B), which is inside this issue; the implementer applies 1B before 1C.

## AI Implementation Instruction
- Edit only the listed targets; do not touch unrelated files or reformat them.
- Derive every statement from current source or the existing ADR; do not invent decisions, approvals, or verification results.
- Do not hand-edit generated guard blocks; if a defect is in a generated aggregate, fix the generator in a separate issue.
- Stop and report if the source contradicts a memo claim instead of choosing a side.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-180759
- **Related target files**: `scripts/shared/tool_registry.py`, `scripts/shared/tool_spec.py`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
