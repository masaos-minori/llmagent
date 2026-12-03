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

## Alternatives considered
- Making the capacity keys required with numeric defaults — rejected: REQ-003 ships defaults only for metrics with an unambiguous meaning, and a required key forces a value that would make every store permanently critical.
- Reading the capacity block outside the model — rejected: it would bypass the schema stage the model already provides.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_models.py`
### Procedure
- Add the capacity fields as optional members of `MdqConfig` with a `None` default.
- Register each field in the model's rule map with the integer rule it uses.
- State in the class docstring that the required-key rule covers the existing keys and that capacity fields are optional.
### Method
- No new validation logic: the rule objects already used by the existing fields are reused.
### Details
- Field names are unit-suffixed so the unit is part of the name, matching the unit contract.

## Compatibility considerations
- The model has 3 importers; adding optional fields is additive, and a payload that omits them keeps validating as it does today.
- The existing test that pins required-key behavior must keep passing; only the new optional fields are exempt.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Optional fields; values pending confirmation (UNK-01) |
| 2 | Add or update tests per Validation plan | Pending | — | — | Covered by Plan row 32 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
