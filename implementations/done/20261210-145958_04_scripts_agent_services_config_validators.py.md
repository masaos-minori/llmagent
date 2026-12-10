# Add validate_memory_embed_dim to the Memory validator module

## Goal

Provide the value rule the configuration contract names, so `REQ-002` (a validator registered for the key) has a
function to register, written in the same shape as the integer Memory validators it sits beside.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add `validate_memory_embed_dim` (new) to `scripts/agent/services/config_validators.py`, between
  `validate_memory_rrf_k` and `validate_memory_recency_days` (`scripts/agent/services/config_validators.py:295-305`).

Out of scope: the dataclass call site (Procedure 2), the field-registry entry (Procedure 5), and every test pin
(Procedures 8, 20-21). See Out of Scope.

## Assumptions

- The module's stated contract is that every validator composes the declared type rule before its range rule and
  that a type-rule error names the field path and the rule, never the configured value
  (`scripts/agent/services/config_validators.py:9-19`) (Explicit in code).
- `strict_int` and `_require_at_least` are already imported and used by the neighbours
  (`scripts/agent/services/config_validators.py:29-36`, `:65-68`, `:286-297`), so no import change is needed.
- The generated API documentation renders this function's signature and docstring into
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md:123-124` through
  `tools/generate_reference_table.py`, which Procedure 22 regenerates.

## Design decisions

- `strict_int` then `_require_at_least(..., 1)`: the two integer Memory fields use exactly this pair
  (`scripts/agent/services/config_validators.py:286-297`), so `memory_embed_dim must be >= 1, got {value}` is the
  message a zero produces, matching the wording Procedure 8 pins.
- The docstring is the single line "Validate that memory_embed_dim is at least 1.", which is the form
  `tools/generate_reference_table.py` copies into the generated table and the manifest Procedure 22 writes.

## Alternatives considered

- `_require_positive` (a `must be > 0` message), as `validate_memory_recency_days` uses
  (`scripts/agent/services/config_validators.py:300-305`): rejected. It reads a float through `strict_float`, and a
  dimension is an integer; the integer siblings define the style `REQ-001` points at.
- `_require_non_negative` (a `must be >= 0` message): rejected. A zero-dimension vector store is exactly the
  condition the startup guard exists to prevent, so zero must be invalid.
- Reusing `validate_memory_fts_limit` with a shared helper: rejected. The module's contract is one function per
  field path (`scripts/agent/services/config_validators.py:5-6`), and the registry entry names a per-field callable.

## Implementation

### Target file
`scripts/agent/services/config_validators.py`

### Procedure

1. Insert the function after `validate_memory_rrf_k` (`scripts/agent/services/config_validators.py:295-297`).
2. Land this edit before Procedure 2's import alias and Procedure 5's import are exercised, in the same commit.
3. Run the validation sequence (`rules/toolchain.md`).

### Method

One added module-level function. No signature change and no import change.

### Details

Before (`scripts/agent/services/config_validators.py:295-300`):

```python
def validate_memory_rrf_k(cfg: MemoryConfig) -> None:
    """Validate that memory_rrf_k is at least 1."""
    _require_at_least("memory_rrf_k", strict_int(cfg.memory_rrf_k, "memory_rrf_k"), 1)


def validate_memory_recency_days(cfg: MemoryConfig) -> None:
```

after:

```python
def validate_memory_rrf_k(cfg: MemoryConfig) -> None:
    """Validate that memory_rrf_k is at least 1."""
    _require_at_least("memory_rrf_k", strict_int(cfg.memory_rrf_k, "memory_rrf_k"), 1)


def validate_memory_embed_dim(cfg: MemoryConfig) -> None:
    """Validate that memory_embed_dim is at least 1."""
    _require_at_least(
        "memory_embed_dim",
        strict_int(cfg.memory_embed_dim, "memory_embed_dim"),
        1,
    )


def validate_memory_recency_days(cfg: MemoryConfig) -> None:
```

## Compatibility considerations

- Procedure 2's alias and Procedure 5's registry import both resolve to this symbol, so this file must be edited
  first inside the commit; `tools/detect_stale_references.py` reports the alias as resolved once it exists.
- The module is 26714 B at `20261210-145958`, under the 32768 B gate
  (`tools/check_module_size.py`), and it is not in `tools/check_module_size_baseline.txt`.
- The generated records that name validators (Procedure 22's manifest, Procedure 16's docs row) stay stale until
  `tools/generate_reference_table.py` is re-run, which is why Procedures 16, 22 and 23 exist as target rows.

## Security considerations

The type-rule composition is the security-relevant part: a non-integer value is rejected with a message naming only
the field path and the rule (`scripts/agent/services/config_validators.py:11-14`), so a value that carries a path or
token never reaches the message or the log.

## Rollback considerations

Revert with Procedures 2 and 5: both import sites disappear with their callers, so this function can be removed
with no further edit.

## Validation plan

- Direct pins: `uv run pytest tests/agent/test_config_dataclasses.py -q` after Procedure 8, which pins the `>= 1`
  boundary and the type rejection through the dataclass call site.
- Registry pins: `uv run pytest tests/agent/services/test_config_reload_classification.py -q` after Procedure 21,
  which pins that the registry entry carries a validator.
- Generated-record gate: `uv run python tools/generate_reference_table.py --check` after Procedures 16, 22 and 23.
- Lint/type: `uv run ruff check scripts/agent/services/config_validators.py`, `uv run black --check
  scripts/agent/services/config_validators.py`, `uv run mypy --no-namespace-packages
  scripts/agent/services/config_validators.py`, `uv run pyright scripts/agent/services/config_validators.py`,
  `uv run bandit -r scripts/agent/services/config_validators.py -q`.
- Docstring gate: `uv run python tools/check_docstrings.py` reports nothing for the new function.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- `validate_memory_embed_dim` exists in the module and raises `ValueError` with the text `memory_embed_dim must be
  >= 1` for 0 and a negative value, and rejects a non-integer through `ConfigFieldTypeError` (AC-002, AC-006).
- `tools/generate_reference_table.py --check` is clean once Procedures 16, 22 and 23 land.
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/config_dataclasses.py` and `scripts/agent/services/config_field_registry.py`: Procedures 2 and 5 own
  the two import sites.
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md`: Procedure 16 owns the re-render, and Procedures
  22-23 own the manifests it reads.
- `tests/agent/test_config_validators.py`: no row. The module already covers the neighbouring validators
  (`tests/agent/test_config_validators.py`), and the Plan records no pin that names this function in isolation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the function | Completed | 20261210-183000 | 20261210-183000 |  |
| 2 | Land it in the same commit as Procedures 2 and 5, this edit first | Completed | 20261210-183000 | 20261210-183000 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-183000 | 20261210-183000 |  |
| 4 | Re-run the generated-record gate after Procedures 16, 22 and 23 | Completed | 20261210-183000 | 20261210-183000 |  |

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
- **Related target files**: `scripts/agent/services/config_validators.py`
