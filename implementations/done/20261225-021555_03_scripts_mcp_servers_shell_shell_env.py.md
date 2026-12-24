## Goal

- Satisfy REQ-001 (split the grab-bag helper module into four concern modules): create
  `scripts/mcp_servers/shell/shell_env.py` (new) carrying `is_loader_env_key`, `resolve_executable`,
  `is_secret_env_key`, `_compose_command_env`, `build_command_env`, and `command_env_key_names`
  moved verbatim from `scripts/mcp_servers/shell/shell_service_static_helpers.py`, plus the four
  env constants (lines 68-89), with no logic, signature, or constant change and no `shutil`
  dependency.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The source module is unchanged since the plan-evidence HEAD `3ed3f89d0`; every line-span claim
  below resolves at that HEAD.
- `resolve_executable` (source lines 178-219) resolves with `os.path` only and never touches
  `shutil` — the Plan's earlier claim that it uses `shutil.which` was wrong at plan time and was
  corrected in the round-2 verification.
- The 10 `shutil.which` monkeypatch fixtures control firejail presence for `ShellService`
  construction or `init_sandbox`; their patched reader is the checks module's
  `_sandbox_backend_error` (source line 111), so all 10 follow the checks module (seq 04), not this
  one.

## Design decisions

- This procedure creates `shell_env` (new), the module home of the six moved functions and the
  four env constants; sibling procedures import from it and re-point their patch targets to it in
  their own steps.
- Env/executable resolution is one concern: all six functions share the four env constants and the
  `os.path`/`Mapping` surface, and `_compose_command_env` is the single decision boundary both
  consumers read.
- The module takes no `shutil` import: `resolve_executable` needs none, and an unused import would
  fail ruff F401; every `shutil.which` patch target follows the checks module instead.

## Alternatives considered

- N/A: the Plan freezes the function-to-module mapping; the no-shutil finding came from the
  round-2 re-verification and needs no new design analysis.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_env.py` (new)

### Procedure
1. Create the module with a module docstring naming the new path (house style mirrors the source
   module's header) and the imports the six functions need: stdlib `os`; `Mapping` from
   `collections.abc`; `Final` from `typing`; `REASON_DUPLICATE_BASENAME`,
   `REASON_PATH_OUT_OF_BOUNDARY`, and `REASON_SYMLINK_ESCAPE` from `shared.security.result_dto`;
   `ShellAuthorizationError` from `mcp_servers.shell.shell_models` (verified against the source
   module's import block at `scripts/mcp_servers/shell/shell_service_static_helpers.py:10-47` and
   the function bodies).
2. Move the four constants (`_BASE_ENV_KEYS`, `_BASE_ENV_PREFIXES`, `_SECRET_ENV_SEGMENTS`,
   `_LOADER_ENV_KEYS`) verbatim from source lines 68-89, including the interleaved comments.
3. Move `is_loader_env_key` (source lines 169-175) and `resolve_executable` (lines 178-219)
   verbatim.
4. Move `is_secret_env_key` (source lines 628-643), `_compose_command_env` (lines 676-704),
   `build_command_env` (lines 707-717), and `command_env_key_names` (lines 720-733) verbatim.
5. Run `uv run pytest tests/mcp_servers/shell/ -q` (per-extraction run), then the companion test
   file after its step (see Companion test files).

### Method

- Verbatim move only: `_compose_command_env` keeps its `identity_vars: Mapping[str, str] = {}`
  default and every signature stays as the pins read them.
- No `shutil` import (see Design decisions); the resolver's search-path, symlink, and ambiguity
  rules are untouched.

### Details

- `resolve_executable`: the canonical contract rules (the plan's `UNK-04` owner decision) — bare
  base name only, `shell_path`-declared directories only, regular executable files only, symlinked
  candidates refused, ambiguous basenames refused; denial messages name the rule, never the token
  or the resolved file.
- `_compose_command_env`: copies only the base allowlist keys, merges the caller env, applies the
  identity variables, sets the server `PATH` last, then drops every secret-shaped and loader key —
  the single env decision both `build_command_env` and `command_env_key_names` read.

### Companion test files
- `tests/mcp_servers/shell/test_shell_command_env.py`
  - Procedure: re-point the from-import at `:12-15` (`build_command_env`, `is_secret_env_key`) to
    `mcp_servers.shell.shell_env`, and the `shutil.which` monkeypatch target string at `:23` to
    `mcp_servers.shell.shell_security_checks` (a firejail-presence fixture; the patched reader is
    the checks module's `_sandbox_backend_error`).
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q` passes with no
    assertion change.

## Compatibility considerations

- Public names unchanged; the production consumer (`scripts/mcp_servers/shell/shell_execution_plan.py:51-56`
  for `build_command_env`, `command_env_key_names`, and `resolve_executable`) re-points in its own
  procedure (seq 07), the stale docstring mention at
  `scripts/mcp_servers/shell/shell_error_codes.py:114` re-points in seq 25, and the test locks
  re-point in seq 15, 18, 21 plus the companion above.

## Security considerations

- N/A: verbatim move; the env allowlist, the secret/loader key rules, and the resolver's denial
  rules are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- Per-extraction: `uv run pytest tests/mcp_servers/shell/ -q` after the move (the importers still
  point at the old module until their own steps land).
- Companion: `uv run pytest tests/mcp_servers/shell/test_shell_command_env.py -q` after the
  companion step.
- Phase-2 gates: `uv run mypy scripts/mcp_servers/shell/` and `uv run ruff check
  scripts/mcp_servers/shell/`, per the Plan's Tests.
- AC-1: per-function greps (`grep -rn "def <name>" scripts/mcp_servers/shell/`) show exactly one
  home for each of the six functions.

## Completion criteria

- `scripts/mcp_servers/shell/shell_env.py` exists with exactly the six functions and four constants
  above, no `shutil` import, and no other top-level definitions.
- The per-extraction shell suite and the companion test file pass.
- The AC-1 per-function greps show one home for each function.

## Out of Scope

- Any change to the functions' logic, signatures, docstrings, or constants.
- A `shutil` import (not needed) and any `shutil.which` patch target (those follow the checks
  module).
- Re-pointing importers (procedures seq 07, 25) and deleting the old module (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `shell_env.py` (new): move the four constants and six functions verbatim, no `shutil` import | Completed | 2026-12-25 | 2026-12-25 | Created `scripts/mcp_servers/shell/shell_env.py`; constants from source lines 65-89 (header comment included), functions from 169-175, 178-219, 628-643, 676-704, 707-717, 720-733, all verbatim; no `shutil` import |
| 2 | Re-point `tests/mcp_servers/shell/test_shell_command_env.py` (companion): import `:12-15` and patch target `:23` | Completed | 2026-12-25 | 2026-12-25 | Import → `shell_env`; patch target → `shell_security_checks.shutil.which`. Ordering note: re-point deferred until after the seq 04 module exists (patch target must be importable); the fixture's effect is fully live once seq 06 re-points `shell_service.py` — host has firejail, so the run passes in the interim |
| 3 | Run the per-extraction shell suite and the companion test file | Completed | 2026-12-25 | 2026-12-25 | Suite 368 passed, 1 warning; companion 31 passed, 1 warning — no assertion change |
| 4 | Run mypy/ruff on `scripts/mcp_servers/shell/`; verify the AC-1 per-function greps | Completed | 2026-12-25 | 2026-12-25 | mypy clean (15 files); ruff All checks passed (also on the three touched test files); AC-1 single-home state completes after seq 10 deletes the old module (plan-batch ordering) |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261224-142112_mcpsrv007_shell-helpers-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-160520_mcpsrv007_shell-helpers-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-021555
- **Related target files**: `scripts/mcp_servers/shell/shell_env.py`, `tests/mcp_servers/shell/test_shell_command_env.py`