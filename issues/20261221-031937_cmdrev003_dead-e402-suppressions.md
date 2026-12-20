# Remove the unused E402 pragmas from cmd_config.py and correct the pyproject justification

## Priority
Medium

## Summary
The four `noqa: E402` directives in `scripts/agent/commands/cmd_config.py` suppress nothing — an isolated `ruff check --select E402` on that file reports "All checks passed" while RUF100 flags exactly those four as unused — yet `pyproject.toml` names this file as the load-bearing example for the repo-wide E402 ignore.

## Background
`uv run ruff check --isolated --select E402 scripts/agent/commands/cmd_config.py` passes; the same isolated run over `scripts tests` reports 28 findings elsewhere (eventbus and tests sites). `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands` flags exactly the four directives in `cmd_config.py` as unused (their imports already sit at module top, after future and typing imports). `pyproject.toml`'s E402 comment states "scripts/agent/commands/cmd_config.py has working pragmas, so the entry is load-bearing". `RUF100` itself stays intentionally deferred repo-wide per the recorded decision (224 findings), and `tools/check_suppression_justification.py` passes. The same shape was already cleaned on the crawler side by `issues/done/20261214-221005_crawlrev005_dead-e402-suppressions.md`.

## Problem
Dead suppressions persist under a justification that names this file as the reason the ignore exists; a maintainer keeping the repo-wide exclusion reads an example that no longer exhibits the problem.

## Reason for Change
Suppression governance (python-lint-typecheck Step 4 posture) requires each suppression to suppress something real and each config justification to name current load-bearing sites; precedent exists for the identical fix.

## Implementation Intent
Delete the four directives from `cmd_config.py` and rewrite the `pyproject.toml` E402 comment so the justification names only the eventbus and tests sites, keeping the measured finding counts current.

## Target Files or Areas
- `scripts/agent/commands/cmd_config.py`
- `pyproject.toml` (E402 comment only)

## Required Changes
- No `noqa: E402` directive remains in `scripts/agent/commands/`.
- The E402 comment no longer cites `cmd_config.py` as load-bearing.

## Constraints
- Do not enable `RUF100` repo-wide as part of this issue (deferred decision stands).
- The E402 ignore entry itself stays (eventbus/tests sites still need it); re-measure the 28-finding figure when rewriting the comment.

## Acceptance Criteria
- `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands` reports no RUF100 findings in the package.
- `uv run ruff check scripts/agent/commands` stays clean.

## Testing Expectations
None beyond lint commands. No pytest run needed.

## Documentation Impact
The `pyproject.toml` comment is the documentation here. No docs page change expected.

## Out of Scope
Enabling RUF100; the remaining 28 E402 findings in eventbus/tests (separate debt); removing the E402 ignore entry.

## Dependencies
- `issues/done/20261214-221005_crawlrev005_dead-e402-suppressions.md` (landed) — the identical fix pattern.

## Unresolved Questions
- None.

## AI Implementation Instruction
Directive deletions plus the comment rewrite; re-measure the isolated E402 count before restating it in the comment.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-031937
- **Related target files**: `scripts/agent/commands/cmd_config.py`, `pyproject.toml`
