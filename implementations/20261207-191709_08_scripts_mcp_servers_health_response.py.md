## Goal
Render readiness from the shared derivation and carry the count fields, so the health builder stops computing its own predicate and every server reports the same shape the Agent parses (REQ-005, REQ-006, AC-5, AC-6).

## Scope
**Release unit**: readiness derivation

The widest blast radius in this Plan: the builder serves every server health path. The change is limited to reading the derivation and passing the counts through; no server's own readiness rule is re-decided.

## Assumptions
- Today readiness requires `security.validated` in `scripts/mcp_servers/health_response.py:95-140`, and `degraded_reasons` is read against the closed set through `parse_health_body()` (`scripts/shared/mcp_health_contract.py:98`). The builder keeps that validation and replaces its own computation with the derivation result.
- Only the shell handler opts into the capability block (plan Risk mitigation); the other servers continue to emit what they emit today, so their pinned results must not move.
- The dedup block and the audit availability field are read through the existing interfaces — `dedup_health_details()` (`scripts/mcp_servers/health_response.py:165`) and `audit_availability_state()` (line 71) — read-only (`REQ-013`, AC-12).
- Counts are added to the payload as numbers only, so no path or username can enter the body (AC-5).

## Design decisions
- The builder is a renderer: it takes the derivation result from plan row 2 and writes it into the response, because a builder that recomputes the predicate is one of the four readers AC-6 names.
- The count fields ride at the health level, as the contract versions already do, so the capability block keeps its existing per-name shape (`scripts/mcp_servers/health_response.py:140-155`).

## Alternatives considered
- Add the counts to each capability entry: rejected, because the capability entry shape is pinned by `tests/shared/test_mcp_health_contract.py` round-trip tests, and per-prerequisite counts are report-level, not per-capability.
- Leave the builder computing readiness for non-shell servers: rejected, because AC-6 requires the predicate to be defined once, and a second computation in the shared builder is the second definition.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`
### Procedure
1. Replace the local readiness computation in `scripts/mcp_servers/health_response.py:95-140` with the state `derive_readiness()` (plan row 2) returns for the prerequisite results the handler passes in.
2. Carry `counts` from `ReadinessDerivation` (plan row 2) into the payload next to `degraded_reasons`, keeping the closed-set validation through `parse_health_body()`.
3. Keep `dedup_health_details()` (line 165) and `audit_availability_state()` (line 71) as the read-only sources of the dedup and audit entries.

### Method
Read-through change: one computation replaced by a call, one field group added to the payload. No I/O and no new validation rule.

### Details
- Fan-in 9 across all ten server health paths means the consumer test set must run before this row is validated (plan Risk).
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the shape pin is plan row 20 and carries its own document; `tests/mcp_servers/test_health_response.py` is not a target row, so it must keep passing unchanged.

## Compatibility considerations
- `tests/mcp_servers/test_health_response.py` and `tests/shared/test_mcp_health_contract.py` (plan row 20) are the pins; the nine consumer modules run in plan phase 6 before the Plan is validated (plan Risk mitigation).
- A legacy body (no capability block) keeps its current behavior, so a server that emits no capability block is unaffected (AC-6).
- `tests/mcp_servers/test_health_response.py` is outside the classified test areas and has no baseline entry; this row adds no taxonomy marker, so the gate reports nothing for it.

## Security considerations
- The redaction rule continues to hold: codes and counts, no configured path, user name, or binary location (AC-5, plan Design).

## Rollback considerations
N/A: revert the commit; the builder has no state, and the count fields are additive.

## Validation plan
- `uv run ruff check scripts/mcp_servers/health_response.py`, `uv run mypy scripts/mcp_servers/health_response.py`, `uv run bandit -r scripts/mcp_servers/health_response.py`.
- `uv run pytest tests/mcp_servers/test_health_response.py -q` and the nine consumer modules (plan Validation plan).
- Full suite: `uv run pytest -n logical -m "not repo_scan" -q` (plan Validation plan).

## Completion criteria
- Readiness is rendered from the derivation and no second computation exists in the builder (AC-6).
- Every code in the body is a member of the closed vocabulary and counts are present (AC-5).
- No other server's pinned health result moves (plan Risk).

## Out of Scope
- The derivation and the count semantics (plan row 2).
- Which prerequisite states the shell handler proves (plan row 7).
- The vocabulary enumeration (plan row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Counts come from plan row 2; shell opts into the capability block through plan row 7. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Shape pin is plan row 20; this row writes no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit; consumer set runs in plan phase 6. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Counts and codes are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-005, REQ-006
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/mcp_servers/health_response.py`
