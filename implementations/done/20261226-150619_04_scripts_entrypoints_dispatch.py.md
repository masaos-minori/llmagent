## Goal
Create the single entry function and the import check over both tables (`REQ-002`: one entry function and one import check).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/entrypoints/dispatch.py`. Its tests are the separate row `tests/entrypoints/test_entrypoints_dispatch.py`.

## Assumptions
- binmod002's stub passes the program name (the basename it was started as) and the remaining arguments; how it starts the interpreter is decided there.

## Design decisions
- `run` (new): `(program: str, args: Sequence[str]) -> int`. `llmctl` goes to `main` of `scripts/entrypoints/llmctl.py` with `args`; a name in `PROGRAMS` of `scripts/entrypoints/programs.py` goes to its runner; any other name writes `entrypoints: unknown program '<name>'` to stderr and returns 2.
- `check_imports` (new): imports every module of both tables' target lists, in order, without running anything, catches `Exception` per module, and returns a list of `<module>: <ExceptionType>: <message>` strings; an empty list is success. Catching per module reports every failure of a staged set at once.
- `main` (new): `(argv: Sequence[str] | None = None) -> int`, reads `[program, *args]` (default `sys.argv[1:]`); no program -> usage on stderr, 2; `--check-imports` -> runs `check_imports` (new), prints each failure to stderr and `entrypoints: N modules import cleanly` or `entrypoints: K of N modules failed to import`, returns 0 or 1. The module ends with `if __name__ == "__main__": sys.exit(main())`.

## Alternatives considered
- Raise on the first failed import: rejected, a smoke check that names every broken module saves rebuild cycles.

## Implementation
### Target file
`scripts/entrypoints/dispatch.py` (new)

### Procedure
1. Write the docstring (`scripts/entrypoints/dispatch.py — <description>`, with a Usage block), `from __future__ import annotations`, and imports `importlib`, `sys`, `collections.abc.Sequence`, and `from entrypoints import llmctl, programs` (new import of sibling modules created by the earlier procedures).
2. Define `run`, `check_imports` (new), and `main` per Design decisions.

### Method
- `check_imports` (new) iterates `programs.import_targets()` then `llmctl.import_targets()`, skipping a module already listed.

### Details
- `run` does not catch exceptions from the targets (Plan Design D4).

## Compatibility considerations
N/A: a new module with no callers.

## Security considerations
- An unknown program name never reaches `importlib`: the name is looked up in the two literal tables only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/entrypoints/test_entrypoints_dispatch.py -q` (written by the procedure of that row), ruff, and mypy.
- `PYTHONPATH=scripts uv run python -m entrypoints.dispatch --check-imports` prints the clean line in the development tree.

## Completion criteria
- `run`, `check_imports` (new), and `main` exist with the stated contracts, and the development-tree import check reports no failure.

## Out of Scope
- The tables themselves.

- The onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` stay unchanged (Plan Scope).
- The launcher stub, the runtime venv, artifact placement, and freshness of the deployed set belong to binmod002 and binmod003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write `run`, `check_imports` (new), and `main` | Completed | 20261226-171136 | 20261226-171136 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the development-tree import check | Completed | 20261226-171136 | 20261226-171136 |  |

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
- **Related target files**: `scripts/entrypoints/dispatch.py`
