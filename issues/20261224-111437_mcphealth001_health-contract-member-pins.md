# The two members that build prerequisite results from a health report are never tested

## Priority
High

## Summary
Add pins for `result_from_capability_state` and `prerequisites_from_report` in
`scripts/shared/mcp_health_contract.py`, the members the readiness gate reads through.

## Background
`scripts/shared/mcp_health_contract.py` is the shared contract that turns a server's parsed health
body into the readiness derivation the agent acts on. `readiness_from_report` (line 421) is the
entry point production callers use: `scripts/agent/http_lifecycle_health_checker.py:105` gates a
lifecycle decision on `readiness_from_report(report, required_capability).proven(...)`, and
`scripts/agent/services/mcp_health.py:236` and `scripts/agent/services/mcp_status.py:70` read the
same derivation. `readiness_from_report` builds its prerequisite mapping through
`prerequisites_from_report` (line 361), which reads each capability entry through
`result_from_capability_state` (line 330).

## Problem
The two members have no test reference at HEAD `1ccb5881b`: `rg -c 'result_from_capability_state|prerequisites_from_report'
tests/` reports no file. Their covered peers show what coverage looks like in the same module:
`parse_health_body` 69 references, `derive_readiness` 28, `prerequisite_result` 22. The uncovered
logic is the mapping that decides a prerequisite's status and reason code:
`result_from_capability_state` maps a capability state to a prerequisite status through
`PREREQUISITE_STATUS_BY_STATE`, raises `ValueError` for a state outside the capability vocabulary or
a code outside the closed reason-code vocabulary, and substitutes the "unproven capability" code for
an entry that carries none. `prerequisites_from_report` decides which entries become results and how
the caller's `required_capability` is inserted. A regression here changes a readiness verdict, which
changes what the agent treats as a usable server.

## Reason for Change
This is the highest-leverage coverage gap in the shared contract: the module's other members are
covered, and the two uncovered ones sit between a server's body and a production gating decision.

## Implementation Intent
Pin each member directly, in the module's existing test home, the way its peers are pinned: a state
→ status table read, the two `ValueError` refusals named in the docstring, the default reason code
for a code-less entry, and the `required_capability` insertion path in
`prerequisites_from_report`. The pins assert values, not that a helper ran.

## Target Files or Areas
- `scripts/shared/mcp_health_contract.py` (read only, unless a pin exposes a defect)
- `tests/shared/test_mcp_health_contract.py` — the module's test home (`rg -l "mcp_health_contract"
  tests/` → 21 files; this one holds 19 `parse_health_body` references, the most of any file)
- `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_http_lifecycle_health_check.py` (the
  consumers whose behavior the members feed)

## Required Changes
- Add pins for `result_from_capability_state`: each capability state and its status, an unknown
  state raising `ValueError` naming the state, a code outside the reason-code vocabulary raising
  `ValueError`, and the default code applied to a code-less entry.
- Add pins for `prerequisites_from_report`: a parsed report with several capability entries becomes
  the expected mapping, and the `required_capability` argument produces the entry the derivation
  later reads.
- Keep the pins on the public contract; do not test private helpers.

## Constraints
- The vocabularies are closed sets owned by this module; pins must read the module's constants rather
  than repeat a hand-copied list that can drift.
- No production behavior change is intended; if a pin fails, that is a defect finding, not a pin to
  adjust.
- `docs/` names this module's contract; documentation statements are only updated if a pin reveals a
  mismatch.

## Acceptance Criteria
- `rg -c 'result_from_capability_state|prerequisites_from_report' tests/` reports a non-zero count in
  at least one test file.
- Each listed behavior above has a pin that fails when the corresponding production mapping is
  mutated (verified locally, not committed).
- `uv run pytest tests/shared -q` and the full filtered run pass; `uv run python
  tools/check_mock_patch_targets.py` reports no findings.
- Coverage of the module's changed lines meets `--fail-under=90` in the diff-cover sequence.

## Testing Expectations
- Unit pins in the module's existing test home.
- Mutation check on each new pin.
- Full: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and
  not repo_scan"`, then `uv run coverage xml` and `diff-cover` per `rules/toolchain.md` section 7.

## Documentation Impact
No documentation change is required if the pins confirm the documented contract. If a pin shows the
documented vocabulary differs from the code, record the mismatch as a finding before changing either
side.

## Out of Scope
- Changing the readiness derivation or the vocabularies.
- Adding a new integration test that starts real MCP servers.
- Changing `scripts/agent/services/mcp_health.py` or the lifecycle checker.

## Dependencies
None.

## Unresolved Questions
- Which home the two pins belong in: the measurement shows the peers are pinned in
  `tests/shared/test_mcp_health_contract.py`, while `tests/agent/test_mcp_health_posture.py` and
  `tests/agent/test_http_lifecycle_health_check.py` exercise the derivation through consumers. The
  Plan must decide whether the members get direct unit pins in the shared file, consumer-side pins, or
  both.

## AI Implementation Instruction
Read the module's docstrings and vocabulary constants first and write pins that assert concrete
statuses and codes. Use no mocks for these two members: they are pure derivations over a parsed
report. Re-check line numbers at HEAD before citing them anywhere.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111437
- **Related target files**: `scripts/shared/mcp_health_contract.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_http_lifecycle_health_check.py`
