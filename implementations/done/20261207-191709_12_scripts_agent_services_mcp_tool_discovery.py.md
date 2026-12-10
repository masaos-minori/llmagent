## Goal
Make the discovery gates read the shared derivation for the unavailable-server and required-capability decisions, while keeping the default exclusion of a disabled tool exactly as it is implemented today (REQ-008, AC-7, AC-8).

## Scope
**Release unit**: readiness derivation

The gate is the LLM-visibility decision point. The change is what the gate reads, not what it excludes.

## Assumptions
- `scripts/agent/services/mcp_tool_discovery.py` builds `unavailable_keys` and lines 305-345 decide the required-capability proof by comparing capability states directly; both read `derive_readiness()` (plan row 2) after this row.
- Adversarial verification against the current source, recorded 2026-12-10: the row is already landed at the current revision. The two decision points read the shared route through `classify_capabilities()` (`scripts/agent/services/mcp_health.py`), which calls `readiness_from_report()`; no local capability comparison remains in this module. The `unavailable_keys` construction holds no capability comparison at all: `unreachable` is fetch failure and the audit refusal reads the contract field only, which is the `REQ-010` shape. The green-gate path reads the posture's own `ready`/`validated` flags, which is the failure-classification path, not the capability decision; the gate agreement per prerequisite state is asserted by plan row 26. No code change; both test modules pass (123 collected: 15 gate + 108 discovery).
- `build_tools_response()` in `scripts/mcp_servers/server.py` excludes a disabled tool unless `include_disabled=True`; that rule is preserved, not redefined, so this row does not change `scripts/mcp_servers/server.py` (plan Reference Files, AC-7).
- The catalog read stays fail-closed: a missing or unreadable `config/tool_catalog.toml` means no required server can prove its declared capability, and the gate blocks (`scripts/agent/services/mcp_tool_discovery.py`). `server.shell` required capability `shell.execution` is what the health report must prove (plan Reference Files).
- `audit_availability` is read at line 401 through the existing field, read-only (`REQ-013`).

## Design decisions
- The gate reads a state, not a comparison: today it compares capability states, which is a second decision path; the derivation owns the state so the gate cannot disagree with `/health` or dispatch (AC-8).
- The default exclusion is not a readiness decision, so it stays in `scripts/mcp_servers/server.py`; moving it here would redefine a rule the plan does not own.

## Alternatives considered
- Decide LLM visibility from the display reason: rejected, because the display is a reader too (plan row 11), and two readers deciding visibility would recreate the disagreement AC-8 tests.
- Treat a degraded optional capability as unavailable: rejected, because the existing behavior excludes that server's tools from the registry while the server remains reachable, which is a different state from an unavailable server.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery.py`
### Procedure
1. Read `derive_readiness()` (plan row 2) for the state in the `unavailable_keys` construction (`scripts/agent/services/mcp_tool_discovery.py`) instead of comparing capability states locally.
2. Read the same derivation for the required-capability check at lines 305-345, keeping the fail-closed behavior for an unreadable catalog.
3. Keep the `audit_availability` read at line 401 through the existing field, and keep the default exclusion of a disabled tool in `scripts/mcp_servers/server.py` unchanged.

### Method
Read-through change: two decision points read one derivation. No new gate semantics, no I/O change.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- `config/tool_catalog.toml` is read, not changed; no new key is added by this Plan.

### Companion test files
N/A: the gate agreement assertions are plan row 26 and carry their own document; `tests/agent/services/test_mcp_tool_discovery.py` is not a target row, so it must keep passing unchanged.

## Compatibility considerations
- `tests/agent/services/test_mcp_tool_discovery.py` and `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` keep their baseline classification (`tools/test_taxonomy_baseline.txt`); no taxonomy marker is added. The gate agreement assertions are plan row 26.
- The disabled-tool rule stays observable through `/v1/tools`, so the plan's AC-7 is asserted by plan row 26 rather than by a new behavior here.

## Security considerations
- Codes and counts only reach the gate output, so no path or username appears in the gate finding (AC-5).
- Fail-closed behavior is preserved: a catalog that cannot be read still blocks.

## Rollback considerations
N/A: revert the commit; the gate has no state beyond the injected posture gates.

## Validation plan
- `uv run ruff check scripts/agent/services/mcp_tool_discovery.py`, `uv run mypy scripts/agent/services/mcp_tool_discovery.py`.
- `uv run pytest tests/agent/services/test_mcp_tool_discovery_posture_gate.py -q` (plan Validation plan).
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py -q` for the unchanged exclusion behavior.
- `uv run lint-imports` (10 kept, 0 broken).

## Completion criteria
- The gate agrees with the derivation for each prerequisite state (AC-8).
- `/v1/tools` does not return a disabled tool by default (AC-7).

## Out of Scope
- The derivation and the vocabulary (plan rows 1, 2).
- `build_tools_response()` in `scripts/mcp_servers/server.py`, read unchanged.
- The per-state recovery documentation (plan row 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Consumes `derive_readiness()` from plan row 2. No code change: the row is already landed at the current revision. Both decision points read the shared route through classify_capabilities(), which calls readiness_from_report(); no local capability comparison remains. unavailable_keys holds no capability comparison (unreachable is fetch failure, audit refusal reads the contract field only); green-gate path reads posture flags, which is the classification path, not the capability decision. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Gate agreement assertions are plan row 26. N/A: companion tests are N/A for this row; gate agreement assertions are plan row 26 (procedure 26). Both test modules keep passing unchanged (15 gate + 108 discovery, 123 collected). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Readiness-derivation unit. . Targeted runs: 15 and 108 passed; ruff check pass, mypy no issues, lint-imports 10 kept 0 broken, run_validation_gates pass, run_procedure_cycle_checks pass (structure, citations, stale); line citations corrected by fix_procedure_line_citations.py. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Disabled reasons are documented by plan row 33. N/A: no documentation row matched the scope of this procedure; disabled reasons are documented by plan row 33. |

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
- **Requirement ID**: REQ-008
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/agent/services/mcp_tool_discovery.py`
