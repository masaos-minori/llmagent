## Goal
`REQ-004`: construct the context through `AgentContext.create()` in `TestBuildAgentConfigErrorPath`.

## Scope
**Release unit**: context-split

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev008 Plan (its procedures touch `scripts/agent/factory.py`, not this file); compatible overlaps with the startuprev006 Plan on `scripts/agent/context.py` (class `AppServices`) and the startuprev001, startuprev002, startuprev009, startuprev011 Plans on the test files. Cite statements, not line numbers.
- The startuprev002 and startuprev011 Plans edit other regions of this file (compatible).

## Design decisions
- Single call-site change; the patch of `ConfigLoader.load_all` and the asserted `RuntimeError` match stay.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (free function in the factory, restrict_to at `__main__.py`, optional `cfg=None`).

## Implementation
### Target file
`tests/agent/test_startup.py`

### Procedure
Edit `test_startup_fails_without_agent_toml` of class `TestBuildAgentConfigErrorPath` in `tests/agent/test_startup.py`.

### Method
Replace `AgentContext()` inside `pytest.raises(RuntimeError, match="Failed to load agent config")` with `AgentContext.create()`.

### Details
Do not touch other tests of the file.

## Compatibility considerations
Test-only change.

## Security considerations
N/A: the restriction and the fail-closed load stay unconditional on the production path; no new input or credential handling.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run pytest tests/agent/test_startup.py -k BuildAgentConfigErrorPath`; `uv run ruff check tests/agent/test_startup.py`.

## Completion criteria
- The test passes against `create()`; no node is added or removed.

## Out of Scope
Other classes of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the call (Method above) | Completed | 20261215-115208 | 20261215-115208 | REQ-004 the call in TestBuildAgentConfigErrorPath.test_startup_fails_without_agent_toml now uses AgentContext.create(); the patch of ConfigLoader.load_all and the asserted RuntimeError match are unchanged, and no other test of the file was touched |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-115208 | 20261215-115208 | pytest and ruff pytest tests/agent/test_startup.py -k BuildAgentConfigErrorPath is 3 passed with -p no:randomly and ruff check on the file passes; the whole file passes in the release-unit run. Executed with procedures 01 and 02, which land together |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-092813_startuprev007_context-config-io-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175236_startuprev007_context-config-io-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191432
- **Related target files**: `tests/agent/test_startup.py`
