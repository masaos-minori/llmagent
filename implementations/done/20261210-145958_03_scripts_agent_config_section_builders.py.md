# Read memory_embed_dim in the Memory section builder

## Goal

Make the startup builder read the new key so the configured value reaches `MemoryConfig`, which is what
`REQ-002` (the builder reads the key) requires at the build layer.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add the `_get_or_default(cfg, "memory_embed_dim", _get_int, 1024)` read to `_build_memory_config()`
  (`scripts/agent/config_section_builders.py:262-307`).
- Pass the value to `_build_model(MemoryConfig, ...)` (`scripts/agent/config_section_builders.py:308-322`).

Out of scope: the key itself (Procedure 1), the dataclass field (Procedure 2), the validator (Procedure 4), the
field-registry entry (Procedure 5), and the `DbConfig` field (Procedure 6). See Out of Scope.

## Assumptions

- The builder reads every Memory key as a local and passes it as a keyword to `_build_model`
  (`scripts/agent/config_section_builders.py:258-322`); an absent key falls back through `_or_default`
  (`scripts/agent/config_section_builders.py:76-86`), so the builder default is what a deployment without the key
  resolves to (Explicit in code).
- `_get_int` comes from `agent.services.typed_validators` (`scripts/agent/config_section_builders.py:46-53`), the
  same typed getter family the reload candidate build uses, so a wrong-typed value is rejected on both paths.
- The builder default must equal the `MemoryConfig` default (1024, Procedure 2): the snapshot test classifies a
  registered field as equal-to-default only when the built value equals the dataclass default
  (`tests/agent/test_config_effective_snapshot.py:136-140`), and the probe recorded the new key in that group.

## Design decisions

- The read uses `_get_or_default` with `_get_int` and an explicit 1024 default, matching the integer siblings
  (`scripts/agent/config_section_builders.py:273-278`), so the builder carries the same default text as the
  dataclass rather than importing the dataclass default.
- The read is placed after `memory_embed_timeout_sec` (`:270-272`), keeping the embedding reads adjacent, and the
  keyword is added after `memory_embed_url=` (`:315`) to mirror the dataclass field order (Procedure 2).

## Alternatives considered

- `_get_str_or_default`-style helper with no default, as `memory_embed_url` does (`:266`): rejected. That field's
  empty-string fallback is a deliberate contract for a disabled endpoint; a dimension needs an integer fallback that
  matches the dataclass default, which `_get_or_default` supplies.
- Omit the read and let the dataclass default apply: rejected because `REQ-002` names the builder read, and an
  operator-set value would otherwise be silently dropped by `_build_model`'s keyword list.

## Implementation

### Target file
`scripts/agent/config_section_builders.py`

### Procedure

1. Add the local read after the `memory_embed_timeout_sec` read (`scripts/agent/config_section_builders.py:270-272`).
2. Add the keyword after `memory_embed_url=` (`scripts/agent/config_section_builders.py:315`).
3. Run the validation sequence (`rules/toolchain.md`).

### Method

Two added lines in one function: one read, one keyword. No signature or import change.

### Details

Step 1 -- before (`scripts/agent/config_section_builders.py:270-273`):

```python
    memory_embed_timeout_sec = _get_or_default(
        cfg, "memory_embed_timeout_sec", _get_float, 5.0
    )
    memory_fts_limit = _get_or_default(cfg, "memory_fts_limit", _get_int, 50)
```

after:

```python
    memory_embed_timeout_sec = _get_or_default(
        cfg, "memory_embed_timeout_sec", _get_float, 5.0
    )
    memory_embed_dim = _get_or_default(cfg, "memory_embed_dim", _get_int, 1024)
    memory_fts_limit = _get_or_default(cfg, "memory_fts_limit", _get_int, 50)
```

Step 2 -- before (`scripts/agent/config_section_builders.py:315-317`):

```python
        memory_embed_url=memory_embed_url,
        memory_dedup_threshold=memory_dedup_threshold,
        memory_embed_timeout_sec=memory_embed_timeout_sec,
```

after:

```python
        memory_embed_url=memory_embed_url,
        memory_embed_dim=memory_embed_dim,
        memory_dedup_threshold=memory_dedup_threshold,
        memory_embed_timeout_sec=memory_embed_timeout_sec,
```

## Compatibility considerations

- Requires Procedure 2's field: `_build_model` passes keywords straight to the dataclass, so this keyword raises
  `TypeError` until `MemoryConfig` declares `memory_embed_dim`. Land Procedures 2 and 3 in one commit.
- `tests/agent/test_config_builders.py:266-283` enumerates the Memory overrides it applies through this builder;
  Procedure 9 adds the key to that payload, and the module's default table at `:234-246` records the same 1024.
- `tools/check_module_size.py`: the module is not in `tools/check_module_size_baseline.txt`, and the added lines keep
  it under the 32768 B gate.

## Security considerations

N/A: the read only moves an integer the validators bound (Procedure 4), and no value is logged or interpolated into
a command or path.

## Rollback considerations

Revert with Procedures 1 and 2: the read and the keyword are inert without the dataclass field and the
configuration key, so removing this pair alone leaves the previous behavior exactly.

## Validation plan

- Pins: `uv run pytest tests/agent/test_config_builders.py -q` after Procedure 9 adds the override and default pins.
- Build path: `uv run pytest tests/agent/test_config_effective_snapshot.py -q` after Procedures 1 and 17, which
  records the equal-group count the new read produces.
- Reload path: `uv run pytest tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py -q` after Procedures 5, 18 and 19.
- Lint/type: `uv run ruff check scripts/agent/config_section_builders.py`, `uv run black --check
  scripts/agent/config_section_builders.py`, `uv run mypy --no-namespace-packages
  scripts/agent/config_section_builders.py`, `uv run pyright scripts/agent/config_section_builders.py`.
- Complexity and architecture: `uv run radon cc scripts/agent/config_section_builders.py -s -n C`, `uv run
  lint-imports`.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- `_build_memory_config()` reads `memory_embed_dim` with default 1024 and passes it to `MemoryConfig` (AC-002).
- A payload with `"memory_embed_dim": 9` yields a `MemoryConfig` whose field is 9 (Procedure 9's pin).
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/services/config_validators.py`: Procedure 4 owns `validate_memory_embed_dim` (new).
- `scripts/agent/services/config_field_registry.py`: Procedure 5 owns the registry entry.
- `tests/agent/test_config_builders.py`: Procedure 9 owns the builder pins; it is a Plan target row, not a companion.
- `tests/agent/_config_test_defaults.py`: no row. Its memory mirror carries no key-by-key comparison against
  `config/agent.toml` (Plan Assumption `:162`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the read and the keyword | Completed | 20261210-183000 | 20261210-183000 |  |
| 2 | Confirm Procedures 1 and 2 land in the same commit | Completed | 20261210-183000 | 20261210-183000 |  |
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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `scripts/agent/config_section_builders.py`
