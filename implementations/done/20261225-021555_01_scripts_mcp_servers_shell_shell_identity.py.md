## Goal

- Satisfy REQ-001 (split the 733-line grab-bag helper module into four concern modules):
  create `scripts/mcp_servers/shell/shell_identity.py` (new) carrying `validate_execution_identity`
  and `identity_child_vars` moved verbatim from
  `scripts/mcp_servers/shell/shell_service_static_helpers.py` (lines 222-253 and 646-673), with no
  logic, signature, docstring, or constant change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The source module is unchanged since the plan-evidence HEAD `3ed3f89d0` (git diff empty); every
  line-span claim below resolves at that HEAD.
- `pwd.getpwnam` is used only inside the two moved functions (`scripts/mcp_servers/shell/shell_service_static_helpers.py:243`
  and `:662`), so the new module owns the `pwd` import; `os` is needed only for `os.getgroups()`
  inside `validate_execution_identity`.

## Design decisions

- Identity is one concern: both functions share the passwd lookup and the
  `REASON_IDENTITY_NOT_APPLIED` vocabulary, and the checks module's `_execution_identity_check` is
  the sole caller of `validate_execution_identity` (AST call graph, Plan evidence).
- The checks module (sibling procedure, seq 04) imports `validate_execution_identity` from here —
  one of the split's two intra-package edges; no other module imports from `shell_identity` (new).

## Alternatives considered

- N/A: the Plan freezes the function-to-module mapping (Design decision 1); the identity placement
  was settled in the round-1 verification and needs no new design analysis.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_identity.py` (new)

### Procedure
1. Create the module with a module docstring naming the new path (house style mirrors the source
   module's header) and the four imports the two functions need: stdlib `os` and `pwd`;
   `REASON_IDENTITY_NOT_APPLIED` from `shared.security.result_dto`; `ShellAuthorizationError` from
   `mcp_servers.shell.shell_models` (import block verified against the source module's imports at
   `scripts/mcp_servers/shell/shell_service_static_helpers.py:10-47` and the functions' bodies).
2. Move `validate_execution_identity` verbatim from source lines 222-253.
3. Move `identity_child_vars` verbatim from source lines 646-673.
4. Run `uv run pytest tests/mcp_servers/shell/ -q` (per-extraction run per the Issue's AI
   Implementation Instruction).

### Method

- Verbatim move only: signatures, bodies, docstrings, and the `REASON_IDENTITY_NOT_APPLIED` codes
  unchanged (Plan Out-of-Scope).
- Neither function references any other moved member, so the module needs no sibling imports and
  no collections/typing imports.

### Details

- `validate_execution_identity`: source `scripts/mcp_servers/shell/shell_service_static_helpers.py:222-253`;
  uses `os.getgroups()` for the inherited-identity case and `pwd.getpwnam` at `:243`; raises
  `ShellAuthorizationError` for root, unresolvable names, and uid 0.
- `identity_child_vars`: source `scripts/mcp_servers/shell/shell_service_static_helpers.py:646-673`;
  `pwd.getpwnam` at `:662`; returns the `HOME`/`USER`/`LOGNAME`/`SHELL` child variables for a
  switched identity, empty mapping for an inherited one.

## Compatibility considerations

- Public names unchanged; the sole production consumer (`scripts/mcp_servers/shell/shell_service.py:45`)
  re-points its import in its own procedure (seq 06), and the test locks re-point in their own
  procedures (seq 15, 21).

## Security considerations

- N/A: verbatim move; the identity checks and their fail-closed denials are unchanged.

## Rollback considerations

- N/A: revert the commit (the split lands as one revert-able change set).

## Validation plan

- Per-extraction: `uv run pytest tests/mcp_servers/shell/ -q` after the move (the importers still
  point at the old module until their own steps land, so the result must match the pre-move state).
- Phase-2 gates: `uv run mypy scripts/mcp_servers/shell/` (baseline: 11 files clean) and
  `uv run ruff check scripts/mcp_servers/shell/` (baseline: All checks passed), per the Plan's Tests.
- AC-1: `grep -rn "def validate_execution_identity" scripts/mcp_servers/shell/` and the same for
  `identity_child_vars` each show exactly one home module.

## Completion criteria

- `scripts/mcp_servers/shell/shell_identity.py` exists with exactly the two functions above and no
  other top-level definitions.
- The per-extraction shell suite passes with the module in place.
- The AC-1 per-function greps show one home for each function.

## Out of Scope

- Any change to the two functions' logic, signatures, docstrings, or constants.
- Re-pointing importers or tests (procedures seq 06, 15, 21) and deleting the old module (seq 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `shell_identity.py` (new): move the two functions and their imports verbatim | Completed | 2026-12-25 | 2026-12-25 | Created `scripts/mcp_servers/shell/shell_identity.py`; functions moved verbatim from source lines 222-253 and 646-673 |
| 2 | Run `uv run pytest tests/mcp_servers/shell/ -q` (per-extraction) | Completed | 2026-12-25 | 2026-12-25 | 368 passed, 1 warning — matches the pre-move state (importers still on the old module) |
| 3 | Run mypy/ruff on `scripts/mcp_servers/shell/`; verify the AC-1 per-function greps | Completed | 2026-12-25 | 2026-12-25 | mypy clean (12 files, +1 new); ruff All checks passed; AC-1 greps show the new module owning both defs — single-home state completes after seq 10 deletes the old module (plan-batch ordering) |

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
- **Related target files**: `scripts/mcp_servers/shell/shell_identity.py`