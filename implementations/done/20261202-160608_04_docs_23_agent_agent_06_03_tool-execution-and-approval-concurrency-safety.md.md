# Implementation Procedure: docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md

## Goal
- Rewrite the fail-safe row at `:67` so the rejection is attributed to the tool's producer-declared tier at
  registration instead of to the removed `tool_safety_tiers` map, while keeping the classification-time fail-safe
  statement (`REQ-002`: declared tier as the single risk source). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so `:67` was re-checked against current source.
- The current contract: `agent_safety_tier` is a required argument with no default, omission fails closed with
  `TypeError` and an explicit `None` with `ValueError` (`scripts/shared/runtime_tool.py:11-12`, `:144-145`, `:173`),
  so no tool with an undeclared tier can enter the registry. There is no startup-time config-map comparison to
  reject.
- The classification-time fail-safe stays as stated: a tool absent from the registry, and a call without a registry,
  resolves to `high` (`scripts/agent/tool_policy.py:471-472`), pinned by
  `tests/agent/test_tool_approval_risk.py::test_truly_unknown_tool_returns_high_risk_fail_safe`.
- The tier vocabulary used by the strict builder is the `_TIER_TO_RISK` dict keys (`scripts/shared/runtime_tool.py:17`).

## Design decisions
- State the registration-time gate as the producer contract and keep the classification-time gate as the runtime
  fail-safe; do not describe either as a configuration check.

## Alternatives considered
N/A: single-row wording rewrite with no design alternative.

## Implementation
### Target file
`docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md`

### Procedure
- Rewrite `:67` so the first clause reads: a tool whose producer declares no `agent_safety_tier` is rejected when it
  is registered by the strict builder; the second clause (a tool absent from the registry is `high` at
  classification time) is kept.

### Method
- Read `scripts/shared/runtime_tool.py` (read only) for the strict-builder behavior the row must state, and
  `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` (read only, must not change) for the canonical
  risk contract this row defers to (`REQ-002`).

### Details
- Keep the row in the same table and keep the fail-closed framing; name the exception types only if the row already
  names behavior, otherwise state the behavior without restating the mapping order (content-policy constraint).

## Compatibility considerations
- No test pins the wording of this row; `tests/agent/test_tool_approval_risk.py` runs unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only; the fail-closed behavior itself is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain agent` — pass on the changed file (AC-002).
- `uv run pytest tests/agent/test_tool_approval_risk.py` — pass unchanged, including
  `test_removed_maps_are_unknown_keys_for_the_validator` (`:95`) (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md`
  returns nothing after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- The row states the producer-declared tier as the registration-time gate and keeps the `high` classification-time
  fail-safe; no key is presented as a live input (AC-001).
- The named test passes unchanged (AC-003); all named gates pass (AC-002).

## Out of Scope
- The concurrency and approval-flow sections of this document other than `:67`.
- `scripts/shared/runtime_tool.py` and `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` (read
  only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-190938 | 20261202-190949 | one table row Files: docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191019 | agent-domain consistency gate applies checkers pass on changed file; pre-existing baseline warnings elsewhere (mcp_04_03 content-policy, agent_14 command-reference) unchanged by edits; named test 40 passed; AC-001 rg empty agent-domain consistency gate applies checkers pass on changed file; pre-existing baseline warnings elsewhere (mcp_04_03 content-policy, agent_14 command-reference) unchanged by edits; named test 40 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Requirement ID**: `REQ-002` (declared tier as the single risk source), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md`
