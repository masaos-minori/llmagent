# Merge `github_service_init` into its only production importer

## Priority
Low

## Summary
`scripts/mcp_servers/github/github_service_init.py` (1910 B) has one production importer, `scripts/mcp_servers/github/github_server.py`. Merge it there after owner approval.

## Background
ADR-019 records this file as an approved candidate pending per-candidate owner approval. `Explicit in code`: the only production importer is `scripts/mcp_servers/github/github_server.py`. Tests use the module's logger name `mcp_servers.github.github_service_init`.

Verification (2026-12-23, adversarial re-check): Confirmed. One production importer (`scripts/mcp_servers/github/github_server.py:71`). `github_server.py` is 16987 B, so the result stays under the limit. `tests/mcp_servers/github/test_service_init.py` captures the logger name `mcp_servers.github.github_service_init`, and `test_github_write_outcomes.py` patches `github_service_init.Github`. The server's `Logger` sets `propagate=False`, so a `caplog`-based test must be adapted to the new logger.

## Problem
A very small module adds a file and an import for code with a single consumer.

## Reason for Change
The owner asked for small-file merge proposals.

## Implementation Intent
Move the contents into the importer unchanged and repoint tests and tooling references.

## Target Files or Areas
- `scripts/mcp_servers/github/github_service_init.py`
- `scripts/mcp_servers/github/github_server.py`
- `tests/mcp_servers/github/test_service_init.py`
- `tests/mcp_servers/github/test_github_write_outcomes.py`

## Required Changes
- Move the definitions and delete the source file.
- Repoint test imports and patch targets.
- Remove the file's row from `tools/check_docstrings_baseline.txt` and update other path references found by a repository search.

## Constraints
- ADR-019 (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) lists this file as a candidate but executes nothing: owner approval is required before the merge.
- Re-run the import-graph scan and `PYTHONPATH=scripts lint-imports` after the merge.
- Recommended option: log the moved token warning through the server's `logger`; keep the message text.

## Acceptance Criteria
- The source file is gone and no reference to it remains in `scripts/`, `tests/` or `tools/` (the dated ADR-019 inventory keeps its row).
- Published tool schemas are unchanged; the no-retry client construction and timeout assignment are unchanged.
- The importer stays under the module size limit.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`. Include `uv run python tools/check_module_size.py`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Behavior changes in the moved code.
- Other merge candidates.

## Dependencies
- `issues/20261223-004348_srvref003_github-token-import-read.md`: do first; it settles where the credential is resolved.
- `issues/20261223-004350_srvref005_github-stale-docstrings.md`: its `__init__.py` layout block names `service_init`.

## Unresolved Questions
Recommended option: approve this merge. ADR-019 requires a per-candidate owner approval; this recommendation is not that record. The implementer records the approval in the plan, citing the owner's instruction, before moving code.

## AI Implementation Instruction
Execute only after the owner approves this candidate.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004356
- **Related target files**: `scripts/mcp_servers/github/github_service_init.py`, `scripts/mcp_servers/github/github_server.py`, `tests/mcp_servers/github/test_service_init.py`, `tests/mcp_servers/github/test_github_write_outcomes.py`

## Decision
Decided 2026-12-23: do not merge. No code change and no Plan.

- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge into `github_server.py`; (B) reject it and keep `github_service_init.py`.
- Choice: B.
- Reason:
  - The module owns GitHub client construction with a write-safety invariant: library retry is disabled so a write is sent at most once, and the timeout tuple is set on a private requester attribute. These are PyGithub internals, not HTTP server wiring, and they have their own tests.
  - The frozen srvref003 Plan adds token resolution to the same module, so it becomes the single place for credential and client setup.
  - That change is expected to push the module above the 2 KB limit of the ADR-019 candidate rule (estimate from 1910 B today, `Needs confirmation` until it is implemented).
  - After a merge, testing the factory would require importing the server module, which loads configuration and builds a client at import time.
  - The gain is one file of about 2 KB.
- Verified against current source: one production importer (`github_server.py`); tests import and patch `github_service_init`; `tools/check_docstrings_baseline.txt` has no row for this module, so the Issue's baseline step did not apply.
- Not done: ADR-019 still lists this module as a candidate; recording the rejection there is a documentation change that this no-action close does not make.
