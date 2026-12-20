# Fix the [DISABLED] mislabel in /mcp status for tools that are enabled

## Priority
Medium

## Summary
After the 2026-12-20 deploy, `/mcp status` lists enabled tools as `[DISABLED]` with the
reason text `production`, even though the servers declare them enabled and the tools work.
The registry diagnostics fallback misreads a server-declared lifecycle status as a
disablement reason. Correct the status-versus-reason boundary so enabled tools display as
enabled.

## Background
- Operationally observed (2026-12-20 deploy, revision f7ba8a227): `/mcp status` renders
  enabled tools as `[DISABLED] ... production`; the same tools respond normally to direct
  tool calls and report `enabled_for_llm` true.
- Explicit in code: `scripts/shared/runtime_tool_registry.py` `diagnostics()` prefers
  `raw_definition["disabled_reason"]` and, when that key is absent or empty, falls back to
  `"" if tool.status == "active" else tool.status`; `enabled` is derived as
  `not disabled_reason`, preserving the invariant documented in
  `docs/04_mcp_03_06_tool-runtime-availability-metadata.md` (`enabled=True` iff
  `disabled_reason == ""`).
- Explicit in code: MCP server tool entries declare `"status": "production"` as lifecycle
  metadata (for example `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`), and
  `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` pins `status='production'` for
  non-admin mdq tools, so the literal is intentional on the producer side.
- Explicit in code: `scripts/agent/services/mcp_tool_discovery_registry.py` copies the entry
  value into the registry field with `status=str(entry.get("status", "active"))`, so an
  entry with `status="production"` and no `disabled_reason` key takes the fallback branch
  and becomes a disablement reason.
- Explicit in code: the diagnostics tests in `tests/shared/test_runtime_tool_registry.py`
  exercise only the `inactive` status and an explicit reason; no test covers a status value
  outside the active/inactive vocabulary.
- History: `diagnostics()` and the `/mcp status` totals derive from the 2026-11-15 runtime
  tool registry batch (`implementations/done/20261115-090843_*`), whose tests assumed the
  active/inactive status vocabulary.

## Problem
Two status vocabularies collide at the registry boundary: a lifecycle value (`production`)
meant to describe where a tool ships is repurposed as a disablement reason, so functioning
enabled tools display as `[DISABLED]` with a meaningless reason.

## Reason for Change
The mislabel is live in production diagnostics and can make an operator believe working
tools are disabled. Any server that ships lifecycle status literals reproduces the defect,
so the boundary contract needs fixing now rather than special-casing one server.

## Implementation Intent
Separate the lifecycle status vocabulary from the enablement-reason contract at the
diagnostics boundary. Directions for the plan to choose: treat known non-disabling
lifecycle values (e.g. `production`) as enabled in the fallback, or derive
`disabled_reason` only from an explicit disablement signal and keep lifecycle status in raw
metadata that diagnostics does not reinterpret. Either way the documented invariant
(`enabled=True` iff `disabled_reason == ""`) is preserved or consciously updated, and a
genuinely disabled tool must still display its reason.

## Target Files or Areas
- `scripts/shared/runtime_tool_registry.py` (`diagnostics()` fallback)
- `scripts/agent/services/mcp_tool_discovery_registry.py` (status copy from server entries)
- `scripts/agent/commands/cmd_mcp.py` (`/mcp status` rendering; reference only if rows
  suffice)
- `tests/shared/test_runtime_tool_registry.py`
- `docs/04_mcp_03_06_tool-runtime-availability-metadata.md` (invariant wording)

## Required Changes
- Make the diagnostics fallback not treat non-disabling lifecycle status values as
  disablement reasons.
- Define and document the canonical status vocabulary contract between server tool entries
  and the registry `status` field.
- Add diagnostics coverage for an entry whose `status` is outside the active/inactive
  vocabulary and which carries no `disabled_reason`.
- Re-check the `/mcp status` rendering against corrected rows (display derives from rows).

## Constraints
- Preserve the documented invariant `enabled=True` iff `disabled_reason == ""`, or update
  `docs/04_mcp_03_06_tool-runtime-availability-metadata.md` as part of a conscious
  contract change.
- Do not change server-side `"status": "production"` literals; the mdq metadata consistency
  test pins them.
- Preserve the fallback display of the status string for tools whose status genuinely means
  disabled (e.g. `inactive`).
- Keep `enabled_for_llm` semantics untouched.

## Acceptance Criteria
- An entry with `status="production"` and no `disabled_reason` produces a diagnostics row
  with `disabled_reason == ""`, `enabled=True`, and unchanged `enabled_for_llm`.
- An entry whose status means disabled still renders `[DISABLED]` with the reason text.
- The new test cases pass, the full suite passes, and the structure/gate checks pass.
- After an owner-approved deploy, a live `/mcp status` check shows no `[DISABLED]` rows for
  enabled servers.

## Testing Expectations
- Unit tests in `tests/shared/test_runtime_tool_registry.py` for the lifecycle-status
  fallback case and the retained `inactive` fallback case.
- `cmd_mcp` rendering tests only if the display path changes.
- Full-suite run plus the standard validation gates.
- Manual production check of `/mcp status` after the rebuild and approved deploy.

## Documentation Impact
`docs/04_mcp_03_06_tool-runtime-availability-metadata.md` must reflect the finalized
status-versus-reason boundary and the invariant; keep the wording at intent and contract
level, not an implementation table.

## Out of Scope
- Server-side tool-entry metadata changes (status literals, new server fields).
- `config_dependent` and capability-exclusion reporting (`exclusion_reason()`).
- The compiled-binary Sudachi defect (filed separately as
  `issues/20261220-133503_ragsud001_sudachi-path-type-error.md`).

## Dependencies
- N/A: none. The archived 2026-11-15 runtime-tool-registry batch is historical context
  only, recorded in Background.

## Unresolved Questions
- Which layer owns the canonical status vocabulary: the registry normalizing lifecycle
  values, or servers being required to send registry-vocabulary values (Needs confirmation:
  decide in `issue-to-plan`; servers currently send their own literals by design).
- Whether any server ships lifecycle values other than `production`, `active`, and
  `inactive` (Needs confirmation: enumerate the shipped tool-entry status literals during
  planning).

## AI Implementation Instruction
Keep the change at the registry diagnostics boundary; do not modify server tool entries or
the mdq metadata consistency test. Preserve the enabled/reason invariant unless the Plan
consciously changes the documented contract. If a server status string is ambiguous between
lifecycle meaning and disablement meaning, stop and report rather than guess.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-133550
- **Related target files**: `scripts/shared/runtime_tool_registry.py`, `scripts/agent/services/mcp_tool_discovery_registry.py`, `scripts/agent/commands/cmd_mcp.py`, `tests/shared/test_runtime_tool_registry.py`, `docs/04_mcp_03_06_tool-runtime-availability-metadata.md`
