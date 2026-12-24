## Goal

- Satisfy REQ-001 and AC-1/AC-2 (stale-reference fixes within the grab-bag split): re-point the two
  stale citations in the `code_for_exception` docstring at
  `scripts/mcp_servers/shell/shell_error_codes.py:114-115` — the executable resolver's home becomes
  `shell_env.py` (the module's new home for `resolve_executable`), and the adjacent dead CWD-check
  citation `shell_service.py:403` (out of range at HEAD; the file is 341 lines) is refreshed to the
  CWD check's actual `REASON_SYMLINK_ESCAPE` raise site `shell_execution_plan.py:227`. Docstring only;
  no code change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`; the docstring citations are at
  `scripts/mcp_servers/shell/shell_error_codes.py:114` (resolver) and `:115` (CWD check) inside the
  `code_for_exception` docstring at `:109-123` (verified at plan amendment time).
- `scripts/mcp_servers/shell/shell_env.py` (seq 03) exists by this step and owns `resolve_executable`.
- The CWD-check raise site `scripts/mcp_servers/shell/shell_execution_plan.py:227`
  (`code=REASON_SYMLINK_ESCAPE` inside `resolve_plan_cwd`, def at `:202`) is re-verified at
  implementation time: seq 07's import restructure keeps the region's net line count unchanged
  (15 lines before and after), so `:227` is expected to hold; the grep in the procedure below is the
  guard.

## Design decisions

- The resolver citation drops its `:190` line suffix and names the module only: a verbatim move into
  a new module file does not preserve the old line number, and the module path is the stable home
  (the Plan row says "to the resolver's new home shell_env.py").
- The CWD-check citation keeps a line number (`:227`) because the raise site is verifiable by grep and
  the citation's value is pinning the exact raise; the docstring's factual claim ("both record it")
  stays true.

## Alternatives considered

- N/A: the Plan row freezes the resolver re-point; the CWD re-point target was settled by grep during
  plan amendment (the only `REASON_SYMLINK_ESCAPE` raise for the CWD path).

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_error_codes.py`

### Procedure
1. Run `grep -n "code=REASON_SYMLINK_ESCAPE" scripts/mcp_servers/shell/shell_execution_plan.py` and
   note the raise-site line (expected `:227` at HEAD; use the grep result if seq 07 shifted it).
2. In the `code_for_exception` docstring, replace the resolver citation
   ``(`scripts/mcp_servers/shell/shell_service_static_helpers.py:190`)`` at `:114` with
   ``(`scripts/mcp_servers/shell/shell_env.py`)``.
3. Replace the CWD citation ``(`scripts/mcp_servers/shell/shell_service.py:403`)`` at `:115` with
   ``(`scripts/mcp_servers/shell/shell_execution_plan.py:<line from step 1>`)``; the rest of the
   docstring and all code are unchanged.
4. Verify `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_error_codes.py`
   returns no hit; run `uv run ruff check scripts/mcp_servers/shell/shell_error_codes.py`.

### Method

- Docstring-only: two citation strings change; no code, signature, vocabulary, or behavior changes;
  the `REASON_SYMLINK_ESCAPE` record stays declared identically.

### Details

- The docstring sentence names the two `REASON_SYMLINK_ESCAPE` recorders: the executable resolver
  (old module `:190` area; new home `shell_env.py`) and the CWD check (raise at
  `shell_execution_plan.py:227` inside `resolve_plan_cwd`). The `shell_service.py:403` citation was
  already dead at HEAD (341-line file) — pre-split drift corrected here per the amended Plan row.
- No test step: docstring-only edit; the batch gates (ruff, mypy, lock suite) cover the file.

## Compatibility considerations

- N/A: docstring-only; the closed code vocabulary and all runtime behavior are unchanged.

## Security considerations

- N/A: no production code changes; the denial-reportability contract is unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `uv run ruff check scripts/mcp_servers/shell/shell_error_codes.py` — clean.
- `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_error_codes.py` — no hit
  (feeds the AC-2 no-hit grep over `scripts/`).
- The batch's full gates (mypy, ruff, diff-cover, validation gates) cover the file.

## Completion criteria

- The docstring names `shell_env.py` for the resolver and a verified in-range line for the CWD check;
  no old-module reference remains in the file; ruff is clean.

## Out of Scope

- Any change to the docstring's factual claims beyond the two citation re-points, and any code change
  in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify the CWD raise-site line; re-point both docstring citations | Completed | 2026-12-25 | 2026-12-25 | grep confirmed `code=REASON_SYMLINK_ESCAPE` at `shell_execution_plan.py:227` (seq 07's net-zero line change held); resolver citation → `shell_env.py` (no line suffix), CWD citation → `shell_execution_plan.py:227` |
| 2 | Verify no old-module reference remains; run ruff on the file | Completed | 2026-12-25 | 2026-12-25 | grep: no hit; ruff clean (the pre-existing 97-char docstring lines show E501 is not enforced on this file; the new 104-char line follows suit) |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_error_codes.py`