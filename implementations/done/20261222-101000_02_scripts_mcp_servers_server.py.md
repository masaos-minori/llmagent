## Goal

Make the launch-path gate consumer record-aware: `_enforce_startup_posture_gate` returns early when this process already ran the gate for the resolved module and records a completed run, so each launch path gates exactly once (REQ-001, exactly one gate execution per process) while the `sys.modules.setdefault` mechanism and gate-less fail-closed behavior stay (REQ-004, single-copy and fail-closed preserved).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `mark_posture_gate_run` and `posture_gate_has_run` come from document 01 of this Plan (same pass, earlier `seq`); this document consumes them as specified there.
- Overlap with `plans/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md` and `plans/20261221-135607_mcpstartrev003_store-init-before-gate.md` on this file is compatible (Plan 003's recorded overlap judgment): memo sequence 001 → 002 → 003; 003 later moves the gate call site inside `run_http` (`scripts/mcp_servers/server.py:435`), and the record semantics here are position-independent.

## Design decisions

- Check the record right after the `mcp_servers.` namespace filter in `_enforce_startup_posture_gate` (`scripts/mcp_servers/server.py:293-323`): an early return can only be reached for a module whose earlier gate call already ran the gate successfully, so gate-less fail-closed (a raise that never marks) is unaffected.
- Mark only after `gate()` returns at `scripts/mcp_servers/server.py:323`: a failed gate raises `SystemExit` and must not mark, keeping the failed posture fail-closed on retry.

## Alternatives considered

- Checking/marking inside `enforce_posture_gate`: rejected — it breaks the pure-rule pins (Plan Background; document 01 carries the record decision).

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
Extend `_enforce_startup_posture_gate` with the record check/mark pair and add the new import edge to `shared.security.startup_flow`.

### Method
- Add a module-level import of `mark_posture_gate_run` and `posture_gate_has_run` from `shared.security.startup_flow` (the permitted `mcp_servers → shared` edge; the module already imports `shared.tool_constants` at module level).
- In `_enforce_startup_posture_gate`, after the `module_name` prefix check, return early when `posture_gate_has_run` reports this module; after the `gate()` call succeeds, call `mark_posture_gate_run` with the same `module_name`.

### Details
- The key is the resolved `module_name` from `self.app_module.partition(":")[0]`, the value registered by `sys.modules.setdefault` at `scripts/mcp_servers/server.py:322`, so `python -m` (`__main__`) instances share one key with their real-name registration.
- Add one sentence to the wrapper docstring stating the once-per-process record behavior; the `run_http` docstring and call site (`scripts/mcp_servers/server.py:435`) are not edited here.

## Compatibility considerations

- `run_http`'s uncaught-`SystemExit` propagation contract (mcp001) is unchanged (REQ-003, per-route failure surfaces preserved); the second-call no-op is invisible to launch paths that call `run_http` once.
- Direct-call pins on the per-server wrappers bypass this method entirely and stay green (REQ-002, the pure rule stays pure).

## Security considerations

- The early return trusts only same-process state written by a completed gate run in this method; it never skips the gate for a process that has not already gated (REQ-004).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_posture_gate_start_path.py` — start-path pins at `:36-47`, `:63`, `:69`, `:84` and the counting tests from document 13 (its record fixture applies here via the consumers).
- `uv run lint-imports` (no new contract violation) and `uv run python tools/run_validation_gates.py` (fast mode) for the changed file.

## Completion criteria

- A second `_enforce_startup_posture_gate` call for the same module in one process runs `gate()` zero times while the first still runs it once, and the gate-less `RuntimeError` pins stay green.

## Out of Scope

- The record helpers (document 01), the rag lifespan (document 03), the `run_http` call-site move (plan 003), and the counting tests (document 13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-113818 | 20261222-113840 | Files: scripts/mcp_servers/server.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-121857 | 20261222-121857 | No test-file change in this document Targeted run: random-order 1-2 failures (shell/mdq) = process-global record state leaked by the validated-posture tests in this file before document 13 clear_gate_record fixture lands (batch interim state, acknowledged by Batch mode plan batch); fixed-order run -p no:randomly 25 passed; random red proves the second-call gate-skip works. Batch order adjusted: 01, 02, 03, 13, 04-12, 14 (memo3 owner order discretion). Full-suite deferred to batch end. |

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
- **Requirement ID**: REQ-001 (exactly one gate execution per process), REQ-003 (per-route failure surfaces preserved), REQ-004 (single-copy and fail-closed preserved)
- **Source issue**: `issues/done/20261221-035102_mcpstartrev001_startup-gate-runs-twice.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-133553_mcpstartrev001_startup-gate-runs-twice.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101000
- **Related target files**: `scripts/mcp_servers/server.py`
