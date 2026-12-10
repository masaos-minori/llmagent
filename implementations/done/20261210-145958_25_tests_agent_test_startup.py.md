# Configure a consistent dimension pair on the startup orchestrator fixture

## Goal

Keep every `_check_services()` pin in this module clean under the new dimension check, by giving the shared ctx factory
a Memory-side and DB-side dimension that match, which `REQ-004` requires of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Set `ctx.cfg.memory.memory_embed_dim` and `ctx.cfg.db.embedding_dims` in `_make_startup_ctx()`
  (`tests/agent/test_startup.py:89-91`).

Out of scope: the check itself (Procedure 7) and the other modules' ctx factories (Procedures 24, 26-27). See Out of
Scope.

## Assumptions

- `_make_startup_ctx()` returns a bare `MagicMock` (`tests/agent/test_startup.py:89-91`), and every pin that drives the
  runtime stage builds its ctx through it and then calls the real `check_services()` through a real
  `StartupValidationPipeline` (`tests/agent/test_startup.py:128-133`, and the pin bodies at `:182-543`) (Explicit in code).
- The probe measured 15 failures in this module with rows 1-7 applied, caused by the unconfigured
  `ctx.cfg.db.embedding_dims` MagicMock attribute recording a spurious FATAL and aborting startup at
  `scripts/agent/startup.py:200-213`, and 0 remaining after the factory set the attribute
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:270-282`).
- This module carries no `db.config.build_db_config` patch, so the only record of the DB-side dimension available here
  is the ctx attribute (`grep` over the module: no such patch).

## Design decisions

- Both sides get the same literal 1024: the pins' subject is severity classification and stage aggregation, and they
  need a consistent pair rather than the store constant itself, which Procedure 20 pins against
  `get_embedding_dims()`.
- The factory is changed rather than the pins: all 15 measured failures share the one fixture defect.

## Alternatives considered

- Have `_run_check_services()` patch the new check: rejected. Several pins in this module assert that a FATAL from a
  named check aborts startup, and patching away the only check that runs unpatched in the helper would make the helper
  a weaker model of the production stage.
- Configure only the DB side and leave the Memory side a MagicMock: rejected. A MagicMock compared with an int is unequal
  in the other direction and records the same spurious FATAL.

## Implementation

### Target file
`tests/agent/test_startup.py`

### Procedure

1. Replace the bare return in `_make_startup_ctx()` with the two attribute assignments and the explanatory sentence
   (`tests/agent/test_startup.py:89-91`).
2. Run the validation sequence (`rules/toolchain.md`).

### Method

One factory: two attribute assignments and a docstring sentence. No pin changes.

### Details

Before (`tests/agent/test_startup.py:89-91`):

```python
def _make_startup_ctx() -> MagicMock:
    """Return a ctx MagicMock configured for _check_services() tests."""
    return MagicMock()
```

after:

```python
def _make_startup_ctx() -> MagicMock:
    """Return a ctx MagicMock configured for _check_services() tests.

    The Memory-side dimension and the DB-side dimension are a matching pair: the
    `embedding_dimensions` check compares them (`scripts/agent/startup_validation.py`), and
    unconfigured MagicMock attributes on the two sides compare unequal, which records a
    spurious FATAL and aborts startup before the check under test runs.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = 1024
    ctx.cfg.db.embedding_dims = 1024
    return ctx
```

## Compatibility considerations

- Safe to land before Procedure 7: the two attributes are unread until the check exists; Procedure 7 lands with this
  factory (Plan Implementation steps `plans/20261209-201423_test002_embedding-dimension-pins.md:321-333`).
- The config-stage pins (`tests/agent/test_startup.py:160-164` routes to `_check_config()`) are unaffected: the check
  lives in the runtime stage (Procedure 7).
- `ctx = MagicMock()` at `tests/agent/test_startup.py:69` belongs to the prompt-setup fixture path, which does not run
  `check_services()`, so it stays unchanged.

## Security considerations

N/A: the fixture configures test values; the FATAL behavior itself is Procedure 7's.

## Rollback considerations

Revert this document together with Procedure 7: without the check the attributes are inert, and without the attributes
the check fails this module's pins.

## Validation plan

- Command: `uv run pytest tests/agent/test_startup.py -q` (AC-004).
- Mutation spot check: set `ctx.cfg.db.embedding_dims = 768` while the Memory side stays 1024; the must-not-raise pins
  fail with a startup abort naming `embedding_dimensions`, which proves the factory is the load-bearing record. Restore
  before committing.
- Related modules: `uv run pytest tests/agent/shared/test_startup_validation_pipeline.py
  tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py -q` after Procedures 24,
  26 and 27.
- Lint: `uv run ruff check tests/agent/test_startup.py`, `uv run black --check tests/agent/test_startup.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the factory change.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The module's `_check_services()` pins pass with the real `check_services()` running and no FATAL outcome with source
  `embedding_dimensions` (AC-004).

## Out of Scope

- `scripts/agent/startup_validation.py`: Procedure 7 owns the check this fixture must satisfy.
- `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup_severity_classification.py`,
  `tests/agent/test_startup_validation.py`: Procedures 24, 26 and 27 own their factories; they are Plan target rows,
  not companions.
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
- **Related target files**: `tests/agent/test_startup.py`
