## Goal

- Satisfy REQ-002 and AC-3 (test-lock update within the pure reorganization): re-point all 5
  references in `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` — the
  `compute_effective_limits` import at `:32` to `shell_resource_limits`, the `shutil.which` patch
  target at `:72` to `shell_security_checks`, the two `resource.setrlimit` patch targets at `:141`
  and `:219` to `shell_resource_limits`, and the module-path mention in the test docstring at `:130`.
  Assertions are unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the 5 references are at
  `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py:32,72,130,141,219` (verified by grep
  at plan time).
- `scripts/mcp_servers/shell/shell_resource_limits.py` (seq 02) owns `compute_effective_limits` and
  imports `resource`; `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) owns the
  module-level `shutil` (sole `shutil.which` reader: `_sandbox_backend_error`).

## Design decisions

- The `:130` docstring mention is re-pointed by rephrasing the split-reference clause: the
  compute-without-apply path now has a single owner module, so the sentence names
  `shell_resource_limits.py` as its home instead of describing the (now-deleted) grab-bag split.

## Alternatives considered

- N/A: the Plan freezes the reference mapping; only the `:130` wording needed a judgment call,
  recorded above.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`

### Procedure
1. At `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py:32`, replace
   `from mcp_servers.shell.shell_service_static_helpers import compute_effective_limits` with
   `from mcp_servers.shell.shell_resource_limits import compute_effective_limits` (ruff rule I
   confirms placement).
2. At `:72`, swap the patch target string to
   `"mcp_servers.shell.shell_security_checks.shutil.which"`.
3. At `:141` and `:219`, swap the patch target strings to
   `"mcp_servers.shell.shell_resource_limits.resource.setrlimit"`.
4. At `:130`, in the docstring sentence "the case shows the compute-without-apply path the split in
   `shell_service_static_helpers.py` exists for", replace the clause "the split in
   `shell_service_static_helpers.py` exists for" with "that `shell_resource_limits.py` now owns"; the
   rest of the docstring (including the UNK-01 enforceability note) is unchanged.
5. Verify `grep -n shell_service_static_helpers
   tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` returns no hit; run
   `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q` and
   `uv run ruff check tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`.

### Method

- Import/patch-string swaps plus one docstring rephrase; every patched attribute resolves to the same
  module object in its new home, so the preview tests' stubbing and assertions are unchanged.

### Details

- The `:141`/`:219` `resource.setrlimit` patches must target `shell_resource_limits` because
  `set_resource_limits` there calls `resource.setrlimit` through that module's globals.
- No companion test files: this row is itself a test file.

## Compatibility considerations

- N/A: test-only edit; no public API or production behavior changes.

## Security considerations

- N/A: no production code changes; all stubbed behaviors are identical.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run pytest tests/mcp_servers/shell/test_shell_preview_no_side_effect.py -q` — same pass count
  as before.
- `uv run ruff check tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` — clean.
- The AC-3 lock suite runs after the deletion step (seq 10) and covers this file.

## Completion criteria

- `grep -n shell_service_static_helpers
  tests/mcp_servers/shell/test_shell_preview_no_side_effect.py` returns no hit; the file's tests pass
  and ruff is clean.

## Out of Scope

- Any change to the test's assertions, fixtures, or stubbed return values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the import and 3 patch strings; rephrase the `:130` docstring mention | Completed | 2026-12-25 | 2026-12-25 | Import → `shell_resource_limits` (ruff I moved it above `shell_service`, per the doc's "ruff rule I confirms placement"); shutil.which → checks; resource.setrlimit ×2 → resource_limits; `:130` clause → "path that `shell_resource_limits.py` now owns" |
| 2 | Run the file's pytest and ruff; verify no old-module reference remains | Completed | 2026-12-25 | 2026-12-25 | 5 passed, 1 warning; ruff clean (one `--fix` applied); grep for the old module: no hit |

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
- **Related target files**: `tests/mcp_servers/shell/test_shell_preview_no_side_effect.py`