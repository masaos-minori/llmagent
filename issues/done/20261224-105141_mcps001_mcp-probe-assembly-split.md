# Split the MCP probe result assembly into field helpers

## Priority
Medium

## Summary
Decompose `McpStatusService._probe_single_server_with_interpretation` (radon D(22), ~113 LOC)
into two pure module-level helpers that own the field derivations — the lifecycle snapshot's
None handling and the interpretation's conditional copy — so the 28-field `McpProbeResult`
literal stays as flat, branch-free assembly. Behavior-preserving; no file split, no schema
change.

## Background
- `scripts/agent/services/mcp_status.py:166-278`: the method probes one MCP server, merges
  the HTTP interpretation with lifecycle/process state, logs warnings, and builds the
  `McpProbeResult` row shown by `/mcp status`.
- radon cc (measured 2026-12-24): `M 166:4 McpStatusService._probe_single_server_with_interpretation
  - D (22)`. The module's other hotspot, `_get_http_status_with_interpretation` (C(11)), is
  out of scope.
- D(22) factors (code reading, 2026-12-24): six `snapshot.x if snapshot else None`-style
  ternaries (L259-263 plus `managed` at L259 and `termination_outcome` at L221-223), the
  interpretation conditional-copy block (L203-210, gated on a non-empty dict body per the
  mcpcallref010 comment), and the `restart_recommended` / `operator_action_required` merge
  conditions (L224-227, the REQ-009 unconfirmed-state rules).
- The logic itself is correct and flat; the decision count comes from assembly volume, not
  branching logic. Existing coverage: `tests/agent/services/test_agent_mcp_status.py`.

Adversarial verification (2026-12-24):
- Confirmed D(22).
- The Issue's two helpers alone leave the method at C(13) (prototype measurement), so its B acceptance criterion needs two more helpers.

## Problem
Any change to one field's derivation requires re-reading the whole 113-line method: snapshot
None handling, interpretation gating, merge conditions, logging, and the 28-field literal
interleave. The repeated ternaries make the managed-versus-unmanaged server distinction easy
to get wrong when adding a field, on a user-facing status surface.

## Reason for Change
Pure maintainability: the extraction concentrates each derivation in one named place, lowers
the method's decision count, and keeps the literal auditable field by field. No behavior
change is intended; the existing suite is the characterization baseline.

## Implementation Intent
Extract two module-level pure helpers in the same file (no file split):

- `_lifecycle_fields(snapshot)`: owns the snapshot None handling (`managed`, `pid`, `pgid`,
  `running`, `last_exit_code`, `termination_outcome` fallback) so the literal stops repeating
  `if snapshot else None`.
- `_interpretation_fields(interp, body)`: owns the conditional copy of `self_reported_status`,
  `dependency_summary`, `details_summary`, including the non-empty-dict-body gate and its
  mcpcallref010 comment.

`_probe_single_server_with_interpretation` keeps: tier computation, the HTTP probe call,
health/lifecycle state reads, the two merge conditions, the two `logger.warning` calls, and
the flat `McpProbeResult(...)` literal consuming the helpers. The merge conditions and the
REQ comments (REQ-005/006/009, mcpcallref010) stay where they are semantically anchored.
Helper return shapes (tuple vs. small dataclass) are an implementation choice.

## Target Files or Areas
- `scripts/agent/services/mcp_status.py` (helpers + rewired method)
- `tests/agent/services/test_agent_mcp_status.py` (reuse as characterization; extend only
  additively for helper unit tests)

## Required Changes
- Add the two pure helpers as module-level functions in `mcp_status.py`.
- Rewire the method body to call them; delete the inlined ternaries and copy block.
- Keep the `McpProbeResult` literal's field order and values identical.
- No changes to the `McpProbeResult` DTO or any other method.

## Constraints
- Behavior-preserving refactor: follow the `python-refactoring` skill's staged process
  (characterization baseline, split, verification). Same output values, same log lines and
  order, same exception behavior for every input class.
- Keep the REQ/mcpcallref comments attached to the logic they justify.
- Single-file source change; no public API change; no new dependencies.
- No file split (the module's maintainability index grade is A; the finding is
  function-level only).

## Acceptance Criteria
- `radon cc` reports `_probe_single_server_with_interpretation` at B or better, and each new
  helper at C or better (2026-12-24 baseline: D(22)).
- `tests/agent/services/test_agent_mcp_status.py` passes with no edits to existing
  expectations; new helper tests are additive only.
- The `McpProbeResult` literal remains a single flat constructor call, and no
  `if snapshot else None` ternary remains in the method body (verified by inspection).
- ruff and mypy clean; full validation sequence per `rules/toolchain.md`.

## Testing Expectations
- Characterization: the existing `test_agent_mcp_status.py` suite passes before and after
  unchanged; it is the baseline that pins the assembled fields.
- Unit (additive): direct tests of the two helpers — snapshot None versus present, interp
  None versus gated body, list passthrough.
- Manual verification: none.

## Documentation Impact
None expected: internal decomposition of a status-row builder with no behavior, output, or
contract change. If a docs file describes this method's shape, update only that claim
(grep `docs/` during implementation).

## Out of Scope
- `_get_http_status_with_interpretation` (C(11)) and the HTTP probe/interpretation logic.
- `McpProbeResult` schema changes or new fields.
- Splitting `mcp_status.py` into multiple modules.
- The lifecycle/snapshot source (`ctx.services_required.lifecycle`) and its contracts.

## Dependencies
N/A: none. Sibling check (2026-12-24, `uv run python tools/view_workitem.py list --dir all
--target services/mcp_status.py`): only archived implementation procedures reference the
file; `issues/` and `plans/` contain no open item targeting it.

## Unresolved Questions
- Helper return shape (tuple vs. frozen dataclass): implementation choice; either satisfies
  the acceptance criteria.

## AI Implementation Instruction
Keep the change minimal and confined to `scripts/agent/services/mcp_status.py` plus additive
tests. Do not change any assembled value, log line, or comment anchor. If an existing test
expectation would need editing, stop and report rather than editing it — that would indicate
a behavior change, which is out of scope. Do not implement out-of-scope items.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-105141
- **Related target files**: scripts/agent/services/mcp_status.py, tests/agent/services/test_agent_mcp_status.py