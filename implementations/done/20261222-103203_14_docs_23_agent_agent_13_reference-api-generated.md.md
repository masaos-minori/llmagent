## Goal
Regenerate the generated agent reference page so it matches the manifest (`REQ-007`: generated reference matches the surface).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 13.
- The page is generated between guard comments and is never hand-edited.

## Design decisions
- Run the generator for the agent domain and review the diff.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
- Run `uv run python tools/generate_reference_table.py --type agent`.

### Method
- Expected change: the `TurnBoundaryMissingError` row (`:271`) is removed and the `complete_round` (`:251`) and `execute_all_tool_calls` (`:254`) rows carry the new signatures.

### Details
- No other row of the page may change.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_content_policy.py --strict`.

## Completion criteria
- The page is consistent with the manifest and `--check` reports no drift.

## Out of Scope
- Hand-written reference pages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the page and review the diff | Completed | 20261222-172100 | 20261222-172200 | Files: docs/23_agent/agent_13_reference-api-generated.md. Regenerated with tools/generate_reference_table.py --type agent (the --manifests run in seq 13 had already refreshed it; the run is idempotent). Diff is exactly the three expected rows: TurnBoundaryMissingError removed, complete_round and execute_all_tool_calls carry the new signatures; no other row changed. |
| 2 | Run the documentation checkers | Completed | 20261222-172200 | 20261222-171556 | generate_reference_table.py --check: No drift found. check_docs_quality.py and check_docs_content_policy.py --strict: pass (exit 0, No issues found). run_validation_gates.py deferred to the end-of-release-unit validation pass. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007` (generated reference)
- **Source issue**: issues/20261221-010541_replrev004_explicit-turn-persistence-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-101129_replrev004_explicit-turn-persistence-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-103203
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
