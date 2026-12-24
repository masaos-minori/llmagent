## Goal

- Satisfy REQ-002 and AC-2 (doc re-point within the pure reorganization): update the 2 module-path
  references in `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` that name the deleted module
  — line 94 (`resolve_executable()` → `shell_env.py`) and line 102 (`validate_shell_security()` →
  `shell_security_checks.py`). Prose-only; no other doc content changes.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the references are at
  `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:94` and `:102` (verified by grep at plan
  time: `grep -n shell_service_static_helpers` → lines 94, 102 only).
- `scripts/mcp_servers/shell/shell_env.py` (seq 03) owns `resolve_executable` and
  `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) owns `validate_shell_security`, so
  both re-pointed claims stay true after the split.

## Design decisions

- N/A beyond the re-point: each reference names one function's module home, and the Plan row freezes
  both destinations; no content change beyond the two paths.

## Alternatives considered

- N/A: a two-path update leaves no design choice.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure
1. At `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:94`, in the "**Executable resolution**"
   paragraph, replace the backticked path
   `` `scripts/mcp_servers/shell/shell_service_static_helpers.py` `` with
   `` `scripts/mcp_servers/shell/shell_env.py` `` (the sentence continues ": the executable operand
   must be a base name ..."; unchanged).
2. At `:102`, in the "**Enforcement:**" blockquote, replace the backticked path
   `` `scripts/mcp_servers/shell/shell_service_static_helpers.py` `` inside
   "(`validate_shell_security()` in ...)" with `` `scripts/mcp_servers/shell/shell_security_checks.py` ``.
3. Verify `grep -n shell_service_static_helpers
   docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` returns no hit.

### Method

- Path-token swap only; the function names, behavioral claims, and all surrounding prose stay
  identical, so the document's factual content is unchanged.

### Details

- The `init_sandbox()` mention in the Security Note at `:100` carries no module path and stays
  unchanged (grep confirms it is not a reference to the old module).
- No test files: docs row; prose-checked (no companion test files).

## Compatibility considerations

- N/A: documentation-only; no API or behavior changes.

## Security considerations

- N/A: the security claims are restatements of unchanged code behavior; only module locations update.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `grep -n shell_service_static_helpers
  docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` — no hit.
- The AC-2 scoped grep `git grep -l shell_service_static_helpers -- scripts/ tests/ docs/` runs after
  all three doc rows (seq 23, 24, 26) and must return no file.
- Prose review: the two sentences read correctly with the new paths (function names unchanged).

## Completion criteria

- Both references name the new home modules; no old-module reference remains in the file; no other
  content changed.

## Out of Scope

- Any rewording, re-structuring, or content change beyond the two module paths.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `:94` and `:102` module paths | Completed | 2026-12-25 | 2026-12-25 | `:94` → `shell_env.py` (resolve_executable's home); `:102` → `shell_security_checks.py` (validate_shell_security's home); surrounding prose unchanged |
| 2 | Verify no old-module reference remains; prose-review the two sentences | Completed | 2026-12-25 | 2026-12-25 | grep: no hit in the file; both sentences read correctly with the new paths; the `:100` init_sandbox mention carries no path and stayed unchanged |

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
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`