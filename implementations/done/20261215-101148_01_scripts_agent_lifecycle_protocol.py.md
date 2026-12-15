## Goal
Declare the typed `get_process_info -> ProcessInfoSnapshot | None` on `LifecycleManagerProtocol` and drop the dict `get_process_snapshot` declaration (`REQ-001`, `REQ-005`) with no behavior change (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: one protocol member added (return type imported under `TYPE_CHECKING`) and one removed. Not in scope: the implementations, which keep `get_process_snapshot` until the final phase.

## Assumptions
- Removing the protocol declaration first is safe: implementations may define extra methods and tests call the concrete classes (Plan Step 3).
- `scripts/agent/services/models.py` imports no lifecycle module, so a `TYPE_CHECKING` import of `ProcessInfoSnapshot` cannot cycle.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans and on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Keep the return type under the existing `TYPE_CHECKING` block (the file already has `from __future__ import annotations`), so no runtime import is added.
- Place `get_process_info` where `get_process_snapshot` is now to keep the method order stable.

## Alternatives considered
Keeping both declarations was rejected: the dict form would stay on the contract with no consumer.

## Implementation
### Target file
`scripts/agent/lifecycle_protocol.py`

### Procedure
1. Add `from agent.services.models import ProcessInfoSnapshot` inside `if TYPE_CHECKING:`. 2. Replace the `get_process_snapshot` stub with `def get_process_info(self, server_key: str) -> ProcessInfoSnapshot | None:` and a one-line docstring. 3. Run mypy and the conformance tests.

### Method
Edit only the `TYPE_CHECKING` block and the one protocol method. All three implementers (`HttpServerLifecycleManager`, `_ServerLifecycleRouter`, `_SubprocessLifecycleManager`) already define `get_process_info`, so `@runtime_checkable` conformance holds.

### Details
`tests/agent/test_agent_factory.py:454` asserts the router classes conform to the protocol; run it. `rg -n "def get_process_info" scripts/agent/lifecycle_protocol.py` must match.

## Compatibility considerations
N/A: adding a member requires every implementation to have it, and all three do; the dict declaration has no consumer left after the consumer switch.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent`
- `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_lifecycle.py`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The protocol declares `get_process_info` and no longer declares `get_process_snapshot` (`REQ-001`).
- mypy, lint-imports, and the conformance tests pass (`REQ-006`).

## Out of Scope
- The redundant cast, the `cfg` parameter, and the uninterpreted probe in `mcp_status.py` (separate Plans).
- `ProcessInfoSnapshot` field set (including making `termination_outcome` an enum).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the typed member and drop the dict declaration in `scripts/agent/lifecycle_protocol.py` | Completed | — | — | verified against HEAD: the TYPE_CHECKING block exists at scripts/agent/lifecycle_protocol.py:22-23 with only ShutdownBudget, finding, the plan cites it at 23-24, off by one at HEAD; the protocol declared only the dict form at :104, replaced in place by the typed member per the Design decision. scripts/agent/services/models.py imports no lifecycle module, the no-cycle Assumption holds. Finding, ruff isort places agent.services.models before agent.shutdown_budget inside the block, applied as ruff fixed. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | validation green: mypy scripts/agent clean (174 files), ruff clean, test_agent_factory + test_lifecycle 152 passed (the conformance node at test_agent_factory.py:454 parametrizes the three protocol members including LifecycleManagerProtocol, confirmed), lint-imports 10 contracts kept, check_module_size all under 32768 B, generate_reference_table --check no drift. Full filtered suite confirmation: 19,743 passed, 1 skipped, 1 failed. Failure: tests/audit_store/test_retention.py::TestHoldWrite::test_the_default_stamp_is_the_shared_iso_format, second occurrence, passes alone; its first occurrence was recorded in procedure 20261214-192011_01 Step 2 Notes, so per the policy it is now registered in the flaky issue as the sixth node, committed separately at 322bae2e3, not baselined. |
| 3 | Update documentation: N/A, the generated reference lists the protocol as a class only | N/A | — | — | confirmed the generated reference lists the protocol as a class only: no document names the dict member, rg get_process_snapshot over docs returns no match, and generate_reference_table --check reports no drift, so nothing to update. |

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
- **Requirement ID**: `REQ-001`, `REQ-005`, `REQ-006` (typed accessor on the protocol)
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095035_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101148
- **Related target files**: `scripts/agent/lifecycle_protocol.py`
