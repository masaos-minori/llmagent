## Goal

- Replace `tests/agent/test_orchestrator.py`'s three-name sibling import block at `:47-51` with shared-fixture imports, repoint the direct `_write_lock` use at `:3971` at the shared `write_lock` (new), and give the file its own `_initialized_conns` set so its local subclass stops mutating the shared class's init state (REQ-005).

## Scope

**Release unit**: private-import removal

## Assumptions

- Verified at HEAD 146f02001: `:47-51` is `from tests.agent.test_turn_persistence import (_SCHEMA_SQL, _FakeSQLiteHelper, _write_lock)`; uses: `:3886` executescript, `:3896-3897` factory constructing `_FakeSQLiteHelper(conn)`, `:3953` `class _InjectingSQLiteHelper(_FakeSQLiteHelper)` (guard message `injected turn-persistence failure` raised at `:3966`), `:3970-3974` auto-init block reading `_FakeSQLiteHelper._initialized_conns` and `_write_lock`, `:3991` executescript; the file collects 147 tests.
- Phase 5 left a temporary `# noqa: F401` `_write_lock` re-export in `tests/agent/test_turn_persistence.py`; this document's commit removes it (that document's step 3).
- `_InjectingSQLiteHelper` already re-declares its own auto-init in its `execute` override (`:3968-3974`), so giving it a local `_initialized_conns` set preserves its behavior exactly while stopping it from mutating the shared class attribute through the imported alias.

## Design decisions

- Import `session_ddl` (bound as `_SCHEMA_SQL`), `FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper`, and `write_lock as _write_lock`: the `:3971` use site stays byte-identical, satisfying AC-4's `rg "_write_lock"` resolves check (REQ-005).
- Declare `_initialized_conns: set[int] = set()` inside `_InjectingSQLiteHelper` and change the three `_FakeSQLiteHelper._initialized_conns` reads (`:3970`, `:3972`, `:3974`) to the subclass attribute - the only class-attribute statement change AC-3 permits for consolidation commits, and it isolates the orchestrator's init state from every other suite (Plan step 6).

## Alternatives considered

- Keeping the shared-class `_initialized_conns` reads through the alias: rejected - the orchestrator's subclass would then skip init for connections another suite already marked, coupling 147 tests to global state the Plan's `reset()` collapse argument does not cover.
- Replacing the local `_write_lock` alias with `write_lock` (new) at the use site: rejected - aliasing keeps `:3971` unchanged and AC-4's grep shape identical (AC-3).

## Implementation

### Target file
`tests/agent/test_orchestrator.py`

### Procedure

1. In the private-import-removal commit (Plan Phase 6): replace `:47-51` with the three shared-fixture imports (`session_ddl` binding, `FaultInjectingFakeSQLiteHelper` (new) alias, `write_lock` (new) alias); add the local `_initialized_conns` class attribute to `_InjectingSQLiteHelper` and re-point the three `_FakeSQLiteHelper._initialized_conns` references at it; remove the temporary `# noqa: F401` `_write_lock` re-export from `tests/agent/test_turn_persistence.py`.
2. Run `uv run pytest tests/agent/test_orchestrator.py -q` at its baseline (Plan step 6), before the `test_turn_persistence.py` re-export deletion is finalized if the runs interleave.

### Method

- One commit across two files (the importer rewrite here plus the bridge deletion in `tests/agent/test_turn_persistence.py`); 147 behavior-locked tests unchanged.

### Details

- `_InjectingSQLiteHelper` inherits `_guard`/`_state` from the shared fault shape unchanged; its own `_guard(self, sql="")` override at `:3961` keeps the INSERT-only injection semantics (AC-3).
- The factory at `:3896-3897` and the `_RealTurnDB` executescript at `:3991` stay byte-identical through the aliases.
- After this document lands, no test module in scope imports a fixture-family private name from a non-shared test module (REQ-005).

## Compatibility considerations

- AC-4: `rg -n "from tests.agent.test_session_restore import|from tests.agent.test_turn_persistence import" tests/agent` must report no match tree-wide once the two service importers land in the same commit.
- The orchestrator is the 147-test hub (Plan Affected areas Medium blast radius): run it at every phase boundary from step 5 onward (Plan step 5/6).

## Security considerations

- Test-only change; persistence-compensation tests keep exercising the injected-failure path unchanged.

## Rollback considerations

- The private-import-removal commit reverts as one unit (Plan Release unit 3), restoring the sibling imports and the bridge line together.

## Validation plan

- `rg -n "from tests.agent.test_session_restore import|from tests.agent.test_turn_persistence import" tests/agent` reports no match (AC-4).
- `rg -n "_write_lock" tests/agent/test_orchestrator.py` resolves to the shared alias import and `:3971` (AC-4).
- `uv run pytest tests/agent/test_orchestrator.py -q` at step-1 baseline (AC-5).

## Completion criteria

- The file's fixture names come only from `tests.agent._session_test_store`, its subclass owns its init set, and the turn-persistence bridge is gone (REQ-005; AC-4, AC-5).

## Out of Scope

- the harness private names `_make_ctx` / `_make_orchestrator` consumed by `workflow/` modules (`UNK-03`) and the shared class bodies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the sibling import block, localize _initialized_conns, and delete the bridge re-export | Completed | — | 2026-12-16 | REQ-005; Plan step 6 |
| 2 | Run the orchestrator suite at baseline and the AC-4 greps | Completed | — | 2026-12-16 | 205 passed (147/12/19/27); AC-4 grep clear; commit 9b68728d8 |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261214-112931_sessrev013_build-session-test-schemas.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-180605_sessrev013_build-session-test-schemas.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-044110
- **Related target files**: `tests/agent/test_orchestrator.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 68dab0f1d: the three-name sibling import at `:47-51`, `_InjectingSQLiteHelper` at `:3953` (with its own `_guard(sql)` override and auto-init override), the `_write_lock` use at `:3971`, and the `:3886`/`:3991` executescript sites all matched; suite baseline 147.
- Landed in commit 9b68728d8 (Phase 6): sibling import replaced by `session_ddl` (bound as `_SCHEMA_SQL`), `FaultInjectingFakeSQLiteHelper as _FakeSQLiteHelper`, and `write_lock as _write_lock`; `_InjectingSQLiteHelper` declares its own `_initialized_conns: set[int] = set()` and the three class-attribute reads point at it; the `# noqa: F401` bridge re-export was removed from `tests/agent/test_turn_persistence.py` in the same commit. `:3971` and the factory/executescript lines byte-identical.
- Gates: 147 passed; AC-4 greps (`from tests.agent.test_turn_persistence import` 0 matches; `_write_lock` resolves only to the shared alias import and its use site); all-Pass full gate run.
