# Add the memory_embed_dim field and its validation to MemoryConfig

## Goal

Give `MemoryConfig` the field the new configuration key resolves to, validated as a positive integer in the style of
its sibling `memory_*` numeric fields, so `REQ-001` (the key and the matching field with the same validation style)
holds at the dataclass layer.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add the `memory_embed_dim` (new) field to `MemoryConfig` (`scripts/agent/config_dataclasses.py:222-270`).
- Add the validator import alias and call it from `MemoryConfig.__post_init__`
  (`scripts/agent/config_dataclasses.py:76-99`, `:272-282`).

Out of scope: the key in `config/agent.toml` (Procedure 1), the builder read (Procedure 3), the validator function
itself (Procedure 4), the field-registry entry (Procedure 5), and the `DbConfig` field (Procedure 6).

## Assumptions

- `__post_init__` calls five of the Memory validators today (`_v_mem_fts`, `_v_mem_rrf`, `_v_mem_rec`, `_v_mem_mie`,
  `_v_mem_met` at `scripts/agent/config_dataclasses.py:274-278`) and the rest run through the field registry
  (`scripts/agent/services/config_field_registry.py:284-347`); adding this field's call follows the numeric group,
  which is the group `REQ-001` names (Explicit in code).
- The dataclass default is 1024, the value the store constant carries (`scripts/db/store_protocols.py:24`), so the
  Memory side's default matches the DB side and the Procedure 7 check records `OK` on a default configuration.
- `tests/agent/test_config_dataclasses.py:481-488` pins other Memory defaults and `:499-527` pins the
  `must be >= 1` / `must be > 0` boundary messages; Procedure 8 extends the same two groups.

## Design decisions

- Default value is the literal 1024 with a comment naming the store constant, not `get_embedding_dims()` imported
  into the dataclass. The Plan Assumption (`plans/20261209-201423_test002_embedding-dimension-pins.md:161`) keeps
  the configuration record and the store constant as two records, and `REQ-003` names the constant the DB side's
  source; the drift between the two is what Procedure 8's default pin detects.
- Validation runs in `__post_init__` through an import alias, matching the module's existing alias block
  (`scripts/agent/config_dataclasses.py:76-99`), so a constructed `MemoryConfig` is invalid before it is used, and
  the registry validator (Procedure 5) composes the same rule object for the reload candidate.
- Field placement: after `memory_embed_url` (`:231`), inside the embedding group, so the three embedding fields read
  together.

## Alternatives considered

- Import `QWEN3_EMBEDDING_DIMS` from `db.store_protocols` as the default: rejected for the reason in Design
  decisions -- it makes the Memory-side key read the store constant, which the Plan separates on purpose, and it adds
  an import edge (`agent` to `db.store_protocols`) that the check does not need.
- Skip the `__post_init__` call and rely on the registry entry alone: rejected. `REQ-001` asks for the same
  validation style as the sibling numeric fields, and those are validated at construction
  (`scripts/agent/config_dataclasses.py:274-278`).
- Validate with `_require_positive` instead of `_require_at_least(..., 1)`: rejected, because the integer siblings use
  `_require_at_least` (`scripts/agent/services/config_validators.py:286-297`) and Procedure 4 mirrors them.

## Implementation

### Target file
`scripts/agent/config_dataclasses.py`

### Procedure

1. Add the validator import alias after the `validate_memory_embed_timeout_sec` alias
   (`scripts/agent/config_dataclasses.py:82-84`).
2. Add the field after `memory_embed_url` (`scripts/agent/config_dataclasses.py:230-231`).
3. Call the alias in `__post_init__` after `_v_mem_met(self)` (`scripts/agent/config_dataclasses.py:278`).
4. Land Procedure 4's validator in the same commit before this import is exercised: the alias resolves to a symbol
   Procedure 4 creates.

### Method

Direct edit: one import statement, one annotated field with a comment, one call line. No new class, no new
dependency, no change to any other dataclass.

### Details

Step 1 -- the new alias statement, written as its own parenthesized import like its neighbours:

```python
from agent.services.config_validators import (
    validate_memory_embed_dim as _v_mem_dim,  # (new)
)
```

Step 2 -- before (`scripts/agent/config_dataclasses.py:230-231`):

```python
    # Embedding endpoint; owned by the Memory section
    memory_embed_url: str = ""
```

after:

```python
    # Embedding endpoint; owned by the Memory section
    memory_embed_url: str = ""
    # Expected embedding dimension of the Memory vectors; must equal the store
    # constant 1024 (scripts/db/store_protocols.py), which the startup check compares
    memory_embed_dim: int = 1024  # (new)
```

Step 3 -- before (`scripts/agent/config_dataclasses.py:274-278`):

```python
        _v_mem_fts(self)
        _v_mem_rrf(self)
        _v_mem_rec(self)
        _v_mem_mie(self)
        _v_mem_met(self)
```

after:

```python
        _v_mem_fts(self)
        _v_mem_rrf(self)
        _v_mem_rec(self)
        _v_mem_mie(self)
        _v_mem_met(self)
        _v_mem_dim(self)
```

## Compatibility considerations

- `scripts/agent/production_config_validator.py:171-184` derives the accepted production key set from
  `MemoryConfig`'s fields, so this field is what makes the key Procedure 1 adds acceptable in the production profile;
  Procedures 1 and 2 land in one commit, Procedure 4's function first.
- The field is read by `/config` and by the effective-snapshot inventory
  (`tests/agent/test_config_effective_snapshot.py:129-141`), so Procedure 17's recorded count must land with it.
- Frozen dataclass: the added field has a default and is last-but-one among defaulted fields, so no positional
  construction site breaks. `scripts/agent/memory/store.py`'s optional `embed_dim` parameter
  (`scripts/agent/memory/store.py:29-32`) is untouched and keeps reading `None`.
- `lint-imports`: no new cross-layer import is added by this document.

## Security considerations

N/A: the field is validated as a positive integer and never reaches a path, URL, or subprocess argument. Rejecting
zero and negative values is itself the guard against a zero-dimension vector write.

## Rollback considerations

Revert the commit with Procedures 1 and 4: removing the field removes the accepted production key, so the
`config/agent.toml` line must go with it.

## Validation plan

- Pins: `uv run pytest tests/agent/test_config_dataclasses.py -q` after Procedure 8 adds the default and boundary
  pins; without them the module must still pass unchanged.
- Cross-module: `uv run pytest tests/agent/test_config_builders.py tests/agent/test_production_config_validator.py
  tests/shared/test_config_loader.py -q`.
- Lint/type: `uv run ruff check scripts/agent/config_dataclasses.py`, `uv run black --check
  scripts/agent/config_dataclasses.py`, `uv run isort --check-only scripts/agent/config_dataclasses.py`,
  `uv run mypy --no-namespace-packages scripts/agent/config_dataclasses.py`, `uv run pyright
  scripts/agent/config_dataclasses.py`.
- Architecture and size: `uv run lint-imports`, `uv run radon cc scripts/agent/config_dataclasses.py -s -n C`,
  `uv run python tools/check_module_size.py` (the module is not in `tools/check_module_size_baseline.txt`).
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- `MemoryConfig` exposes `memory_embed_dim` with default 1024 and rejects 0 and a negative value with the
  `memory_embed_dim must be >= 1` message (AC-001, AC-006).
- `__post_init__` runs the new validator through an alias, and no other Memory validation order changed.
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/services/config_validators.py`: Procedure 4 owns `validate_memory_embed_dim` (new).
- `scripts/agent/config_section_builders.py` and `scripts/agent/services/config_field_registry.py`: Procedures 3 and
  5.
- `tests/agent/test_config_dataclasses.py` and `tests/agent/test_config_builders.py`: Procedures 8 and 9 own the
  pins; they are Plan target rows, so they are not companions of this document.
- `tests/agent/_config_test_defaults.py`: no row. No pin compares its memory mirror key-by-key against
  `config/agent.toml` (Plan Assumption `:162`).
- `scripts/agent/memory/store.py`'s optional `embed_dim` parameter and its accessor
  (`scripts/agent/memory/store.py:29-32, 45-47`): unchanged by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the field, the alias, and the `__post_init__` call | Completed | 20261210-183000 | 20261210-183000 |  |
| 2 | Confirm Procedure 4's validator and Procedure 8's pins land in the same commit | Completed | 20261210-183000 | 20261210-183000 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-183000 | 20261210-183000 |  |
| 4 | Run the cross-module gates named in Validation plan | Completed | 20261210-183000 | 20261210-183000 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `scripts/agent/config_dataclasses.py`
