## Goal
- Modify: delete the class attribute, the constructor argument, and the stored attribute.

## Scope
**Release unit**: constant removal
- One file: `scripts/agent/http_lifecycle_command_validator.py`.

## Assumptions
- No code outside the repository passes `protected_env_vars`.
- The default validator keeps the same allowed set because `allowed_commands or _DEFAULT_ALLOWED_COMMANDS` supplies it.
- Overlap judgment: compatible. The other lifecycle Plans (startref002 to startref006) edit other statements of the manager and lifecycle test modules; this Plan deletes one class attribute and one fixture.

## Design decisions
- Path B: removes a public constructor argument.
- Consumer scan (`rg` over `scripts` and `tests`): no caller passes `protected_env_vars` or reads `PROTECTED_ENV_VARS`; `_ALLOWED_COMMANDS` has one test patch.
- The Issue suggests an injected validator as a replacement seam; it is not needed, because the patched value adds nothing to the set.
- Predictable fallout check: both modules shrink; no generated block changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/http_lifecycle_command_validator.py`
### Procedure
- Delete the validator members (`REQ-002`, `REQ-003`; `scripts/agent/http_lifecycle_command_validator.py`).
- Run the Validation plan commands (`REQ-003`; `scripts/agent/http_lifecycle_command_validator.py`).
### Method
- A duplicate and an argument with no effect.
### Details
- A duplicate and an argument with no effect.
- `REQ-002`: `PROTECTED_ENV_VARS`, `_protected_env_vars`, and the `protected_env_vars` argument no longer exist.
- `REQ-003`: Each set is defined once with unchanged contents, and validation results are unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle*.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -n "_ALLOWED_COMMANDS\b|\bPROTECTED_ENV_VARS\b|protected_env_vars=|_protected_env_vars\b" scripts tests` finds no definition, attribute, or argument of the removed names.
- `AC-2` (`REQ-003`): Each set literal appears once, and the command-validator and env-allowlist tests pass.

## Out of Scope
- What is allowed or protected, confinement rules, strict or permissive mode.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-002427_startref007_command-validator-duplicate-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014758_startref007_command-validator-duplicate-constants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124419
- **Related target files**: `scripts/agent/http_lifecycle_command_validator.py`
