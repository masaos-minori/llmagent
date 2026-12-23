# Merge `index_delete` into its only production importer

## Priority
Low

## Summary
`scripts/mcp_servers/mdq/index_delete.py` (1169 B) has one production importer, `scripts/mcp_servers/mdq/indexer.py`. Merge it there after owner approval.

## Background
ADR-019 records this file as an approved candidate pending per-candidate owner approval. `Explicit in code`: the only production importer is `scripts/mcp_servers/mdq/indexer.py`. This file is indexing code rather than startup code. ADR-019 notes the import relation with `mdq_service` through `indexer.py`, which stays a type-checking-only import here.

Verification (2026-12-23, adversarial re-check): Refuted; closed without implementation. The merge was already examined and not adopted, and the reasons apply to the target proposed here.

- `issues/done/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`, "2 KB consolidation decision (recorded, not adopted)": merging `index_delete.py` (then into `index_write.py`) was rejected because it breaks the documented pair of statement executors, the separate characterization test premise ("executes statements only and never commits"), and gives no size-gate benefit. It left a separate item open to the owner.
- The ADR-019 target, `indexer.py`, is the transaction owner. Moving the executor there mixes the two roles that `docs/22_mcp/mcp_04_04_mdq.md` "Transaction ownership" keeps apart.
- ADR-019 requires a per-candidate approval that does not exist.
- Recommended option (taken, per the owner's instruction to proceed with recommendations): do not approve the merge.

## Problem
A very small module adds a file and an import for code with a single consumer.

## Reason for Change
The owner asked for small-file merge proposals.

## Implementation Intent
Move the contents into the importer unchanged and repoint tests and tooling references.

## Target Files or Areas
- `scripts/mcp_servers/mdq/index_delete.py`
- `scripts/mcp_servers/mdq/indexer.py`
- `tests/mcp_servers/mdq/test_index_delete.py`
- `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`
- `docs/22_mcp/mcp_04_04_mdq.md`

## Required Changes
- Move the definitions and delete the source file.
- Repoint test imports and patch targets.
- Remove the file's row from `tools/check_docstrings_baseline.txt` and update other path references found by a repository search.

## Constraints
- ADR-019 (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) lists this file as a candidate but executes nothing: owner approval is required before the merge.
- Re-run the import-graph scan and `PYTHONPATH=scripts lint-imports` after the merge.
- Keep the statements-only transaction contract that the mdq documentation states for this function.

## Acceptance Criteria
- The source file is gone and no reference to it remains.
- Behavior and published tool schemas are unchanged.
- The importer stays under the module size limit.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`. Include `uv run python tools/check_module_size.py`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Behavior changes in the moved code.
- Other merge candidates.

## Dependencies
N/A: none

## Unresolved Questions
N/A: decided by the recommended option recorded in Background (do not merge)

## AI Implementation Instruction
Do not implement. This issue is closed as refuted.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004359
- **Related target files**: `scripts/mcp_servers/mdq/index_delete.py`, `scripts/mcp_servers/mdq/indexer.py`, `tests/mcp_servers/mdq/test_index_delete.py`, `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py`, `docs/22_mcp/mcp_04_04_mdq.md`
