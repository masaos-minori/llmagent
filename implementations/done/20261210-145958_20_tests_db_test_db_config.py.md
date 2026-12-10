# Pin that build_db_config populates the dimension from the store constant

## Goal

Pin the DB-side record: `build_db_config()` writes the store constant into the new field, a supplied key cannot
override it, and a hand-built `DbConfig` cannot carry a dimension below 1, which is `REQ-003` for this module.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add `TestEmbeddingDimsConfig` (new) to `tests/db/test_db_config.py`, after `TestSessionVectorEnabledConfig`
  (`tests/db/test_db_config.py:48-66`).

Out of scope: the field and its population (Procedure 6), the production accepted-key exclusion (Procedure 28), and the
startup comparison (Procedure 7). See Out of Scope.

## Assumptions

- `_mapping()` is the supplied-mapping fixture every pin in this module uses
  (`tests/db/test_db_config.py:38-45`), and the pins read the built config's attributes directly
  (`:74-81`) (Explicit in code).
- `build_db_config()` reads only the keys it names and ignores the rest of the mapping
  (`scripts/db/config.py:214-238`), so an `embedding_dims` entry in a supplied mapping has no effect.
- `__post_init__` validates the three path parents before and after the value rules
  (`scripts/db/config.py:50-69`), so a hand-built `DbConfig` case needs paths whose parents exist
  (`tmp_path` supplies them).

## Design decisions

- Three pins, one for each part of the contract `REQ-003` states: the population, the immunity to a configuration key,
  and the `>= 1` guard. The middle pin is the one that keeps the Plan's "no third value" design honest: it fails if a
  later change makes the field configurable.
- The pins import `get_embedding_dims` at module level next to the existing `db.config` import, because every one of
  the three compares against it.

## Alternatives considered

- Compare against the literal 1024 instead of the accessor: rejected. The literal is the field's fallback default
  (Procedure 6), not the record the check compares; pinning the literal twice would hide a constant change.
- Pin the population through a production process's config load: rejected. `build_db_config()` reads no file by design
  (`scripts/db/config.py:209-213`), and this module's contract is the supplied mapping.

## Implementation

### Target file
`tests/db/test_db_config.py`

### Procedure

1. Add `get_embedding_dims` and `DbConfig` to the module's `db` imports (`tests/db/test_db_config.py:22-27`).
2. Add the class after `TestSessionVectorEnabledConfig` (`tests/db/test_db_config.py:66`).
3. Add the new contract bullet to the module docstring (`tests/db/test_db_config.py:6-7`).
4. Run the validation sequence (`rules/toolchain.md`).

### Method

One new class with three pins, one import line, one docstring bullet. No existing pin changes.

### Details

Step 1 -- before (`tests/db/test_db_config.py:22-27`):

```python
from db.config import (
    CAPACITY_STORE_PATH_KEYS,
    CapacityThresholds,
    build_capacity_thresholds,
    build_db_config,
)
```

after:

```python
from db.config import (
    CAPACITY_STORE_PATH_KEYS,
    CapacityThresholds,
    DbConfig,
    build_capacity_thresholds,
    build_db_config,
)
from db.store_protocols import get_embedding_dims
```

Step 2, new class after `tests/db/test_db_config.py:66`:

```python
class TestEmbeddingDimsConfig:
    """`embedding_dims` is the store constant, populated by the builder, never configured."""

    def test_build_db_config_populates_the_store_constant(self, tmp_path: Path) -> None:
        assert build_db_config(_mapping(tmp_path)).embedding_dims == get_embedding_dims()

    def test_a_supplied_key_does_not_override_the_constant(self, tmp_path: Path) -> None:
        """A mapping entry is ignored: the DB-side dimension has no configuration owner."""
        supplied = {**_mapping(tmp_path), "embedding_dims": 768}
        assert build_db_config(supplied).embedding_dims == get_embedding_dims()

    def test_dimension_below_one_is_rejected(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match=re.escape("embedding_dims must be >= 1, got 0")):
            DbConfig(
                rag_db_path=str(tmp_path / "rag.sqlite"),
                session_db_path=str(tmp_path / "session.sqlite"),
                embedding_dims=0,
            )
```

Step 3 -- after (`tests/db/test_db_config.py:7`, a new bullet in the docstring list):

```
- ``build_db_config()`` populates ``embedding_dims`` from ``db.store_protocols.get_embedding_dims()``
  and ignores a supplied key of that name; ``DbConfig`` rejects a dimension below 1
```

The new class needs `import re` added to the module's import block (`tests/db/test_db_config.py:16-19`).

## Compatibility considerations

- Requires Procedures 6 and 28: the field, the population, and the guard are Procedure 6's, and the accepted-key
  exclusion is Procedure 28's; the pins land in the same commit as both.
- `test_dimension_below_one_is_rejected` (new) passes paths whose parents exist because `__post_init__` validates the parents
  (`scripts/db/config.py:60-69`); with `tmp_path` the guard under test is reached in the order Procedure 6 adds it
  (after the `sqlite_timeout` rule at `scripts/db/config.py:58-59`).
- `tests/db/test_db_recovery.py:36` and `tests/rag/test_fts_sync.py:96` build `MagicMock(spec=DbConfig)`; the new
  attribute appears automatically and the reverted probe recorded no failure in those modules.

## Security considerations

The zero-dimension pin is the guard's evidence: a width below 1 is rejected before any vector table is created or any
`sqlite-vec` query is attempted.

## Rollback considerations

Revert this document together with Procedures 6 and 28; the three pins assert exactly that contract.

## Validation plan

- Command: `uv run pytest tests/db/test_db_config.py -q` (AC-003).
- Mutation spot checks: with Procedure 6's `embedding_dims=get_embedding_dims()` keyword removed, the first pin fails;
  with the guard removed, the third pin fails. Restore before committing.
- Related modules: `uv run pytest tests/db/test_db_recovery.py tests/rag/test_fts_sync.py -q` (spec-based fixtures).
- Lint: `uv run ruff check tests/db/test_db_config.py`, `uv run black --check tests/db/test_db_config.py`,
  `uv run isort --check-only tests/db/test_db_config.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the new class.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- All three pins pass, and the first one reports agreement with `get_embedding_dims()` rather than a literal (AC-003).
- No pre-existing pin in the module changed its assertion.

## Out of Scope

- `scripts/db/config.py`: Procedure 6 owns the field, the guard, and the population.
- `scripts/agent/production_config_validator.py`: Procedure 28 owns the accepted-key exclusion the new field forces.
- `scripts/db/store_protocols.py`: a Reference File (Plan Reference Files). The constant and accessor stay unchanged.
- `tests/agent/test_config_dataclasses.py`: Procedure 8 owns the Memory-side drift pin against the same accessor.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the pins described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 6 and 28 |
| 2 | Add or update tests per Validation plan | Completed | 20261210-183000 | 20261210-183000 | Mutation spot checks are part of this step |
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
- **Requirement ID**: `REQ-003`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/db/test_db_config.py`
