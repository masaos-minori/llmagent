# Run the services through a launcher stub on a shared runtime venv

## Priority
Medium

## Summary
Provide the production runtime for the module build: a runtime venv on the host with the locked third-party dependencies, and one small native launcher stub that every program name in `/opt/llm/bin` hard-links to. The stub starts the shared interpreter on the compiled modules and the entry dispatcher of issues/20261226-134900_binmod001_build-extension-modules.md, so no process extracts a payload.

## Background
- Every onefile process extracts its whole payload to `{TEMP}/onefile_<pid>_<time>_<random>` (the Nuitka default spec) and removes it on exit. For the file-read MCP server that was 263 MB on `/tmp`, which is a 1.9 GB tmpfs on a host with 3.7 GB of RAM (`Operationally observed` 2026-12-26: `du -sm /tmp/onefile_*`, `df -m /tmp`, `free -m`).
- The same server per process (`Operationally observed`, `/proc/<pid>/smaps_rollup`): as a onefile binary, Pss_Anon 41.6 MB plus the tmpfs copy, plus a loader process that maps the 65 MB binary; from the compiled `.so` files on a plain interpreter, Pss 59.5 MB (Pss_Anon 38.0 MB, Pss_File 21.5 MB) and no tmpfs use.
- Third-party and standard-library imports hold most of the heap: in an import breakdown, first-party code added 2.9 MB of about 48 MB (`Operationally observed`). The gain comes from removing the extraction and sharing file pages, not from compiling more code.
- In strict mode `CommandValidator` accepts only a regular file whose realpath's parent is exactly the allowed binary directory (`/opt/llm/bin`, or `LLMAGENT_BINARY_DIR`), so an interpreter path or a symlink into a venv is rejected (`Explicit in code`: `_inside_allowed_binary_dir` in `scripts/agent/http_lifecycle_command_validator.py`). Hard links pass; `tools/manage_binaries.py` already places hard-linked names.
- A server's configured `env` cannot override `PATH`, `PYTHONPATH`, `LD_LIBRARY_PATH`, `HOME`, or `USER` (`Explicit in code`: `_DEFAULT_PROTECTED_ENV_VARS`).
- `config/agent.toml` launches each subprocess MCP server as `/opt/llm/bin/mcp_<server>` (`Explicit in code`: `rg -n "/opt/llm/bin/" config/*.toml`).
- `/opt/llm/venv` does not exist on the deploy host (`Operationally observed`, `ls -d /opt/llm/venv`), although `deploy/deploy.sh` looks there for the Sudachi dictionary and copies `pyproject.toml`, `.python-version`, and `uv.lock` to `/opt/llm/` (`Explicit in code`).

## Problem
N/A: this issue builds the runtime that issues/20261226-134903_binmod004_retire-onefile-binaries.md switches to; the problem it solves is stated there.

## Reason for Change
Prerequisite of the cutover in issues/20261226-134903_binmod004_retire-onefile-binaries.md.

## Implementation Intent
- Runtime venv: created on the host from `uv.lock` with the development group excluded and the lock unchanged (the existing `UV_PROD_FLAGS` of `deploy/deploy.sh`), at a fixed location under `/opt/llm`, on the Python version of `.python-version`.
- Launcher stub: one small C program built from source in the repository, independent of Nuitka. It takes the program name from how it was invoked (the hard-link name) and replaces itself (exec) with the runtime interpreter running the entry dispatcher with that name and the remaining arguments. No extra resident process remains.
- The interpreter runs isolated from the caller's environment (`PYTHONPATH`, `PYTHONHOME`, user site), and the stub sets the module search path itself, so environment variables cannot redirect what is imported.
- Each program name in `/opt/llm/bin` (`agent`, the ten `mcp_<server>`, `eventbus`, `llmctl`) is a hard link to the stub, so `config/agent.toml` and `CommandValidator` need no change.
- The stub exits non-zero with a message naming the missing path when the interpreter or the module directory is missing.

## Target Files or Areas
- New C source of the stub and its build step under `deploy/` (Unknown: exact names)
- `deploy/deploy.sh` (runtime venv provisioning step)
- `scripts/agent/http_lifecycle_command_validator.py` (read only; tested against)
- New tests under `tests/deploy/`

## Required Changes
- Add the stub source and its build step.
- Add runtime venv provisioning: create or update it, verify the interpreter version, and verify that no development-group package is installed.
- Add tests: name dispatch through hard links, argument pass-through, exit status and message when the interpreter or the module directory is missing, isolation from `PYTHONPATH`, and acceptance of a hard-linked stub name by `CommandValidator` in strict mode.

## Constraints
- No new long-running process, and no extraction to any temporary directory.
- The stub, the runtime venv, and the module directory must not be group- or world-writable, matching the validator's trust model for `/opt/llm/bin`.
- Production holds no first-party Python source (`rules/env.md` "Architecture"): compiled modules only.
- A deployment runs only on the user's instruction.

## Acceptance Criteria
- Invoking any program name through a hard link to the stub starts the dispatcher with that name, and the process list shows the interpreter, not the stub, as the running process.
- `CommandValidator` in strict mode accepts the hard-linked stub names (test).
- A `PYTHONPATH` set in the caller's environment does not change what is imported (test).
- A missing interpreter or module directory gives a non-zero exit and a message that names the missing path (test).
- Runtime venv provisioning fails when the interpreter version differs from `.python-version` or a development-group package is present (test).

## Testing Expectations
Tests under `tests/deploy/` with a temporary directory standing in for `/opt/llm`; `uv run python tools/run_validation_gates.py`; the check on the deploy host is part of issues/20261226-134903_binmod004_retire-onefile-binaries.md.

## Documentation Impact
Covered by issues/20261226-134903_binmod004_retire-onefile-binaries.md: the deployment documents describe the runtime layout when it goes into use.

## Out of Scope
- Changing `CommandValidator`'s rules or the commands in `config/agent.toml`.
- Switching the deploy and service scripts (issues/20261226-134903_binmod004_retire-onefile-binaries.md); swap and rollback of artifacts (issues/20261226-134902_binmod003_manage-module-artifacts.md).
- Removing the onefile builds.

## Dependencies
- Depends on issues/20261226-134900_binmod001_build-extension-modules.md (the dispatcher's name and the module layout).
- Blocks issues/20261226-134903_binmod004_retire-onefile-binaries.md.

## Unresolved Questions
- `Needs confirmation`: how the host obtains the locked packages: network access at deploy time, a local wheel cache, or a wheelhouse shipped with the deploy.
- `Needs confirmation`: which interpreter the runtime venv uses (the uv-managed CPython of the deploying user, or a system-wide installation), and the permissions of its location.
- `Needs confirmation`: whether the Sudachi dictionary inside the runtime venv makes the separate dictionary copy in `deploy/deploy.sh` unnecessary.
- `Needs confirmation`: page sharing across all services is inferred from shared file mappings; it was not measured with all services running at once.

## AI Implementation Instruction
- Do not modify `CommandValidator` or `config/agent.toml`.
- Keep the stub minimal: name derivation, search-path setup, exec, error reporting. No configuration parsing.
- Do not create or change anything under `/opt/llm`; tests use temporary directories.
- Report the open questions about the package source and the interpreter before writing the provisioning step.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-134901
- **Related target files**: new stub source and build step under `deploy/`, `deploy/deploy.sh`, `scripts/agent/http_lifecycle_command_validator.py` (read only), new tests under `tests/deploy/`
