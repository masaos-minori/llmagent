# Record the DB-side dimension on the severity-classification fixture instead of an unused patch

## Goal

Make this module's "dims match by default" fixture statement actually true under the new check: write the DB-side
dimension onto the ctx the check reads, which `REQ-004` requires of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Set `ctx.cfg.db.embedding_dims` in `_make_startup_ctx()` (`tests/agent/test_startup_severity_classification.py:27-34`).
- Retarget the helper's `embedding_dims` override to that ctx attribute and remove the inert
  `db.config.build_db_config` patch (`tests/agent/test_startup_severity_classification.py:65-68`, `:99-104`).

Out of scope: the check itself (Procedure 7) and the other modules' ctx factories (Procedures 24-25, 27). See Out of
Scope.

## Assumptions

- `_make_startup_ctx()` already sets the Memory side (`tests/agent/test_startup_severity_classification.py:29-33`) and
  `_run_check_services()` already declares an `embedding_dims` override with the comment "clean pass: dims match by
  default" (`:40`, `:65-68`) (Explicit in code).
- That default is not currently true: the override feeds `MagicMock(embedding_dims=embedding_dims)` through a patch of
  `db.config.build_db_config` (`:99-104`), and `check_services()` never calls that function — its only use of the DB
  configuration is `RagMaintenanceService(ctx.cfg.db)` (`scripts/agent/startup_validation.py:285`). The patch is
  scaffolding left by the design the two skipped pins were written against.
- The probe measured 13 failures in this module with rows 1-7 applied and 0 after the ctx attribute was set
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:270-282`).

## Design decisions

- One record per value: the ctx attribute is what Procedure 7's check reads, so the override writes it and the patch of
  `build_db_config` is removed. Keeping both would leave two records for one dimension, only one of which the code sees.
- The Memory side stays the fixture's primary value (768) and the DB side defaults to it, so every existing pin keeps
  its clean-pass condition unchanged and a pin that wants a mismatch names `embedding_dims=`.

## Alternatives considered

- Keep the patch and additionally set the ctx attribute: rejected. The patch would remain a record that claims to supply
  the dimension while nothing reads it, which is the class of stale claim `tools/detect_stale_references.py` exists to
  remove.
- Use the store constant (`get_embedding_dims()`) for both sides: rejected here. This module's pins compare severities
  against a configured value, and its existing 768 fixture value already expresses "a configured dimension" rather than
  the constant; the constant agreement is Procedure 20's pin.

## Implementation

### Target file
`tests/agent/test_startup_severity_classification.py`

### Procedure

1. Add the DB-side assignment to `_make_startup_ctx()` (`tests/agent/test_startup_severity_classification.py:33`).
2. Replace the override block and the patch in `_run_check_services()` (`:65-68`, `:99-104`).
3. Run the validation sequence (`rules/toolchain.md`).

### Method

Two edits in the module's two helpers. No pin changes.

### Details

Step 1 -- before (`tests/agent/test_startup_severity_classification.py:27-34`):

```python
def _make_startup_ctx(
    *,
    memory_embed_dim: int = 768,
) -> MagicMock:
    """Return a ctx MagicMock configured for _check_services() tests."""
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = memory_embed_dim
    return ctx
```

after:

```python
def _make_startup_ctx(
    *,
    memory_embed_dim: int = 768,
) -> MagicMock:
    """Return a ctx MagicMock configured for _check_services() tests.

    Both dimension records are written on the ctx, because the `embedding_dimensions` check
    compares `cfg.memory.memory_embed_dim` with `cfg.db.embedding_dims`
    (`scripts/agent/startup_validation.py`); an unset DB side is a MagicMock attribute, which
    compares unequal and records a spurious FATAL.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = memory_embed_dim
    ctx.cfg.db.embedding_dims = memory_embed_dim
    return ctx
```

Step 2 -- before (`tests/agent/test_startup_severity_classification.py:65-68`):

```python
    if embedding_dims is None:
        embedding_dims = (
            ctx.cfg.memory.memory_embed_dim
        )  # clean pass: dims match by default
```

after:

```python
    if embedding_dims is None:
        embedding_dims = (
            ctx.cfg.memory.memory_embed_dim
        )  # clean pass: dims match by default
    ctx.cfg.db.embedding_dims = embedding_dims
```

and before (`tests/agent/test_startup_severity_classification.py:99-104`):

```python
        stack.enter_context(
            patch(
                "db.config.build_db_config",
                return_value=MagicMock(embedding_dims=embedding_dims),
            )
        )
```

after: removed. The `patch` and `ExitStack` imports stay, because the remaining patches use them
(`tests/agent/test_startup_severity_classification.py:86-98`).

## Compatibility considerations

- Safe to land before Procedure 7: the ctx attribute is unread until the check exists, and removing the patch changes no
  behavior because nothing in the driven path calls `build_db_config()`. Procedure 7 lands with this helper (Plan
  Implementation steps `plans/20261209-201423_test002_embedding-dimension-pins.md:321-333`).
- `tests/agent/test_startup_memory_failures.py`'s helper drops the same patch for the same reason (Procedure 10), so the
  two modules record the DB dimension the same way.
- The config-stage pins (`tests/agent/test_startup_severity_classification.py:115-119`) are unaffected: the check lives
  in the runtime stage.

## Security considerations

N/A: the helper configures test values; the FATAL behavior itself is Procedure 7's.

## Rollback considerations

Revert this document together with Procedure 7. If the revert restores only the check, this module's 13 measured
failures return; if it restores only the helper, the check has no record to read.

## Validation plan

- Command: `uv run pytest tests/agent/test_startup_severity_classification.py -q` (AC-004).
- Mutation spot check: pass `embedding_dims=768` against a ctx whose Memory side is 1024; the must-not-raise pins fail
  with a startup abort naming `embedding_dimensions`, and the FATAL pins name the dimension rather than the intended
  check. Restore before committing.
- Related modules: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_validation.py
  tests/agent/shared/test_startup_validation_pipeline.py tests/agent/test_startup_memory_failures.py -q` after
  Procedures 24, 25, 27 and 10.
- Lint: `uv run ruff check tests/agent/test_startup_severity_classification.py`, `uv run black --check
  tests/agent/test_startup_severity_classification.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the helper change.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The module's `_check_services()` pins pass with the real `check_services()` running, with no FATAL outcome with source
  `embedding_dimensions`, and no `db.config.build_db_config` patch remains in the module (AC-004).

## Out of Scope

- `scripts/agent/startup_validation.py`: Procedure 7 owns the check this helper must satisfy.
- `tests/agent/test_startup.py`, `tests/agent/test_startup_validation.py`,
  `tests/agent/shared/test_startup_validation_pipeline.py`: Procedures 25, 27 and 24 own their factories; they are Plan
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
- **Related target files**: `tests/agent/test_startup_severity_classification.py`
