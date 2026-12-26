# Track, swap, and roll back the module build as one artifact set

## Priority
Medium

## Summary
Extend `tools/manage_binaries.py` so the module build (the per-package `.so` files, the entry dispatcher, and the launcher stub) is placed, checked for freshness, swapped atomically, and rolled back the way the onefile binaries are today.

## Background
- `tools/manage_binaries.py` writes build info, checks freshness against `BINARY_SOURCES`, swaps a staging directory into the bin directory after checksum verification, keeps the previous set for `rollback`, and records `DEPLOYED_REV` (`Explicit in code`: the module docstring). It treats the ten MCP names as one rebuild unit and keeps hard-linked names as one inode (`Explicit in code`; commit `195299def`).
- The module build of issues/20261226-134900_binmod001_build-extension-modules.md changes the unit of freshness from a binary to a package: a change under `scripts/<pkg>/` makes only that package's `.so` stale.
- A running process keeps the files it has mapped, and rewriting a mapped file in place can crash it: with Nuitka's cached onefile mode, which rewrites files with `fopen(path, "wb")` (`Explicit in code`: `nuitka/build/static_src/OnefileBootstrap.c` of Nuitka 4.2.2), 1 to 2 of 8 concurrent first starts ended with `SIGBUS` (`Operationally observed` 2026-12-26). A swap must never rewrite a file that a running process may have mapped.
- `issues/20261226-113129_flowfix003_deploy-completion-check.md` adds `llmctl` and `eventbus` to the current freshness check. Re-verify this issue against current source after that one is resolved.

## Problem
N/A: prerequisite of issues/20261226-134903_binmod004_retire-onefile-binaries.md; the module layout is not in use yet, so nothing fails today.

## Reason for Change
Without per-package freshness, atomic swap, and rollback, the module layout cannot be deployed with the guarantees the onefile layout has.

## Implementation Intent
- One installed module set per build under `/opt/llm`, selected by a single atomic switch; the previous set stays for rollback. A new set never overwrites files of a set that may be in use.
- Freshness per package: the source paths of each package map to its `.so` (the successor of `BINARY_SOURCES`), plus the dispatcher and the stub.
- The bin directory keeps the program names as hard links to the stub, so the validator rules and the configuration stay unchanged.
- `DEPLOYED_REV` records the module set's build identity and the per-package build info.
- Pruning keeps the current and the previous set.

## Target Files or Areas
- `tools/manage_binaries.py`
- `tests/tools/test_manage_binaries.py`
- `tools/TOOL_DESCRIPTIONS.md`
- `deploy/deploy.sh` (only the calls into the tool; switching the build itself is issues/20261226-134903_binmod004_retire-onefile-binaries.md)

## Required Changes
- Add the module-set layout to `write-info`, `check`, `swap`, `rollback`, and `record-revision`.
- Map package source paths to package artifacts for freshness.
- Make swap and rollback atomic for the whole set, and keep the previous set.
- Prune sets other than the current and the previous one.
- Add tests for each item, including one where the old set's files stay byte-identical after a swap.

## Constraints
- `tools/manage_binaries.py` stays runnable by path with the system `python3` and the standard library only, because `deploy/*.sh` call it that way.
- The onefile handling keeps working until issues/20261226-134903_binmod004_retire-onefile-binaries.md removes it.

## Acceptance Criteria
- A change under one `scripts/<pkg>/` reports only that package as stale.
- `swap` installs a complete new set or nothing, and the previous set's files are unchanged after it.
- `rollback` restores the previous set in one step.
- `DEPLOYED_REV` lists the module set's identity and the per-package source commits.
- `tests/tools/test_manage_binaries.py` passes, with new tests for each item above.

## Testing Expectations
Unit tests with temporary repositories and directories, as the existing tests use; `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The `manage_binaries.py` rows of `tools/TOOL_DESCRIPTIONS.md`: subcommand behavior for the module set. The deployment documents change in issues/20261226-134903_binmod004_retire-onefile-binaries.md.

## Out of Scope
- Building modules (issues/20261226-134900_binmod001_build-extension-modules.md); the stub and the runtime venv (issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md); switching the deploy and service scripts (issues/20261226-134903_binmod004_retire-onefile-binaries.md).

## Dependencies
- Depends on issues/20261226-134900_binmod001_build-extension-modules.md (artifact layout and build info).
- Blocks issues/20261226-134903_binmod004_retire-onefile-binaries.md.
- Overlaps `issues/20261226-113129_flowfix003_deploy-completion-check.md` in `tools/manage_binaries.py`: finish that issue first, then re-verify this one.

## Unresolved Questions
- `Needs confirmation`: the install location and the form of the atomic switch; a directory per build with a pointer renamed into place is the expected shape.
- `Needs confirmation`: whether the runtime venv of issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md is versioned with the module set or updated separately when `uv.lock` changes.

## AI Implementation Instruction
- Keep the existing onefile paths and their tests passing.
- Never write into an installed set; build the new set beside it and switch.
- Do not touch `/opt/llm`; tests use temporary directories.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-134902
- **Related target files**: `tools/manage_binaries.py`, `tests/tools/test_manage_binaries.py`, `tools/TOOL_DESCRIPTIONS.md`, `deploy/deploy.sh`
