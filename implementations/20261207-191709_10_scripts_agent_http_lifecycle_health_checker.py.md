## Goal
Make the health checker delegate to the shared derivation, so the third independent implementation of the readiness predicate becomes a reader of one definition (REQ-005, AC-6).

## Scope
**Release unit**: readiness derivation

`HealthChecker.is_ready()` is the predicate the discovery gate also uses, so this row changes what the Agent-side gate reads for every server, not only for shell.

## Assumptions
- `scripts/agent/http_lifecycle_health_checker.py:117-129` proves readiness as the declared `required_capability` reported `ok`, with the legacy-body and no-declared-capability fallbacks, and states that `liveness` alone is never proof. The delegation must preserve those semantics, so `derive_readiness()` (plan row 2) receives the parsed report and the required capability as arguments.
- `scripts/agent/shared/health_models.py` stays the parsed report DTO; this row reads it, it does not change it.
- The import direction stays `agent` reading `shared`, which the import-layer contract allows (REQ-014).

## Design decisions
- The checker keeps its public signature and loses its computation, so `scripts/agent/services/mcp_tool_discovery.py` (plan row 12) needs no call-site change and the pinned predicate tests keep their shape.
- No new predicate is introduced for the legacy case: the derivation owns the fallback, which is what makes AC-6 decidable from one module.

## Alternatives considered
- Keep `is_ready()` as the definition and move the derivation into it: rejected, because `scripts/shared/mcp_health_contract.py` is the file both sides already read as the single definition (plan Assumptions), and an `agent` module cannot be read by the server side.

## Implementation
### Target file
`scripts/agent/http_lifecycle_health_checker.py`
### Procedure
1. Replace the computation in `is_ready()` (`scripts/agent/http_lifecycle_health_checker.py:117-129`) with a call to `derive_readiness()` (plan row 2), passing the parsed report and the required capability.
2. Keep the proof semantics: a declared `required_capability` must be proven `ok`, and `liveness` alone is not proof.
3. Return the derivation's state rather than a locally computed boolean, so the codes and counts remain available to the caller.

### Method
Read-through change: one call replaces one computation. No I/O, no lifecycle state change.

### Details
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The pinned predicate cases are plan row 24.

### Companion test files
N/A: the delegation cases are plan row 24 and carry their own document; this row writes no test.

## Compatibility considerations
- `tests/agent/test_http_lifecycle_health_check.py` keeps its baseline classification (`tools/test_taxonomy_baseline.txt`); no taxonomy marker is added.
- `scripts/agent/services/mcp_tool_discovery.py` is the reader that must agree with the derivation (plan row 12, AC-8).
- Polling behavior (`poll_until_ready`) is unchanged.

## Security considerations
N/A: no value, path, or username is added; the derivation carries codes and counts only (AC-5).

## Rollback considerations
N/A: revert the commit; the checker has no state.

## Validation plan
- `uv run ruff check scripts/agent/http_lifecycle_health_checker.py`, `uv run mypy scripts/agent/http_lifecycle_health_checker.py`.
- `uv run pytest tests/agent/test_http_lifecycle_health_check.py -q` (plan Validation plan).
- `uv run lint-imports` (10 kept, 0 broken).

## Completion criteria
- `is_ready()` calls the shared derivation and no longer recomputes the predicate (AC-6).
- The required-capability proof and the legacy fallback behave as before for every server.

## Out of Scope
- The derivation itself (plan row 2).
- The discovery gates (plan row 12) and the display (plan row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Consumes `derive_readiness()` from plan row 2. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Delegation cases are plan row 24. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Readiness-derivation unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Readiness statements are plan row 30; the codes are enumerated by plan row 31. |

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
- **Requirement ID**: REQ-005
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`
