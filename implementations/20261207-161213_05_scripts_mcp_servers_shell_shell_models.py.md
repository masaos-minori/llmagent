## Goal
Give the process result a typed shape that records how the process ended, and give the shell's domain exceptions a stable code, so the code the shell decided travels to the response and the audit record without parsing message text (REQ-001, REQ-004, REQ-009).

## Scope
**Release unit**: Outcome vocabulary and mapping
One model module in the shell layer: the typed process record and the code attribute on the two domain exceptions. No policy, no I/O, no status mapping.

## Assumptions
- The exceptions carry only a message today (`scripts/mcp_servers/shell/shell_models.py:21-25`), so the code attribute is an addition, not a rename.
- `ShellRunResponse` (`scripts/mcp_servers/shell/shell_models.py:154-162`) is the response body and is pinned by `tests/mcp_servers/shell/test_shell_mcp_service.py:811-827`, so its fields are not redefined here; the typed process record is added beside it.
- The code names live in the vocabulary module created by row 3, so this module does not name codes; the raise site passes a value produced by that module.
- Import direction stays inside the shell layer: `shell_models` is not allowed to import `shell_error_codes` because `shell_error_codes` imports `shell_models`; the code reaches the exception as a value from the caller, keeping the direction acyclic and `uv run lint-imports` at 10 kept contracts.
- Plan row 5 lists `tests/mcp_servers/shell/test_shell_mcp_service.py`, which the plan also lists for row 7; that test row carries its own design decisions, so it is covered by its own document (Plan row 21) rather than as a companion here.

## Design decisions
- The typed record is a separate dataclass, not an extension of `ShellRunResponse`: the response model is the display carrier the Agent parses, and the process record is the execution evidence the mapping reads. Keeping them separate is what lets display text and stable codes stay distinct (REQ-004).
- The record carries the termination kind as its own field rather than inferring it from `exit_code`: a signal exit, a timeout, a resource-limit kill, a spawn failure, and an unconfirmed exit cannot all be read out of one integer.
- Exit evidence is stored as what the parent actually observed (`returncode` or the signal), and the recorded kill steps are stored as a list of the steps performed, so the mapping can state which evidence supports which code (UNK-01).
- Bounded partial output stays bounded by the configured output limit (`scripts/mcp_servers/shell/subprocess_runner.py:116-122`), so the record does not grow past the configured cap.
- The exception's code attribute is optional with an empty default, so existing raise sites that have no condition recorded keep working.

## Alternatives considered
- Put the typed record in `subprocess_runner.py`: rejected, because the runner, the service, and the mapping all read it, and the models module is the shell layer's shared data definition.
- Parse the code from the exception message: rejected, because REQ-004 keeps display text and stable codes separate, and message text is not a closed vocabulary.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`
### Procedure
1. Add the typed process record with the fields REQ-001 and REQ-004 name: termination kind, exit evidence, the recorded kill steps, the bounded partial output, and the stable code.
2. Add the spawn-evidence flag the mapping reads for `side_effect_applied` (REQ-008).
3. Add the code attribute to `ShellAuthorizationError` and `ShellValidationError` (`scripts/mcp_servers/shell/shell_models.py:21-25`) with an empty default, and document that the value comes from the vocabulary module.
4. Keep `ShellRunResponse` unchanged.

### Method
Model addition in the shell layer's shared data module: one dataclass and one attribute on two existing exception classes.

### Details
- The termination kinds are the ones the runner produces (row 6): confirmed exit, signal exit, timeout, attributable resource-limit kill, spawn failure, unconfirmed termination.
- `tests/mcp_servers/shell/test_shell_mcp_service.py:811-827` builds `ShellRunResponse` directly, so the new record must not change that model's constructor.

### Companion test files
N/A: the plan's test row 21 for `tests/mcp_servers/shell/test_shell_mcp_service.py` carries its own document, so this row has no companion.

## Compatibility considerations
- The record is new, so no test pins it yet; the existing shell suite (147 passed at `tests/mcp_servers/shell`) must keep passing.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Termination kinds include the resource-limit case whose attribution is UNK-01; the record stores the evidence, not the attribution. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 21 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 29 of the Plan. |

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
