## Goal
- Make the `last_timings` fixtures of the rag-pipeline MCP service tests use the stage class-name keys that production produces, so no test pins a key vocabulary no production path can emit.

## Priority
Low

## Scope
- **In-Scope**: rename the fixture keys at the three sites in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` and the one assertion that echoes them.
- **Out-of-Scope**: any `scripts/` file (`scripts/rag/stage_lifecycle.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`); the `stage_results` fixtures of the same module; changing production to enum keys (rejected by piprev010 Decision A).
- **Dependencies**: N/A: none open. The origin is piprev010 (stage-name vocabulary), already archived.

## Background
piprev010 kept the class-name vocabulary for stage timings and pinned it in `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` ("the `timings` keys are the class names"). The MCP service test fixture is the recorded residue that still uses enum-style keys.

## Problem
Production writes `self.last_timings[stage.__class__.__name__]` (`scripts/rag/stage_lifecycle.py` line 68; the Issue's cited line 73 is stale), so a real run yields `MqeStage` and `SearchStage`. `test_rag_pipeline_mcp_service.py` sets `{"mqe": 0.1, "search": 0.2}` at line 240, asserts it at line 250, and sets `{"mqe": 0.1}` at line 274. `rag_pipeline_service.py` line 222 passes the dict through unchanged, so the test pins a vocabulary no production path produces.

## Reason for Change
A fixture encoding a nonexistent vocabulary invites a maintainer to copy enum keys for a payload a real run never carries. Test-only change; production behavior cannot change.

## Implementation Intent
Rename the fixture keys to the class names (`{"MqeStage": 0.1, "SearchStage": 0.2}` and `{"MqeStage": 0.1}`) and update the echoing assertion in the same commit.

## Requirements
- `REQ-001`: The three `last_timings` fixture sites use stage class-name keys, and the assertion that echoes them expects the same keys.
- `REQ-002`: No `scripts/` file changes and the `elapsed` payload shape (stage name to seconds) is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Rename the fixture keys and the echoing assertion (modify) | Fixture keys `"mqe"` / `"search"` at lines 240, 250, 274 do not match production class names | `REQ-001`, `REQ-002` / AC-1, AC-2 | `pipeline.last_timings = {"mqe": 0.1, "search": 0.2}` at line 240, assertion at line 250, `{"mqe": 0.1}` at line 274; production key rule at `scripts/rag/stage_lifecycle.py` line 68 (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/stage_lifecycle.py` | Production key rule `stage.__class__.__name__` (line 68) and the class names `MqeStage`, `SearchStage` | `REQ-001` |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Pass-through `elapsed=dict(pipeline.last_timings)` (line 222) | `REQ-002` |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | States the class-name rule the fixture must agree with | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n "last_timings" tests/mcp_servers/rag_pipeline` shows only class-name keys or empty dicts.
- AC-2 (`REQ-001`, `REQ-002`): `uv run pytest tests/mcp_servers/rag_pipeline -q` passes with the same pass count as before the change, and `git diff --stat` lists no `scripts/` file.

## Tests
- `REQ-001`: the module's own `test_run_debug_pipeline` assertion on `result.elapsed` is the regression proof; no new test is added.

## Documentation Impact
N/A: the doc already states the class-name rule for `timings` keys; this change makes the fixture agree with it (`REQ-001`).

## Assumptions
- No other test in `tests/mcp_servers/rag_pipeline` asserts the enum-style keys: `rg -n "last_timings"` shows only the sites above plus empty dicts (checked in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None: the Issue lists no unresolved question and the sites were re-measured | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify | Low: fixture and one assertion in one test module | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (1 test file, no interface or schema change). Consumer scan: no symbol is renamed or removed; only string keys in a test fixture change. Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Rename the fixture keys**
   - [ ] Replace the keys at the three sites and the echoing assertion (`REQ-001`, `REQ-002`; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`)
2. **Phase 2: Verification**
   - [ ] Run `uv run pytest tests/mcp_servers/rag_pipeline -q` and `uv run python tools/run_validation_gates.py`; confirm no `scripts/` change (`REQ-001`, `REQ-002`). No `scripts/` or `config/` file changes, so no deploy step applies.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Unit | `uv run pytest tests/mcp_servers/rag_pipeline -q` | Same pass count as before, all pass |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Static | `uv run python tools/run_validation_gates.py` | No Fail |

## Risks
- **Risk**: another assertion elsewhere echoes the old keys and fails after the rename → **Mitigation**: run the whole `tests/mcp_servers/rag_pipeline` directory before and after, and compare pass counts.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the fixture keys and the echoing assertion | Completed | — | 20261217-151144 |  |
| 2 | Verification | Completed | 20261217-151143 | 20261217-151143 | pytest 272 passed, full suite 19888 passed, gates no Fail, no scripts change |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-150428_01_tests_mcp_servers_rag_pipeline_test_rag_pipeline_mcp_service.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261216-195217_mcpfix001_rag-timings-fixture-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-143815
- **Evidence revision**: 4f028d1cd3950250ee5da8c6219a36526b1ea57b
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; Acceptance Criteria 1 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-002 | Issue Constraints; Acceptance Criteria 2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-150428 -->
