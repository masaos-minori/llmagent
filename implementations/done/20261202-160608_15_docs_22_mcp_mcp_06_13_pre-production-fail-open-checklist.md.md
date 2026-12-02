# Implementation Procedure: docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md

## Goal
- Rewrite the checklist items at `:23-24` so they verify the tool's producer-declared `agent_safety_tier` at
  registration instead of entries in the removed `tool_safety_tiers` map (`REQ-003`; AC-001). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so each cited line was re-checked against current source.
- `:23` ("All registered tools have an entry in `tool_safety_tiers`") and `:24` ("No unknown keys in
  `tool_safety_tiers`") test entries in a map that no longer exists; the validator rejects the key as an unknown
  key (`scripts/agent/production_config_validator.py:65-73`), pinned by
  `tests/agent/test_removed_config_keys_rejected.py`.
- Current contract: a tool with no declared `agent_safety_tier` is rejected by the strict builder at registration
  (`scripts/shared/runtime_tool.py`), so the fail-closed outcome of `:23` is preserved while the mechanism changes
  from a config-entry check to the producer declaration. The "unknown key" condition of `:24` cannot occur as a
  config state; the equivalent live-registry fact is the drift finding in
  `scripts/shared/tool_routing_validation.py` (findings only, `REQ-001`).

## Design decisions
- Rewrite `:23` as a registration-time statement of the producer declaration; rewrite `:24` as the drift-check
  boundary (the removed key is rejected as unknown at config validation) rather than as a live-map audit.
- Keep the fail-closed framing, which is the checklist's purpose.
- Adversarial finding (2026-12-02, execution): the Procedure requires `:24` to state the key as rejected (naming
  it), while the Validation plan's zero-hit `rg` criterion is then unsatisfiable. Resolved per Plan UNK-01 /
  AC-001 reading: naming the key as removed is compliant; verified with `check_docs_content_policy.py --strict`
  plus a manual read, not with a zero-hit `rg`.

## Alternatives considered
N/A: wording rewrite with no design alternative; the single-risk-source contract is fixed by `REQ-002`/`REQ-003`.

## Implementation
### Target file
`docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`

### Procedure
- Rewrite `:23` so the item states: every registered tool declares its `agent_safety_tier` in its tool definition
  under `scripts/mcp_servers/`; an undeclared tier is rejected at registration (fail closed).
- Rewrite `:24` so the item states: the removed `tool_safety_tiers` key is rejected as an unknown key at config
  validation; no live map audit is required.

### Method
- Read `scripts/shared/runtime_tool.py` and `scripts/agent/production_config_validator.py:65-73` (read only, must
  not change) for the contracts the items must state.
- Keep both items as checkbox lines in the same list so `check_docs_structure.py` is unaffected.

### Details
- Do not present either key as a live config key (`REQ-006`).

## Compatibility considerations
- `tests/agent/test_removed_config_keys_rejected.py` (row's Related Tests) pins the rejection behavior and runs
  unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only; the fail-closed behavior itself is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain mcp` — pass on the changed file (AC-002).
- `uv run pytest tests/agent/test_removed_config_keys_rejected.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
  returns nothing after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- Neither item tests entries in a removed map; `:23` states the producer declaration gate and `:24` states the
  unknown-key rejection (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other checklist items in this file.
- `scripts/shared/runtime_tool.py`, `scripts/agent/production_config_validator.py` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-192125 | 20261202-192140 | two checklist items Files: docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-192200 | mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 11 passed; AC-001 manual-read: remaining hit names the key as removed (compliant per recorded finding; zero-hit rg not satisfiable while the item states the key's rejection) mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 11 passed; AC-001 manual-read: remaining hit names the key as removed (compliant per recorded finding; zero-hit rg not satisfiable while the item states the key's rejection); end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Requirement ID**: `REQ-003` (checklist items must not test a removed map), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
