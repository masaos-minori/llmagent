## Goal
- The allowed-command set and the protected-environment set are each defined once, as the validator module constants.

## Priority
Low

## Scope
- **In-Scope**: Delete the manager's class copy of the allowed set, the validator's class copy of the protected set, the unread attribute, and the ineffective constructor argument; update the test that patches the removed attribute.
- **Out-of-Scope**: What is allowed or protected, confinement rules, strict or permissive mode.
- **Dependencies**: The other lifecycle Plans edit other statements of the same manager and test modules.

## Background
`http_lifecycle_command_validator.py` owns the security constants and the launch specification imports the protected set from it.

## Problem
`HttpServerLifecycleManager._ALLOWED_COMMANDS` repeats `_DEFAULT_ALLOWED_COMMANDS`; `CommandValidator.PROTECTED_ENV_VARS` repeats `_DEFAULT_PROTECTED_ENV_VARS`; `_protected_env_vars` is stored and never read, so the `protected_env_vars` argument has no effect.

## Reason for Change
A change to one copy of a security list can silently miss the other.

## Implementation Intent
Keep the module constants as the only source and remove the copies and the ineffective argument.

## Requirements
- `REQ-001`: The manager constructs its default validator without its own copy of the allowed set.
- `REQ-002`: `PROTECTED_ENV_VARS`, `_protected_env_vars`, and the `protected_env_vars` argument no longer exist.
- `REQ-003`: Each set is defined once with unchanged contents, and validation results are unchanged.
- `REQ-004`: No test patches a removed attribute.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_command_validator.py` | Modify: delete the class attribute, the constructor argument, and the stored attribute. | A duplicate and an argument with no effect. | `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/http_lifecycle_command_validator.py` `PROTECTED_ENV_VARS: frozenset[str] = frozenset(`, `self._protected_env_vars = protected_env_vars or _DEFAULT_PROTECTED_ENV_VARS` (checked in Step 2) | `tests/agent/test_http_lifecycle_command_validator.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify: delete `_ALLOWED_COMMANDS` and construct `CommandValidator()` with its default. | A duplicate of the module constant. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/http_lifecycle.py` `_ALLOWED_COMMANDS: frozenset[str] = frozenset(`, `allowed_commands=type(self)._ALLOWED_COMMANDS` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `tests/agent/test_lifecycle.py` | Modify: delete the `_patch_allowed_commands` fixture. | It patches the removed attribute and adds `uvicorn`, which the set already holds. | `REQ-004` / `AC-3` | `tests/agent/test_lifecycle.py` `def _patch_allowed_commands(self):`, `patched = frozenset(original \| {"uvicorn"})` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle_launch_spec.py` | Imports `_DEFAULT_PROTECTED_ENV_VARS`, which stays. | `REQ-003` |
| `tests/agent/test_http_lifecycle_command_validator.py` | Passes only `allowed_commands`. | `REQ-002` |
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Imports the module constant. | `REQ-003` |
| `tests/agent/test_http_lifecycle_integration.py` | Named by the Issue's traceability; it references no removed symbol. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -n "_ALLOWED_COMMANDS\b|\bPROTECTED_ENV_VARS\b|protected_env_vars=|_protected_env_vars\b" scripts tests` finds no definition, attribute, or argument of the removed names.
- `AC-2` (`REQ-003`): Each set literal appears once, and the command-validator and env-allowlist tests pass.
- `AC-3` (`REQ-004`): The lifecycle tests pass without the fixture.

## Tests
- `REQ-001`, `REQ-002`: Search.
- `REQ-003`: Validator and env-allowlist suites.
- `REQ-004`: Lifecycle suite.

## Documentation Impact
N/A: internal cleanup. The generated reference lists the class only, so it does not change.

## Assumptions
- No code outside the repository passes `protected_env_vars`.
- The default validator keeps the same allowed set because `allowed_commands or _DEFAULT_ALLOWED_COMMANDS` supplies it.
- Overlap judgment: compatible. The other lifecycle Plans (startref002 to startref006) edit other statements of the manager and lifecycle test modules; this Plan deletes one class attribute and one fixture.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_command_validator.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | 8 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: removes a public constructor argument.
- Consumer scan (`rg` over `scripts` and `tests`): no caller passes `protected_env_vars` or reads `PROTECTED_ENV_VARS`; `_ALLOWED_COMMANDS` has one test patch.
- The Issue suggests an injected validator as a replacement seam; it is not needed, because the patched value adds nothing to the set.
- Predictable fallout check: both modules shrink; no generated block changes.

## Implementation steps
1. **Phase 1: Production code**
   - [ ] Delete the validator members (`REQ-002`, `REQ-003`; `scripts/agent/http_lifecycle_command_validator.py`).
   - [ ] Delete the manager copy (`REQ-001`, `REQ-003`; `scripts/agent/http_lifecycle.py`).
2. **Phase 2: Tests**
   - [ ] Delete the fixture (`REQ-004`; `tests/agent/test_lifecycle.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-003`; `scripts/agent/http_lifecycle_command_validator.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/http_lifecycle.py`).

### Release units
**Unit**: constant removal | **Phases**: 1, 2 | **Reason**: the fixture patches the removed attribute

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Lifecycle and validator tests | Unit / Integration | `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle*.py` | All pass | Pass (existing cases) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A security list changes by accident. → **Mitigation**: Delete copies only; leave both module constants untouched and check the diff.
- **Risk**: A caller added by parallel work would break. → **Mitigation**: Re-run the search before deleting; stop on a production caller.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the duplicates | Completed | — | 20261223-131443 |  |
| 2 | Drop the fixture | Completed | — | 20261223-131443 |  |
| 3 | Validate and hand off | Completed | — | 20261223-131443 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124419_01_scripts_agent_http_lifecycle_command_validator.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-124419_02_scripts_agent_http_lifecycle.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002427_startref007_command-validator-duplicate-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014758
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/http_lifecycle_command_validator.py`, `scripts/agent/http_lifecycle.py`, `tests/agent/test_lifecycle.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle_command_validator.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_command_validator.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `scripts/agent/http_lifecycle_command_validator.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_command_validator.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/http_lifecycle.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-004 | Required Changes | `tests/agent/test_lifecycle.py` | 2 | AC-3 | Lifecycle suite | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124419 -->
