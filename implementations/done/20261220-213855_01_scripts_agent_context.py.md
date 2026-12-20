## Goal

Remove the dead per-session state: the `stat_latency` field and its entry in the per-session reset, keeping the declaration rule true for the fields that remain (REQ-002, on the recommended removal branch recorded 2026-12-20 per the operator instruction, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this module, two lines (field `:287` and reset entry `:307`).

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: comment `:286`, field `:287`, declaration rule `:299-300`, reset entry `:307`; `grep -rn "stat_latency" scripts/` reports 4 hits, the two writes here plus the consumer reads at `scripts/agent/commands/cmd_config_stats.py:98` and `scripts/agent/session_persister.py:208`, which the same pass removes (rows 3 and 4).
- Module 22666 B, shrinking; no row in `tools/check_module_size_baseline.txt`, so no baseline change.
- The producer decision is recorded as the recommended removal branch (plan step 1, In Progress); the owner may override to the producer branch, which reopens REQ-002 and this row.
- Corrected 2026-12-21 (Step 3a, full verification at HEAD `7dd780828`): the recorded claim that no test pins the field itself was false. Pins that read the field exist in two files outside the plan's frozen target table: `tests/agent/services/test_conversation_service.py` fixture kwarg `:34` and test_resets_stat_latency_to_empty_dict `:87-90` (asserts the reset entry), and `tests/agent/services/test_session_transition.py` fixture kwarg `:73`, `_state_of` `:114`, `_seed_all_stats` `:130`, `_assert_stats_fresh` `:143`, and the case assertion `:170`. The operator decided 2026-12-21 that these pins move in the same pass, so the two service files are executed as an extension of this row.
- Name-level counts that include the field in `tests/agent/services/test_session_transition.py` (`nine RuntimeStats counters` `:125`, test_all_nine_stat_fields_are_fresh_after_load `:327` with its docstring `:330`, test_all_nine_stat_fields_are_fresh_after_clear_new `:435` with its docstring `:438`) count eight after the removal and are renamed (REQ-005).
- Unlisted fixture assignments, covered as REQ-006 pins by the same decision, were removed at `tests/agent/test_capacity_monitor.py:126`, `tests/agent/test_repl_error_handling.py:37`, `tests/agent/test_orchestrator_bg_failure_threshold.py:36`.

## Design decisions

- Execute the recommended branch (Decision D2): remove the field together with its consumers; not deletion-first alone, the whole surface goes in one change so no consumer points at removed state.

## Alternatives considered

- Keep the field as dead state (UNK-03): rejected, the declaration rule at `:299-300` would then reset a field for no reason.
- Implement a producer: rejected on the recommended branch; the issue forbids a new timing mechanism.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure

Remove the comment at `:286` and the field at `:287`, and remove the `self.stat_latency = {}` entry at `:307` from the per-session reset method. No other field or line changes; the reset method must still cover every remaining field per the declaration rule.

### Method

Field deletion; consumers go in the same pass, so no remaining reader can reference the removed field.

### Details

- The declaration rule at `:299-300` stays as written; it applies to the fields that remain.

## Compatibility considerations

- 56 importers read the module, but none of the remaining code names the field after this pass; tests that construct the stats fixture must change in the same commit (rows 12, 13, 14, 15 and the companion of row 3).

## Security considerations

- N/A: field removal only.

## Rollback considerations

- N/A: revert the commit; the whole latency surface lands in one pass.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| No remaining reference | `grep -rn "stat_latency" scripts/` | No hits |
| Reset contract | `uv run pytest tests/integration/test_capacity_policy_invariant.py tests/agent/test_repl.py tests/agent/test_orchestrator.py tests/integration/test_orchestrator_integration.py` | Pass after the fixture rows change in the same pass |
| Service pins added by the 2026-12-21 correction | `uv run pytest tests/agent/services/test_conversation_service.py tests/agent/services/test_session_transition.py` | Pass after the fixture kwargs and the latency reset assertions move in the same pass |
| Gates | `uv run python tools/run_validation_gates.py` | Pass; no new lint or type-check findings |

## Completion criteria

- The field and its reset entry no longer exist (AC-002).
- The declaration rule stays true for the fields that remain (REQ-002).

## Out of Scope

- The consumer removals (rows 2, 3, 4) and the fixture updates (test rows); the producer decision itself (plan step 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 2 | Remove the field and its reset entry per Procedure (REQ-002) | Completed | 2026-12-20 | 2026-12-21 | Landed at the pass commit (`scripts/agent/context.py`: comment `:286` and field `:287`, reset entry `:307` removed at HEAD `7dd780828`, module 22503 B at landing, below the gate, no baseline row). Pins moved in the same commit: rows 12, 13, 14, 15 plus the two service files added by the Step 3a correction (`tests/agent/services/test_conversation_service.py` `:34` kwarg and the test_resets_stat_latency_to_empty_dict case `:87-90`; `tests/agent/services/test_session_transition.py` `:73` kwarg, `:114`, `:130`, `:143`, `:170`, and the `nine`→`eight` renames at `:125`, `:327`/`:330`, `:435`/`:438`) and the unlisted fixture assignments `tests/agent/test_capacity_monitor.py:126`, `tests/agent/test_repl_error_handling.py:37`, `tests/agent/test_orchestrator_bg_failure_threshold.py:36` per the operator decision of 2026-12-21 |
| 9 | Run the validation sequence including this document's gates (REQ-002, REQ-008) | Completed | 2026-12-21 | 2026-12-21 | `grep -rn "stat_latency" scripts/` reports no hit; targeted run green, full filtered suite green after the service pins moved (the suite was 14 failed and 26 errors before the move); gates pass at the landing commit (ruff format and check, mypy, `uv run lint-imports` 10 kept 0 broken, `diff-cover --fail-under 90`); ADR-cited capacity-policy case `docs/10_adr/adr_01_index.md:234` stays green (9 passed) |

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
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `scripts/agent/context.py`
