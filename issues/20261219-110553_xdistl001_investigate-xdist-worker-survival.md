# Investigate xdist worker survival after test runs

## Priority
Medium

## Summary
Find why a pytest-xdist worker process survived its test run on this host for eleven days and consumes CPU, reproduce the survival mechanism, and record the cleanup and prevention procedure; file a follow-up issue if a repository-side fix is indicated.

## Background
- On 2026-12-19, `ps` shows a worker from a run started 2026-12-07 still alive: 11 days 13 hours elapsed with 7 h 45 m accumulated CPU time, titled as an xdist worker executing `tests/eventbus/test_eventbus_dlq_index.py::test_dlq_index_plan_matches_production_sql` (Operationally observed).
- The testflaky002 investigation attributes cross-test contamination to shared worker processes and fixes the state-bleed path, but it deliberately does not address the worker lifecycle (`plans/20261219-092618_testflaky002_parallel-run-flakes.md`, frozen).
- pytest-xdist workers are expected to terminate when their controlling session ends; nothing in the repository configures daemonized or detached workers (Explicit in code for the pinned configuration; the survival mechanism itself is Needs confirmation).

## Problem
A test-run worker outlived its run by eleven days on a host that also runs production services, accumulating CPU time. The mechanism is unknown, so the same leak can recur invisibly after any interrupted or timed-out parallel run.

## Reason for Change
The leak is concrete and long-lived, was produced by normal repository test work (the 2026-12-07 run), and its unknown mechanism makes every future parallel run a candidate. The testflaky002 plan explicitly leaves this lifecycle question outside its scope, so this issue is the tracked home for it.

## Implementation Intent
Root-cause investigation first, then an operational procedure. Reproduce worker survival under bounded scenarios (interrupted run, controller killed by timeout, normal completion) with the repository's pinned xdist configuration in a scratch workspace. Name the mechanism with an evidence label, then record the operator-visible outcome: how to detect leftover workers after a run and what prevents them. A repository-side change (for example a timeout or shutdown configuration) is only proposed if the root cause supports it, and then as a separate issue.

## Target Files or Areas
- Investigation only in scratch; candidates for a follow-up change: `pyproject.toml` and `tox.ini` test-run configuration, `tests/conftest.py` session fixtures
- `docs/` test operations note location (the plan's owner chooses which operations doc carries the detection procedure)

## Required Changes
- Reproduce the survival in at least one scenario, or record a negative result across at least three distinct interrupted/completed scenarios.
- State the root cause with an evidence label; where unconfirmed, state the specific next check.
- Document the detection procedure (a post-run leftover-worker check) in the chosen test operations document.
- If the root cause indicates a repository-side fix, file a follow-up issue instead of implementing it here.

## Constraints
- MUST NOT kill or signal processes on the production host as part of this issue: removing the surviving worker is an operator-approved cleanup, separate from the investigation.
- Repetition is bounded: no repeated full-suite loops during reproduction; use targeted selections in a scratch workspace.
- Do not modify the testflaky002 frozen plan or its conftest repair; coordinate by sequence if that plan is executing.
- Treat xdist behavior evidence from the pinned version in `uv.lock`, not from upstream assumptions.

## Acceptance Criteria
- The issue's record names a reproduced survival scenario (exact command and condition) or a documented negative result over three distinct scenarios.
- A root cause statement exists with an evidence label, or an explicit Needs confirmation with the next check.
- The detection procedure is recorded in one test operations document.
- If a code fix is indicated, a follow-up issue file exists and this issue cites it.

## Testing Expectations
- Manual verification during reproduction; no new automated tests in this issue. Any future fix ships with its own tests in its follow-up.

## Documentation Impact
- One test operations document gains the leftover-worker detection note (operational note only, concise). No implementation-location mapping.

## Out of Scope
- Changing xdist worker-count policy or CI parallelism.
- The testflaky002 flake repairs and its UNK-01 diagnostic procedure.
- Killing the surviving 2026-12-07 worker (operator action).

## Dependencies
- Related plan: `plans/20261219-092618_testflaky002_parallel-run-flakes.md` — same failure group; its frozen scope excludes the worker lifecycle, and its conftest repairs must not be disturbed by this investigation.

## Unresolved Questions
- How the 2026-12-07 run terminated (interrupt, controller timeout, crash) was not recorded: Needs confirmation through reproduction scenarios.
- Whether survival is specific to interrupted runs or systematic for the repository's fixture shape (long-lived handles in workers): Needs confirmation.

## AI Implementation Instruction
Run every reproduction in a scratch workspace with targeted test selections; never loop the full suite as a leak probe. Never signal processes under `/opt/llm` or production PIDs; the existing surviving worker stays for the operator. Report the root cause with `skills/DESIGN.md` evidence labels; if confidence is below Medium after the bounded scenarios, record the next check rather than a theory.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-092618_testflaky002_parallel-run-flakes.md` (worker lifecycle left out of its scope)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-110553
- **Related target files**: `pyproject.toml`, `tox.ini`, `tests/conftest.py` (candidates only; investigation is scratch-side); `docs/` test operations note
