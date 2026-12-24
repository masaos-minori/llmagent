## Goal

- Satisfy REQ-002 and AC-2 (doc re-point within the pure reorganization): update the single
  module-path reference in `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` at line 153 —
  `init_sandbox`'s home becomes `shell_security_checks.py`. Prose-only; no other doc content changes.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the reference is at
  `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:153` (verified by grep at plan time: line
  153 only).
- `scripts/mcp_servers/shell/shell_security_checks.py` (seq 04) owns `init_sandbox`, so the
  re-pointed claim stays true after the split.

## Design decisions

- N/A beyond the re-point: the reference names one function's module home and the Plan row freezes
  the destination; no content change beyond the path.

## Alternatives considered

- N/A: a one-path update leaves no design choice.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

### Procedure
1. At `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:153`, in the "**Sandbox note:**"
   paragraph, replace the backticked path
   `` `scripts/mcp_servers/shell/shell_service_static_helpers.py` `` inside
   "(`scripts/mcp_servers/shell/shell_service_static_helpers.py` `init_sandbox`)" with
   `` `scripts/mcp_servers/shell/shell_security_checks.py` `` (the `init_sandbox` token and the rest
   of the sentence are unchanged).
2. Verify `grep -n shell_service_static_helpers
   docs/22_mcp/mcp_06_01_configuration-file-inventory.md` returns no hit.

### Method

- Path-token swap only; the function name, the `RuntimeError`-at-init claim, and all surrounding
  prose stay identical, so the document's factual content is unchanged.

### Details

- No test files: docs row; prose-checked (no companion test files).

## Compatibility considerations

- N/A: documentation-only; no API or behavior changes.

## Security considerations

- N/A: the fail-closed startup claim restates unchanged code behavior; only the module location
  updates.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `grep -n shell_service_static_helpers
  docs/22_mcp/mcp_06_01_configuration-file-inventory.md` — no hit.
- The AC-2 scoped grep `git grep -l shell_service_static_helpers -- scripts/ tests/ docs/` runs after
  all three doc rows (seq 23, 24, 26) and must return no file.
- Prose review: the sentence reads correctly with the new path (function name unchanged).

## Completion criteria

- The reference names `shell_security_checks.py`; no old-module reference remains in the file; no
  other content changed.

## Out of Scope

- Any rewording, re-structuring, or content change beyond the one module path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-point the `:153` module path | Completed | 2026-12-25 | 2026-12-25 | → `shell_security_checks.py` (init_sandbox's home); the `init_sandbox` token and the RuntimeError-at-init claim unchanged. Superseded during the rebase onto upstream 23116acc1: the upstream rewrite replaced the whole sentence with an mcp_05_02 cross-reference and removed the stale reference, so the re-point hunk was dropped and the final tree keeps the upstream wording |
| 2 | Verify no old-module reference remains; prose-review the sentence | Completed | 2026-12-25 | 2026-12-25 | grep: no hit in the file; sentence reads correctly with the new path |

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
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`