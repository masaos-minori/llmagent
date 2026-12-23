# Merge `cicd_service_init` into its only production importer

## Priority
Low

## Summary
`scripts/mcp_servers/cicd/cicd_service_init.py` (1439 B) has one production importer, `scripts/mcp_servers/cicd/cicd_server.py`. Merge it there after owner approval.

## Background
ADR-019 records this file as an approved candidate pending per-candidate owner approval. `Explicit in code`: the only production importer is `scripts/mcp_servers/cicd/cicd_server.py`. After the merge `cicd_credential.py` would have one production importer and could be re-evaluated; that is not part of this issue.

Verification (2026-12-23, adversarial re-check): Confirmed. One production importer (`scripts/mcp_servers/cicd/cicd_server.py:71`); the other references are `tests/mcp_servers/cicd/test_cicd_lifecycle.py` and `tools/check_docstrings_baseline.txt`. `cicd_server.py` is 21167 B, so the result stays under 32768 B. No convention requires a `*_service_init.py` module.

One behavior detail was missing: the server's `Logger` sets `propagate=False` on the `mcp_servers.cicd.cicd_server` logger. If the moved warning logs there, it goes to the server log file and `test_missing_credential_keeps_the_rate_limit_warning` (which reads `caplog`) no longer sees it.

## Problem
A very small module adds a file and an import for code with a single consumer.

## Reason for Change
The owner asked for small-file merge proposals.

## Implementation Intent
Move the contents into the importer unchanged and repoint tests and tooling references.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_service_init.py`
- `scripts/mcp_servers/cicd/cicd_server.py`
- `tests/mcp_servers/cicd/test_cicd_lifecycle.py`

## Required Changes
- Move the definitions and delete the source file.
- Repoint test imports and patch targets.
- Remove the file's row from `tools/check_docstrings_baseline.txt` and update other path references found by a repository search.

## Constraints
- ADR-019 (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) lists this file as a candidate but executes nothing: owner approval is required before the merge.
- Re-run the import-graph scan and `PYTHONPATH=scripts lint-imports` after the merge.
- Recommended option: log the moved rate-limit warning through the server's `logger`, and adapt the test to capture that logger. The message text is unchanged.

## Acceptance Criteria
- The source file is gone and no reference to it remains in `scripts/`, `tests/` or `tools/` (the dated ADR-019 inventory keeps its row).
- Published tool schemas are unchanged, and the warning is still emitted when no credential resolves.
- The importer stays under the module size limit.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`. Include `uv run python tools/check_module_size.py`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Behavior changes in the moved code.
- Other merge candidates.

## Dependencies
- `issues/20261223-004352_srvref007_cicd-lifespan-client-cleanup.md` and `issues/20261223-004353_srvref008_cicd-posture-backend-branch.md` edit the same module; do them first.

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
- **Generated at**: 20261223-004355
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_init.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `tests/mcp_servers/cicd/test_cicd_lifecycle.py`
