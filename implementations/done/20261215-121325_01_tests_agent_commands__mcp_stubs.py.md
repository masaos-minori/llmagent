## Goal
Create the shared MCP stub module (``REQ-004``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Create the shared MCP stub module. Not in scope: the other documents of this Plan.

## Assumptions
- Baseline: `uv run pytest tests/agent/commands --collect-only -q` collects 461 nodes; the target after the change is 456, the five removals being the three duplicate `TestTokenSourceLabel` methods, `test_dry_run_tools_not_printed`, and `test_risk_rules_not_printed`. Capture the node list before editing (Plan Phase 1).
- The surviving `TestTokenSourceLabel` is the one in `test_cmd_context_refactor.py` (not edited); the copy and its import in `test_agent_cmd_context.py` are deleted.
- `TestPrintConfigValues` survives only in `test_cmd_config_char.py`; its three unique tests move there and run against real `LLMConfig`, `ToolConfig`, and `ApprovalConfig` values; `_make_cfg_ctx` stays as a module-level helper in `test_agent_cmd_config.py` because `TestPrintMemorySettings` uses it (`:912,921,929`).
- The permissive `MagicMock` stub is safe for the note-removal tests: they only dispatch unknown commands or raise before any context read.
- Tests-only change: no production file is edited.

## Design decisions
- Keep the union of assertions; every removed node pairs with a surviving equivalent.

## Alternatives considered
Merging the two config classes wholesale was rejected: only two tests are redundant.

## Implementation
### Target file
`tests/agent/commands/_mcp_stubs.py` (new)

### Procedure
1. Create the module with a `path — description` docstring. 2. Move the parameterized `MagicMock` `_Ctx` from `test_cmd_mcp.py:26-55` into it and add `self.session = SimpleNamespace(session_id="test-session")`. 3. Add `_Mcp(_McpMixin)` with `__init__(self, ctx, out=None)` that sets `self._ctx = ctx` and sets `self._out = out` only when `out` is given. 4. Keep the `# type: ignore[assignment]` already used for `_ctx`.

### Method
Edit the file, then run the focused tests after each step.

### Details
Precedent: `tests/agent/_config_test_defaults.py`; importable as `tests.agent.commands._mcp_stubs` (namespace package). Names created here: `_Ctx` (new here), `_Mcp` (new here).

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands -q` and `uv run pytest tests/agent/commands --collect-only -q` (456 nodes; diff the node lists)
- `uv run ruff check tests/agent/commands`
- `rg -n "class TestTokenSourceLabel|class TestPrintConfigValues" tests` and `rg -n "class _Ctx\b|class _Mcp\b" tests/agent/commands` each show one owning location

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- Any production file, splitting oversized files, stale path docstrings, `tests/test_cli_view.py` placement.
- Deployment: not applicable, tests are not deployed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-191818 | 20261215-191818 | Step2 clean; Files: tests/agent/commands/_mcp_stubs.py (new; _Ctx also carries session, _Mcp takes an optional out); nodes 474 before, 469 after (config 56 to 51, char 13 to 16, context 70 to 67) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-191818 | 20261215-191818 |  |
| 3 | Update documentation: none required | Completed | 20261215-191818 | 20261215-191818 |  |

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
- **Source issue**: issues/20261214-102129_replrev011_dedup-command-test-harnesses.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115535_replrev011_dedup-command-test-harnesses.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121325
- **Related target files**: `tests/agent/commands/_mcp_stubs.py`
