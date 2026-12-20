## Goal

Remove latency from the persisted-counter list at `:122` while keeping the statement that the field set is defined by the summary builder in code (REQ-004, REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 7 of `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`. One file is modified: this documentation page, one line.

## Assumptions

- Re-verified 2026-12-20 at HEAD `7dd780828`: `:122` lists latency among the persisted counters of `session_summary` and states that the field set is defined by the summary builder in code (checked in Step 3).
- On the recorded branch the builder no longer writes latency_summary (row 4), so the list is false and must drop the name; the field set itself is not restated.

## Design decisions

- Behavior-level edit only; no historical note (REQ-004).

## Alternatives considered

- Keeping the name with a qualifier ("when recorded"): rejected; on the recorded branch nothing is recorded, so the page would still present a counter the system cannot report.

## Implementation
### Target file
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Procedure

Remove "latency," from the persisted-counter list at `:122`; the builder-defined field-set sentence stays. No other line changes.

### Method

Documentation-only edit under the document-quality and consistency gates.

### Details

- The list keeps every other counter it names (REQ-008).

## Compatibility considerations

- The `debug_mode` field and other persisted names on this page are tracked elsewhere in this batch; not touched.

## Security considerations

- N/A: documentation only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Changed page | `uv run python tools/check_docs_consistency.py`; `uv run python tools/run_validation_gates.py` | Pass; no documentation presents latency as a persisted counter |

## Completion criteria

- The page no longer lists latency among the persisted counters (AC-003).

## Out of Scope

- The builder change itself (row 4); row 6; the historical note about `c6354e5ac` (not written).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: the producer decision is recorded at plan level (recommended removal, In Progress, UNK-01 open) | N/A | — | — | N/A: plan-level step |
| 7 | Remove latency from the persisted-counter list at `:122` per Procedure (REQ-004) | Completed | 2026-12-20 | 2026-12-21 | Pin verified at HEAD `7dd780828` and edited: the `session_summary` counter list no longer names latency; the sentence stating that the field set is defined by the summary builder in code is kept, and the field set is not restated. No historical note about the retired recording path |
| 9 | Run the documentation gates for this page (REQ-004) | Completed | 2026-12-21 | 2026-12-21 | `uv run python tools/check_docs_consistency.py --domain agent` Pass; `uv run python tools/run_validation_gates.py` Pass. Coverage gate for this row alone is `N/A: documentation-only change; replaced by run_validation_gates.py` (the whole pass included `scripts/` changes, so the coverage run executed once for the pass) |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/20261220-115805_cmdrev011_latency-stats-no-producer.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-141553_cmdrev011_latency-stats-no-producer.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-213855
- **Related target files**: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
