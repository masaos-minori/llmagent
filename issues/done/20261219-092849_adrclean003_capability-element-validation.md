# Decide and enforce the discovery contract for capability elements, absent config_dependent, and the legacy ready fallback

## Priority
Medium

## Summary
Three tolerant paths in MCP tool discovery and readiness can hide an invalid producer contract: `capabilities` elements are never type-checked, an absent `config_dependent` is accepted and defaulted, and a missing `required_capability` makes readiness read the legacy `ready` flag. Decide with the owner which are still intended, then reject the obsolete ones with tests and keep ADR-003 and the catalog contract consistent.

## Background
- `scripts/agent/services/mcp_tool_discovery_fetch.py`: the entry validator checks only that `capabilities` is a list; its docstring states that elements are not checked today. The archived plan `plans/done/20261215-095247_mcprev002_type-validated-tool-entries.md` recorded this as UNK-02 and said to file a separate issue if element validation is wanted; no such issue exists in `issues/` or `issues/done/` (Explicit in code and plan).
- The same validator accepts an entry with no `config_dependent` field and rejects only a present non-bool value; its docstring notes the producer's entry shape marks the field Required. The registry builder then defaults the field to False (`scripts/agent/services/mcp_tool_discovery_registry.py`, `scripts/shared/runtime_tool.py`) (Explicit in code).
- `scripts/shared/tool_catalog.py`: `required_capability_for` returns None when the server entry or its `required_capability` is missing, and `required_capability_or_none` returns None (after a warning) when the catalog file is unreadable; both are documented as the legacy `ready` fallback labelled D-6. `scripts/agent/services/mcp_health.py` documents that a server with no declared capability is read through its `ready` flag, and `scripts/agent/http_lifecycle.py` and `scripts/agent/startup_mcp_starter.py` call the helper (Explicit in code).
- The docstring of `required_capability_or_none` says the fail-closed FATAL for a missing catalog stays at tool discovery, so the fallback is intentional design, not an accident (Explicit in code). Whether it is still wanted is not recorded as a decision (不明).
- Not carried over from the source note: the claim that drift validation is absent. The pre-discovery drift helper sees an empty registry by design and the post-discovery check is separate; this issue does not change that split.
- Source: consolidated notes in `memo-issue.md` (ADR-CLEAN-03), narrowed to the parts re-verified on 2026-12-19.

## Problem
A producer that sends a non-string capability, omits `config_dependent`, or omits `required_capability` is accepted and silently given default policy attributes or a legacy health reading. The first two can register a tool with wrong policy data; the third lets a server with no declared capability count as ready through an unproven flag. None of the three is covered by a decision that says it is still wanted.

## Reason for Change
The element check was explicitly deferred to a follow-up that was never filed, and the other two tolerances are labelled as legacy. They sit on the startup and routing path, so an invalid contract could pass without a finding. This is a maintainability and contract-clarity risk with no reproduced failure, which is Medium.

## Implementation Intent
First decide, per path, whether the tolerance is still part of the approved contract, with the owner. For each tolerance judged obsolete, reject the malformed input with a typed, fatal-or-finding result that matches the existing fail-closed convention, and add negative tests. For each judged intended, document the reason once in the owning document and leave the code. Keep `RuntimeToolRegistry` as the only routing source and keep the pre-discovery versus post-discovery drift split unchanged.

## Target Files or Areas
- `scripts/agent/services/mcp_tool_discovery_fetch.py`
- `scripts/agent/services/mcp_tool_discovery_registry.py`
- `scripts/shared/runtime_tool.py`
- `scripts/shared/tool_catalog.py`
- `scripts/agent/services/mcp_health.py`
- `scripts/agent/http_lifecycle.py` and `scripts/agent/startup_mcp_starter.py` (callers of the catalog helper)
- `scripts/mcp_servers/models.py` (the producer entry shape)
- `config/tool_catalog.toml`
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (the `config_dependent` and capability exclusion contract)
- `docs/22_mcp/mcp_03_02_tool-registry.md`
- `tests/agent/services/` and `tests/shared/`

## Required Changes
- Record the owner's decision for each of the three tolerances (keep with reason, or remove).
- Check that every active catalog server entry declares `required_capability` before removing the legacy fallback for it, and list any entry that does not.
- Reject a `capabilities` list containing a non-string element, and reject an entry without `config_dependent`, only where the decision says so; keep the existing finding text style.
- Add negative tests for each rejected input and a test that a valid entry still registers.
- Update ADR-003 to describe the owned contract and operational consequence, without copying the producer field inventory.
- Update `mcp_03_06_tool-runtime-availability-metadata.md` so its `config_dependent` section states whether the field is required of every producer, and what discovery does with an absent field, a non-string capability, and a server with no declared `required_capability`; update `mcp_03_02_tool-registry.md` only if it restates the changed behavior.

## Constraints
- MUST NOT make unreadable or malformed required catalog data pass as healthy; on removal of a fallback the failure is typed and fatal at the same enforcement point.
- Preserve approved optional-component availability behavior.
- Do not change unknown-key rejection, the circuit-breaker visibility rule, or the live drift and duplicate-owner fatal paths.
- No concrete port, path, or threshold is added to docs (`skills/DESIGN.md` Shared Vocabulary).

## Acceptance Criteria
- Each of the three tolerances has a recorded decision in ADR-003 or the owning document, and `mcp_03_06_tool-runtime-availability-metadata.md` states the same behavior as the code.
- A `capabilities` element that is not a string is rejected where the decision says so, with a test.
- An entry without `config_dependent` is rejected, or accepted with a documented reason, matching the decision, with a test.
- No server in the active catalog depends on the legacy `ready` fallback when it is removed, shown by a test or a catalog check; otherwise the fallback stays and the reason is documented.
- `uv run pytest tests/agent/services tests/shared`, `uv run mypy`, `uv run ruff check`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Unit tests for the discovery validator and the registry builder (negative and positive cases), a readiness test for the catalog helper paths, and a regression test showing a live drift mismatch and a duplicate tool name stay fatal. Run the documentation gates for the ADR edit.

## Documentation Impact
Yes. ADR-003 states the contract owner, what happens on malformed discovery data, and the retained or removed legacy path; `mcp_03_06_tool-runtime-availability-metadata.md` states the producer-to-consumer rule for `config_dependent`, capabilities, and the required capability. Intent and consequence only.

## Out of Scope
- Changing the pre-discovery drift helper or the post-discovery drift enforcement.
- The three pending ADR-003 amendments, tracked in `issues/20261219-092847_adrclean001_adr003-pending-approvals.md`.
- New catalog fields.

## Dependencies
- `issues/20261219-092847_adrclean001_adr003-pending-approvals.md` is related: both edit ADR-003. Land the approval recording first, or coordinate the ADR-003 edits; no code dependency.
- Archived `plans/done/20261215-095247_mcprev002_type-validated-tool-entries.md` (UNK-02) is the origin of the element-check question.

## Unresolved Questions
- Is the legacy `ready` fallback (D-6) still intended for any server, or are all active catalog entries compliant? (不明.)
- Is `config_dependent` required of every producer, so an absent field should be rejected? (不明: the producer model marks it Required, the consumer accepts absence.)
- Does any current server send a non-string capability today? (Needs confirmation by running discovery validation against the current producers.)

## AI Implementation Instruction
Change only the paths whose decision the owner has recorded; leave the others and document them. Add the failing test before each behavior change. Do not hand-edit generated reference blocks. Stop and report if an active catalog entry would become unhealthy after a fallback removal.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261215-095247_mcprev002_type-validated-tool-entries.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-092849
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/agent/services/mcp_tool_discovery_registry.py`, `scripts/shared/runtime_tool.py`, `scripts/shared/tool_catalog.py`, `scripts/agent/services/mcp_health.py`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
