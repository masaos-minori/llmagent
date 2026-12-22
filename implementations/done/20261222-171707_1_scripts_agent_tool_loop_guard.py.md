## Goal
Give `ToolLoopGuard` the round-scoped fact "a scan tripped during this round" and a reader that maps it to the stop reason: `begin_round()` (new), `mark_fired()` (new), `round_stop_reason()` (new) (REQ-001; REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- UNK-02 proceeds with the Plan's recommendation: the guard owns the flag; the runner sets it at its two break sites (document 2).
- Adversarial correction recorded in the Plan (Step 3a): one guard serves every round of a turn and the empty counts reset on success (`scripts/agent/tool_loop_guard.py:222-228`), so the flag is cleared at each round start, not only at construction.
- UNK-01 proceeds with `ROUND_NOT_COMPLETED` for a round without a trip; no `ToolCallStopReason` member or stop text changes.
- `agent.tool_enums` imports only `enum`, so importing `ToolCallStopReason` at runtime adds a same-package leaf edge and no cycle.

## Design decisions
- `scan_empty_result_repeat()` stays a pure scan that records nothing; the flag is set by the caller at the trip sites, never inside the scan, so `check_empty_result_repeat` and the hint ordering are unchanged.
- The flag is instance state initialized false in `__init__`, cleared by `begin_round()`.

## Alternatives considered
- A runner-local flag (UNK-02 override): drops this row but moves the trip fact away from the guard that detects it; not chosen.

## Implementation
### Target file
`scripts/agent/tool_loop_guard.py`

### Procedure
- Add `from agent.tool_enums import ToolCallStopReason` to the runtime imports.
- In `ToolLoopGuard.__init__` add `self._round_fired: bool = False` next to the other per-turn state.
- Add three methods taking only `self`: `begin_round` (new) returns `None` and clears the flag, `mark_fired` (new) returns `None` and sets it, and `round_stop_reason` (new) returns a `ToolCallStopReason` and returns `GUARD_STOP` when it is set and `ROUND_NOT_COMPLETED` otherwise; one-line docstrings, placed after `scan_empty_result_repeat`.

### Method
- Do not touch `scan_empty_result_repeat`, `check_empty_result_repeat`, or `record_tool_result`.

### Details
- The reader's docstring states the derivation: guard text when a scan tripped this round, round-not-completed otherwise; it is the single place the runner reads the reason from.

## Compatibility considerations
N/A: additive instance state and three new methods; no existing caller or test reads guard state shape.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_loop_guard.py tests/agent/test_tool_result_pairing.py tests/agent/test_tool_round_completion.py -q` (unchanged, must pass); the new behavior is covered by the tests of document 2.
- `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` together with document 2.

## Completion criteria
- The three methods exist, the flag defaults false and is cleared by `begin_round()`, the reader returns the guard text only after `mark_fired()`, and the scan still records nothing (AC-1).

## Out of Scope
- The runner call sites and tests (document 2), the stop-reason members and texts, and guard thresholds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the round-scoped activation flag with `begin_round()`, `mark_fired()`, and `round_stop_reason()` (all new) | Completed | 20261222-215755 | 20261222-215755 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Run the validation sequence (`rules/toolchain.md`): guard, pairing, and round-completion tests unchanged, ruff, mypy, lint-imports, fast gates | Completed | 20261222-215755 | 20261222-215755 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: `REQ-001` (round-scoped activation fact), `REQ-002` (derived reason reader), `REQ-005` (static checks)
- **Source issue**: issues/20261221-025652_mcpcallrev004_always-guard-stop-reason.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-111717_mcpcallrev004_always-guard-stop-reason.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-171707
- **Related target files**: `scripts/agent/tool_loop_guard.py`
