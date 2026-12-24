## Goal

- Satisfy REQ-001 and AC-2 (stale-reference fix within the grab-bag split): update the comment at
  `scripts/mcp_servers/shell/shell_models.py:488` that names the deleted module as the limits
  computation's owner. Comment-only; no code change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The file is unchanged since the plan-evidence HEAD `3ed3f89d0`;
  `scripts/mcp_servers/shell/shell_models.py:488` is the file's only reference to the old module
  (verified by grep at plan time; the mention sits in the `EffectiveLimits` docstring block at
  `:485-490`).
- `scripts/mcp_servers/shell/shell_resource_limits.py` (seq 02) exists by this step; `compute_effective_limits`
  there computes the effective values and imports `EffectiveLimits` from this module, so the comment's
  factual claim stays true after the swap.

## Design decisions

- N/A beyond the re-point: the comment's claim ("computes them and already imports this module, so no
  other row can own the record") holds verbatim for the new owner module; only the module name
  changes.

## Alternatives considered

- N/A: a one-token update leaves no design choice.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_models.py`

### Procedure
1. In the `EffectiveLimits` docstring at `scripts/mcp_servers/shell/shell_models.py:485-490`, replace
   the `shell_service_static_helpers.py` mention at `:488` with `shell_resource_limits.py`; the
   surrounding sentences — including the historical plan-row amendment note (approved 2026-12-09) —
   are unchanged.
2. Verify `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_models.py` returns no
   hit; run `uv run ruff check scripts/mcp_servers/shell/shell_models.py`.

### Method

- Comment-only: the docstring text changes, but no code, signature, or behavior changes; the record's
  declaration location stays here.

### Details

- The sentence at `:488` currently reads "because `shell_service_static_helpers.py` computes them and
  already imports this module, so no other row can own the record"; after the edit it names
  `shell_resource_limits.py`, the new home of `compute_effective_limits` (seq 02), which imports
  `EffectiveLimits` from this module.
- No test files: comment-only row; the shell suite in the batch gates locks the module's behavior.

## Compatibility considerations

- N/A: comment-only; no API or behavior changes.

## Security considerations

- N/A: no code changes.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- `grep -n shell_service_static_helpers scripts/mcp_servers/shell/shell_models.py` — no hit (feeds the
  AC-2 no-hit grep over `scripts/`).
- `uv run ruff check scripts/mcp_servers/shell/shell_models.py` — clean.
- `uv run pytest tests/mcp_servers/shell/ -q` — same pass count (docstring-only edit; the batch gates
  cover the file).

## Completion criteria

- The docstring names `shell_resource_limits.py`; no old-module reference remains in the file; ruff is
  clean.

## Out of Scope

- Any rewording beyond the module-name swap, and any code change in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Swap the `:488` module mention in the `EffectiveLimits` docstring | Completed | 2026-12-25 | 2026-12-25 | `shell_service_static_helpers.py` → `shell_resource_limits.py`; surrounding sentences unchanged |
| 2 | Verify no old-module reference remains; run ruff | Completed | 2026-12-25 | 2026-12-25 | grep: no hit; ruff clean; suite 366 passed, 2 failed — the same two expected mid-batch reds as seq 08 (seq 15 and seq 22 fix them) |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_models.py`