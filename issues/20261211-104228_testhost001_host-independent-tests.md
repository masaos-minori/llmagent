# Detect tests whose result depends on files under /opt/llm

## Priority
Low

## Summary
A test that passes on a host without `/opt/llm/db/audit.sqlite` and fails where the Writer is installed went unnoticed until a full run on a deployed host. Provide a way to run the suite with `/opt/llm` empty, so host-dependent tests are found before they reach a deployed host.

## Background
- The audit restore refusal test resolved the default store path `/opt/llm/db/audit.sqlite` (`scripts/audit_store/writer_config.py`), which exists on this host since 2026-12-09, and failed in the full run of 2026-12-11 (see `issues/20261211-*_testfail001_*`, archived).
- The suite is run by CI and by developers on hosts that may or may not hold a deployment; an earlier change isolated other tests from `/opt/llm`, yet this dependence remained (Derived from confirmed evidence).
- `unshare` exists on this host (`/usr/bin/unshare`); whether an unprivileged mount namespace works here is unknown (`不明`).

## Problem
The suite's result depends on the deployment state of the host, so a clean CI run does not prove a deployed host's run is clean.

## Reason for Change
The failure is cheap to fix once known; the cost is in finding it only on a deployed host.

## Implementation Intent
Investigate a wrapper that runs `pytest` with an empty tmpfs over `/opt/llm` (mount namespace) and report every test that fails there but passes normally; if namespaces are unavailable, propose a lighter detection (a fixture that fails a test opening a path under `/opt/llm`).

## Target Files or Areas
- `tools/run_tests_isolated.py`
- `tests/conftest.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Measure whether `unshare -rm` (or an alternative) works on the development host and in CI.
- Implement the wrapper or the fixture, depending on the result, and record the chosen approach.
- Run it once on the current tree and list each host-dependent failure as a follow-up item.

## Constraints
- The wrapper never writes under `/opt/llm` and never needs root.
- A fixture-based fallback must not slow the suite measurably (measure before and after).
- The pre-commit hook that checks the required fixtures of `tests/conftest.py` must keep passing.

## Acceptance Criteria
- A run with an empty `/opt/llm` is possible with one command.
- Host-dependent failures found by the first run are listed.
- The chosen approach and its limits are recorded.

## Testing Expectations
Prototype first and measure; unit tests for any new tool code; Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
`rules/toolchain.md` gets one sentence only if the wrapper becomes part of the sequence.

## Out of Scope
- Fixing the tests it reports.
- Changing production paths.

## Dependencies
- N/A: none.

## Unresolved Questions
- Whether mount namespaces are available on the development hosts and CI (`不明`; decides the approach).

## AI Implementation Instruction
Measure first and report the result before building. Do not require root. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104228
- **Related target files**: `tools/run_tests_isolated.py`, `tests/conftest.py`, `tools/TOOL_DESCRIPTIONS.md`
