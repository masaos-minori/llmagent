# Add the embedding-dimension comparison to the startup pipeline

## Goal

Compare the Memory-side configured dimension with the DB-side store dimension at startup and record the outcome in
the validation pipeline under the `embedding_dimensions` source, which is what `REQ-004` requires and what the two
dormant pins assert.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add the `_check_embedding_dimensions` (new) module-level helper to `scripts/agent/startup_validation.py`, after
  `_check_component_mandatoriness` (`scripts/agent/startup_validation.py:116-155`).
- Call it first in `StartupValidationPipeline.check_services()` (`scripts/agent/startup_validation.py:214-241`).

Out of scope: the two records it compares (Procedures 1-6), the pins that assert the outcome (Procedures 10, 24-27),
and the documentation of the stage rule (Procedure 13). See Out of Scope.

## Assumptions

- `check_services()` returns early on a FATAL at `scripts/agent/startup_validation.py:240-241` and `:275-276`, so a
  FATAL recorded before the readiness probe skips the network probe, tool discovery, and the RAG check, and
  `StartupOrchestrator` aborts on the returned FATAL (`scripts/agent/startup.py:200-213`) (Explicit in code).
- The pipeline records a check as `pipeline.add_fatal(source, message, remediation=...)` or `pipeline.add_ok(source)`
  (`scripts/agent/shared/health_models.py:102-112`); source labels are free strings and the pins filter on
  `o.source == "embedding_dimensions"` (`tests/agent/test_startup_memory_failures.py:111, 124`).
- The two records being compared are `ctx.cfg.memory.memory_embed_dim` (Procedure 2) and `ctx.cfg.db.embedding_dims`
  (Procedure 6); reading `ctx.cfg.db` needs no new import because the module already imports `db.models`
  (`scripts/agent/startup_validation.py:19`).

## Design decisions

- A module-level helper called from `check_services()`, mirroring `_check_component_mandatoriness`
  (`scripts/agent/startup_validation.py:116-155`): the Plan records that `check_services()` is already complexity C
  (17), so the comparison must not grow the method's grade (Plan Design `plans/20261209-201423_test002_embedding-dimension-pins.md:236-240`).
- The call is placed first in `check_services()`, before `collect_server_postures(ctx)` at
  `scripts/agent/startup_validation.py:228`: a configuration mismatch is determinable without probing, so the
  aborting case costs no network call and no tool publication.
- The helper records `OK` when the pair matches, so the outcome appears in the pipeline report like every other
  check, and the FATAL carries a remediation naming both records.

## Alternatives considered

- Re-add the historical `StartupOrchestrator._check_embedding_dimensions()` method that raised `RuntimeError`
  (`implementations/done/20260706-105836_startup.py.md:69-72`): rejected. That shape was removed with the memory
  startup path; the Issue's pins call `_check_services()` and assert pipeline outcomes, not a raised exception, and
  the pipeline shape records the FATAL instead of propagating it.
- Run the comparison in `check_config()` instead: rejected by Plan Design `plans/20261209-201423_test002_embedding-dimension-pins.md:236-238`
  — the pins call `startup._check_services()`, and moving stages would change the pins' call shape, which the Issue
  forbids. Procedure 13 records the stage exception in the severity document instead.
- Compare against `get_embedding_dims()` inside this module: rejected. Plan Design
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:215-218`) keeps the module's stated boundary that it
  "validates no configuration of another module" (`scripts/agent/startup_validation.py:8-9`); it reads the typed
  `DbConfig` the orchestrator already carries.

## Implementation

### Target file
`scripts/agent/startup_validation.py`

### Procedure

1. Add the helper after `_check_component_mandatoriness` (`scripts/agent/startup_validation.py:155`).
2. Call it as the first check inside `check_services()`, after `pipeline = StartupValidationResult()`
   (`scripts/agent/startup_validation.py:221`).
3. Run the validation sequence (`rules/toolchain.md`), then the fixture fixes of Procedures 10 and 24-27 in the same
   commit.

### Method

One added module-level function and one call line. No import change and no signature change.

### Details

Step 1, after (`scripts/agent/startup_validation.py:155`):

```python
def _check_embedding_dimensions(
    ctx: AgentContext, pipeline: StartupValidationResult
) -> None:
    """Record a FATAL when the Memory and DB embedding dimensions differ.

    Compares the configured Memory-side dimension (`agent.config_dataclasses.MemoryConfig`)
    with the DB-side dimension `db.config.build_db_config()` populated from the store
    constant. A mismatch means the vector stores and the configured expectation disagree,
    so startup aborts before tool discovery publishes anything; a match records OK.
    Synchronous; reads no database file and no network state.
    """
    memory_dim = ctx.cfg.memory.memory_embed_dim
    db_dim = ctx.cfg.db.embedding_dims
    if memory_dim == db_dim:
        pipeline.add_ok("embedding_dimensions")
        return
    pipeline.add_fatal(
        "embedding_dimensions",
        f"Embedding dimension mismatch: memory_embed_dim={memory_dim} "
        f"but the store uses {db_dim}.",
        remediation=(
            "Set memory_embed_dim in config/agent.toml to the store dimension "
            "reported by scripts/db/store_protocols.py (get_embedding_dims)."
        ),
    )
```

Step 2 -- before (`scripts/agent/startup_validation.py:220-228`):

```python
        ctx = self._ctx
        pipeline = StartupValidationResult()

        # 2. Service readiness
```

after:

```python
        ctx = self._ctx
        pipeline = StartupValidationResult()

        # 1c. Embedding dimension agreement
        # Runs before the readiness probe: a mismatch is determinable from the typed
        # config alone, so the aborting case costs no probe and publishes no tools.
        _check_embedding_dimensions(ctx, pipeline)
        if pipeline.has_fatal:
            return pipeline

        # 2. Service readiness
```

## Compatibility considerations

- Requires Procedures 2 and 6: the two attributes must exist on the typed config, otherwise a real run compares two
  `AttributeError`-raising reads. Land Procedures 1-6 first, in the Plan's phase order.
- The new FATAL path is what made the reverted probe fail 53 pins in the five startup modules: their `ctx` MagicMocks
  leave both attributes unset, so `MagicMock != int` records a spurious FATAL that aborts at
  `scripts/agent/startup.py:213`. Procedures 10 and 24-27 configure the pair on those fixtures in the same commit.
- `check_services()` keeps its complexity grade: the added body is two lines, and `radon cc` must not raise the
  method's grade above the recorded C.
- `tests/agent/shared/test_startup_validation_pipeline.py` drives the real pipeline (not the patched helpers) and its
  two production-scenario pins build `ctx.cfg` MagicMocks; Procedure 24 supplies the matching pair there.

## Security considerations

The FATAL is the Fail-Fast: a deployment whose configured dimension disagrees with the store's is stopped before it
writes vectors of the wrong width into `rag.sqlite` or `session.sqlite`. The message names the two integers and the
remediation names the file and the accessor; neither echoes a secret, which matches this pipeline's other remediation
strings (`scripts/agent/startup_validation.py:136-139`).

## Rollback considerations

Revert this document alone: with no call site left, the pipeline behaves exactly as before, and the configuration
fields added by Procedures 1-6 stay inert.

## Validation plan

- Pins: `uv run pytest tests/agent/test_startup_memory_failures.py -q` after Procedure 10 un-skips the two pins; the
  mismatch pin asserts `StartupCheckStatus.FATAL` under source `embedding_dimensions` and the match pin asserts `OK`.
- Stage and severity pins: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py tests/agent/test_startup_validation.py -q` after Procedures 25-27.
- Pipeline pins: `uv run pytest tests/agent/shared/test_startup_validation_pipeline.py -q` after Procedure 24, which
  must stay clean while the probe-count pins keep counting exactly one `collect_server_postures` call.
- Lint/type: `uv run ruff check scripts/agent/startup_validation.py`, `uv run black --check
  scripts/agent/startup_validation.py`, `uv run mypy --no-namespace-packages
  scripts/agent/startup_validation.py`, `uv run pyright scripts/agent/startup_validation.py`, `uv run bandit -r
  scripts/agent/startup_validation.py -q`.
- Complexity and architecture: `uv run radon cc scripts/agent/startup_validation.py -s -n C`, `uv run lint-imports`,
  `uv run python tools/check_module_size.py`.
- Docs gate: `uv run python tools/check_docs_consistency.py --domain agent` after Procedure 13 records the stage
  exception for `embedding_dimensions`.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- A mismatched pair produces exactly one `FATAL` outcome with source `embedding_dimensions` and aborts startup; a
  matched pair produces one `OK` outcome with the same source and startup continues (AC-004, AC-005).
- `check_services()` complexity grade does not grow beyond the recorded C, and `lint-imports` keeps 10 contracts.
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/startup.py`: a Reference File (Plan Reference Files). The abort-on-FATAL path is unchanged.
- `scripts/db/config.py` and `scripts/agent/config_dataclasses.py`: Procedures 6 and 2 own the records compared.
- `tests/agent/test_startup_memory_failures.py`, `tests/agent/shared/test_startup_validation_pipeline.py`,
  `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`,
  `tests/agent/test_startup_validation.py`: Procedures 10 and 24-27 own their fixtures and pins; they are Plan
  target rows, not companions.
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`: Procedure 13 owns the stage
  enumeration that names `embedding_dimensions`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and the call site | Completed | 20261210-183000 | 20261210-183000 |  |
| 2 | Land Procedures 10 and 24-27 in the same commit | Completed | 20261210-183000 | 20261210-183000 |  |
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
- **Related target files**: `scripts/agent/startup_validation.py`
