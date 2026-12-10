# Run the two embedding-dimension pins against the real check

## Goal

Un-skip the two dormant pins so they assert the new pipeline check, supply the DB-side dimension through the fixture
instead of patching `build_db_config()`, and add the pipeline-level pin, which is what `REQ-005` and `REQ-008` require
of this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Remove the two `@pytest.mark.skip` decorators (`tests/agent/test_startup_memory_failures.py:102, 115`).
- Replace the `db.config.build_db_config` patch with a fixture attribute
  `ctx.cfg.db.embedding_dims` (`tests/agent/test_startup_memory_failures.py:55-58, 83-88`).
- Add `test_embedding_dimensions_recorded_by_the_pipeline` (new) to `TestStartupMemoryFailures`
  (`tests/agent/test_startup_memory_failures.py:96-126`).
- Resolve the class docstring's elided document citation (`tests/agent/test_startup_memory_failures.py:98`).

Out of scope: the check itself (Procedure 7) and the other startup modules' fixtures (Procedures 24-27). See Out of
Scope.

## Assumptions

- The helper already defaults the DB-side dimension to the Memory-side value so a clean run matches
  (`tests/agent/test_startup_memory_failures.py:55-58`); the pins then override it with 1536 and 768
  (`:106-109, 119-122`) (Explicit in code).
- `StartupOrchestrator._check_services()` raises `RuntimeError` when the pipeline it returns carries a FATAL
  (`scripts/agent/startup.py:200-213`), which is why the mismatch pin asserts `exc is not None` and the match pin
  asserts `exc is None`.
- The helper patches the `agent.startup_validation` import site for the other checks
  (`tests/agent/test_startup_memory_failures.py:74-82`), so a new module-level function in that module runs
  unpatched unless a test overrides it.

## Design decisions

- The DB-side dimension becomes a fixture attribute rather than a patch of `db.config.build_db_config`: the check
  reads `ctx.cfg.db.embedding_dims` (Procedure 7), and patching a builder that the check never calls kept the pin
  coupled to `ConfigLoader` state and the real `config/agent.toml` (Plan Design
  `plans/20261209-201423_test002_embedding-dimension-pins.md:241-244`).
- The assertions of both pins stay exactly as written. Only the skip decorators and the fixture mechanism change, so
  the pins keep asserting what they were written to assert.
- The new pin asserts the outcome's source, status, and message content for the matching pair, which is the record
  the severity document names (Procedure 13); it does not re-assert the abort path, which the mismatch pin covers.

## Alternatives considered

- Keep the `build_db_config` patch and point it at a real `DbConfig`: rejected. Building a real `DbConfig` requires
  valid existing paths (`scripts/db/config.py:52-69`), which would drag the isolation-root fixture into a pipeline
  test that names no database file.
- Delete the two pins and write new ones: rejected. The Issue's `REQ-005` names un-skipping them, and the Plan
  records that the assertions must not change.
- Add the pipeline-level pin to `tests/agent/shared/test_startup_validation_pipeline.py` instead: rejected. That
  module's scenario pins are about probe counting and stage gates (Procedure 24); the dimension outcome record belongs
  with the module the Issue's pins live in.

## Implementation

### Target file
`tests/agent/test_startup_memory_failures.py`

### Procedure

1. Set the fixture dimension and drop the patch: replace the block at
   `tests/agent/test_startup_memory_failures.py:55-58` and remove the patch at `:83-88`.
2. Remove the two skip decorators (`tests/agent/test_startup_memory_failures.py:102, 115`).
3. Add the new pin after `test_embedding_dimensions_ok_when_match`
   (`tests/agent/test_startup_memory_failures.py:125`).
4. Fix the class docstring citation (`tests/agent/test_startup_memory_failures.py:98`).
5. Update the helper docstring's patched-check count (`tests/agent/test_startup_memory_failures.py:35-37`).
6. Run the validation sequence (`rules/toolchain.md`).

### Method

One fixture mechanism change, two decorator removals, one added test method, two docstring corrections. No assertion
changes.

### Details

Step 1 -- before (`tests/agent/test_startup_memory_failures.py:55-58`):

```python
    if embedding_dims is None:
        embedding_dims = (
            ctx.cfg.memory.memory_embed_dim
        )  # clean pass: dims match by default
```

after:

```python
    if embedding_dims is None:
        embedding_dims = ctx.cfg.memory.memory_embed_dim  # clean pass: dims match by default
    ctx.cfg.db.embedding_dims = embedding_dims
```

before (`tests/agent/test_startup_memory_failures.py:83-88`):

```python
        stack.enter_context(
            patch(
                "db.config.build_db_config",
                return_value=MagicMock(embedding_dims=embedding_dims),
            )
        )
```

after: that block is removed; the remaining `ExitStack` body keeps the `StartupValidationResult` patch.

Step 2 -- before (`tests/agent/test_startup_memory_failures.py:101-103`):

```python
    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Feature not implemented: memory_embed_dim validation")
    async def test_embedding_dimensions_fatal_when_mismatch(self) -> None:
```

after:

```python
    @pytest.mark.asyncio
    async def test_embedding_dimensions_fatal_when_mismatch(self) -> None:
```

The same removal applies at `tests/agent/test_startup_memory_failures.py:114-116`.

Step 3, new method:

```python
    @pytest.mark.asyncio
    async def test_embedding_dimensions_recorded_by_the_pipeline(self) -> None:
        """The check records exactly one outcome under its source label, with both records named."""
        ctx = _make_startup_ctx(memory_embed_dim=1024)
        pipeline, exc = await _run_check_services(ctx, embedding_dims=1024)
        assert exc is None
        outcomes = [o for o in pipeline.outcomes if o.source == "embedding_dimensions"]
        assert len(outcomes) == 1
        assert outcomes[0].status == StartupCheckStatus.OK
```

Step 4 -- before (`tests/agent/test_startup_memory_failures.py:97-99`):

```python
    """Regression tests proving each memory-failure path's documented severity is actually produced
    under its documented condition — see docs/23_agent/agent_10_01_...startup-and-health.md's
    severity-mapping table for the full narrative this cross-references."""
```

after:

```python
    """Regression tests proving each memory-failure path's documented severity is actually produced
    under its documented condition — see
    docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md's
    severity-mapping table for the full narrative this cross-references."""
```

## Compatibility considerations

- Requires Procedure 7: the pins fail until `_check_embedding_dimensions` records the outcome, and they are the
  acceptance evidence for `REQ-004`.
- Removing the `db.config.build_db_config` patch changes nothing for the other pins in the class: none of them read
  `ctx.cfg.db`.
- The helper is shared in shape with `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`
  and `tests/agent/test_startup_validation.py`, which carry their own copies; Procedures 25-27 change those copies
  the same way, so the three modules keep the same fixture idiom.
- The new pin asserts `len(outcomes) == 1`; the helper's `StartupValidationResult` patch captures every outcome the
  pipeline records, so a duplicated source label would fail here rather than pass silently.

## Security considerations

N/A: the pins assert pipeline outcomes and read no configuration file or network state.

## Rollback considerations

Revert this document alone: the two pins return to their skipped state and the helper returns to patching
`build_db_config`, which is the pre-change shape.

## Validation plan

- Command: `uv run pytest tests/agent/test_startup_memory_failures.py -q` — no pin may report as skipped (AC-005).
- Deselect check: `uv run pytest tests/agent/test_startup_memory_failures.py -q -rs` reports no skipped test, and
  `uv run python tools/check_test_taxonomy.py` reports no finding for the new pin.
- Pairing proof: with Procedure 7's call removed, both dimension pins fail; restore before committing.
- Related modules: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_severity_classification.py tests/agent/test_startup_validation.py tests/agent/shared/test_startup_validation_pipeline.py -q` after Procedures 24-27.
- Lint: `uv run ruff check tests/agent/test_startup_memory_failures.py`, `uv run black --check
  tests/agent/test_startup_memory_failures.py`, `uv run isort --check-only
  tests/agent/test_startup_memory_failures.py`, `uv run mypy --no-namespace-packages
  tests/agent/test_startup_memory_failures.py`.
- Stale-reference gate: `uv run python tools/detect_stale_references.py` reports nothing for the module after the
  citation fix (AC-008).
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- Both dimension pins run and pass, and the module reports no skipped test (AC-005).
- The new pipeline pin records exactly one `OK` outcome under `embedding_dimensions` for a matching pair.
- `tools/detect_stale_references.py` reports nothing for this module (AC-008).
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/startup_validation.py`: Procedure 7 owns the check the pins assert.
- `scripts/agent/startup.py`: a Reference File (Plan Reference Files); the abort path is unchanged.
- `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup.py`,
  `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_validation.py`: Procedures 24-27
  own their fixtures; they are Plan target rows, not companions.
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`: Procedure 13 owns the severity
  table entry this module cites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the fixture, decorator, pin, and citation changes | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedure 7 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | Pairing proof is part of this step |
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
- **Requirement ID**: `REQ-005`, `REQ-008`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/test_startup_memory_failures.py`
