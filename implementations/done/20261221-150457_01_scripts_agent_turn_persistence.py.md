## Goal

Call `self.session.mark_degraded()` in `rollback_partial_turn`'s failing-compensation branch (REQ-001: the REQ-004 degraded consequence on both entry points) and define the `True` value for a failed compensation in the method docstring (REQ-002: attempted semantics documented, not redefined).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261221-103723_sessrev002_compensation-failure-degraded-flag.md`. One file is modified: this module, one branch of `rollback_partial_turn` plus its docstring.

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `rollback_partial_turn` is `scripts/agent/turn_persistence.py:329-348` (corrected in this cycle; the plan-time citation `329-349` was past end); the `except sqlite3.Error` branch at `:341-344` only logs; `_fail_from_error` mirror site `:317-318` confirmed.
- `mark_degraded()` is a plain state setter and cannot itself fail on this path (`scripts/agent/session.py:98`, plan Assumption, re-verified).
- UNK-01 (Needs confirmation, non-blocking, recommended: keep the boolean as attempted semantics): the recommended reading is recorded here; pending the owner. The distinguishing signal for a failed attempt is the degraded state plus the error log, not the audit field.

## Design decisions

- Add the `mark_degraded()` call inside the existing `except sqlite3.Error` branch, mirroring `_fail_from_error` (`:317-318`), so both entry points enforce the same documented REQ-004 consequence.
- Keep the boolean return contract; the docstring defines what `True` means when the compensation failed (attempted; DB may retain partial rows; session degraded).

## Alternatives considered

- Returning `CompensationStatus` from `rollback_partial_turn`: rejected by the Plan — it would change the caller's `was_compensated = bool(compensated)` derivation (`scripts/agent/orchestrator.py:219`) and the audit value silently, which the issue's instruction forbids.

## Implementation
### Target file
`scripts/agent/turn_persistence.py`

### Procedure

In the `except sqlite3.Error` branch (`:341-344`), add `self.session.mark_degraded()` alongside the existing error log. Extend the method docstring with the failed-compensation semantics of `True`. No change to `_compensate`, the `finally` restore, the `_write_committed` early return, or `_fail_from_error`.

### Method

One statement added to the branch; the docstring sentence added to the existing Returns paragraph.

### Details

- No new exception type is raised on this path; the `finally` memory restore and undo-floor reset stay as is (REQ-003).

## Compatibility considerations

- The caller mapping at `scripts/agent/orchestrator.py:217,219` is unchanged; existing audit assertions `was_compensated == "true"` (`tests/agent/test_orchestrator.py:1683,1711`) stay green (REQ-005).
- Newly engaging the degraded flag makes the turn-entry gate (`scripts/agent/repl_input_loop.py:448`) refuse the next turn after a failed compensation — the documented invariant; accepted.

## Security considerations

- N/A: no trust boundary or config change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| New case | `uv run pytest tests/agent/test_turn_persistence.py` | Degraded set, `True` return, memory restored |
| Regression | `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_repl_error_handling.py` | No regression in modules that exercise the file per the consumer scan |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding |

## Completion criteria

- With compensation failing inside `rollback_partial_turn`, `session.is_degraded` is `True` and the docstring states the `True` semantics (REQ-001, REQ-002, AC-1, AC-2).

## Out of Scope

- `_compensate` internals, the `finally` restore, the early return, `_fail_from_error`; the orchestrator `except BaseException` branch code; the test row (row 2); degraded-flag lifecycle beyond this site.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Add the `mark_degraded()` call and the docstring semantics per Procedure (REQ-001, REQ-002) | Completed | 20261221-164035 | 20261221-164035 | Files changed: `scripts/agent/turn_persistence.py` (one `self.session.mark_degraded()` added inside the `except sqlite3.Error` branch, before the error log; one sentence added to the Returns paragraph of the `rollback_partial_turn` docstring). Full re-verification at HEAD `86f287e75` confirmed all branch/mirror citations accurate (`:329-348`, `:341-344`, mirror `:317-318`, `session.py:98`). UNK-01 executed per the recorded recommended proposal (keep the boolean, attempted semantics). `_compensate`, the `finally` restore, the early return, `_fail_from_error` unchanged (REQ-003). |
| 3 | Run the validation sequence including this document's gates (AC-5) | Completed | 20261221-164035 | 20261221-164910 | Gates fast mode Pass (ruff format/check, mypy, docstrings, module size, mock patch targets, reference table, ADR checks). Targeted run green: `tests/agent/test_turn_persistence.py` + `tests/agent/test_repl_error_handling.py` 31 passed; existing `was_compensated == "true"` pins unaffected (REQ-005). New case lands via document 02. End-of-batch full suite: 20237 passed, 1 skipped; diff-cover 100% on changed lines. |
| 5 | Documentation update per `docs/00_index.md` task-scope mapping | Completed | 20261221-164035 | 20261221-164035 | N/A: no docs/00_index.md task-scope mapping for `scripts/agent/turn_persistence.py` |
| 6 | Validate documentation | Completed | 20261221-164035 | 20261221-164035 | N/A: no documentation changes to validate |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: `issues/20261221-012932_sessrev002_compensation-failure-degraded-flag.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-103723_sessrev002_compensation-failure-degraded-flag.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-150457
- **Related target files**: `scripts/agent/turn_persistence.py`
