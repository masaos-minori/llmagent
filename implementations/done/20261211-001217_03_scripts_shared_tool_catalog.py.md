## Goal

State the approved exception boundary in the `scripts/shared/tool_catalog.py` docstring: the tool catalog is data read outside `ConfigLoader`, so no `ConfigPermissionError` check applies to that read (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

Docstring-only change. No code path, signature or return shape changes.

## Assumptions

- `docs/10_adr/adr_02_01_002_platform-config-isolation.md:186` and `:261` already record the exception; the module text states it as a boundary rule and must not contradict the ADR (REQ-014).
- `tests/shared/test_tool_catalog.py` (row `11`) is the test that covers this read for the first time; nothing in this document changes test code.

## Design decisions

- The docstring names the rule (the catalog is DATA read through this one reader) and states the consequence (the file-authorization rule of `ConfigLoader.restrict_to()` does not apply to this read) rather than repeating the ADR's exception list.
- No path list, no helper inventory: the boundary is one sentence per rule (`skills/DESIGN.md` Docs content policy).

## Alternatives considered

- N/A: docstring wording only, with no behavioral alternative.

## Implementation
### Target file
`scripts/shared/tool_catalog.py`

### Procedure

- Extend the module docstring at `scripts/shared/tool_catalog.py:1-11` with the boundary sentence for file authorization.
- Add one sentence to the `load_tool_catalog` docstring at `:26-38` stating that the read is outside the `ConfigLoader` authorization boundary.

### Method

- Reference files to read before writing: `docs/10_adr/adr_02_01_002_platform-config-isolation.md:62`, `:186`, `:261`.

### Details

- Keep the existing statements that the catalog crosses no import boundary and that `shared` is a leaf layer; append, do not rewrite them.
- Keep the `Raises:` section as is (`OSError`, `tomllib.TOMLDecodeError`): no new exception is introduced.

## Compatibility considerations

- 4 importers (`agent/services/mcp_health.py`, `agent/services/mcp_tool_discovery.py` and their test doubles) are unaffected: text only.

## Security considerations

- Stating the exception explicitly makes the one config read that bypasses `restrict_to()` auditable; it adds no new bypass.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/shared/test_tool_catalog.py` (row `11`).
- `uv run python tools/check_docstrings.py` after touching `scripts/` and `uv run python tools/run_validation_gates.py` for the documentation gates.

## Completion criteria

- The module states in one place that the catalog is read as data outside `ConfigLoader`, and the wording matches the ADR exception.
- `tools/check_docstrings.py` reports no new finding.

## Out of Scope

- Changing `ConfigLoader.restrict_to()`, the catalog file format, or `config/tool_catalog.toml` contents.
- Any ADR edit (REQ-014).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-030532 |  |
| 2 | Run the paired test procedure `implementations/20261211-001217_11_tests_shared_test_tool_catalog.py.md` | Completed | 20261211-030520 | 20261211-030532 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030520 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-004` (catalog read stated as the approved exception to file authorization)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/tool_catalog.py`
