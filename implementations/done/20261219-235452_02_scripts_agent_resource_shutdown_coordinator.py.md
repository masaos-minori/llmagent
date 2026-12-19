## Goal

- Rewrite the constants-block comments of `scripts/agent/resource_shutdown_coordinator.py` so each fallback constant names the construction path it serves, recording the keep decision for the shutdown-timeout and settle-timeout fallbacks (REQ-002: the keep decision names the construction path each constant serves).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: the two comment lines above `_SHUTDOWN_TIMEOUT_S` and `_SETTLE_TIMEOUT_S` in `scripts/agent/resource_shutdown_coordinator.py`.
- **Out-of-Scope**: the constants themselves, both read sites (`_SHUTDOWN_TIMEOUT_S` in the sequence start, `_SETTLE_TIMEOUT_S` in `_settle_seconds`), and every other comment in the file.

## Assumptions

- Repository evidence (verified again in this cycle): `AgentREPL.__init__` always supplies a budget (`scripts/agent/repl.py:103-105`), so a production coordinator never reads `_SHUTDOWN_TIMEOUT_S`; the budget-less constructions are the test fixtures (for example `tests/agent/test_resource_shutdown_coordinator.py`). The config path validates `shutdown_settle_seconds` (`scripts/agent/config_builders.py` through `_get_or_default(..., _get_float, 10.0)`; `scripts/agent/services/typed_validators.py` `_get_float` rejects bools and strings), so `_SETTLE_TIMEOUT_S` is a guard for non-config `AgentConfig` constructions.
- The Plan's `rg -n "_SHUTDOWN_TIMEOUT_S" docs/` no-match claim was re-run in this cycle and still returns no match; `rg -n "_SETTLE_TIMEOUT_S" docs/` likewise returns no match.
- The overlap on this file with the other replrev Plans does not reach it: replrev001 and replrev002 target `scripts/agent/repl_input_loop.py` only; the sibling Plans' `check_plan_target_overlaps.py` findings do not name this file.

## Design decisions

- Comment-only change: the constants keep their values and both read sites stay, because the deletion follow-ups in the Plan's Unknowns are separate Issues; the comment rewrite is what turns the unevaluated branch into a recorded decision (Plan Design).

## Alternatives considered

- Deleting `_SHUTDOWN_TIMEOUT_S` and making `budget` required: rejected by the Plan's keep decision; the Plan's UNK-003 resolution records that a required `budget` is a separate follow-up that also touches the loop and seven test constructions.

## Implementation
### Target file
`scripts/agent/resource_shutdown_coordinator.py`

### Procedure
1. Replace the two-line comment above `_SHUTDOWN_TIMEOUT_S` so it names both construction paths: `AgentREPL.__init__` always supplies a budget (so production never reads this), and budget-less constructions (the test fixtures and any future non-REPL caller) get this as the bound every blocking step receives.
2. Replace the one-line comment above `_SETTLE_TIMEOUT_S` so it names its guarded path: the config path validates `shutdown_settle_seconds` (`config_builders` via `typed_validators._get_float`, default 10.0), so this constant only guards non-config `AgentConfig` constructions; keep the value `10.0`.

### Method
- Two comment replacements in the constants block; no code line changes.

### Details
- The current comments already describe the fallback roles (a pre-budget remark and a not-a-number fallback); the rewrite adds the construction-path names the Plan's REQ-002 requires without changing their meaning.
- Do not restate the constant values in the comments (the literals carry them); do not name line numbers of other files, since the comments must stay stable after edits shift lines.

## Compatibility considerations

- AC-5 (Plan): `rg -n "_SHUTDOWN_TIMEOUT_S|_SETTLE_TIMEOUT_S" scripts/` reports the same constant definitions and read sites as before (comment text is not a read site).
- AC-1 (Plan): the decision statement now exists in the owning module, satisfying item 2 of the Plan's decision table.

## Security considerations

- N/A: comment text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_resource_shutdown_coordinator.py -q` passes unchanged (Plan Phase 4, AC-3/AC-4 pattern for kept paths).
- `uv run python tools/check_compat_shims.py` reports "All checks passed" (AC-3).
- `uv run python tools/detect_stale_references.py` on this document stays clean.

## Completion criteria

- Both constants' comments name the construction path each serves, the constants and read sites are untouched, and the coordinator test module passes unchanged.

## Out of Scope

- Deleting either constant (separate follow-up per the Plan's Unknowns).
- Changing `ShutdownBudget` handling in the sequence start or `_settle_seconds`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the two constants-block comments | Completed | 20261220-082929 | 20261220-082929 | Plan Phase 3 Constants comments rewritten; values 30.0 and 10.0 unchanged |
| 2 | Add or update tests per Validation plan | N/A | — | — | Existing module tests are the behavior lock; comment-only change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-083615 | 20261220-083615 | Plan Phase 4 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The docs sentence for this decision belongs to row 6's document |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (coordinator fallbacks kept with the decision recorded); `REQ-006` (no deletion)
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232936_replrev003_repl-compat-fallbacks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235452
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`
