## Goal

- Generated-index regeneration (tool-owned): the same pipeline run adds a `LogWarningSink` row beside the `WarningSink` row (docs/23_agent/agent_13_reference-api-generated.md:157) and the `SessionPersister` row (:160), and `--check` stays green (REQ-008).

## Scope

**Release unit**: docs and index

## Assumptions

- Verified at HEAD 146f02001 (266 lines): the `scripts/agent/session_persister.py` block renders `WarningSink` at :157, `SessionStatsSnapshot` at :158, `SessionPersistenceSnapshot` at :159 and `SessionPersister` at :160 (the census's :158/:161 shifted by predecessor regenerations).
- `agent_14` is not a target: the session_persister rows render in `agent_13` (Plan Documentation Impact).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Tool-owned file: the Plan reviews the emitted row (name, signature, first-line docstring) and records the outcome; a row for the new public class is the expected diff.

## Alternatives considered

- Defer the regeneration to a later pass (rejected - AC-5 requires the index to describe the shipped class in this Plan's docs commit).

## Implementation

### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure

1. In the docs commit (Plan phase 4): with the sibling manifest row regenerated, review the `agent_13` diff row-by-row (expected: one added `LogWarningSink` row in the session_persister block), then run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_quality.py`.

### Method

- Tool invocation plus reviewed diff; zero hand edits.

### Details

- The row's description column must show the REQ-001 docstring's first line - a wording failure here is fixed in scripts/agent/session_persister.py, never by editing this file.

## Compatibility considerations

- Generated file.

## Security considerations

- Documentation pipeline only.

## Rollback considerations

- The regenerated row lands in the docs commit and reverts with it.

## Validation plan

- `agent_13` shows the `LogWarningSink` row and `--check` is green (AC-5).

## Completion criteria

- The generated API index lists the published fallback sink (REQ-008; AC-5).

## Out of Scope

- the manifest entry (sibling procedure 12) and every source file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Review the regenerated agent_13 row and run --check | Pending | — | — | REQ-008; commit 2; Plan step 4 |
| 2 | Record the reviewed outcome | Pending | — | — | AC-5 |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
