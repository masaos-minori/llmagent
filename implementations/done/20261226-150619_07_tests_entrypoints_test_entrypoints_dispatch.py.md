## Goal
Test the entry function and the import check of `scripts/entrypoints/dispatch.py` (`REQ-002`: one entry function and one import check).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module only.

## Assumptions
- `tests/entrypoints/` has no `__init__.py`, like `tests/deploy/` and `tests/eventbus/`; the module basename is unique in `tests/` (`rg --files tests` found no `test_entrypoints_dispatch.py`).
- The module is outside the classified taxonomy areas of `tools/check_test_taxonomy.py` (`tests/agent`, `tests/shared`), so no taxonomy marker is required.

## Design decisions
- Replace the runners with recorders through `monkeypatch` on the `programs` and `llmctl` modules as `dispatch` references them; no subprocess.

## Alternatives considered
N/A: unit tests of a small module.

## Implementation
### Target file
`tests/entrypoints/test_entrypoints_dispatch.py` (new)

### Procedure
1. Write the docstring (`tests/entrypoints/test_entrypoints_dispatch.py — <description>`) citing `REQ-002` of the source Plan.
2. Test `run` with `agent` (program runner called with the args, its 0 returned), with `llmctl` (llmctl `main` called with the args), and with an unknown name (2, stderr text).
3. Test `check_imports` in the development tree: it returns `[]`.
4. Test `check_imports` with `importlib.import_module` replaced to raise for one module: the list names that module and the exception type, and the other modules are still attempted.
5. Test `main` with no argument (2), with `--check-imports` clean (0, clean line) and failing (1, failure lines on stderr), and with a program name forwarding to `run`.

### Method
- Use `capsys` for output and `monkeypatch.setattr` for recorders.

### Details
- The development-tree test imports every target module, so it needs the `tests/conftest.py` path setup only; MCP server modules are imported without `ConfigLoader.restrict_to`, as `--check-imports` of today's `llmctl` does for its modules.

## Compatibility considerations
N/A: a new test module.

## Security considerations
N/A: test code.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/entrypoints/test_entrypoints_dispatch.py -q`.
- `uv run ruff check tests/entrypoints` and `uv run ruff format --check tests/entrypoints`.

## Completion criteria
- Every branch of `run`, `check_imports`, and `main` has a passing test.

## Out of Scope
- The table contents, tested by the companion tests of `scripts/entrypoints/programs.py` and `scripts/entrypoints/llmctl.py`.

- The onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` stay unchanged (Plan Scope).
- The launcher stub, the runtime venv, artifact placement, and freshness of the deployed set belong to binmod002 and binmod003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests for `run`, `check_imports`, and `main` | Completed | 20261226-171136 | 20261226-171136 |  |
| 2 | Run the tests, ruff, and the full validation sequence (`rules/toolchain.md`) | Completed | 20261226-171136 | 20261226-171136 |  |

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
- **Requirement ID**: `REQ-002` (one entry function and one import check)
- **Source issue**: issues/20261226-134900_binmod001_build-extension-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-141259_binmod001_build-extension-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150619
- **Related target files**: `tests/entrypoints/test_entrypoints_dispatch.py`
