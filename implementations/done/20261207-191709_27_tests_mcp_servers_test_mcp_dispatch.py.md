## Goal
Assert that the dispatch gate reports the shared codes for the static prerequisite states, so the executed-call decision and the health report state one result for one state (REQ-006, REQ-008, AC-6, AC-8).

## Scope
**Release unit**: readiness derivation

The pin for the dispatch boundary, which serves all ten servers. The cases assert the reported code for each prerequisite state; the dedup and audit refusal pins keep their existing codes.

## Assumptions
- `tests/mcp_servers/test_mcp_dispatch.py` pins the dedup and audit refusal outcomes for the dispatch boundary; the existing cases pass unchanged, so only the prerequisite-code assertions are added.
- `tests/mcp_servers` is not a taxonomy-classified area (`tools/check_test_taxonomy.py:69`) and this module has no baseline entry, so `tools/check_test_taxonomy.py` reports nothing for it; no marker is added.
- The codes for the dedup and audit states stay in the registry `scripts/audit_store/events.py` (`dedup_store_error`, `database_unavailable`, `dependency_unreachable`), which this row does not extend (`REQ-013`, AC-12).
- The audit-failure code naming condition recorded in the frozen shellmcp002 and shellmcp003 Blocker Logs is not resolved here; the cases assert the codes those Plans define.
- No dispatch outcome changes for a non-shell server, so the existing outcome pins are the guard for that statement (plan Risk).
- Adversarial verification against the current source, recorded 2026-12-10: plan row 13 has landed. The boundary reads no per-server module; the two names it can decide are `dedup_readiness` and `audit_writer_readiness`, each from an observed boolean through `_gate_prerequisite()`, and the reported value is `code_for_reason_code()` resolving the derivation's code, the mechanism `scripts/mcp_servers/dispatch.py` already uses (`_failed_row_code`). The per-state cases assert this landed shape; no source change is made by this row.
- Shape decision recorded 2026-12-10 (owner-confirmed, assertion shape amended): the per-state case asserts the resolved code, `code_for_reason_code()` applied to the code the derivation carries for the state, not the raw code; the gate codes (`capability_unavailable`, `ok`) are not named by the resolver table, so the resolved value is the resolver's fallback, and the registry codes (`dedup_store_error`) are not vocabulary members, which is why they stay on the refusal path unchanged (AC-12).
- Shape decision recorded 2026-12-10 (AC-6, delegation-pin shape): the sentinel patch of `derive_readiness()` in the dispatch module namespace, built through the contract and disagreeing with what the observed boolean would decide by a local comparison, proves the boundary calls the derivation; the comparison case proves the decision equals the route for the same observation. For the dedup gate the sentinel flips to proven on the path that always supplies unproven, proving the refusal is the derivation's decision.
- Finding recorded 2026-12-10: the boundary's boolean observation cannot produce a WARNING input, so the degraded state is asserted at the derivation boundary as what the contract states for a contract-shaped result, not as a dispatch observation.
- Finding recorded 2026-12-10: mypy reports two errors on unchanged lines of the checked set — `tests/conftest.py` (the pre-existing overloaded-which assignment, already recorded by plan row 14) and `tests/mcp_servers/test_mcp_dispatch.py` (a parametrized `outcome` str passed to a `Literal` field). The added lines are mypy-clean, so these findings are out of this row's scope.

## Design decisions
- Assert the code, not the message, because AC-8 compares codes across the four readers, and a message assertion would not be comparable with the health and display pins.
- Keep the typed refusal path as the assertion target, because the gate decision is captured for the audit through the existing typed start state, and a new outcome would change behavior for every server.

## Alternatives considered
- Assert the dispatch decision through a shell-specific branch: rejected, because the module is shared and a branch would create a second decision path, which is the hazard the plan Risk names.
- Assert the counts at the dispatch boundary: rejected, because counts are reported by the health path (plan row 8), and the cross-reader agreement over counts is asserted by plan row 28.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_dispatch.py`
### Procedure
1. Add one case per prerequisite state asserting the code plan row 1 declares for that state on the typed refusal at `scripts/mcp_servers/dispatch.py:120` and the dedup refusal path (lines 320-345) (AC-8).
2. Keep the dedup and audit refusal outcomes pinned with their existing registry codes (AC-12).
3. Add the case that the gate decision comes from `derive_readiness()` (new, plan row 2) rather than a local comparison (AC-6).
4. Keep every existing outcome pin passing unchanged, including the pins for the other servers.
5. Name `REQ-006` and `REQ-008` in each new case.

### Method
New cases in an existing module; no marker, no baseline entry, no fixture change.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: this row is the test row for plan row 13; the cross-reader agreement is plan row 28 and carries its own document.

## Compatibility considerations
- Depends on plan rows 1, 2, and 13 landing in plan order.
- `scripts/mcp_servers/dedup_gate.py` and `scripts/shared/mcp_dedup.py` are read through their existing interfaces, so the dedup pins are unaffected.
- The cross-reader agreement is asserted by plan row 28 in the same unit.

## Security considerations
- Codes only, so a dispatch report cannot carry a path or a user name (AC-5).
- The gate stays fail-closed for a prerequisite that cannot be proven (AC-8).

## Rollback considerations
N/A: remove the added cases; the existing pins are unchanged.

## Validation plan
- `uv run ruff check tests/mcp_servers/test_mcp_dispatch.py`, `uv run mypy tests/mcp_servers/test_mcp_dispatch.py`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q` (plan Validation plan).
- Cross-reader agreement: `uv run pytest tests/mcp_servers/shell/test_readiness_agreement.py -q` (plan row 28).
- `uv run python tools/check_test_taxonomy.py` (no findings, no baseline entry added).

## Completion criteria
- Dispatch reports the shared codes for each prerequisite state and agrees with the other three readers (AC-6, AC-8).
- No dispatch outcome changes for a non-shell server (plan Risk).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- The outcome mapping and intent semantics owned by the frozen shellmcp002 Plan.
- The audit event content owned by the frozen shellmcp003 Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Depends on plan rows 1, 2, and 13. Test row; no source change: plan row 13 landed. Assertion shape amended to the resolved code (owner-confirmed): the reported value is code_for_reason_code() applied to the derivation code; gate codes are unnamed by the table so the resolved value is the fallback. Delegation-pin shape: sentinel patch of derive_readiness() in the dispatch namespace, built through the contract, disagreeing with the observed-boolean decision, for audit and dedup; comparison cases prove equality for the same observation. Degraded state asserted as the contract reading, recorded as a finding (boolean observation cannot yield WARNING). |
| 2 | Add or update tests per Validation plan | Completed | — | — | This row is the test row for plan row 13. This row is the test row for plan row 13: 198 collected cases (191 before the row), 5 test functions added (3 parametrized). Dedup and audit refusal pins pass unchanged with their registry codes (AC-12), including the non-shell outcome pins; each new case names REQ-006 and REQ-008. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit; validation runs with plan rows 17-26 and 28. . Targeted run: 198 passed. ruff format/check pass, check_test_taxonomy no findings, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale). mypy: added lines clean; two errors on unchanged lines recorded as out-of-scope findings (tests/conftest.py pre-existing overload, already recorded by plan row 14; the parametrized outcome str finding in test_mcp_dispatch.py). End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Codes are enumerated by plan row 31. N/A: no documentation row matched the scope of this procedure; codes are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-006, REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`
