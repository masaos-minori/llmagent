## Goal

Remove the dead per-session state: the `stat_latency` field and its entry in the per-session reset, keeping the declaration rule true for the fields that remain (REQ-002, on the recommended removal branch recorded 2026-12-20 per the operator instruction, UNK-01 open with the owner).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this module, two lines (field `:287` and reset entry `:307`).

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: comment `:286`, field `:287`, declaration rule `:299-300`, reset entry `:307`; `grep -rn "stat_latency" scripts/` reports 4 hits, the two writes here plus the consumer reads at `scripts/agent/commands/cmd_config_stats.py:98` and `scripts/agent/session_persister.py:208`, which the same pass removes (rows 3 and 4).
- Module 22666 B, shrinking; no row in `tools/check_module_size_baseline.txt`, so no baseline change.
- The producer decision is recorded as the recommended removal branch (plan step 1, In Progress); the owner may override to the producer branch, which reopens REQ-002 and this row.
- No test pins the field itself; the affected test rows only assign the mapping as fixture state and are covered by their own documents in the same pass.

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
| 2 | Remove the field and its reset entry per Procedure (REQ-002) | Pending | — | — | Runs only on the recorded branch |
| 9 | Run the validation sequence including this document's gates (REQ-002, REQ-008) | Pending | — | — | Runs at the landing commit with the whole pass |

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
