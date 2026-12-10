# Record the DB-side dimension on the validation-stage fixture instead of an unused patch

## Goal

Make this module's fixture actually carry the pair the new comparison reads, by writing the DB-side dimension onto the
ctx and dropping the patch that claims to supply it, which `REQ-004` requires of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Set `ctx.cfg.db.embedding_dims` in `_make_ctx()` (`tests/agent/test_startup_validation.py:47-50`).
- Remove the two inert `db.config.build_db_config` patches (`tests/agent/test_startup_validation.py:85-90`,
  `:369-375`).

Out of scope: the check itself (Procedure 7) and the other modules' ctx factories (Procedures 24-26). See Out of Scope.

## Assumptions

- `_make_ctx()` already sets the Memory side to 768 (`tests/agent/test_startup_validation.py:47-50`), and the helper
  supplies the DB side as `MagicMock(embedding_dims=768)` through a patch of `db.config.build_db_config` (`:85-90`), as
  does `test_runtime_registry_published_after_posture_gate` (`:369-375`) (Explicit in code).
- `check_services()` never calls `build_db_config()`: its only use of the DB configuration is
  `RagMaintenanceService(ctx.cfg.db)` (`scripts/agent/startup_validation.py:285`), so both patches are scaffolding left
  by the design the two skipped pins were written against.
- The probe measured 17 failures in this module with rows 1-7 applied and 0 after the ctx attribute was set
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:270-282`).

## Design decisions

- One record per value: the ctx attribute is what Procedure 7's check reads, so `_make_ctx()` writes it and the patches
  are removed; keeping both would leave a record the code never sees.
- The fixture's 768 value is kept on both sides. 768 is not the store constant, and that is deliberate: this module's
  pins are about stage and severity behavior, and a value that differs from the constant proves the check reads the
  records rather than the constant.

## Alternatives considered

- Keep the patches and add the attribute: rejected. The patches would continue to claim a channel the check does not
  read, which is the stale-record class `tools/detect_stale_references.py` reports.
- Set the sides through `build_agent_config()` instead of MagicMocks: rejected. Every pin in this module asserts on
  mocked neighbor checks (`:72-77`), and a real typed config would change what those pins model.

## Implementation

### Target file
`tests/agent/test_startup_validation.py`

### Procedure

1. Add the DB-side assignment to `_make_ctx()` (`tests/agent/test_startup_validation.py:49`).
2. Remove the patch block from `_run_check_services()` (`tests/agent/test_startup_validation.py:85-90`).
3. Remove the same patch block from `test_runtime_registry_published_after_posture_gate`
   (`tests/agent/test_startup_validation.py:369-375`).
4. Run the validation sequence (`rules/toolchain.md`).

### Method

One factory line and two patch-block deletions. No pin changes.

### Details

Step 1 -- before (`tests/agent/test_startup_validation.py:47-50`):

```python
def _make_ctx() -> MagicMock:
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = 768
    return ctx
```

after:

```python
def _make_ctx() -> MagicMock:
    """Return a ctx whose two dimension records match, for the `embedding_dimensions` check.

    The check compares `cfg.memory.memory_embed_dim` with `cfg.db.embedding_dims`
    (`scripts/agent/startup_validation.py`); an unset DB side is a MagicMock attribute, which
    compares unequal and records a spurious FATAL.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = 768
    ctx.cfg.db.embedding_dims = 768
    return ctx
```

Step 2 -- before (`tests/agent/test_startup_validation.py:85-90`):

```python
        stack.enter_context(
            patch(
                "db.config.build_db_config",
                return_value=MagicMock(embedding_dims=768),
            )
        )
```

after: removed. The `ExitStack` loop and the Logger patch (`tests/agent/test_startup_validation.py:82-84`, `:91-92`)
stay as they are, so the stack is still used.

Step 3 -- before (`tests/agent/test_startup_validation.py:369-375`):

```python
        stack.enter_context(
            patch(
                "db.config.build_db_config",
                return_value=MagicMock(embedding_dims=768),
            )
        )
```

after: removed, leaving the `collect_server_postures` patch (`:364-368`) and the Logger patch (`:376-377`) in place.

## Compatibility considerations

- Safe to land before Procedure 7: the ctx attribute is unread until the check exists, and the deletions change no
  behavior because nothing in the driven path calls `build_db_config()`. Procedure 7 lands with this factory (Plan
  Implementation steps `plans/20261209-201423_test002_embedding-dimension-pins.md:321-333`).
- `_run_check_config()` (`tests/agent/test_startup_validation.py:107-124`) patches no DB name and drives the config-only
  stage, which the check does not run, so it stays unchanged.
- `test_runtime_registry_published_after_posture_gate` drives both stages in order; after this change its runtime stage
  reaches the dimension check with the matching pair `_make_ctx()` provides, which is the condition its ordering
  assertion requires.
- `tests/agent/test_startup_memory_failures.py`'s helper drops the same patch for the same reason (Procedure 10), so the
  two modules record the DB dimension the same way.

## Security considerations

N/A: the fixture configures test values; the FATAL behavior itself is Procedure 7's.

## Rollback considerations

Revert this document together with Procedure 7. Reverting only this document returns the 17 measured failures; reverting
only Procedure 7 leaves the attributes unread.

## Validation plan

- Command: `uv run pytest tests/agent/test_startup_validation.py -q` (AC-004).
- Mutation spot check: set `ctx.cfg.db.embedding_dims = 1024` while the Memory side stays 768; the clean-pass pins fail
  with a startup FATAL naming `embedding_dimensions` and the ordering pin no longer reaches publication. Restore before
  committing.
- Related modules: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py
  tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_startup_memory_failures.py -q` after
  Procedures 25, 26, 24 and 10.
- Lint: `uv run ruff check tests/agent/test_startup_validation.py`, `uv run black --check
  tests/agent/test_startup_validation.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the helper change.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The module's `check_services()` pins pass with the real check running, with no FATAL outcome with source
  `embedding_dimensions`, and no `db.config.build_db_config` patch remains in the module (AC-004).

## Out of Scope

- `scripts/agent/startup_validation.py`: Procedure 7 owns the check this fixture must satisfy.
- `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`,
  `tests/agent/shared/test_startup_validation_pipeline.py`: Procedures 25, 26 and 24 own their factories; they are Plan
  target rows, not companions.
- `tests/agent/test_startup_memory_failures.py`: Procedure 10 owns the pins that assert the mismatch itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedure 7 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | Mutation spot check is part of this step |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-183000 | 20261210-183000 |  |
| 4 | Run the cross-file gates named in Validation plan | Completed | 20261210-183000 | 20261210-183000 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability

- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/test_startup_validation.py`
