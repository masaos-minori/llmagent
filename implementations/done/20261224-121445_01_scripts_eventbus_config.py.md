## Goal
- Modify: remove the `data.get` fallbacks of optional keys.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/eventbus/config.py`, with its companion tests.

## Assumptions
- `cfg = EventBusConfig(...)` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/eventbus/config.py`
### Procedure
- Modify: remove the `data.get` fallbacks of optional keys.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The EventBus loader holds no fallback literal for an optional key.
- Design (from the Plan): `load_config` passes only the keys present in the file to `EventBusConfig`, so the dataclass defaults apply. `agent/config_dataclasses.py` uses `DEFAULT_PENDING_TIMEOUT_MINUTES`. The process terminator defines the terminate timeout constant and `http_lifecycle.py` imports it, which avoids an import cycle. `config/eventbus.toml` is operator configuration, not a code default.

### Companion test files
- `tests/eventbus/test_eventbus_config.py`
  - Procedure: Modify: add the minimal-file comparison.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- A test loads a minimal file and compares every field with the dataclass default.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115030_cfgdefault001_single-owner-config-defaults.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120225_cfgdefault001_single-owner-config-defaults.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121445
- **Related target files**: `scripts/eventbus/config.py`, `tests/eventbus/test_eventbus_config.py`
