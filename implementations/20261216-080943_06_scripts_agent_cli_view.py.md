## Goal

- State the conformance without a new edge: `CLIView`'s class docstring (scripts/agent/cli_view.py:23) gains one sentence saying it satisfies `agent.session_persister.WarningSink` for session-finalization warnings, and the file gains no `agent.session_persister` import (REQ-004).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001 (159 lines, replrev009 landed at commit 71f21c3b6): `class CLIView` is at :23 and `write_warning` is the delegation `self._port.write_warning(msg)` at :137-139; the WriterBase ABC the Plan's census recorded does not exist (grep empty), so the sentence attaches to the collapsed class the replrev009 procedure left behind.
- Docstring-only edit: the Plan adds a sentence to the existing class docstring; nothing in the method bodies changes (AC-3: the diff is docstring-only).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink`, the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- No Protocol import (Plan Design decision 1): importing `WarningSink` here would add a `cli_view -> session_persister` edge for no type-checking gain - mypy checks structural conformance at the `SessionPersister(ctx, store, view)` boundary instead.
- "Every implementer states the protocol" is satisfied by docstrings on the two implementers (`CLIView` here, `LogWarningSink` in sibling procedure 01); `OutputPort`/`CliOutputPort` are not annotated (Constraint bullet 5).

## Alternatives considered

- Inherit from the Protocol for nominal conformance (rejected - adds the edge the Issue forbids).
- Annotate `OutputPort`/`CliOutputPort` instead (rejected - they are the general presentation ports, not the narrow warning sink; the Issue's Out-of-Scope owns them).

## Implementation

### Target file
`scripts/agent/cli_view.py`

### Procedure

1. In commit 1 (Plan phase 3): append one sentence to the `CLIView` class docstring naming the Protocol and the finalization-warning use; add no import.
2. Run the docstring check (`uv run python tools/check_docstrings.py`) and the docs gates with the docs commit's rows.

### Method

- One docstring sentence; zero code changes.

### Details

- AC-3 grep gate: `rg -n "agent.session_persister" scripts/agent/cli_view.py` stays empty; the replrev009 procedure's rows are not re-touched.

## Compatibility considerations

- Docstring only; behavior byte-identical.

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `git diff -- scripts/agent/cli_view.py` is a docstring-only hunk (AC-3).

## Completion criteria

- The CLI implementer states the conformance the type checker already proves (REQ-004; AC-3).

## Out of Scope

- the sink class (sibling procedure 01) and the ports in scripts/agent/commands/output_port.py.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the WarningSink conformance sentence to the CLIView docstring | Pending | — | — | REQ-004; commit 1; Plan step 3 |
| 2 | Confirm no agent.session_persister import is added | Pending | — | — | AC-3 |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `scripts/agent/cli_view.py`
