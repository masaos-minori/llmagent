## Goal
Create the shell's closed execution-code set as a subset of the registry, plus the mapping from the shell's domain exceptions to a code, so a refusal is reported as a stable name rather than as message text (REQ-009, REQ-004).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new policy module inside the shell layer. No I/O, no logging, no status mapping.

## Assumptions
- The established pattern is `scripts/mcp_servers/mdq/mdq_error_codes.py:33-45` with the exception mapping the module exposes (`code_for_exception`), and the comparable subset test is `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:67-82`.
- The set is the fifteen codes REQ-009 lists; eleven of them are added by row 2 and four are already registry members, so the subset assertion holds only after row 2 lands, which is the same phase.
- The reason-code vocabulary in `scripts/shared/security/result_dto.py` (shellmcp001) is the posture-denial vocabulary and is not merged with these execution codes (Plan Assumptions); the two vocabularies answer different questions.
- Import direction: `shell_error_codes` (new) → `shell_models` and `audit_store/events`. `audit_store must not import from mcp_servers` is a kept contract, and the reverse direction is allowed, so `uv run lint-imports` stays at 10 kept contracts.
- The exception classes this module maps are `ShellAuthorizationError` and `ShellValidationError` (`scripts/mcp_servers/shell/shell_models.py:21-25`), which carry only a message today; the code attribute is added by row 5.

## Design decisions
- Codes are decided by the module, not by the message: the exception's stable name is the key, and `str(exc)` stays display text only (REQ-004).
- The subset is declared as a frozenset of the codes this server can report, and the mapping's values are asserted to be inside it, so a code that is not a registry member fails the test rather than reaching `validate_event()`.
- The module keeps the `mdq` module-docstring shape: closed vocabulary, policy only, and the dependency direction recorded.

## Alternatives considered
- Read the codes from `REQUIRED_CHECK_IDS` or the posture reason codes: rejected, because those are startup-posture names, and the Plan keeps the two vocabularies separate.
- Map every shell exception to `unexpected_error`: rejected, because AC-5 requires the code to replace message parsing, and a refusal before spawn must be distinguishable from a post-spawn failure.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_error_codes.py` (new)
### Procedure
1. Create the module with the `mdq` docstring shape: closed vocabulary, policy only, dependency direction, and the import line consumers use.
2. Declare `SHELL_DOMAIN_ERROR_CODES` (new) as the fifteen codes REQ-009 lists.
3. Add `code_for_exception(exc)` mapping `ShellAuthorizationError` to the refusal codes named by the condition that raised it (`command_not_allowed`, `argument_shape_not_allowed`, `cwd_not_allowed`, `environment_not_allowed`, `sandbox_unavailable`, `execution_user_unavailable`, `idempotency_key_required`) and `ShellValidationError` to `argument_shape_not_allowed` when no condition is recorded, with `unexpected_error` as the default.
4. Map the execution codes (`timeout`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`) from the process result in row 4, not here: this module owns only the exception-to-code step, so the mapping function takes the exception, not the process record.
5. Keep the rule that a code never carries message text: the function returns a name, and the message stays with the caller.

### Method
New policy-only module following the per-server subset pattern; one frozenset and one pure function.

### Details
- The module imports `shell_models` for the exception classes and `audit_store.events` for the registry, matching the plan's import-layer statement.
- `audit_persist_failed` is the code for a refused audit append (`scripts/mcp_servers/shell/shell_service.py:432-433`), decided by the service, so the mapping exposes it as a member only.

### Companion test files
N/A: Plan row 18 creates `tests/mcp_servers/shell/test_shell_error_codes.py` (new) and carries its own document, so this row writes no test.

## Compatibility considerations
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` builds the shell dispatch table and the registry key set; neither changes, so it must still pass (Plan Design, predictable fallout).
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- A stable code is what keeps raw exception text and secrets out of the response and the audit record (REQ-009, AC-5); the trust boundary statement is in `docs/91_security/security_01_architecture-and-trust-boundaries.md`.

## Rollback considerations
N/A: delete the new module; rows 4, 7, and 8 read it, so the rollback is the whole unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_error_codes.py`, `uv run mypy scripts/mcp_servers/shell/shell_error_codes.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_error_codes.py -q`.
- `uv run lint-imports` for the new module (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shell set is a subset of `ERROR_CODES`, every mapping value is inside the set, and one case per code is asserted (REQ-009, AC-5, AC-8).

## Out of Scope
- The process-result-to-code mapping (row 4).
- The response envelope and the carrier field (rows 8, 9).
- The startup reason-code vocabulary owned by shellmcp001.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on row 2 adding the eleven codes in the same phase. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Row 18 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is rows 29 and 30 of the Plan. |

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
- **Requirement ID**: REQ-009, REQ-004
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/shell_error_codes.py`
