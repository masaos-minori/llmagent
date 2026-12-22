## Goal

Add the per-process posture-gate execution record to the shared gate-rule module so launch paths can gate a server process exactly once (REQ-001, one gate execution per process), without touching the pure gate rule (REQ-002, `enforce_posture_gate` stays pure).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The record is process-global state keyed by the module name `_enforce_startup_posture_gate` resolves (`scripts/mcp_servers/server.py:322`); no production reset API is added — tests clear the record directly (Plan Assumptions).
- Overlap with `plans/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` and `plans/20261221-135607_mcpstartrev003_store-init-before-gate.md` on `scripts/mcp_servers/server.py` is compatible: memo sequence 001 → 002 → 003, and the record semantics are position-independent (recorded in Plan 003's Design overlap judgment).
- The counting-test document (`implementations/20261222-101000_13_tests_mcp_servers_test_posture_gate_start_path.py.md`) exposes a per-test record-clearing fixture reusable by plan 003's later tests; nothing here changes for that.

## Design decisions

- The record lives outside `enforce_posture_gate` (Plan Background correction): memoizing inside the pure rule would break the same-process repeated direct-call pins in the per-server health-posture tests.
- Module-level record of module names plus two additive accessors; no signature changes, no persistence, no cross-process state.

## Alternatives considered

- Memoization inside `enforce_posture_gate`: rejected — the pins at `tests/mcp_servers/git/test_git_health_posture.py:128` then `:149`, `tests/mcp_servers/cicd/test_cicd_health_posture.py:258` then `:308`, and `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py:177` then `:215` call the gate rule repeatedly in one pytest process.

## Implementation
### Target file
`scripts/shared/security/startup_flow.py`

### Procedure
Add the execution record and its two accessors next to the gate rule (`scripts/shared/security/startup_flow.py:241-256`); the gate rule itself is not edited.

### Method
- Module-level record `_POSTURE_GATE_RUNS` (new): a set of module names whose gate has already run in this process.
- `mark_posture_gate_run` (new): records that the gate ran for the given module name.
- `posture_gate_has_run` (new): reports whether the record already holds the given module name.

### Details
- The key is the `module_name` value `sys.modules.setdefault` registers at `scripts/mcp_servers/server.py:322`, so a `python -m` instance registered as `__main__` maps to the same key as its real-name registration (Plan Risks, mitigation 4).
- Docstrings state the contract: the record is consulted only by the launch-path mechanisms (`_enforce_startup_posture_gate` in `scripts/mcp_servers/server.py` and `_lifespan` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`); per-test isolation clears the record in the test fixture.

## Compatibility considerations

- `enforce_posture_gate` body and signature stay unchanged; the ten per-server wrappers and `mdq_security_validation.py` keep importing it as today (Plan Design consumer scan).
- No import change in this module: `startup_flow` imports nothing from `mcp_servers`, so no cycle is created by the new consumer edge (`.importlinter` contract `mcp_servers → shared` at `.importlinter:16`).

## Security considerations

- The record stores module names only — never posture payloads, secrets, or paths; the gate content and fingerprint computation are untouched (REQ-002).

## Rollback considerations

N/A: revert the commit; the record is process-local state with no persistence.

## Validation plan

- `uv run pytest tests/shared/test_security_startup_flow.py` — existing pins stay green (Plan Validation plan row 1).
- `uv run python tools/run_validation_gates.py` (fast mode) for the changed file; `uv run lint-imports` reports no new contract violation.

## Completion criteria

- `mark_posture_gate_run` (new) and `posture_gate_has_run` (new) are importable from `shared.security.startup_flow`, existing pins pass, and `enforce_posture_gate` is unchanged in body and signature.

## Out of Scope

- The launch-path check/mark consumers (`scripts/mcp_servers/server.py`, the rag lifespan) and the counting tests — other documents of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-113451 | 20261222-113451 | Files: scripts/shared/security/startup_flow.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-121857 | 20261222-121857 | No test-file change in this document; helper coverage arrives via the counting-test document |
| 3 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs row is a separate target document |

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
- **Requirement ID**: REQ-001 (exactly one gate execution per process), REQ-002 (the pure gate rule stays pure)
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101000
- **Related target files**: `scripts/shared/security/startup_flow.py`
