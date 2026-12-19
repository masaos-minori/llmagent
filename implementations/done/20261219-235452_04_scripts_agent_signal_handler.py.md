## Goal

- Record the keep decision for the Windows console control-handler path in the comments of the Windows fallback region of `scripts/agent/signal_handler.py`, stating that the pywin32 branch is dormant in this repository and the ctypes branch is the reachable one (REQ-004: the keep decision records the dormant pywin32 fact; REQ-006: both registration branches stay).

## Scope
**Release unit**: N/A: not part of a release unit

- **In-Scope**: comments in `_register_windows_fallback` and `_register_ctypes_fallback` in `scripts/agent/signal_handler.py`.
- **Out-of-Scope**: both registration branches' code, the module-level event lists (`_INTERRUPT_EVENTS`, `_SHUTDOWN_EVENTS`), the POSIX signal path, and the module docstring.

## Assumptions

- Owner decision (Plan UNK-001, non-blocking, resolved with the recommended option): keep the whole non-POSIX path and record the dormant-pywin32 fact. If the owner confirms no Windows deployment, deleting the block plus the two `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` clauses is a separate follow-up Issue; if Windows is intended, the pywin32 branch alone can be dropped because `pywin32` is undeclared (Plan Unknowns).
- Repository evidence (verified again in this cycle): `pyproject.toml` has no `pywin32` entry in `dependencies`; `uv.lock` lists it only as a `sys_platform == 'win32'` dependency of `mcp` and of the dev tool `semgrep`, so in this repository's installs `import win32api` raises `ImportError` and the ctypes branch is the one that would run.
- `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` documents the Windows close, logoff, and shutdown events as beginning graceful shutdown; that documentation claim is unchanged by this Plan.
- No overlap with the other replrev Plans reaches this file (`tools/check_plan_target_overlaps.py` lists no sibling Plan targeting it).

## Design decisions

- Comment-only change: both branches stay (REQ-006). The decision text is placed inside the fallback region so a future deletion reader finds the evaluated decision where the code lives, per the Plan's Design ("Recording each reason in code is what turns an unevaluated branch into an evaluated decision").

## Alternatives considered

- Deleting the pywin32 branch now: rejected; `pywin32` being undeclared makes it dormant, not dead — a Windows deployment that installs it transitively would take that branch first, and the owner has not confirmed the platform policy (Plan UNK-001).

## Implementation
### Target file
`scripts/agent/signal_handler.py`

### Procedure
1. In `_register_windows_fallback`, extend the comment on the `import win32api` line (or add a comment above the try block) stating: `pywin32` is not a declared dependency of this repository (`uv.lock` carries it only as a win32-marker transitive of `mcp` and `semgrep`), so this branch is dormant here and the ctypes fallback below is the reachable registration path; both branches are kept by decision pending the owner's Windows-platform question (Plan UNK-001).
2. In `_register_ctypes_fallback`, extend the first line of its docstring body (or a comment above the ctypes getattr calls) to state that this is the reachable branch in this repository's installs.

### Method
- Comment additions only inside the two fallback methods; no code, import, or noqa-comment relocation.

### Details
- Keep the existing `# noqa: PLC0414` justification comments intact (they satisfy the linter rule and the decision text is added next to them, not in place of them).
- The ctypes registration must remain import-safe on POSIX (the existing `getattr(ctypes, "WINFUNCTYPE")` pattern and its comment stay untouched).

## Compatibility considerations

- AC-3 (Plan): `uv run python tools/check_compat_shims.py` still reports "All checks passed"; `uv run pytest tests/agent/test_signal_handler.py -q` passes unchanged (the module tests cover only the failure path, as their module docstring states).
- AC-5 (Plan): `rg -n "win32api|WINFUNCTYPE" scripts/` reports the same sites as before.

## Security considerations

- N/A: comment text only; the deferred-import pattern that prevents a top-level Windows-only import stays untouched.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_signal_handler.py -q` passes unchanged (Plan Phase 4).
- `uv run python tools/check_compat_shims.py` reports "All checks passed" (AC-3).

## Completion criteria

- The Windows fallback region carries the keep decision with the dormant-pywin32 evidence, both branches are byte-identical apart from comments, and the signal-handler test module passes unchanged.

## Out of Scope

- Deleting either registration branch (separate follow-up Issue per Plan UNK-001).
- The `agent_07_05` documentation clauses (touched only if the owner orders the deletion follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the keep-decision comments in the Windows fallback region | Completed | 20261220-082934 | 20261220-082934 | Plan Phase 3; UNK-001 recorded as keep with the dormant-pywin32 fact Keep-decision comments added in both fallback methods; noqa comments intact |
| 2 | Add or update tests per Validation plan | N/A | — | — | Comment-only change; existing module tests are the behavior lock |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-083615 | 20261220-083615 | Plan Phase 4; includes the compat-shims gate (AC-3) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | `agent_07_05` clauses stay unchanged unless the owner orders the deletion follow-up |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (Windows console-handler keep decision recorded); `REQ-006` (no deletion)
- **Source issue**: `issues/20261219-215120_replrev003_repl-compat-fallbacks.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261219-232936_replrev003_repl-compat-fallbacks.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-235452
- **Related target files**: `scripts/agent/signal_handler.py`
