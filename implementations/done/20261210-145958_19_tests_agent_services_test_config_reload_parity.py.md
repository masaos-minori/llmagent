# Give the new key a startup-only row in the reload parity table

## Goal

Make the parametrized startup-only parity row cover the new key and keep the registry-coverage pin satisfied, which
`REQ-002` requires and which a reverted probe showed failing without the change.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add one `("memory", "memory_embed_dim", 1536)` row to `_STARTUP_ONLY_ROWS`
  (`tests/agent/services/test_config_reload_parity.py:193-208`).

Out of scope: the registry entry (Procedure 5) and the reload classification inventories (Procedure 18). See Out of
Scope.

## Assumptions

- `test_startup_builds_and_reload_reports_without_applying` is parametrized over `_STARTUP_ONLY_ROWS` and asserts, for
  each row, that the startup build reads the value, that `/reload` reports the field as startup-only, that the section
  is not applied, and that the live value is unchanged
  (`tests/agent/services/test_config_reload_parity.py:539-554`) (Explicit in code).
- `test_every_registry_entry_is_covered_by_the_table` compares the registry's hot and startup-only name sets with the
  table's row groups (`tests/agent/services/test_config_reload_parity.py:556-571`); a reverted probe recorded `:571`
  failing with the extra `memory_embed_dim` (Plan Design
  `plans/20261209-201423_test002_embedding-dimension-pins.md:262-264`).
- The module's `memory` payload carries a non-empty `memory_embed_url`
  (`tests/agent/services/test_config_reload_parity.py:284-287`), so a memory override reaches the enabled-gated
  validation path the way the existing memory rows do.

## Design decisions

- The row value is 1536: it is inside the `>= 1` rule and differs from the 1024 default, which is what makes the row
  assert a read rather than a fallback, and it differs from the store constant so the value under test is a
  configured value rather than a mirror of the constant.
- The row joins the startup-only group rather than the accept group: the coverage pin sorts entries by
  `hot_reloadable`, and Procedure 5 registers the entry as not hot-reloadable.

## Alternatives considered

- Add the key to `_ACCEPT_ROWS` with a hot-reloadable assumption: rejected. It would contradict Procedure 5's
  classification and the coverage pin would then fail in the hot group.
- Extend the coverage pin to accept new entries automatically: rejected for the same reason as Procedure 18's exact-set
  reading — the pin exists to force a decision about every new entry.

## Implementation

### Target file
`tests/agent/services/test_config_reload_parity.py`

### Procedure

1. Add the row after `("memory", "memory_max_events_per_session", 25)`
   (`tests/agent/services/test_config_reload_parity.py:207`).
2. Run the validation sequence (`rules/toolchain.md`).

### Method

One table row. No helper, fixture, or assertion changes.

### Details

Before (`tests/agent/services/test_config_reload_parity.py:205-208`):

```python
    ("memory", "use_memory_layer", False),
    ("memory", "memory_embed_enabled", False),
    ("memory", "memory_max_events_per_session", 25),
]
```

after:

```python
    ("memory", "use_memory_layer", False),
    ("memory", "memory_embed_enabled", False),
    ("memory", "memory_max_events_per_session", 25),
    ("memory", "memory_embed_dim", 1536),
]
```

## Compatibility considerations

- Requires Procedure 5: without the registry entry the new row fails the coverage pin in the other direction, because
  the row group would name a field the registry does not carry.
- `_MEMORY_LIVE` (`tests/agent/services/test_config_reload_parity.py:284-294`) stays unchanged: the row supplies the
  override, and the fixture's live side resolves the key to its code default, which is the state a running process has
  before any reload.

## Security considerations

N/A: the row asserts read-once behavior.

## Rollback considerations

Revert this document together with Procedure 5: the table row and the registry entry are one contract.

## Validation plan

- Commands: `uv run pytest tests/agent/services/test_config_reload_parity.py -q` and, for the parametrized id,
  `uv run pytest "tests/agent/services/test_config_reload_parity.py::TestStartupOnlyParity::test_startup_builds_and_reload_reports_without_applying[memory-memory_embed_dim-1536]" -q`
  (AC-002).
- Pairing proof: with Procedure 5's `hot_reloadable` set to `True`, the coverage pin fails at `:570` while the new row
  fails at `:552`; restore before committing.
- Lint: `uv run ruff check tests/agent/services/test_config_reload_parity.py`, `uv run black --check
  tests/agent/services/test_config_reload_parity.py`.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The new parametrized case passes all four assertions, and the coverage pin reports the registry and the table
  agreeing in both groups (AC-002).

## Out of Scope

- `scripts/agent/services/config_field_registry.py`: Procedure 5 owns the entry.
- `tests/agent/services/test_config_reload.py`: Procedure 18 owns its two name sets; it is a Plan target row, not a
  companion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedure 5 |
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
- **Requirement ID**: `REQ-002`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/services/test_config_reload_parity.py`
