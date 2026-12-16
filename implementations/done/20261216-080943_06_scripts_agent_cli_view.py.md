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
| 1 | Add the WarningSink conformance sentence to the CLIView docstring | Completed | — | 2026-12-17 | REQ-004; commit 1; Plan step 3 |
| 2 | Confirm no agent.session_persister import is added | Completed | — | 2026-12-17 | AC-3 |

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
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5: the replrev009/010 dependency held (71f21c3b6/79a1db1f1 are ancestors, verified by `git merge-base`) - the file is 159 lines with `CLIView` at :23 and the `write_warning` delegation at :137-139, both exact pins.
- Executed in commit eb9469616: the class docstring gained the one sentence "It satisfies ``agent.session_persister.WarningSink`` for session-finalization warnings." and the file gained no import - `git diff` is docstring-only (REQ-004, the no-new-edge AC-4 check). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `uv run python tools/check_docstrings.py` reports "OK - no new violations (252 grandfathered in the baseline)". Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
