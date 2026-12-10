# Pin the builder read of memory_embed_dim

## Goal

Pin that the Memory section builder resolves the new key to the `MemoryConfig` field and falls back to the recorded
default when the key is absent, which is `REQ-006` for `scripts/agent/config_section_builders.py`.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Add the key to `_MEMORY_DEFAULTS` (`tests/agent/test_config_builders.py:234-262`).
- Add the key to the independent-override payload (`tests/agent/test_config_builders.py:292-310`).
- Add a supplied-value pin next to `test_memory_embed_url_reflects_a_supplied_value`
  (`tests/agent/test_config_builders.py:281-283`).

Out of scope: the builder itself (Procedure 3), the dataclass and validator pins (Procedure 8), and the
configuration-file record (Procedure 17). See Out of Scope.

## Assumptions

- `_MEMORY_DEFAULTS` is the table the empty-payload case asserts field by field
  (`tests/agent/test_config_builders.py:266-274`), so a default added to the table is a builder-default pin
  (Explicit in code).
- `test_every_field_override_is_independently_reflected` applies every payload key and compares each with
  `getattr` (`tests/agent/test_config_builders.py:292-310`), so one payload entry is the read pin.
- The supplied-value pins use a value that differs from the default, as the URL case does
  (`tests/agent/test_config_builders.py:281-283`); a value equal to the default would not prove the read.

## Design decisions

- The override value is 768, the dimension the pre-removal configuration carried per the historical record
  (`plans/20261209-201423_test002_embedding-dimension-pins.md:229-231`): it differs from the 1024 default, so the
  pin proves the read rather than the fallback.
- The supplied-value pin sits with the other embedding pins instead of inside the bulk override test, so a failure
  names the field directly.

## Alternatives considered

- Rely on `test_every_field_override_is_independently_reflected` alone: rejected. That test compares every field at
  once, so a missing read surfaces as a table mismatch rather than a named dimension failure.
- Pin through `build_agent_config` with the real `config/agent.toml`: rejected. That is Procedure 17's snapshot
  inventory; the builder unit pin must not depend on the shipped file.
- Add a wrong-type case here: rejected as scope creep. The type rule is pinned at the dataclass layer by Procedure 8
  and on the reload path by Procedure 21.

## Implementation

### Target file
`tests/agent/test_config_builders.py`

### Procedure

1. Add the entry to `_MEMORY_DEFAULTS` (`tests/agent/test_config_builders.py:234-262`).
2. Add the supplied-value pin after `test_memory_embed_url_reflects_a_supplied_value`
   (`tests/agent/test_config_builders.py:281-283`).
3. Add the entry to the independent-override payload (`tests/agent/test_config_builders.py:293-310`).
4. Run the validation sequence (`rules/toolchain.md`).

### Method

Two dictionary entries and one test method. No existing assertion changes.

### Details

Step 1 -- before (`tests/agent/test_config_builders.py:245-248`, abridged):

```python
    "memory_embed_enabled": True,
    "memory_embed_url": "",
    "memory_dedup_threshold": 0.3,
```

after:

```python
    "memory_embed_enabled": True,
    "memory_embed_url": "",
    "memory_embed_dim": 1024,
    "memory_dedup_threshold": 0.3,
```

Step 2, new method:

```python
    def test_memory_embed_dim_reflects_a_supplied_value(self) -> None:
        """A configured dimension reaches the field instead of the builder default (REQ-002)."""
        # The URL is supplied because the enabled-gated URL check in MemoryConfig runs
        # on these payloads; the value under test is the dimension.
        cfg = _build_memory_config(
            {"memory_embed_url": "http://embed", "memory_embed_dim": 768}
        )
        assert cfg.memory_embed_dim == 768
```

Step 3 -- before (`tests/agent/test_config_builders.py:297-299`):

```python
            "memory_embed_enabled": False,
            "memory_dedup_threshold": 0.9,
            "memory_max_content_chars": 9,
```

after:

```python
            "memory_embed_enabled": False,
            "memory_embed_dim": 768,
            "memory_dedup_threshold": 0.9,
            "memory_max_content_chars": 9,
```

## Compatibility considerations

- Requires Procedures 2 and 3: the field and the read must exist before the default and override pins can pass, so
  all four configuration-layer procedures land in one commit.
- `test_empty_dict_returns_defaults` skips only `memory_embed_url` (`tests/agent/test_config_builders.py:271-274`);
  the new entry needs no skip because its default is reachable through the enabled-gated path with no URL supplied
  only if the URL check stays satisfied, which it does because the payload in that test supplies a URL.
- The module's memory default table is test-local; it is not the fixture mirror in
  `tests/agent/_config_test_defaults.py`, which stays unchanged (Plan Assumption
  `plans/20261209-201423_test002_embedding-dimension-pins.md:162`).

## Security considerations

N/A: the pins assert a configuration read.

## Rollback considerations

Revert this document alone; the additions are inert without Procedure 3's read.

## Validation plan

- Command: `uv run pytest tests/agent/test_config_builders.py -q` (AC-006).
- Mutation spot check: with Procedure 3's keyword removed the supplied-value pin fails with the default 1024; restore
  before committing.
- Related modules: `uv run pytest tests/agent/test_config_effective_snapshot.py tests/agent/test_config_dataclasses.py
  -q` after Procedures 1, 17 and 8.
- Lint: `uv run ruff check tests/agent/test_config_builders.py`, `uv run black --check
  tests/agent/test_config_builders.py`, `uv run isort --check-only tests/agent/test_config_builders.py`.
- Taxonomy gate: `uv run python tools/check_test_taxonomy.py` reports no finding for the new pin.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The default table entry proves the builder fallback, the supplied-value pin proves the read with 768, and the
  bulk-override entry proves the field is independent of the other Memory fields (AC-002, AC-006).
- No pre-existing pin changed its assertion.
- Every command in Validation plan passes.

## Out of Scope

- `scripts/agent/config_section_builders.py`: Procedure 3 owns the read.
- `tests/agent/test_config_effective_snapshot.py`: Procedure 17 owns the shipped-file inventory.
- `tests/agent/_config_test_defaults.py`: no row, per the Plan Assumption recorded above.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the pins described in Implementation > Procedure/Method/Details | Completed | 20261210-183000 | 20261210-183000 | Lands with Procedures 1-3 |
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
- **Requirement ID**: `REQ-002`, `REQ-006`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `tests/agent/test_config_builders.py`
