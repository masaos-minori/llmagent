## Goal

Add optional capacity fields to `MdqConfig` so the mdq process can read its capacity block without breaking the rule that every existing key is required (REQ-002, REQ-003, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/mdq/mdq_models.py`.

## Assumptions
- Values stay unconfirmed (UNK-01); the fields carry no numeric default, so an omitted key stays `None`.
- The capacity block is read from `config/mdq_mcp_server.toml` (Plan row 15).

## Design decisions
- Capacity fields are optional with a `None` default, which is the only way an unconfigured metric can assign no level; the module's documented "every key is required" rule keeps applying to the existing keys, so the deviation is scoped to the new fields and stated in the class docstring.
- Each new field uses the same `FieldRule` declaration style as the existing keys, so the model applies the rule the startup loader uses and the error names the field path only.
- Unit-suffixed field names carry the unit in the name, following the EventBus convention.
- Correction on rule registration: the model runs the declared rule through a `@field_validator("*", mode="before")`
  that looks up `cls._CONFIG_FIELD_RULES[info.field_name]` (`scripts/mcp_servers/mdq/mdq_models.py:180-195`), so a new
  field cannot be added without registering its rule — an unregistered field raises `KeyError` for every payload.
  Registering the optional rules is what makes this row's "no new validation logic" claim hold: the same
  `apply_field_rule` call serves the new fields through `RULE_OPTIONAL_INT` and `RULE_OPTIONAL_FLOAT` (Plan row 5).
  `apply_field_rule` rejects `None` for the plain numeric rules, so the optional rules are the only ones that can
  serve a field whose unconfigured state is `None`.
- Correction on which rule each field registers: sizes and free disk are integers, growth rate and retention lag are
  floats, so the field types and the registered rules differ per metric — `float` fields cannot use `RULE_OPTIONAL_INT`,
  and `apply_field_rule` with `RULE_FLOAT` widens an `int` while a pydantic `float` field does not, which is why the
  declared rule is used for those fields.
- Correction on the direction rule: this model is the fourth caller of the single definition
  `shared.capacity_metrics.check_pair_direction` (`scripts/shared/capacity_metrics.py:162`), alongside `db.config`,
  the Agent field registry validator, and `shared.config_validator`. Row 32's completion criterion requires the model
  itself to reject a direction violation, so a pair validator that calls the shared predicate is added here; the rule
  is not redefined, and the pair is checked only when both values are configured, because an unconfigured metric has
  no pair to compare.

## Alternatives considered
- Making the capacity keys required with numeric defaults — rejected: REQ-003 ships defaults only for metrics with an unambiguous meaning, and a required key forces a value that would make every store permanently critical.
- Reading the capacity block outside the model — rejected: it would bypass the schema stage the model already provides.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_models.py`
### Procedure
- Add the capacity fields as optional members of `MdqConfig` with a `None` default.
- Register each field in the model's rule map with the rule its type uses (`RULE_OPTIONAL_INT` for the size and
  free-disk metrics, `RULE_OPTIONAL_FLOAT` for growth rate and retention lag); registration is required by the
  wildcard validator, see the correction in Design decisions.
- Add one `model_validator(mode="after")` that calls `shared.capacity_metrics.check_pair_direction` for each
  configured pair, so the model rejects a direction violation through the shared definition.
- State in the class docstring that the required-key rule covers the existing keys and that capacity fields are optional.
### Method
- No new validation logic for types: the rule objects already used by the existing fields are reused through the
  optional variants added by Plan row 5. The only new call is the shared direction predicate, which adds no rule
  definition of its own.
### Details
- Field names are unit-suffixed so the unit is part of the name, matching the unit contract.
- The model is the boundary that reads `config/mdq_mcp_server.toml`, and the fields are the shape the mdq process
  passes to `db.config.build_capacity_thresholds()`, so no separate capacity mapping is introduced here.

## Compatibility considerations
- Correction on the importer count: production fan-in is 12, not 3 (`tools/scan_import_graph.py mcp_servers.mdq.mdq_models`),
  so the additive change reaches 12 modules. Adding optional fields is still additive: a payload that omits them keeps
  validating as it does today, because `strict_optional_int` and `strict_optional_float` return `None` for an unconfigured
  value, and the pair validator does nothing when either side is `None`.
- The existing test that pins required-key behavior must keep passing; only the new optional fields are exempt.
  `tests/mcp_servers/mdq/test_mdq_config.py:84` (`test_construction_requires_every_key`) builds a payload with every
  existing key, so it is unaffected by fields that carry a default.

## Security considerations
- No new trust boundary; the model validates the same mapping it already validates.

## Rollback considerations
- Revert the commit; the fields have no consumer before the admission call site lands.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_config.py` (Plan row 32)
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- An omitted capacity key resolves to `None` and assigns no level, while the existing required-key behavior is unchanged (AC-2).

## Out of Scope
- The configuration file, the admission decision, and the health-body mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | Ten optional capacity fields added to MdqConfig with None defaults, registered in _CONFIG_FIELD_RULES with RULE_OPTIONAL_INT for the size and free-disk metrics and RULE_OPTIONAL_FLOAT for growth rate and retention lag; registration is required because the wildcard validator looks every field up in the map. One model_validator(mode=after) calls the shared check_pair_direction for each configured pair, reusing db.config.CAPACITY_THRESHOLD_PAIRS so field names cannot drift. backup_age has no field (report-only) and integrity state has no pair. Class docstring states the scoped exception to the required-key rule. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-03 | 2026-12-03 | No test added in this row; the capacity cases landed in Plan row 32 (tests/mcp_servers/mdq/test_mdq_config.py), which verifies an omitted key stays None, a high-water violation is rejected, and a low-water pair is accepted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/mcp_servers/mdq/test_mdq_config.py reports 36 passed unchanged (the required-key case at :84 is unaffected); ruff, mypy, check_module_size (26152 B of 32768) and the validation gates pass; lint-imports 10 kept 0 broken with mcp_servers -> db. Importer count corrected to production fan-in 12. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to scripts/mcp_servers/mdq/mdq_models.py. |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `AC-2`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`
