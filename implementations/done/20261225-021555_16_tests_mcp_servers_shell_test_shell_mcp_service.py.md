## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point all 18
  references in `tests/mcp_servers/shell/test_shell_mcp_service.py` — the 3 alias imports at
  `:43-47` split across `shell_security_checks` and `shell_resource_limits`, the `shutil.which`
  patch strings at `:84`/`:335` follow to checks, the 13 resource/`os`/`set_resource_limits` patch
  strings at `:558`-`:635` follow to `shell_resource_limits`, and the `pwd.getpwnam` patch string at
  `:760` follows to `shell_identity`. Assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the references are at
  `tests/mcp_servers/shell/test_shell_mcp_service.py:43,44,45,84,335,558,570,585,594,598,602,615,618,620,630,633,635,760`
  (verified by grep at plan time; the largest test consumer).
- The new modules exist by this step: `shell_security_checks` (seq 04; owns `init_sandbox` and the
  module-level `shutil`), `shell_resource_limits` (seq 02; owns `make_preexec`,
  `set_resource_limits`, and imports `resource` and `os`), `shell_identity` (seq 01; imports `pwd`).

## Design decisions

- The 3 alias imports at `:43-47` are replaced by 3 single-line imports — `make_preexec` and
  `set_resource_limits` from `shell_resource_limits`, `init_sandbox` from `shell_security_checks` —
  keeping the file's one-alias-per-line style; isort order (`shell_resource_limits` <
  `shell_security_checks` < `shell_service`) places them directly above the existing
  `from mcp_servers.shell.shell_service import ShellService` line.
- Patch strings swap only the module prefix; every patched attribute resolves to the same module
  object in its new home, so the patch semantics are unchanged.

## Alternatives considered

- N/A: the Plan freezes the reference mapping; the re-points are forced by the new homes.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_mcp_service.py`

### Procedure
1. Replace the imports at `tests/mcp_servers/shell/test_shell_mcp_service.py:43-47` with
   `from mcp_servers.shell.shell_resource_limits import make_preexec as _make_preexec`,
   `from mcp_servers.shell.shell_resource_limits import set_resource_limits as _set_resource_limits`,
   and `from mcp_servers.shell.shell_security_checks import init_sandbox as _init_sandbox` (the
   `:45-47` parenthesized block collapses to one line; placed above the `shell_service` import).
2. Swap the `shutil.which` patch strings at `:84` and `:335` to the
   `mcp_servers.shell.shell_security_checks.shutil.which` prefix.
3. Swap the patch strings at `:558`, `:570` (`resource.setrlimit`); `:585`, `:602`, `:620`, `:635`
   (`set_resource_limits`); `:594`, `:598`, `:615`, `:618`, `:630`, `:633` (`os.setgid`/`os.setuid`)
   to the `mcp_servers.shell.shell_resource_limits.` prefix.
4. Swap the `pwd.getpwnam` patch string at `:760` to
   `"mcp_servers.shell.shell_identity.pwd.getpwnam"`.
5. Verify `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_shell_mcp_service.py`
   returns no hit; run `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_shell_mcp_service.py`.

### Method

- Mechanical re-point; `_init_sandbox`, `_make_preexec`, and `_set_resource_limits` bind to the same
  function objects as before, and each patch target names the same attribute object in its new
  module, so every test's stubbing and assertions are unchanged.

### Details

- The `set_resource_limits` patch strings at `:585`-`:635` must target `shell_resource_limits`
  because `make_preexec` there resolves the name through that module's globals.
- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; all stubbed behaviors are identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q` — all service tests pass
  (same count as before).
- `uv run ruff check tests/mcp_servers/shell/test_shell_mcp_service.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers tests/mcp_servers/shell/test_shell_mcp_service.py` returns no
  hit; the file's tests pass and ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or stubbed return values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the 3 alias imports and the 15 patch strings | Completed | 2026-12-25 | 2026-12-25 | Imports → `shell_resource_limits` (make_preexec, set_resource_limits) + `shell_security_checks` (init_sandbox), placed above the `shell_service` import per isort; patch strings: shutil.which ×2 → checks, resource.setrlimit ×2 + set_resource_limits ×4 + os.setgid ×3 + os.setuid ×3 → resource_limits, pwd.getpwnam → shell_identity |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 60 passed, 1 warning; ruff clean (one `--fix` applied: ruff wraps the 95-char `set_resource_limits` alias import in parentheses, one-alias-per-line style kept); grep for the old module: no hit. Follow-up at seq 10: `ruff format` collapsed the `os.setgid`/`os.setuid` patch calls onto single lines (shorter module names) — formatting only, assertions unchanged |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-142112_mcpsrv007_shell-helpers-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-160520_mcpsrv007_shell-helpers-module-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-021555
- **Related target files**: `tests/mcp_servers/shell/test_shell_mcp_service.py`