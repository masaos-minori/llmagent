## Goal
Regenerate the agent API manifest so it drops `TurnBoundaryMissingError` and carries the new `complete_round` and `execute_all_tool_calls` signatures (`REQ-007`: generated reference matches the surface).

## Scope
**Release unit**: explicit-turn-boundary

## Assumptions
- Depends on `seq` 04 to 11: the generator reads the final source.
- The file is generated; it is never edited by hand (`tools/generate_reference_table.py`).

## Design decisions
- Run the repository generator and review the diff; only this manifest and the signatures named here may change.

## Alternatives considered
N/A: the Plan records the chosen design and the owner-decision recommendations (UNK-04, UNK-05); no further file-level alternative applies.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests`.

### Method
- Check `git diff --stat registry/manifests`: the expected change is the removed `TurnBoundaryMissingError` entry (`:2584-2589`) and the two updated signatures (`:2284-2288`, `:2302-2304`).

### Details
- If another manifest changes, stop and report it instead of keeping the unrelated drift.

## Compatibility considerations
N/A: this file is part of the release unit `explicit-turn-boundary` (or the additive Phase 1); callers, fixtures, and the generated reference change together, and no behavior of a successful turn changes.

## Security considerations
N/A: no input, path, or trust boundary changes; the persistence boundary keeps compensation and audit behavior unchanged.

## Rollback considerations
N/A: revert the commit; the release unit lands as one commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` reports no drift for the manifests.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The manifest matches the source and contains no `TurnBoundaryMissingError`.

## Out of Scope
- The generated page (`seq` 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifests and review the diff | Completed | 20261222-171800 | 20261222-172000 | Files: registry/manifests/agent_api.yaml. Regenerated with tools/generate_reference_table.py --manifests. git diff --stat registry/manifests: only agent_api.yaml changed. Diff is exactly the expected three edits: complete_round signature now ends with *, boundary; execute_all_tool_calls signature now *, guard, boundary; TurnBoundaryMissingError entry removed. No other manifest drifted. The generator also refreshed docs/23_agent/agent_13_reference-api-generated.md (seq 14). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-172000 | 20261222-171556 | generate_reference_table.py --check reports No drift found. run_validation_gates.py deferred to the end-of-release-unit validation pass, which also runs the full suite and diff-cover. End of release unit: filtered full suite rc=0, 20419 passed, 12 skipped; mypy clean over 707 source files; coverage diff-cover against origin/master 100% of 25 changed lines (fail-under 90 pass); run_validation_gates fast mode all Pass |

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
- **Related target files**: `registry/manifests/agent_api.yaml`
