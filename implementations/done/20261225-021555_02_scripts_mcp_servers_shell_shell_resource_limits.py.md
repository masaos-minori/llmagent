## Goal

- Satisfy REQ-001 (split the grab-bag helper module into four concern modules): create
  `scripts/mcp_servers/shell/shell_resource_limits.py` (new) carrying `_resource_limits_error`,
  `compute_effective_limits`, `set_resource_limits`, and `make_preexec` moved verbatim from
  `scripts/mcp_servers/shell/shell_service_static_helpers.py`, plus the six resource-limit constants
  (lines 54-62), with no logic, signature, or constant change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The source module is unchanged since the plan-evidence HEAD `3ed3f89d0`; every line-span claim
  below resolves at that HEAD.
- The constants sit at `scripts/mcp_servers/shell/shell_service_static_helpers.py:54-62` (with their
  interleaved comments); `_resource_limits_error` reads all five checkable constants at call time
  (`:130-134`) and `compute_effective_limits` reads them at `:574-578`.

## Design decisions

- This procedure creates `shell_resource_limits` (new), the module home of the four moved
  functions and the six resource-limit constants; sibling procedures import from it and re-point
  their patch targets to it in their own steps.
- Reader and constants share one namespace (Option A, settled in the round-1 amendment): the
  constant-patch monkeypatches (`tests/mcp_servers/shell/test_shell_health_posture.py:274`,
  `tests/mcp_servers/shell/test_shell_security_validation.py:272`,
  `tests/mcp_servers/shell/test_subprocess_runner.py:101` and `:282`,
  `tests/mcp_servers/shell/test_shell_outcome_mapping.py:82`) then stay on a single module, avoiding
  duplicate bindings.
- `_resource_limits_error` travels here rather than into the checks module: its only caller is the
  checks module's `validate_shell_security`, but the function reads the limits module's constants,
  so the checks module imports it across modules (private cross-module imports are an established
  convention in this package).

## Alternatives considered

- N/A: the Plan freezes the function-to-module mapping and the Option A reader/constants decision;
  no new design analysis is needed.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_resource_limits.py` (new)

### Procedure
1. Create the module with a module docstring naming the new path (house style mirrors the source
   module's header) and the imports the moved code needs: stdlib `os` and `resource`; `Callable`
   and `Sequence` from `collections.abc`; `EffectiveLimits` from `mcp_servers.shell.shell_models`
   (verified against the source module's import block at
   `scripts/mcp_servers/shell/shell_service_static_helpers.py:10-47` and the four function bodies).
2. Move the six constants (`_CPU_LIMIT_SAFETY_MULTIPLIER`, `_MIN_CPU_LIMIT_SEC`, `_BYTES_PER_MB`,
   `_MAX_OPEN_FILE_DESCRIPTORS`, `_MAX_SUBPROCESS_COUNT`, `_MAX_WRITTEN_FILE_MB`) verbatim from
   source lines 54-62, including the interleaved comments.
3. Move `_resource_limits_error` verbatim from source lines 123-139.
4. Move `compute_effective_limits` (source lines 560-579), `set_resource_limits` (lines 582-596),
   and `make_preexec` (lines 599-625) verbatim, in that order.
5. Run `uv run pytest tests/mcp_servers/shell/ -q` (per-extraction run).

### Method

- Verbatim move only: the nested `_preexec` closure stays nested and `set_resource_limits` keeps its
  signature (the pins read both, per its docstring).
- No `logging` import: `make_preexec`'s docstring forbids logging in the forked child ("No logging
  here — called in forked child").

### Details

- `set_resource_limits` remains the only `resource.setrlimit` call site (five calls, source lines
  593-597); the test patches of `resource.setrlimit` (mcp_service test `:558`, `:570`) follow the
  module that owns the call site.
- The `_preexec` closure applies groups, then GID, then UID, then limits (order frozen, REQ-008);
  the test patches of `os.setgroups`/`os.setgid`/`os.setuid` (mcp_service test `:594`, `:598`,
  `:615`, `:618`, `:630`, `:633`) follow the module that owns those reads.

## Compatibility considerations

- Public names unchanged; the production consumers (`scripts/mcp_servers/shell/shell_execution_plan.py:51-56`
  for `compute_effective_limits`, `scripts/mcp_servers/shell/subprocess_runner.py:21` for
  `make_preexec`) re-point in their own procedures (seq 07, 08), and the constant-patch tests
  re-point in their own procedures (seq 15, 17, 21, 22).

## Security considerations

- N/A: verbatim move; the RLIMIT values, the application order, and the preview never-call-rlimit
  contract (REQ-005) are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- Per-extraction: `uv run pytest tests/mcp_servers/shell/ -q` after the move (the importers still
  point at the old module until their own steps land).
- Phase-2 gates: `uv run mypy scripts/mcp_servers/shell/` and `uv run ruff check
  scripts/mcp_servers/shell/`, per the Plan's Tests.
- AC-1: per-function greps (`grep -rn "def <name>" scripts/mcp_servers/shell/`) show exactly one
  home for each of the four functions.

## Completion criteria

- `scripts/mcp_servers/shell/shell_resource_limits.py` exists with exactly the four functions and
  the six constants above, and no other top-level definitions.
- The per-extraction shell suite passes with the module in place.
- The AC-1 per-function greps show one home for each function.

## Out of Scope

- Any change to the functions' logic, signatures, docstrings, or constants.
- Re-pointing importers or tests (procedures seq 07, 08, 15, 17, 21, 22) and deleting the old
  module (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `shell_resource_limits.py` (new): move the six constants and four functions verbatim | Completed | 2026-12-25 | 2026-12-25 | Created `scripts/mcp_servers/shell/shell_resource_limits.py`; constants from source lines 54-62, functions from 123-139, 560-579, 582-596, 599-625, all verbatim |
| 2 | Run `uv run pytest tests/mcp_servers/shell/ -q` (per-extraction) | Completed | 2026-12-25 | 2026-12-25 | 368 passed, 1 warning — matches the pre-move state |
| 3 | Run mypy/ruff on `scripts/mcp_servers/shell/`; verify the AC-1 per-function greps | Completed | 2026-12-25 | 2026-12-25 | mypy clean (13 files, +1 new); ruff All checks passed; AC-1 greps show the new module owning all four defs — single-home state completes after seq 10 deletes the old module (plan-batch ordering) |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_resource_limits.py`