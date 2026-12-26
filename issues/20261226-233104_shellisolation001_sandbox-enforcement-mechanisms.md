# Supply enforcement mechanisms for the unverified isolation elements

## Priority
High

## Summary
Build the enforcement mechanisms for the isolation elements ADR-022 lists as required-but-unenforced
— read-only root, Unix-socket isolation, the dedicated execution identity, and the authorized-cwd
mechanism — and turn the skipped integration isolation cases into executed ones.

## Background
`Documented decision`: the 2026-12-26 production-host probe recorded in ADR-022 `## Verification`
showed user-owned directories writable inside the sandbox, a host Unix socket reachable from inside,
no identity switch under `--noroot`, and no declared mechanism group for the authorized working
directory. ADR-022 records these as Known Deviations with Needs Confirmation items NC-024 to NC-027.

## Problem
The sandbox contract names these elements as required isolation, but no mechanism enforces them, so
the coding profile's precondition (a dedicated execution identity actually applied, ADR-022 DD-05)
cannot be satisfied today.

## Reason for Change
ADR-022 makes these mechanisms the enabling precondition of the coding profile and the fix for
NC-024 to NC-027.

## Implementation Intent
Identify mechanisms the deployed Firejail supports (or an alternative enforcement path), wire them
into the sandbox contract, and make `tests/integration/test_shell_firejail_isolation.py` execute
instead of skip for the elements they cover.

## Target Files or Areas
`scripts/mcp_servers/shell/shell_sandbox_contract.py`, `scripts/mcp_servers/shell/shell_security_checks.py`,
`tests/integration/test_shell_firejail_isolation.py`, deployment documentation

## Required Changes
- A mechanism decision per element (NC-024 read-only root, NC-025 Unix-socket isolation, NC-026
  execution identity switch with its capability grants, NC-027 authorized-cwd mechanism), recorded as
  a Plan before code.
- Executed integration coverage replacing the skip shapes for every element with a mechanism;
  elements with no mechanism stay named gaps with their NC entries open.
- Re-probe evidence recorded for whatever the deployed backend enforces after the change (ADR-022
  Review Trigger).

## Constraints
- The design must not weaken the confirmed elements (network absence, placeholder masking,
  descriptor closure).
- Identity switching requires operator capability grants (existing privilege-precondition language in
  `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`).

## Acceptance Criteria
- Each element either has an enforced mechanism with an executed integration test, or stays an open
  NC entry with the coding profile's precondition stated as unmet.
- The integration isolation file reports executed cases (not skips) for the covered elements on a
  Firejail-capable host.

## Testing Expectations
Executed integration tests for each supplied mechanism; contract unit tests for the new argument
shapes; skip shapes kept only where the host genuinely lacks the backend.

## Documentation Impact
NC-024 to NC-027 resolve or stay open with updated evidence; `docs/22_mcp/mcp_05_02_auth-profiles-and-
sandboxing.md` enforcement record updates; ADR-022 Known Deviations update when mechanisms land.

## Out of Scope
The verification tool itself (`shellverify001`), profile selection (`shellprofile001`), and the
configuration layout (`shellrepo001`).

## Dependencies
ADR-022; NC-024, NC-025, NC-026, NC-027
(`docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

## Unresolved Questions
Whether a Landlock-absent kernel can enforce read-only root through Firejail options alone or needs a
different mechanism (resolve in the Plan).

## AI Implementation Instruction
Probe the deployed backend's capabilities before designing; never claim an element is enforced without
an executed test on a Firejail-capable host.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: issues/done/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261226-101126_shellexec001_execution-permission-design.md
- **Source implementation procedure**: implementations/20261226-232019_01_docs_10_adr_adr_02_03__seq__shell-execution-permission-design.md.md
- **Generated at**: 20261226-233104
- **Related target files**: `scripts/mcp_servers/shell/shell_sandbox_contract.py`, `tests/integration/test_shell_firejail_isolation.py`
