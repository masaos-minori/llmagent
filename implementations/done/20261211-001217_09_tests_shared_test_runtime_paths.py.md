## Goal

Extend `tests/shared/test_runtime_paths.py` with a case per supported resolution mode and a case for the `dict_path` argument contract of `resolve_sudachi_dict_path` (REQ-012; AC-03).

## Scope
**Release unit**: value-free message shape and its assertions

Test-only change in `tests/shared/test_runtime_paths.py`. Covers the module changed by `implementations/20261211-001217_01_scripts_shared_runtime_paths.py.md`.

## Assumptions

- The existing mode cases stay as they are: `tests/shared/test_runtime_paths.py:34-74` covers `resolve_config_dir` and `:77-114` covers `resolve_registry_dir`, including the explicit-argument, environment, compiled and repository-root branches.
- Compiled mode is simulated by `rp.__dict__["__compiled__"] = True` together with `monkeypatch.setattr` on the compiled constants (`:135-141`); reuse that pattern rather than introducing a new fixture.
- `_isolate_resolver_state(monkeypatch)` at `:23` already clears the `LLMAGENT_*` variables, so new cases do not inherit environment state.

## Design decisions

- Test the precedence chain, not the constants: each case asserts which branch produced the result, so a mode statement change that silently reorders branches fails.
- Name the repository-root case as the development mode to match the wording the module now states.

## Alternatives considered

- N/A: test-row document; no production alternative is introduced here.

## Implementation
### Target file
`tests/shared/test_runtime_paths.py`

### Procedure

- Add `test_dict_path_argument_wins` (new) to `TestResolveSudachiDictPath`: pass a `tmp_path` file and assert it is returned unchanged.
- Add `test_dict_path_argument_beats_environment` (new): set `LLMAGENT_SUDACHI_DICT` to a different existing file and assert the argument still wins.
- Add `test_development_mode_returns_repository_root_config` (new) to `TestResolveConfigDir` only if the existing `:54` case does not already name it; otherwise rename that case's docstring wording and keep its assertion.
- Add a `resolve_registry_dir` argument case, `test_registry_argument_beats_environment` (new), matching `:81-93`.

### Method

- Use the file's existing style: plain `monkeypatch` and `tmp_path` fixtures, one assertion per branch, no new module-level helper.
- Keep the existing 14 cases passing unchanged; each new case is additive.

### Details

- For the argument cases, do not assert existence validation: `resolve_sudachi_dict_path` returns the argument as a `Path` without checking it, matching `resolve_config_dir` (`scripts/shared/runtime_paths.py:78-79`).
- Keep `test_unset_uncompiled_returns_core_literal` (`:132-133`) as the literal `"core"` pin.

## Compatibility considerations

- Test-only: no consumer import changes, and the module's 16 importers are untouched.
- Coverage gate: the new cases must keep `scripts/shared/runtime_paths.py` at its recorded line rate (0.9434 baseline, per the Plan) by exercising the argument branch that was previously uncovered.

## Security considerations

- The environment-branch fail-fast cases at `:47-53` and `:87-93` stay, so the missing-path failure mode remains pinned.

## Rollback considerations

- N/A: revert the commit. Revert together with row `01`, whose argument branch these cases pin.

## Validation plan

- `uv run pytest tests/shared/test_runtime_paths.py -v`.
- `uv run diff-cover` after the implementation row lands, to confirm the new branch is covered.
- `uv run ruff format && uv run ruff check` on the test module.

## Completion criteria

- Each supported mode of the three directory resolvers and of `resolve_sudachi_dict_path` has one asserting case, and the `dict_path` argument precedence is pinned at both the argument-wins and argument-beats-environment level.
- All previously existing cases still pass with unchanged assertions.

## Out of Scope

- Testing the module's docstring wording.
- Adding deployment-level integration tests; the deploy-script callers are verified by `tests/integration/` already.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new cases described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030521 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-012` (new tests cover the named untested paths)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `tests/shared/test_runtime_paths.py`
