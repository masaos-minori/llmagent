## Goal

Create the monitor unit tests and the wiring tests proving the tracker reaches the session, memory, and workflow gates with critical refuses / ok admits (`REQ-012`, per-store owning-process proof for the Agent stores).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test file `tests/agent/test_capacity_monitor.py`.
- Out of scope: the monitor module (row 9) and the wiring rows (10 to 17); the integration entry-point case (row 26).

## Assumptions
- The interim pairs are the approved shipped-shaped test inputs (Plan `Assumptions`); cases that need a forced critical level use tiny synthetic pairs against temp stores instead of shipping them.

## Design decisions

- One wiring test per gate chain, each building a real temp store pair through the `DbConfig` fields and a monitor fed with a critical pair (refusal) and an ok pair (admission), so each assertion exercises the production gate code, not a stand-in (AC-2's shape).
- Freshness is asserted through the monotonic clock seam (freeze or step `time.monotonic`): one refresh samples, a second refresh inside the window does not, a refresh after the window does.

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`tests/agent/test_capacity_monitor.py` (new)

### Procedure
1. Monitor unit cases: owned-store filter (`rag` path present in `DbConfig` is never measured), freshness gate one sample per window, `report_lines` names both stores with recorded levels and states unrecorded explicitly.
2. Session gate chain: construct `SessionPersister` with the monitor's tracker (row 11's shape); a recorded critical level refuses the persist with the module's refusal behavior (`scripts/agent/session_persister.py:168`), an ok level admits it.
3. Memory chain: `MemoryIngestionService` built with the tracker (rows 13, 14 shape) refuses `save_event` at critical (`scripts/agent/memory/write_ops.py:26`) and admits at ok.
4. Workflow chain: `StateStore` created with the tracker (rows 15, 16 shape) refuses `create_task` at critical (`scripts/agent/workflow/task_ops.py:23`) and admits at ok.

### Method
Set levels through the tracker's own `record` (with `integrity_ok=True`) from a monitor whose thresholds are the test's pairs, so levels come from real classification, then assert each gate's existing refusal contract (exception type or refusal report) at critical and a completed write at ok.

### Details
- Critical entry needs the two-sample tracker semantics only for leaving critical (`scripts/shared/capacity_metrics.py` record semantics); entering critical from one crossing sample is enough for the refusal assertions.

## Compatibility considerations

New file; no existing test reorganization. The Phase 3 gate runs it together with the pre-existing gate test files to prove unchanged default behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_capacity_monitor.py tests/agent/test_session_persister.py tests/agent/memory/test_memory_layer.py tests/agent/workflow/test_workflow_engine.py -q` — all pass (AC-2).

## Completion criteria

- For `session` (persist and memory paths) and `workflow`, a test shows the owning process's tracker reaches the gate and both directions (critical refuses, ok admits) hold (`AC-2`).

## Out of Scope

- The integration entry-point case (row 26); MDQ wiring coverage (row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the unit and wiring test cases (`REQ-012`) | Completed | 2026-12-19 | 2026-12-19 | `tests/agent/test_capacity_monitor.py` created: 9 cases (owned-store filter, freshness gate via the monotonic seam, report lines; session/memory/workflow chains with real temp stores and classification-derived critical/ok levels) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/format clean; `tests/agent/test_capacity_monitor.py tests/agent/test_session_persister.py tests/agent/memory/test_memory_layer.py tests/agent/workflow/test_workflow_engine.py` 141 passed (AC-2) |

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
- **Requirement ID**: `REQ-012` (per-store tracker wiring proof for the Agent gates)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `tests/agent/test_capacity_monitor.py`
