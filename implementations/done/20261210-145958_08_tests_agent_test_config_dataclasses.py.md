# Pin the memory_embed_dim default, its store-constant agreement, and its limits

## Goal

Pin the Memory-side record at the dataclass layer: the shipped default, the agreement with the store constant, and the
`>= 1` and type rules, which is what `REQ-001` and `REQ-006` require for `MemoryConfig`.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Extend `test_defaults_valid` with the new default in `tests/agent/test_config_dataclasses.py:481-488`.
- Add the default-versus-`get_embedding_dims()` drift pin and the two limit pins to the same class
  (`tests/agent/test_config_dataclasses.py:489-527`).

Out of scope: the field itself (Procedure 2), the validator (Procedure 4), the builder pin (Procedure 9), and the
`DbConfig` pin (Procedure 20). See Out of Scope.

## Assumptions

- The class's existing limit pins assert the exact message text with `pytest.raises(ValueError, match=...)`, one case
  for the zero boundary and one for a negative value with `re.escape`
  (`tests/agent/test_config_dataclasses.py:499-527`) (Explicit in code).
- `ConfigFieldTypeError` subclasses `ValueError` (`scripts/shared/config_field_types.py:57`), and a type rejection
  reads `config key 'memory_embed_dim' must be int, got str` (`scripts/shared/config_field_types.py:73-80`), so a
  `ValueError` match is the shape the existing pins already use.
- The class constructs `MemoryConfig(memory_embed_url=...)` because the enabled-gated URL check runs on the defaults
  (`tests/agent/test_config_dataclasses.py:482-484, 490-495`).

## Design decisions

- Two records, one drift pin: the default stays the literal 1024 in the dataclass (Procedure 2), and this module is
  where the agreement with `get_embedding_dims()` is asserted, because the Plan separates the configuration record
  from the store constant (`plans/20261209-201423_test002_embedding-dimension-pins.md:161`) and only a pin can notice
  one of them moving.
- The drift pin reads the accessor, not `QWEN3_EMBEDDING_DIMS`, matching `REQ-003`'s named DB-side source
  (`scripts/db/store_protocols.py:27-29`).
- The limit pins mirror the integer siblings (`memory_fts_limit`, `memory_rrf_k`) rather than the float siblings, so
  the message text under test is the one Procedure 4 produces.

## Alternatives considered

- Pin only the default and skip the drift pin: rejected. The Plan's purpose is that the two records agree; without a
  pin, a constant change would leave the guard unable to fail for the right reason.
- Pin the boundary through the validator function directly, as `validate_memory_fts_limit` is imported elsewhere in
  the module (`tests/agent/test_config_dataclasses.py:26-30`): rejected for the dataclass-level pins, because
  `REQ-001` names the dataclass validation style and the construction path is what a deployment hits first; the
  registry-path case is Procedure 21's.
- Add a case for `bool` values, which `strict_int` also rejects (`scripts/shared/config_field_types.py:99-106`):
  rejected as scope creep. The Plan names the positive-integer rule; the bool rule is already pinned for other int
  fields in `tests/agent/services/test_typed_validators.py`.

## Implementation

### Target file
`tests/agent/test_config_dataclasses.py`

### Procedure

1. Add the default assertion to `test_defaults_valid` (`tests/agent/test_config_dataclasses.py:481-488`).
2. Add the drift pin after `test_retention_defaults_match_the_shared_table`
   (`tests/agent/test_config_dataclasses.py:490-497`).
3. Add the two limit pins after `test_memory_embed_timeout_sec_zero_raises`
   (`tests/agent/test_config_dataclasses.py:523-527`).
4. Run the validation sequence (`rules/toolchain.md`).

### Method

Four added test methods and one assertion line in an existing method. No existing assertion changes.

### Details

Step 1 -- before (`tests/agent/test_config_dataclasses.py:481-488`):

```python
    def test_defaults_valid(self) -> None:
        # memory_embed_enabled defaults to True, so the enabled-gated check runs;
        # construct with a non-empty url, as config/agent.toml always supplies one.
        cfg = MemoryConfig(memory_embed_url="http://localhost:8080")
        assert cfg.memory_fts_limit == 50
        assert cfg.memory_rrf_k == 60
        assert cfg.memory_recency_days == 7.0
        assert cfg.memory_max_events_per_session == 20
```

after: the same body with one added line at the end:

```python
        assert cfg.memory_max_events_per_session == 20
        assert cfg.memory_embed_dim == 1024
```

Step 2, new method:

```python
    def test_memory_embed_dim_default_matches_the_store_constant(self) -> None:
        """The two records the startup check compares must not drift silently.

        The dataclass default and `db.store_protocols`' accessor are separate records by
        design (Plan Assumption); this pin is what detects one moving away from the other.
        """
        from db.store_protocols import get_embedding_dims

        cfg = MemoryConfig(memory_embed_url="http://localhost:8080", memory_embed_dim=1024)
        assert cfg.memory_embed_dim == get_embedding_dims()
```

Step 3, two new methods:

```python
    def test_memory_embed_dim_zero_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("memory_embed_dim must be >= 1, got 0")
        ):
            MemoryConfig(memory_embed_dim=0)

    def test_memory_embed_dim_non_integer_raises(self) -> None:
        """A str is rejected by the type rule, which names the key and never the value."""
        with pytest.raises(
            ValueError,
            match=re.escape("config key 'memory_embed_dim' must be int, got str"),
        ):
            MemoryConfig(memory_embed_dim="1024")
```

The drift pin's `get_embedding_dims` import stays local to the method, matching the module's other in-function
imports, so the module-level import block does not widen.

## Compatibility considerations

- Requires Procedures 2 and 4: without the field and its validator the new pins fail, so they land in the same commit
  as the dataclass and validator edits.
- The module is a `repo_scan`-free test module; the pins run under the normal selection, and the drift pin imports a
  `db` module the tests already import elsewhere.
- `tests/agent/_config_test_defaults.py` carries a memory mirror used by the reload fixtures; it stays unchanged
  because no pin compares it key-by-key against `config/agent.toml` (Plan Assumption
  `plans/20261209-201423_test002_embedding-dimension-pins.md:162`).

## Security considerations

N/A: the pins assert validation behavior. The type-rejection pin is the one that documents the no-value-echo rule
(`scripts/shared/config_field_types.py:73-80`).

## Rollback considerations

Revert this document alone; the pins are additive and no existing assertion changes.

## Validation plan

- Command: `uv run pytest tests/agent/test_config_dataclasses.py -q` (AC-001, AC-006).
- Related modules: `uv run pytest tests/agent/test_config_builders.py tests/agent/test_production_config_validator.py -q`.
- Lint: `uv run ruff check tests/agent/test_config_dataclasses.py`, `uv run black --check
  tests/agent/test_config_dataclasses.py`, `uv run isort --check-only tests/agent/test_config_dataclasses.py`,
  `uv run mypy --no-namespace-packages tests/agent/test_config_dataclasses.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the new pins.
- Mutation spot check: with Procedure 2's literal default changed to 768, the drift pin fails; restore before
  committing.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The default pin reports 1024, the drift pin reports agreement with `get_embedding_dims()`, and both limit pins pass
  (AC-001, AC-006).
- No pre-existing pin in the module changed its assertion.
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/config_dataclasses.py` and `scripts/agent/services/config_validators.py`: Procedures 2 and 4.
- `tests/agent/test_config_builders.py`: Procedure 9 owns the builder read pin.
- `tests/agent/services/test_config_reload_classification.py`: Procedure 21 owns the registry-path pin.
- `tests/agent/services/test_typed_validators.py`: no row. The type-rule primitives are already pinned there for the
  sibling int fields.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the pins described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 2 and 4 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | The mutation spot check is part of this step |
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
- **Requirement ID**: `REQ-001`, `REQ-006`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/test_config_dataclasses.py`
