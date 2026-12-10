# Configure a consistent dimension pair on the production-scenario startup fixture

## Goal

Keep the pipeline-driven pins in this module clean under the new dimension check, by giving the production-scenario ctx
a Memory-side and DB-side dimension that match, which `REQ-004` requires of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Set `ctx.cfg.memory.memory_embed_dim` and `ctx.cfg.db.embedding_dims` in the `mock_ctx_production` fixture
  (`tests/agent/shared/test_startup_validation_pipeline.py:359-363`).

Out of scope: the check itself (Procedure 7) and the other modules' ctx factories (Procedures 25-27). See Out of Scope.

## Assumptions

- `mock_ctx_production` returns a bare `MagicMock` (`tests/agent/shared/test_startup_validation_pipeline.py:359-363`),
  and the pins that use it build a real `StartupValidationPipeline` and call the real `check_services()` while patching
  only the neighbouring checks (`:384-386`, `:423-430`, `:462-469`) (Explicit in code).
- On a bare `MagicMock`, `ctx.cfg.memory.memory_embed_dim` and `ctx.cfg.db.embedding_dims` are distinct auto-created
  attributes, so they compare unequal and the new check records a FATAL that aborts startup at
  `scripts/agent/startup.py:200-213` (Explicit in the Plan's probe, `plans/20261209-201423_test002_embedding-dimension-pins.md:270-282`).
- The probe measured this module: 4 failures with rows 1-7 applied, and the 2 remaining suite-wide failures after the
  other factories were fixed belong here (`plans/20261209-201423_test002_embedding-dimension-pins.md:271-280`).

## Design decisions

- Both sides are set to the same literal 1024: what these pins need is a consistent pair, not the constant's value. The
  agreement between the shipped Memory default and `get_embedding_dims()` is pinned elsewhere (Procedure 8, Procedure
  20), so this fixture stays free of a `db.store_protocols` import.
- The fixture is changed rather than the five pins: the pins' subject is pipeline aggregation, and a ctx that cannot
  pass a dimension check is the fixture's defect, not theirs.

## Alternatives considered

- Patch the new check out in each pin (`patch(f"{MODULE}._check_embedding_dimensions")`): rejected. Every
  production-scenario pin would then carry a patch for a check that is supposed to run in production, and the pins
  would stop exercising the real pipeline the way they do for the other checks.
- Add `pytest.skip`-style guards instead of values: rejected. Skipping hides the spurious FATAL instead of removing it.

## Implementation

### Target file
`tests/agent/shared/test_startup_validation_pipeline.py`

### Procedure

1. Add the two attribute assignments and the explanatory sentence to `mock_ctx_production`
   (`tests/agent/shared/test_startup_validation_pipeline.py:359-363`).
2. Also give the matching pair to the other shapes that drive the real `check_services()`:
   the `mock_ctx` fixture, `TestOneProbePerStartup._instance()`, and the inline `ctx` in
   `test_validation_pipeline_reports_fatal_when_config_missing` (discovered during
   implementation: the probe-count pins build their ctx inline through `_instance()`, and
   `test_skipped_live_routing_no_raise` swaps in the real pipeline; the Plan's fallout row
   records that `mock_ctx` and `_instance()` carry the same shape).
3. Run the validation sequence (`rules/toolchain.md`).

### Method

One fixture: two attribute assignments and a docstring sentence. No pin changes.

### Details

Before (`tests/agent/shared/test_startup_validation_pipeline.py:359-363`):

```python
@pytest.fixture()
def mock_ctx_production():
    """Return a MagicMock ctx configured for production startup validation."""
    ctx = MagicMock()
    return ctx
```

after:

```python
@pytest.fixture()
def mock_ctx_production():
    """Return a MagicMock ctx configured for production startup validation.

    The Memory-side dimension and the DB-side dimension are a matching pair: the
    `embedding_dimensions` check compares them (`scripts/agent/startup_validation.py`), and
    unconfigured MagicMock attributes on the two sides compare unequal, which would record a
    spurious FATAL in every pin that drives the real `check_services()`.
    """
    ctx = MagicMock()
    ctx.cfg.memory.memory_embed_dim = 1024
    ctx.cfg.db.embedding_dims = 1024
    return ctx
```

## Compatibility considerations

- Safe to land before Procedure 7: the two attributes are unread until the check exists. Procedure 7 must not land
  without this fixture and the Procedure 25-27 factories in the same commit, which is what the Plan's phase map records
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:321-333`).
- The pins this protects are the two that must not raise: `test_truthy_own_config_file_does_not_produce_fatal`
  (`tests/agent/shared/test_startup_validation_pipeline.py:409-436`) and `test_unknown_top_level_key_produces_error_in_production`
  (`:448-476`). The two that expect a raise (`:375-407`, `:491-519`) would also pass with a spurious FATAL while
  attributing the abort to the wrong check; the fixture change removes that ambiguity.
- `test_safety_tier_failure_produces_fatal` (`:521-556`) drives `instance._check_config()`, the config-only stage, which
  does not run the dimension check, so it is unaffected either way.
- `startup_instance` (`:73-84`) wires a mocked validation pipeline, so the real `check_services()` never runs through
  it. `mock_ctx` alone needs no values, but `TestOneProbePerStartup._instance()` builds a real
  `StartupValidationPipeline` over inline `MagicMock()` ctxs, so the matching pair is set inside `_instance()`
  (implementation finding; the Procedure records the extension).

## Security considerations

N/A: the fixture configures test values; the FATAL behavior itself is Procedure 7's.

## Rollback considerations

Revert this document together with Procedure 7: without the check the attributes are inert, and without the attributes
the check fails these pins.

## Validation plan

- Command: `uv run pytest tests/agent/shared/test_startup_validation_pipeline.py -q` (AC-004).
- Mutation spot check: set `ctx.cfg.db.embedding_dims = 768` while the Memory side stays 1024; the two must-not-raise
  pins fail with a startup abort naming `embedding_dimensions`, which proves the fixture is the load-bearing record.
  Restore before committing.
- Related modules: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_validation.py
  tests/agent/test_startup_severity_classification.py tests/agent/test_startup_memory_failures.py -q` after Procedures
  25-27 and 10.
- Lint: `uv run ruff check tests/agent/shared/test_startup_validation_pipeline.py`, `uv run black --check
  tests/agent/shared/test_startup_validation_pipeline.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the fixture change.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- All five `mock_ctx_production` pins pass with the real `check_services()` running, and the two must-not-raise pins
  report no FATAL outcome with source `embedding_dimensions` (AC-004).

## Out of Scope

- `scripts/agent/startup_validation.py`: Procedure 7 owns the check these fixtures must satisfy.
- `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`,
  `tests/agent/test_startup_validation.py`: Procedures 25, 26 and 27 own their ctx factories; they are Plan target
  rows, not companions.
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
- **Related target files**: `tests/agent/shared/test_startup_validation_pipeline.py`
