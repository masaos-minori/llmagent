## Goal

Make the rag_pipeline served path gate exactly once: remove the `__main__` direct gate call and let `_lifespan` consult the execution record, keeping the `SystemExit`→`RuntimeError` conversion only for a first gate run inside the lifespan (REQ-001, exactly one gate execution per process; REQ-003, per-route failure surfaces preserved).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `mark_posture_gate_run` and `posture_gate_has_run` come from document 01 of this Plan (same pass, earlier `seq`).
- The served route's failure shape changes from `RuntimeError` to `SystemExit` because `run_http` now runs the gate first — recorded as an outcome aligning with the landed mcp001 contract (Plan Background), not a regression.

## Design decisions

- The lifespan guard uses the module's own real name `mcp_servers.rag_pipeline.rag_pipeline_server` as the record key — the same value `_enforce_startup_posture_gate` registers via `sys.modules.setdefault` (`scripts/mcp_servers/server.py:322`) — and consults it only: the lifespan never writes the record, because the plan pin invariant (Plan Compatibility row `test_rag_pipeline_lifespan.py:146-159`) is that the record is written only by the launch-path gate in `run_http`. On the served route `run_http` gates and records first, then the lifespan skips.
- Corrected at Step 4 of this cycle (Step 3b recheck): an earlier draft had `_lifespan` mark the record after a successful first run; that broke the lifespan pins because a successful lifespan start in the same pytest process left a record the failed-posture tests then skipped. Consult-only lifespan keeps every pin green without edit and still gates the served path exactly once (`run_http` first in every process where `run_http` runs).

## Alternatives considered
N/A: removing the lifespan gate entirely is rejected in the Plan (owner decision: lifespan-only routes must still gate).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
Delete the `__main__` direct gate call at `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:371` and make the lifespan gate call record-aware at `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:117`.

### Method
- Extend the existing import at `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:26` with `posture_gate_has_run`.
- In `_lifespan`, skip the gate call when `posture_gate_has_run` reports this module; on a first run keep the existing `try`/`except SystemExit` conversion unchanged. `_lifespan` does not write the record (Step 4 correction above).

### Details
- The `__main__` block keeps its shape apart from the deleted line: server construction and `server.run_http()` stay; `run_http` gates once through `_enforce_startup_posture_gate` (`scripts/mcp_servers/server.py:293-323`).
- The wrapper `_enforce_posture_gate` definition stays (health-posture pins call it directly).

## Compatibility considerations

- The lifespan-conversion pin `tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py:146-159` stays green without edit: no `run_http` runs in that process and `_lifespan` never writes the record, so the record is empty and the conversion path is unchanged (REQ-003).
- The repeated direct wrapper pins `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py:177` `:215` bypass the record and stay green (REQ-002).

## Security considerations
N/A: gate content and posture semantics are untouched; the record holds module names only (REQ-002).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` — conversion and direct pins green (Plan Validation plan row 4).
- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` — the rag served-path counting test from document 13.
- `uv run python tools/run_validation_gates.py` (fast mode) for the changed file.

## Completion criteria

- `python -m mcp_servers.rag_pipeline.rag_pipeline_server` gates exactly once (via `run_http`, `SystemExit` surface), the TestClient route still refuses a failed posture with the `RuntimeError` conversion, and both pin modules pass without edit.

## Out of Scope

- The record helpers (document 01), the launch-path consumer pair (document 02), and the counting tests (document 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-114229 | 20261222-114303 | Files: scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py Step 3b correction (found via Step 4): draft had _lifespan mark the record; that broke the lifespan/health pins (successful lifespan start in same pytest process leaked the record). Corrected doc to consult-only lifespan; record written only by the run_http gate (Plan rows 51/52/70 invariant). Files: scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-121857 | 20261222-121857 | No test-file change in this document Targeted run: lifespan+health+start_path 55 passed with -p no:randomly (fixed order). start_path under random order still leaks shell/mdq records from validated-posture tests until document 13 clear_gate_record fixture lands (batch interim, recorded in doc 02 Notes). Full suite deferred to batch end. |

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
- **Requirement ID**: REQ-001 (exactly one gate execution per process), REQ-003 (per-route failure surfaces preserved)
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101000
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
