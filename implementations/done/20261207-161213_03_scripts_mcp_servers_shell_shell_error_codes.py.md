## Goal
Create the shell's closed execution-code set as a subset of the registry, plus the mapping from the shell's domain exceptions to a code, so a refusal is reported as a stable name rather than as message text (REQ-009, REQ-004).

## Scope
**Release unit**: Outcome vocabulary and mapping
One new policy module inside the shell layer. No I/O, no logging, no status mapping.

## Assumptions
- The established pattern is the subset block `scripts/mcp_servers/mdq/mdq_error_codes.py:33-45`, and the comparable subset test is `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py:67-82`.
- The exception mapping that module exposes (`code_for_exception`) is at `scripts/mcp_servers/mdq/mdq_error_codes.py:72`.
- The set is the fifteen codes REQ-009 lists; eleven of them are added by row 2 and four are already members of the closed vocabulary in `scripts/shared/error_codes.py`, which `ERROR_CODES` derives from (Plan amendment rows 35, 36), so the subset assertion holds only after row 2 lands, which is the same phase.
- The reason-code vocabulary in `scripts/shared/security/result_dto.py` (shellmcp001) is the posture-denial vocabulary and is not merged with these execution codes (Plan Assumptions); the two vocabularies answer different questions.
- Import direction: `shell_error_codes` (new) → `shell_models` and `scripts/shared/error_codes.py`, the vocabulary source, not `audit_store/events`, per the Plan amendment. `audit_store must not import from mcp_servers` is a kept contract, and `shared` is the lowest layer, so `uv run lint-imports` stays at 10 kept contracts.
- The exception classes this module maps already carry `code` from `SECURITY_REASON_CODES`, so the existing reason code is mapped to a REQ-009 domain code; the attribute is not added here, and the mapping reads the value row 5 left unchanged.
- `ShellAuthorizationError` is `scripts/mcp_servers/shell/shell_models.py:49-59`.
- `ShellValidationError` is `scripts/mcp_servers/shell/shell_models.py:62-71`.
- The existing `code` default `None` is at `scripts/mcp_servers/shell/shell_models.py:57,69`.
- Seven test pins keep the existing reason-code values unchanged: `tests/mcp_servers/shell/test_shell_mcp_service.py:221,322,328`, `tests/mcp_servers/shell/test_shell_security_validation.py:363-398`, and `tests/mcp_servers/shell/test_shell_command_arg_contract.py:180`.

## Design decisions
- Codes are decided by the module, not by the message: the exception's stable name is the key, and `str(exc)` stays display text only (REQ-004).
- The subset is declared as a frozenset of the codes this server can report, and the mapping's values are asserted to be inside it, so a code that is not a member of the vocabulary in `scripts/shared/error_codes.py` fails the test rather than reaching `validate_event()`.
- The module keeps the `mdq` module-docstring shape: closed vocabulary, policy only, and the dependency direction recorded.
- Owner decision (2026-12-08): the mapping resolves a reason code that names exactly one condition through a table, and takes an optional `condition` the caller names when a reason code is shared by two conditions. `REASON_SYMLINK_ESCAPE` is that case: it is recorded by the executable resolver (`scripts/mcp_servers/shell/shell_service_static_helpers.py:190`, a `command_not_allowed` denial) and by the cwd check (`scripts/mcp_servers/shell/shell_service.py:403`, a `cwd_not_allowed` denial), and the reason-code vocabulary cannot distinguish them, so the caller — which knows the condition — names it. A `condition` outside the closed set is refused with `ValueError`, because the module must not accept an arbitrary string as a code.
- Owner decision (2026-12-08): `environment_not_allowed`, `sandbox_unavailable`, and `idempotency_key_required` are declared as members only. No reason code produces them: `SECURITY_REASON_CODES` has no environment entry, the sandbox codes are startup-posture values with no runtime raise (`scripts/mcp_servers/shell/shell_service_static_helpers.py:85-101`), and `idempotency_key_required` is the control API's value (`scripts/shared/mcp_call_state_contract.py:34-44`). They are reported at the decision points (rows 12 and 13), not by this mapping.

## Alternatives considered
- Read the codes from `REQUIRED_CHECK_IDS` or the posture reason codes: rejected, because those are startup-posture names, and the Plan keeps the two vocabularies separate.
- Map every shell exception to `unexpected_error`: rejected, because AC-5 requires the code to replace message parsing, and a refusal before spawn must be distinguishable from a post-spawn failure.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_error_codes.py` (new)
### Procedure
1. Create the module with the `mdq` docstring shape: closed vocabulary, policy only, dependency direction, and the import line consumers use.
2. Declare `SHELL_DOMAIN_ERROR_CODES` (new) as the fifteen codes REQ-009 lists.
3. Add `code_for_exception(exc, *, condition=None)` mapping the exception's existing reason code to a REQ-009 domain code: a reason code that names exactly one condition is resolved through the table (`ShellAuthorizationError` to the refusal codes named by the condition that raised it, `ShellValidationError` to `argument_shape_not_allowed` when no condition is recorded), a shared reason code is resolved from the `condition` the caller names, and `unexpected_error` is the default. A `condition` outside the shell set raises `ValueError`.
4. Map the execution codes (`timeout`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`) from the process result in row 4, not here: this module owns only the exception-to-code step, so the mapping function takes the exception, not the process record.
5. Keep the rule that a code never carries message text: the function returns a name, and the message stays with the caller.

### Method
New policy-only module following the per-server subset pattern; one frozenset and one pure function.

### Details
- The module imports `shell_models` for the exception classes and `scripts/shared/error_codes.py` for the closed vocabulary that `ERROR_CODES` derives from, matching the Plan amendment's import-layer statement.
- The allowlist denial (`scripts/mcp_servers/shell/shell_service.py:330-331`) records no reason code, so the caller names `command_not_allowed` through `condition` at that site; the mapping cannot resolve a condition from an exception that records nothing.
- `audit_persist_failed` is the code for a refused audit append, decided by the service at the append-failure decision point, so the mapping exposes it as a member only.
- The decision point is inside `_write_audit_log` (`scripts/mcp_servers/shell/shell_service.py:433-480`); the docstring states the rule at `:447`.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-152000 | 20261208-155500 | Step 3b: the shell set is 15 members, read as a subset of scripts/shared/error_codes.py (plan amendment rows 35, 36); the mapping reads the existing exception code field through EXCEPTION_CODE_FIELD, so the seven pins in tests/mcp_servers/shell/test_shell_security_validation.py are unchanged. Two unknowns were resolved by the owner on 2026-12-08 and written into this document: (a) REASON_SYMLINK_ESCAPE is shared by two conditions (executable resolver at scripts/mcp_servers/shell/shell_service_static_helpers.py:190, cwd check at scripts/mcp_servers/shell/shell_service.py:403), so code_for_exception takes an optional condition the caller names when a reason code is shared, and a condition outside the shell set or a condition on a ShellValidationError raises ValueError; (b) environment_not_allowed, sandbox_unavailable, and idempotency_key_required have no reason-code source, so they are declared as members and reported at the decision points (rows 12, 13), not by this mapping. Implemented: 15-member subset, REASON_CODE_TO_DOMAIN_CODE for the eight reason codes that name exactly one condition, MEMBER_ONLY_CODES for the three with no source, and the mapping function with the caller-named condition. The allowlist denial at scripts/mcp_servers/shell/shell_service.py:330-331 records no reason code, so the caller names command_not_allowed there (row 7). Post-execution amendment (2026-12-08, plan Design): the reason-code table moved to scripts/shared/error_codes.py, so this module keeps the shell subset, the member-only codes, and the class checks its own exceptions need, and reads the table from shared. The table's earlier placement here made mcp_servers.dispatch reach shell_models through it, which contract agent-mcp-config-models (.importlinter:83-92) forbids; the code_for_exception behavior for a reason code the shared table names is unchanged. Source plan keeps the pre-archive path convention. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Row 18 (tests/mcp_servers/shell/test_shell_error_codes.py) carries its own procedure document and runs after this row, so no test is written here. Procedure 18 was updated for the owner decision: the parametrized cases cover only the codes a reason code resolves through the table, and the three member-only codes are asserted as membership. The completion criterion 'one case per code' is verified by that row's run. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-162011 | 20261208-155500 | ruff format --check and ruff check pass; mypy with the CI invocation reports 720 source files clean; lint-imports 10 kept 0 broken (shell_error_codes -> shell_models and shared, the direction the contracts allow); bandit 0 findings; check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, and run_validation_gates pass. The existing shell suite passes unchanged at 197 tests. The stale check reports new_target_exists for the file this row created, which is the expected post-execution state. Citation findings on this document are the known false positives: prose-only terms in a citation that names a paragraph. Mapping behavior was checked by hand for the table, the shared reason code with and without a condition, and both ValueError guards. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is rows 29 and 30 of the Plan, not this row. |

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
