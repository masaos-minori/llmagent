## Goal
Create the package `entrypoints` (`REQ-001`: one dispatcher for every program name; `REQ-003`: the top import layer) with its module docstring only.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new file `scripts/entrypoints/__init__.py` and its docstring.
- The package directory `scripts/entrypoints/` is created with this file.

## Assumptions
- `[tool.setuptools.packages.find] where = ["scripts"]` in `pyproject.toml` discovers the package without a `pyproject.toml` change (Plan Reference Files).
- The package user confirmed the name and location on 2026-12-26 (Plan `UNK-01`, resolved).

## Design decisions
- The package imports nothing at import time: importing `entrypoints` must not load any other first-party package, so the compiled `entrypoints` module stays small and the config restriction of `REQ-001` can run before a server import (Plan Design D2).

## Alternatives considered
N/A: the location was decided in the Plan (Design D1) and confirmed by the user.

## Implementation
### Target file
`scripts/entrypoints/__init__.py` (new)

### Procedure
1. Create the directory `scripts/entrypoints/` and the file with a module docstring and no code.

### Method
- First docstring line in the standard format checked by `tools/check_docstrings.py`: `scripts/entrypoints/__init__.py — <description>` (em dash).
- The body names the three modules (`programs`, `llmctl`, `dispatch`), states that the package is the top import layer that no other first-party package imports (`.importlinter`), and that binmod004 replaces the generated launchers of the three onefile build scripts with it.

### Details
- No `from __future__ import annotations` is needed in a file with no code; keep the file to the docstring.

## Compatibility considerations
N/A: a new package with no importers.

## Security considerations
N/A: no code.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` reports no new violation.
- `uv run python -c "import entrypoints"` with `PYTHONPATH=scripts` succeeds.

## Completion criteria
- The file exists with a docstring that passes `tools/check_docstrings.py`, and importing `entrypoints` loads no other first-party module.

## Out of Scope
- The modules of the package; they have their own procedures.

- The onefile build scripts (`deploy/build_binaries.sh`, `deploy/build_eventbus_binary.sh`, `deploy/build_llmctl_binary.sh`), `deploy/deploy.sh`, the service scripts, and anything under `/opt/llm` stay unchanged (Plan Scope).
- The launcher stub, the runtime venv, artifact placement, and freshness of the deployed set belong to binmod002 and binmod003.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/entrypoints/__init__.py` with its docstring | Completed | 20261226-171136 | 20261226-171136 |  |
| 2 | Run `tools/check_docstrings.py` and the import check | Completed | 20261226-171136 | 20261226-171136 |  |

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
- **Requirement ID**: `REQ-001` (dispatcher for every program name), `REQ-003` (top import layer)
- **Source issue**: issues/20261226-134900_binmod001_build-extension-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-141259_binmod001_build-extension-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150619
- **Related target files**: `scripts/entrypoints/__init__.py`
