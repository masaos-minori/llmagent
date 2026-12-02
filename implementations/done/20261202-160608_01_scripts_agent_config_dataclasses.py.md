# Implementation Procedure: scripts/agent/config_dataclasses.py

## Goal
- Comment-only correction: the `ToolConfig.plan_blocked_tools` comment at `:187` states the plan-mode rule through
  the removed `tool_safety_tiers` map; rewrite it to name the declared `agent_safety_tier` (`REQ-005`). No behavior
  change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02. `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so the claim was checked against current source (`:187` confirmed).
- The matching implementation is `tool_policy.is_plan_mode_blocked()` at `scripts/agent/tool_policy.py:428-450`; the
  symbol name `is_plan_blocked()` recorded earlier in the Plan does not exist and is corrected there.
- `tools/check_docstrings_baseline.txt:24` records a `missing separator` violation for this file. The change edits no
  docstring, so the recorded entry stays as recorded (AC-005).

## Design decisions
- The comment states the current rule: the declared tier is the authority and `plan_blocked_tools` is an explicit
  operational extension.

## Alternatives considered
N/A: comment text, no design alternative.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
- Rewrite the two-line comment above `plan_blocked_tools` so plan-mode blocking is attributed to the declared
  `agent_safety_tier` rather than to a config map.

### Method
- Read `scripts/agent/tool_policy.py:428-450` before writing so the comment matches the implementation (Reference
  File, read only).

### Details
- Keep the comment in place above the field and keep the `see agent.tool_policy` reference; no field, default, or
  validator change.

## Compatibility considerations
- 16 modules import `agent.config_dataclasses`; none reads the comment, so no other file changes.
- Module size 18072 B, below the 24576 B gate.

## Security considerations
N/A: comment text only, no trust-boundary change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format --check scripts/agent/config_dataclasses.py`, `uv run ruff check scripts/agent/config_dataclasses.py` — pass (REQ-005).
- `uv run python tools/check_docstrings.py` — pass with `tools/check_docstrings_baseline.txt:24` unchanged (AC-002, AC-005).
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_tool_policy.py` — pass unchanged (row's Related Tests).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/toolchain.md`, REQ-008).
- Search: `rg -n "tool_safety_tiers" scripts/agent/config_dataclasses.py` returns only the `ApprovalConfig` removal record at `:300-301` (AC-001).

## Completion criteria
- The comment names the declared `agent_safety_tier` and matches `is_plan_mode_blocked()` (AC-005).
- No test is modified and the named test stays passing (AC-003); all validation commands pass (AC-002).

## Out of Scope
- Any change to `ToolConfig` fields, defaults, or validation behavior.
- `scripts/agent/tool_policy.py` (read-only reference).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-190301 | 20261202-190310 | comment-only edit Files: scripts/agent/config_dataclasses.py |
| 2 | Add or update tests per Validation plan | Completed | — | — | N/A - no new test; existing tests run unchanged. testmon unavailable (no .testmon data); ran procedure-named targeted tests (tests/agent/test_config_dataclasses.py, tests/agent/test_tool_policy.py): 368 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-193407 | 20261202-193407 | ruff, docstrings, path-keyed gates |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | the documentation change is other rows of the Plan |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `scripts/agent/config_dataclasses.py`
