## Goal
Make `audit_unavailable` (new) a member of the closed shell subset with the named constant the call boundary reads, so the response reports a registry name rather than a literal spelling (REQ-008, REQ-009).

## Scope
**Release unit**: N/A: not part of a release unit

One constant and one subset member in an existing closed vocabulary module, plus the closed-set assertion in its test. Plan row 13 and row 14, added to the Frozen table on 2026-12-09 by the owner decision recorded in the Plan's Blocker Log; this document is the procedure for row 13, and row 14 is its companion.

## Assumptions
- The member enters the closed union through Plan row 1 (`scripts/shared/error_codes.py`, procedure `implementations/20261207-174147_01_scripts_audit_store_events.py.md`), so this module records it in the shell subset only. The subset must stay a subset of the union, which `tests/mcp_servers/shell/test_shell_error_codes.py:68` asserts.
- The code names no stage, so `derive_audit_outcome()` reads it through its `failed` argument (`scripts/shared/error_codes.py:160-176`); `PRE_SPAWN_REFUSAL_CODES` and `POST_SPAWN_FAILURE_CODES` are not extended (procedure 01 Assumptions).
- `test_shell_set_is_closed` (`tests/mcp_servers/shell/test_shell_error_codes.py:70-91`) compares `SHELL_DOMAIN_ERROR_CODES` with a literal set, so a new member changes that assertion; that test file is Plan row 14 and this document's companion.

## Design decisions
- The constant is `AUDIT_UNAVAILABLE` (new), placed with the other shell constants, and the subset gains it, so the handler reports the constant rather than the string (REQ-008, REQ-009).
- The subset comment states that this member is reported at the call boundary instead of from the process result, which is why it does not belong to the seven pre-spawn or five post-spawn groups the comment enumerates.

## Alternatives considered
- Let the handler report the literal `audit_unavailable`: rejected, because REQ-008 names the shell module's constants as the values the response carries, and the closed-set assertion would then not name the member.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_error_codes.py` (Plan row 13)

### Procedure
1. Add `AUDIT_UNAVAILABLE = "audit_unavailable"` (new) with the shell constants (`scripts/mcp_servers/shell/shell_error_codes.py:28-41`).
2. Make it a member of `SHELL_DOMAIN_ERROR_CODES` (`scripts/mcp_servers/shell/shell_error_codes.py:47-64`) and state in the block comment that it is the code the call boundary reports when the Writer cannot be reached at append time.
3. Do not add the name to either stage set (Assumptions).

### Method
One constant plus one subset member; no signature, no call-site, and no storage change. The handler that reports the constant is Plan row 3 (`scripts/mcp_servers/shell/shell_server.py`, procedure 03).

### Details
- `AUDIT_UNAVAILABLE` (new) is marked with `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/mcp_servers/shell/test_shell_error_codes.py` (Plan row 14)
  - Procedure: add `audit_unavailable` (new) to the literal set `test_shell_set_is_closed` compares at `tests/mcp_servers/shell/test_shell_error_codes.py:70-91` (REQ-009, AC-9). `tests/shared/test_error_codes.py` needs no change: it asserts the shell set is a subset of the union, not exact equality.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_error_codes.py tests/shared/test_error_codes.py -q`.

## Compatibility considerations
- The subset assertion against the shared union (`tests/mcp_servers/shell/test_shell_error_codes.py:68`) depends on the member already being in the union, so this row runs after Plan row 1.
- No existing assertion pins the count of the shell constants, so the added constant is additive; the closed-set assertion is the only consumer that changes.

## Security considerations
- The registry code is what keeps raw exception text and secrets out of the persisted record and out of the response (AC-8, AC-9); the trust boundary statement is in `docs/91_security/security_01_architecture-and-trust-boundaries.md`.

## Rollback considerations
N/A: remove the constant, the subset member, and the assertion entry; the handler that reads the constant (procedure 03) then reports the shared literal instead.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_error_codes.py`, `uv run mypy scripts/mcp_servers/shell/shell_error_codes.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_error_codes.py tests/shared/test_error_codes.py -q`.
- `uv run lint-imports` (10 kept contracts): the module gains no new import direction.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `AUDIT_UNAVAILABLE` (new) is a shell constant and a member of `SHELL_DOMAIN_ERROR_CODES`, the closed-set assertion names it (REQ-009, AC-9), and the subset assertion against the shared union still holds.

## Out of Scope
- The union member itself (Plan row 1, procedure 01).
- The call boundary that reports the constant (Plan row 3, procedure 03).
- The documentation statement of the vocabulary (Plan row 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Constant AUDIT_UNAVAILABLE and the subset member added, with the block comment naming the call boundary as the emitter. This row was added to the frozen table on 2026-12-09 by the owner decision recorded in the plan Blocker Log, and this document is the procedure for it. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Companion row 14 - audit_unavailable added to the closed-set assertion test_shell_set_is_closed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff, mypy, lint-imports (10 kept contracts), bandit and the validation gates pass, and detect_stale_references reports the document not stale. Targeted run 58 passed over tests/mcp_servers/shell/test_shell_error_codes.py, tests/shared/test_error_codes.py and tests/audit_store/test_events.py. In this plan batch the full-suite run belongs at batch close, so this cycle ends at the targeted tests; the batch single run was executed during procedure 01 cycle and reported 18470 passed with one pre-existing failure at HEAD tracked by issues/20261208-172433_raghealth001_health-test-ambient-config.md. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | N/A - no docs/00_index.md task-scope row for scripts/mcp_servers/shell/shell_error_codes.py. The statement of the vocabulary is plan row 11 and row 12, which run as their own procedures. |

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
- **Requirement ID**: REQ-008, REQ-009
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101901
- **Related target files**: `scripts/mcp_servers/shell/shell_error_codes.py`, `tests/mcp_servers/shell/test_shell_error_codes.py`
