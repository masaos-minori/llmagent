# Remove private-name coupling across the agent startup path

## Priority
Low

## Summary
Three startup-path call sites reach across module boundaries through private names: `startup_component_init.py` calls `self._cmds._generate_session_title` (defined in `commands/cmd_session.py`), and `startup_mcp_starter.py` and `http_lifecycle_health_checker.py` import `_mask_secrets` from `agent.secrets_masker`.

## Background
Private-name contracts are unenforced: a rename in the owning module breaks the caller at runtime rather than statically (`Explicit in code`, Confidence High). `check_compat_shims.py` currently reports no registered shims, so these are live direct couplings, not shims.

## Problem
The coupling is invisible to the type checker and the compat-shim gate; renaming `_generate_session_title` or `_mask_secrets` in the owning module silently breaks the startup path (`Strongly implied by code`).

## Reason for Change
Low-cost consolidation of three cross-module private-name contracts into public symbols before the next rename drifts.

## Implementation Intent
Expose public symbols in the owning modules (e.g. `mask_secrets`, a public `generate_session_title`) and switch the call sites; keep behavior identical.

## Target Files or Areas
- `scripts/agent/startup_component_init.py`
- `scripts/agent/startup_mcp_starter.py`
- `scripts/agent/http_lifecycle_health_checker.py`
- `scripts/agent/commands/cmd_session.py`
- `scripts/agent/secrets_masker.py`

## Required Changes
- Add public names in the owning modules; update the three call sites to use them.
- Keep the masking behavior and log-line redaction identical.

## Constraints
- No secrets in output: masking behavior must not regress.
- No behavior change; this is a name-contract fix only.

## Acceptance Criteria
- No startup-path module imports or accesses a private name owned by another module for these three cases.
- Existing masking tests keep passing.

## Testing Expectations
Existing tests; a grep-level check that the private names have no cross-module users remains documented as manual verification.

## Documentation Impact
None.

## Out of Scope
Other private-name uses elsewhere in the codebase; `services/routing_drift.py` behavior.

## Dependencies
None.

## Unresolved Questions
Whether the repository intends private-name cross-module access as an accepted pattern anywhere — `Needs confirmation` (owner decision).

## AI Implementation Instruction
Rename-expose only; do not refactor the modules' internals.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215115
- **Related target files**: `scripts/agent/startup_component_init.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/secrets_masker.py`
