# Make the repository gateway required and remove the bypass path

## Priority
Medium

## Summary
Tool execution keeps a path without the gateway that production never takes.

## Background
- The only production constructor, in `factory.py`, always sets `gateway`; `_execute_prepared_call` in `tool_runner.py` keeps a preflight and grant check for `gateway is None` that duplicates `RepositoryGateway`.
- Test fixtures in `tests/agent` and `tests/integration` set `gateway = None` and reach execution through the fallback, and several tests patch `agent.tool_runner.check_preflight`; they need a gateway.

## Problem
A second, weaker authorization path exists beside the gateway.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Require the gateway, delete the fallback preflight, duplicate grant check, and helper, and keep the side-effect flag.

## Target Files or Areas
- `scripts/agent/tool_runner.py`
- `scripts/agent/context.py`

## Required Changes
- Make `gateway` required on the service container.
- Delete the fallback and its helper.
- Move the tests to the gateway path, covering grant and policy denial there, and drop the tests that assert the fallback exists.

## Constraints
- A policy violation must still prevent execution; the gateway reports it as a denied result.

## Acceptance Criteria
- No `gateway is None` branch remains.
- Tests show a denied grant and a policy violation do not execute.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the preflight list in `docs/23_agent/agent_02_*`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234824
- **Related target files**: `scripts/agent/tool_runner.py`, `scripts/agent/context.py`
