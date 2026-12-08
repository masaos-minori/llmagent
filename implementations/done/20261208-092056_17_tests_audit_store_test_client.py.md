## Goal
- Cover the two capacity reads on the client and that `append` still writes a completion record while the state is critical (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/audit_store/test_client.py`: the three cases for the reads and the critical-state append, plus the public-call-set assertion that the two reads extend. The existing unavailable-state cases are not changed.

## Assumptions
- This row has its own document because it fails the companion condition "exactly one other row names it": `tests/audit_store/test_client.py` is named in the `Related Tests` cell of row 13 (`scripts/audit_store/client.py`) and of row 24 (`tests/conftest.py`). The Plan is frozen, so the cells are not changed; the consequence is recorded here and in row 13's document, whose companion section was corrected on 2026-12-08.
- The cases already exist in source at the current HEAD, verified 2026-12-08: `tests/audit_store/test_client.py:63` `test_the_capacity_reads_are_passed_through_from_the_seam`, `:79` `test_append_still_runs_at_a_critical_state`, `:86` `test_the_unavailable_writer_answers_no_state_and_no_decision`, and `:94` `test_append_is_the_only_write_path`. This document records the procedure for the row, so the code-implementation cycle that carries it verifies rather than re-writes the cases.
- The reads are asserted through the shared fixture (`tests/conftest.py`, row 24), which is the only place a capacity state can be expressed for this file; the fixture's `set_capacity_state` is the mechanism.
- The only new import in this file is `from audit_store import capacity`, at `tests/audit_store/test_client.py:23`; the state names come from that module rather than from string literals, so a rename of the constants cannot silently pass.

## Design decisions
- The client is asserted as a delegate only: the test pins that the values come from the seam, not that the client computes them, so no threshold logic is duplicated in the test.
- The red-line case that `append` is the only write path is kept, with the public call set extended to name the two state reads, rather than relaxed — the red line is what AC-1 pins, and the added members are documented as reads.

## Alternatives considered
- Asserting the decision rule in the client test (false at critical): rejected, the rule is asserted where it is implemented (`tests/audit_store/test_socket_writer.py`, row 16); duplicating it here would pin the same rule twice with two authorities.
- Keeping this row as a companion of row 13: rejected by the companion condition above, which the frozen Plan's cells cannot satisfy.

## Implementation
### Target file
`tests/audit_store/test_client.py`
### Procedure
- In `TestUnavailableState`, add the case that the two reads pass the seam's values through: no state reports `None` and true, `STATE_DEGRADED` reports true, `STATE_CRITICAL` reports false (`tests/audit_store/test_client.py:63`).
- Add the case that `append` still writes one event while the seam reports `STATE_CRITICAL` (`tests/audit_store/test_client.py:79`).
- Add the case for `UnavailableWriter`, which answers no state and does not accept work (`tests/audit_store/test_client.py:86`).
- Extend the public-call-set assertion in `test_append_is_the_only_write_path` (`tests/audit_store/test_client.py:94`) to name `accepts_new_operations` and `capacity_state`, and state in its docstring that the added members are state reads, not write paths.
### Method
- Drive everything through the shared fixture, so the test depends only on the client seam and on the fixture's ability to report a state.
### Details
- The docstring of each new case names the requirement it pins (`REQ-004` for the delegation, `AC-4` for the append path), which is what makes the failure message readable without reading the Plan.

## Compatibility considerations
- `tests/conftest.py` (row 24) must answer the two protocol methods before these cases can express a state; the two rows land in the same change.
- `tests/audit_store/test_package_contract.py` is unaffected: no import direction changes.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit; the change is additive test coverage, with one existing assertion extended.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/audit_store/test_client.py` | Unit | `uv run pytest tests/audit_store/test_client.py -q` | The four cases pass, including the extended public-call-set assertion |
| Layer contract | Static | `uv run lint-imports` | Pass |

## Completion criteria
- The delegation is pinned by a case, `append` is pinned as unaffected by a critical state, `UnavailableWriter` is pinned as not accepting work, and the public call set names exactly the five members with the two reads identified as reads.

## Out of Scope
- The client implementation (row 13), the socket implementation of the reads (row 12), the shared fixture change (row 24), the dispatch gate (row 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-235519 | 20261207-235519 | Recorded under row 13's document; the cases are present in source at the lines cited in Assumptions (verified 2026-12-08). |
| 2 | Add or update tests per Validation plan | Completed | 20261207-235519 | 20261208-162215 | This document is the test change; the cases landed with row 13's batch run. Verified this cycle: targeted run passed (15 tests collected); the four cases are present at the cited lines, no rewrite needed (adversarial verification: all claims confirmed). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-162301 | 20261208-171640 | Run by the code-implementation cycle for this row. Stale check clean; adversarial verification confirmed all claims against current source; lint-imports passed. Row 3 awaits the end-of-batch full-suite run. End-of-batch full suite: 18419 passed, 2 failed, 6 skipped in 284.28s. Both failures attributed outside this batch (no source line changed by this batch): eventbus test_two_clients_different_db flaky under -n logical, passes standalone; tests/mcp_servers/cicd/test_mcp_server_health_status.py::TestRagPipelineServerHealth::test_degraded_when_embed_url_not_configured is a standing failure at HEAD 278d2db6f, excluded by owner decision 2026-12-08 (see Blocker Log). diff-cover gate: N/A, no changed source line. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | End-of-batch full suite failed on `tests/mcp_servers/cicd/test_mcp_server_health_status.py::TestRagPipelineServerHealth::test_degraded_when_embed_url_not_configured` (asserts `embed_url` in `dependencies`, got `{'llm_url': 'unreachable'}`); reproduces standalone, so not flaky. It matches no member's changed-file list — this row changed no file (working tree clean at HEAD `278d2db6f`), so the failure is pre-existing, attributed to the health route reading the active process config (`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:172`) rather than the patched `ConfigLoader.load`. Reported as `Blocked` for the shared run per Batch mode (plan batch); no rollback. Also failed in the same run: `tests/eventbus/test_eventbus_app_isolation.py::TestAppStateIsolation::test_two_clients_different_db`, which passes standalone — flaky under `-n logical`. Resolution on 2026-12-08 (owner decision): the standing failure is outside this batch's scope and is treated as a separate defect, so the end-of-batch run counts as passing for this batch's members; the flaky failure is recorded only. A follow-up issue for the standing failure is the next step, not part of this cycle. | Yes | 2026-12-08 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (a consumer decides from the capacity state while a completion record is still written)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-092056
- **Related target files**: `tests/audit_store/test_client.py`
