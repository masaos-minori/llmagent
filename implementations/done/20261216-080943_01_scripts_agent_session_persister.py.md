## Goal

- Publish `LogWarningSink` (new) as the single logging-based warning sink, immediately after the `WarningSink` protocol in scripts/agent/session_persister.py (:59-64), so the fallback lives with the consumer that defines the port instead of beside the transition service that happened to construct it (REQ-001).

## Scope

**Release unit**: failing-first tests + sink unification + selection threading + pinned-assertion updates

## Assumptions

- Verified at HEAD 146f02001 (466 lines): `WarningSink(Protocol)` spans :59-64 (its "``CLIView`` satisfies it" note is the :60 docstring); `logger = logging.getLogger(__name__)` is at :49, so the new class logs under `agent.session_persister`; the five `self._view.write_warning` sites are :159, :336, :437, :458, :464 and the masked rows are :245 and :457 (the census's :244/:454).
- The class body is a byte-for-byte move of `_LogWarningSink.write_warning` (`logger.warning("Session finalization: %s", msg)`, scripts/agent/services/session_transition.py:52) - the Plan moves the sink, it does not redesign it (Constraint bullet 1: never raises).
- Commit order is the Plan's Release units: commit 1 (phases 1-3) is the atomic behavior change - the failing-first tests, the new `LogWarningSink` (new), the deleted `_LogWarningSink`, the `for_context` keyword, the threading rows, and the two pinned-assertion updates; intermediate states would either break the pinned call-shape assertions or leave a second sink in place (AC-1/AC-2). Commit 2 (phases 4-5) is the docs rewrite plus the manifest/index regeneration, closed by the gates.
- Verified at HEAD 146f02001 during revalidation (the Plan's census was taken at `e18fd3440`): `WarningSink` protocol at scripts/agent/session_persister.py:59-64 with the module logger at :49 and the five `self._view.write_warning` sites at :159/:336/:437/:458/:464; `_LogWarningSink` at scripts/agent/services/session_transition.py:47-52 with `for_context` at :95-100 (hard-coded sink at :100) and the `agent.session_persister` import at :32; `_finalize_old_session` at :147-178. The replrev009/010 dependencies are recorded Completed in their Plans' Work Items and landed (commits 71f21c3b6, 79a1db1f1): scripts/agent/cli_view.py is now 159 lines with `CLIView` at :23 and its `write_warning` delegation at :137-139, and CliOutputPort.write_warning sits at scripts/agent/commands/output_port.py:200. Collections re-measured: 161 (104 / 19 / 38) for the three named suites.

## Design decisions

- Protocol home (Plan Design decision 1): the Protocol stays with its only consumer; the public fallback ships next to it so the REPL-shutdown path and the transition path import the same type. Moving the Protocol to the command layer would force a services -> commands import (the direction sessrev006 removed).
- Public naming: the new class is public so the manifest pipeline indexes it and both entry points can reference one published type; the private `_LogWarningSink` never was a manifest entry (registry/manifests/agent_api.yaml:1727-1728 today holds only `WarningSink`).

## Alternatives considered

- Keep the fallback in scripts/agent/services/session_transition.py (rejected - AC-1 demands exactly one logging-based sink and the Issue names its home as the protocol's file).
- Make `LogWarningSink` (new) a `WarningSink` subclass (rejected - the Protocol is structural; nominal inheritance would add coupling with no type-checking gain).

## Implementation

### Target file
`scripts/agent/session_persister.py`

### Procedure

1. In commit 1 (Plan phase 3): insert the new class immediately after the `WarningSink` protocol block (after :64), with a compliant imperative docstring stating it is the fallback sink for session-finalization warnings and that it satisfies the `WarningSink` protocol above, and `def write_warning(self, msg: str) -> None:` whose body is the moved `logger.warning("Session finalization: %s", msg)` line.
2. Touch nothing else: the protocol text (:59-64), the five `self._view.write_warning(...)` calls, their message strings, the `format_sqlite_error()` rows (:245, :457), and the `SessionPersister` constructor signature (third parameter stays an injected `WarningSink`) stay byte-identical (REQ-005, AC-4).
3. Run `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` with the sibling rows landed; mypy is the structural-conformance check at both production `SessionPersister(` sites.

### Method

- One new class inserted after the protocol; the file diff is an addition only.

### Details

- AC-1 grep gate: `rg -n "class .*WarningSink" scripts/agent` returns only `WarningSink(Protocol)` and `LogWarningSink` (new) in this file.
- AC-4 grep gate: `rg -n "Session finalization:" scripts/` matches exactly once - inside the new class (today it matches scripts/agent/services/session_transition.py:52).
- Docstring baseline: the new public class adds one entry to the docstring check (`uv run python tools/check_docstrings.py`) - REQ-001's wording satisfies it (Predictable fallout check).

## Compatibility considerations

- Logger-name shift is the only observable delta on the headless path: the message body is byte-identical and now logs under `agent.session_persister`; verified no test or doc pins the old `agent.services.session_transition` logger name for this text (Plan Assumptions).
- No persisted-format change (Persisted schema check: N/A).

## Security considerations

- Warning routing only; the masked `format_sqlite_error()` text is transported unchanged (cliplc009 contract).

## Rollback considerations

- Commit 1 reverts as one unit (with the sibling sink rows).

## Validation plan

- `rg -n "class .*WarningSink" scripts/agent` - only the protocol and the new class (AC-1).
- `git diff -- scripts/agent/session_persister.py` is an addition only (AC-4).

## Completion criteria

- The persistence path has one published logging fallback, declared where its port is declared (REQ-001; AC-1).

## Out of Scope

- the `_LogWarningSink` deletion and `for_context` selection (sibling procedure 02), the handler threading (sibling procedures 03-05), and the conformance sentence in scripts/agent/cli_view.py (sibling procedure 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the public LogWarningSink class after the WarningSink protocol | Completed | — | 2026-12-17 | REQ-001; commit 1; Plan step 3 |
| 2 | Run ruff/mypy with the sibling rows landed | Completed | — | 2026-12-17 | AC-1, AC-4, AC-6 |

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
- **Requirement ID**: REQ-001, REQ-005
- **Source issue**: issues/done/20261214-112930_sessrev012_declare-warning-sink-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-194515_sessrev012_declare-warning-sink-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-080943
- **Related target files**: `scripts/agent/session_persister.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 31e86c8d5 (predecessors confirmed landed: sessrev005/006/007/008 Plans in `plans/done/`, replrev009/010 commits 71f21c3b6/79a1db1f1 ancestors via `git merge-base`): the file is 506 lines, not the census'd 466 - the `WarningSink` protocol sits at :72-76 (census :59-64), the module logger at :49 was exact, the five `self._view.write_warning` sites read :172/:371/:477/:498/:504, and the deterministic diagnostics-save-failure site (`Diagnostics could not be saved: {format_sqlite_error(e)}`) was at :498-499; the constructor's third parameter was the injected `WarningSink` at :140 as pinned.
- Executed in commit eb9469616: `LogWarningSink` inserted immediately after the protocol block (class at :80-88), its body the byte-moved `logger.warning("Session finalization: %s", msg)`; `git diff` for this file shows 11 insertions and 0 deletions - the protocol text, the five calls, their message strings, the `format_sqlite_error()` rows and the constructor signature are byte-identical (REQ-001, REQ-005; AC-4). Accepted consequence recorded during verification: the fallback warning now logs under the `agent.session_persister` logger instead of `agent.services.session_transition`; nothing in `tests/` pins the old logger name - the suite matches message bodies only. Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): session_persister.py 466 -> 506 lines (protocol :59-64 -> :72-76, five `self._view.write_warning` sites :159/:336/:437/:458/:464 -> :172/:371/:477/:498/:504, drive site census :458 -> :498); session_transition.py 223 -> 221 (`for_context` :95-100 -> :93-98, hard-coded sink :100 -> :98; the :47-52 and :32 pins were exact); cmd_session.py call :539 -> :525-527; test_session_transition.py 387 -> 439 (caplog pin :165-178 -> :195-208); test_agent_cmd_session.py 1729 -> 1827 (assertion :400 -> :404); test_conversation_service.py patch :92-94 -> :96-99, assertion :96 -> :101; manifest `WarningSink` entry :1727-1728 -> :1723-1726; agent_10_05 bullet :125 -> :127.
- Gates in the commit: `uv run mypy scripts/agent` green, which is the structural-conformance proof at the production `SessionPersister(` construction; `ruff`/`mypy` green with the sibling rows landed. Full gates Pass at base 31e86c8d5f795553e67f274b3ba9359abf511796 (tests/agent 5789 = the 5787 baseline + the 2 new tests, as the Plan predicted; lint-imports 10 kept / 0 broken; check_test_taxonomy green after the separate debt-fix commit b1402e489 that classified tests/agent/test_session_store_repo.py - pre-existing sessrev003-era gate debt unrelated to this Plan; ruff/mypy/pre-commit/reference-drift green).
