## Goal
Give the process result a typed shape that records how the process ended, and keep the stable reason code the shell's domain exceptions already carry, so the code the shell decided travels to the response and the audit record without parsing message text (REQ-001, REQ-004, REQ-009).

## Scope
**Release unit**: Outcome vocabulary and mapping
One model module in the shell layer: the typed process record, and the `code` attribute the two domain exceptions already carry. No policy, no I/O, no status mapping.

## Assumptions
- The exceptions already carry `code` from `SECURITY_REASON_CODES`, so this row keeps the attribute and maps the existing reason code to a REQ-009 domain code.
- `SECURITY_REASON_CODES` is `scripts/shared/security/result_dto.py:59-84`.
- `ShellAuthorizationError` is `scripts/mcp_servers/shell/shell_models.py:49-61`.
- `ShellValidationError` is `scripts/mcp_servers/shell/shell_models.py:64-75`.
- The existing `code` default `None` is at `scripts/mcp_servers/shell/shell_models.py:59,72`; the citations record the post-execution lines, because this row's docstring edit moved the exception bodies from `:49-59` and `:62-71` with the default at `:57,69`.
- Seven test pins keep the existing reason-code values unchanged: `tests/mcp_servers/shell/test_shell_mcp_service.py:221,322,328`, `tests/mcp_servers/shell/test_shell_security_validation.py:363-398`, `tests/mcp_servers/shell/test_shell_command_arg_contract.py:180`.
- `ShellRunResponse` is `scripts/mcp_servers/shell/shell_models.py:350-358`, so its fields are not redefined here; the typed process record is added beside it.
- `ShellRunResponse` is pinned by `tests/mcp_servers/shell/test_shell_mcp_service.py:868-884`, where it is constructed at `:869`.
- The code names live in the vocabulary module created by row 3, so this module does not name codes; the raise site passes a value produced by that module.
- Import direction stays inside the shell layer: `shell_models` is not allowed to import `shell_error_codes` because `shell_error_codes` imports `shell_models`; the code reaches the exception as a value from the caller, keeping the direction acyclic and `uv run lint-imports` at 10 kept contracts.
- Plan row 5 lists `tests/mcp_servers/shell/test_shell_mcp_service.py`, which the plan also lists for row 7; that test row carries its own design decisions, so it is covered by its own document (Plan row 21) rather than as a companion here.

## Design decisions
- The typed record is a separate dataclass, not an extension of `ShellRunResponse`: the response model is the display carrier the Agent parses, and the process record is the execution evidence the mapping reads. Keeping them separate is what lets display text and stable codes stay distinct (REQ-004).
- The record carries the termination kind as its own field rather than inferring it from `exit_code`: a signal exit, a timeout, a resource-limit kill, a spawn failure, and an unconfirmed exit cannot all be read out of one integer.
- Exit evidence is stored as what the parent actually observed (`returncode` or the signal), and the recorded kill steps are stored as a list of the steps performed, so the mapping can state which evidence supports which code (UNK-01).
- Bounded partial output stays bounded by the configured output limit in `truncate_output` (`scripts/mcp_servers/shell/subprocess_runner.py:126-134`), so the record does not grow past the configured cap.
- The existing `code` attribute is optional with a `None` default, so existing raise sites that have no condition recorded keep working.
- The termination kinds are named as a `Literal` set: `confirmed_exit`, `nonzero_exit`, `signal_exit`, `timeout`, `resource_limit_kill`, `spawn_failed`, `unconfirmed_exit`. Rows 4 and 6 read these names, and `signal_exit` is the kind an unattributable resource-limit death reports, so the kind is evidence and `resource_limit_kill` is the attributable case only.
- Kill steps are named as a `Literal` set: `graceful_signal`, `forced_kill`, `final_wait`, so the record lists the steps the runner actually performed rather than a count or a boolean.
- The record's `code` field is a plain `str | None`, because the vocabulary module that owns the code names imports `shell_models`; the value is either a code the caller decided at a decision point or `None` for the mapping to derive. The spawn-evidence flag is `spawned` on the record and `side_effect_applied` in the mapping result.
- Order note: this row lands before row 4, which reads the record type.

## Alternatives considered
- Put the typed record in `subprocess_runner.py`: rejected, because the runner, the service, and the mapping all read it, and the models module is the shell layer's shared data definition.
- Parse the code from the exception message: rejected, because REQ-004 keeps display text and stable codes separate, and message text is not a closed vocabulary.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`
### Procedure
1. Add the typed process record with the fields REQ-001 and REQ-004 name: termination kind, exit evidence, the recorded kill steps, the bounded partial output, and the stable code.
2. Add the spawn-evidence flag the mapping reads for `side_effect_applied` (REQ-008).
3. Keep the existing code attribute on ShellAuthorizationError and ShellValidationError, whose default `None` is at `scripts/mcp_servers/shell/shell_models.py:59,72`, and document that the value is the existing reason code the row 3 mapping turns into a REQ-009 domain code. The seven pins listed in Assumptions keep their values.
4. Keep `ShellRunResponse` unchanged.

### Method
Model addition in the shell layer's shared data module: one dataclass, plus the existing code attribute on two exception classes, kept and mapped rather than added.

### Details
- The termination kinds are the ones the runner produces (row 6): confirmed exit, signal exit, timeout, attributable resource-limit kill, spawn failure, unconfirmed termination. The record stores the kind, not the code, so an unattributable resource-limit death is recorded as `signal_exit`; the code for it is the mapping's decision (UNK-01, resolved by the owner on 2026-12-08).
- `tests/mcp_servers/shell/test_shell_mcp_service.py:868-884` builds `ShellRunResponse` directly, so the new record must not change that model's constructor.

### Companion test files
N/A: the plan's test row 21 for `tests/mcp_servers/shell/test_shell_mcp_service.py` carries its own document, so this row has no companion.

## Compatibility considerations
- The record is new, so no test pins it yet; the existing shell suite (`tests/mcp_servers/shell`, 197 passed as of 2026-12-08) must keep passing. The Plan recorded 147, which is stale.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` is unaffected: no tool, field, or dispatch key changes.

## Security considerations
- The record stores evidence, not secrets: the partial output stays bounded and the code is a name from the closed registry, so raw exception text and path values do not enter the record (`docs/91_security/security_01_architecture-and-trust-boundaries.md`).

## Rollback considerations
N/A: revert the commit; rows 4, 6, 7, and 8 read the record, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/shell/shell_models.py`, `uv run mypy scripts/mcp_servers/shell/shell_models.py`.
- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The process result has a typed shape with the fields REQ-001 names, the exceptions carry a code, and the display model is unchanged (REQ-001, REQ-004, REQ-009, AC-1, AC-3, AC-5).

## Out of Scope
- The mapping that decides the code and the outcome (row 4).
- The runner that fills the record (row 6).
- The response envelope that carries the code (rows 8, 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-160000 | 20261208-162000 | Step 3b: exceptions read as mapping the existing reason code from SECURITY_REASON_CODES (scripts/shared/security/result_dto.py:59-84) to a REQ-009 domain code, with the seven pins unchanged; the exception citations now record the post-execution lines 49-61 and 64-75 with the default at 59,72, because this row's docstring edit moved them from 49-59 and 62-71. Implemented: ShellTerminationKind names the seven kinds the runner records (confirmed_exit, nonzero_exit, signal_exit, timeout, resource_limit_kill, spawn_failed, unconfirmed_exit), ShellKillStep names the three steps performed (graceful_signal, forced_kill, final_wait), and ShellProcessResult is a frozen dataclass of eight fields (termination_kind, returncode, signal_number, kill_steps, stdout, stderr, spawned, code). code is a plain string or None because shell_error_codes imports shell_models, so this module names no code. The second exception docstring now points to the first instead of restating the field meaning. This row landed before row 4, which reads the record type. Source plan keeps the pre-archive path convention. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Plan row 21 (tests/mcp_servers/shell/test_shell_mcp_service.py) carries its own procedure document, so no test is written here. ShellRunResponse is unchanged, so the pin at tests/mcp_servers/shell/test_shell_mcp_service.py:868-884 still passes. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-163151 | 20261208-162000 | ruff format --check and ruff check pass; mypy with the CI invocation reports 721 source files clean; lint-imports 10 kept 0 broken; check_docstrings, check_module_size, check_test_taxonomy, and run_validation_gates pass. The existing shell suite passes at 197 tests, the baseline recorded on 2026-12-08. Citation drift on the exception lines was corrected to the post-execution lines 49-61, 64-75 with the default at 59,72. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 29 of the Plan, not this row. |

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
- **Requirement ID**: REQ-001, REQ-004, REQ-009
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`
