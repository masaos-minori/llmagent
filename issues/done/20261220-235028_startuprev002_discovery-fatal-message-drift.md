# Align the MCP tool discovery failure text with the fail-fast startup outcome

## Priority
Medium

## Summary
The MCP tool discovery stage's unexpected-exception handler records a FATAL whose message promises a degraded session, with a suppression justification that claims the catch prevents an abort, while the startup pipeline aborts on any FATAL. Rewrite the operator-facing message and the justification so both state the fail-closed outcome.

## Background
In `scripts/agent/startup_validation.py`, the discovery stage handler adds the fatal message ending "No MCP tools will be available this session." and carries a broad-catch justification stating that one failing MCP server discovery does not abort the whole startup sequence. The same method states the ADR-004 fail-fast rule for that safety path, `StartupOrchestrator._finish_validation_stage` in `scripts/agent/startup.py` raises when the pipeline holds a fatal, and `tests/agent/shared/test_startup_validation_pipeline.py` locks that abort. The message text appears only in this handler (`rg` for the phrase matches no other site).

## Problem
Two statements in one handler contradict the code that runs after it: the message describes a session that continues without MCP tools, and the justification describes a non-aborting catch, but the fatal the handler adds terminates startup with rollback. A maintainer trusting the justification can "restore" the described behavior and weaken a fail-closed path; an operator reading the message is told to expect a session that never starts.

## Reason for Change
The contradiction sits on a security-relevant fail-closed path and directly beside the comment that states the fail-fast rule, so it is a live misreading risk rather than historical drift.

## Implementation Intent
Treat the current fail-closed behavior as the intended one (ADR-004) and make the text say so: the message states that startup is aborted, the suppression justification states that the broad catch converts an unexpected discovery error into a classified fatal rather than letting it escape the validation stage unreported. No control-flow change.

## Target Files or Areas
- `scripts/agent/startup_validation.py` (discovery stage handler)
- `tests/agent/test_startup_validation.py` and `tests/agent/shared/test_startup_validation_pipeline.py` (only if they pin the current wording)

## Required Changes
- Rewrite the fatal message so it states the actual outcome: startup aborts, no session is created.
- Rewrite the broad-catch justification so it describes the conversion to a fatal, not a non-aborting continuation.
- Keep the remediation line that points at MCP server connectivity and configuration.
- Update any test assertion that depends on the old wording.

## Constraints
- No change to the fail-closed decision recorded in `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`.
- The justification format required by `rules/coding.md` Suppression governance must stay satisfied.
- Message text in English; no secrets or production paths in it.

## Acceptance Criteria
- The handler's message and justification describe an aborting, fail-closed outcome, and no text in the module claims a degraded-but-live MCP discovery result.
- `rg` for the old "no MCP tools will be available this session" phrasing returns no match in `scripts/`.
- Targeted startup validation tests pass, and `uv run python tools/check_skills_references.py` plus the fast gates report no finding.

## Testing Expectations
Targeted pytest on `tests/agent/test_startup_validation.py` and `tests/agent/shared/test_startup_validation_pipeline.py`; a text-only change needs no new test unless an assertion pinned the old wording.

## Documentation Impact
Verify that `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` describes MCP discovery failures as aborting startup; correct it only if it currently repeats the degraded-session wording. No new documentation content is required.

## Out of Scope
Any change to whether startup aborts; discovery retry policy; the severity classification of individual discovery findings; the MCP server health paths.

## Dependencies
- `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` — the fail-fast decision this issue's wording must match.

## Unresolved Questions
- Whether a degraded session with zero MCP tools was ever an intended outcome (`不明`, owner decision). If it is intended, that is a design change against ADR-004 and must be filed separately instead of implemented here.

## AI Implementation Instruction
Text and comment changes only. Do not alter the fatal/warning classification, the pipeline, or `_finish_validation_stage`. If a test asserts the removed phrase, update the assertion rather than keeping the old message.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-235028
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup_validation.py`, `tests/agent/shared/test_startup_validation_pipeline.py`
