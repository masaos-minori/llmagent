## Goal
`REQ-001`, `REQ-002`: make `AgentContext.__init__(cfg)` free of config I/O and `ConfigLoader` mutation, and add `AgentContext.create()` that applies `restrict_to("agent.toml")`, loads the config and keeps the fail-closed `RuntimeError` wrap.

## Scope
**Release unit**: context-split

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev008 Plan (its procedures touch `scripts/agent/factory.py`, not this file); compatible overlaps with the startuprev006 Plan on `scripts/agent/context.py` (class `AppServices`) and the startuprev001, startuprev002, startuprev009, startuprev011 Plans on the test files. Cite statements, not line numbers.
- `restrict_to()` stays tied to context creation (`create()`); moving it to `__main__.py` is Plan UNK-01 and is decided against.
- `AgentSession(db_config=cfg.db)` stays in `__init__` (existing behavior).
- This unit breaks every zero-argument `AgentContext()` until `scripts/agent/repl.py` and the tests are repointed; they land together.

## Design decisions
- `create()` is a classmethod returning `cls(cfg)`; the `try`/`except Exception` and message are moved verbatim, including the `# noqa: BLE001` justification.
- `AgentConfig` is imported under `TYPE_CHECKING` from `agent.config_dataclasses`.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (free function in the factory, restrict_to at `__main__.py`, optional `cfg=None`).

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
Edit `AgentContext` in `scripts/agent/context.py`: the class docstring, `__init__`, and a new `create()` classmethod.

### Method
1. Add `from agent.config_dataclasses import AgentConfig` to the `TYPE_CHECKING` block (isort: before `agent.diagnostic_store`).
2. Change `def __init__(self) -> None:` to `def __init__(self, cfg: AgentConfig) -> None:`; its docstring says it stores a ready config and performs no I/O.
3. Replace the lines `ConfigLoader.restrict_to("agent.toml")` and the `try: self.cfg = build_agent_config() except Exception ...` block with `self.cfg = cfg`.
4. Add directly after `__init__`:
```python
@classmethod
def create(cls) -> AgentContext:
    """Load agent.toml under the unconditional config restriction and build the context."""
    # unconditional restriction, matching every other process entry point
    ConfigLoader.restrict_to("agent.toml")
    try:
        cfg = build_agent_config()
    except Exception as e:  # noqa: BLE001 — any config-load failure must be wrapped into one RuntimeError with context
        config_dir = resolve_config_dir()
        raise RuntimeError(
            f"Failed to load agent config ({config_dir}): {e.__class__.__name__}: {e}"
        )
    return cls(cfg)
```
   (`create` (new) is the symbol this document adds.)
5. Update the class docstring line `__init__ restricts ConfigLoader to agent.toml before loading cfg.` to `create() restricts ConfigLoader to agent.toml before loading cfg; __init__ performs no I/O.`

### Details
Keep the order of the rest of `__init__` (conv, turn, stats, workflow, cfg, session, then the remaining attributes). The `ConfigLoader`, `build_agent_config` and `resolve_config_dir` imports stay in use by `create()`. Do not soften the broad except. Do not touch `AppServices` (startuprev006).

### Companion test files
- `tests/agent/test_context.py`
  - Procedure: In `TestRestrictToUnconditional.test_restrict_to_called_unconditionally` replace `AgentContext()` with `AgentContext.create()` and update the docstring wording `AgentContext.__init__ calls restrict_to()` to `AgentContext.create()`. Add `test_init_with_config_performs_no_config_io` (new): patch `agent.context.AgentSession`, `agent.context.build_agent_config` and `ConfigLoader.restrict_to` (`patch.object(ConfigLoader, "restrict_to")`), build `cfg = MagicMock()`, call `AgentContext(cfg)`, assert `ctx.cfg is cfg` and none of the three mocks was called.
  - Validation: `uv run pytest tests/agent/test_context.py`; one new node, existing nodes unchanged.
- `tests/agent/test_startup_config_error.py`
  - Procedure: In `test_startup_fails_without_agent_toml` replace `AgentContext()` with `AgentContext.create()`.
  - Validation: `uv run pytest tests/agent/test_startup_config_error.py`.

## Compatibility considerations
`AgentContext()` with no argument stops working; the Plan's scan found one production site (`repl.py`, procedure 02) and the test sites (procedure 05 and the companions). `AgentContext.__new__(AgentContext)` uses in tests bypass `__init__` and are unaffected.

## Security considerations
N/A: the restriction and the fail-closed load stay unconditional on the production path; no new input or credential handling.

## Rollback considerations
N/A: revert the commit; the release unit members revert together.

## Validation plan
`uv run ruff check scripts/agent/context.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/context.py -c pyproject.toml`; with the companions and procedures 02 and 05 applied: `uv run pytest tests/agent/test_context.py tests/agent/test_startup_config_error.py tests/agent/test_startup.py tests/agent/test_repl.py tests/agent/test_config_permission_cross_server.py`.

## Completion criteria
- `__init__` has a required `cfg: AgentConfig` and calls neither `ConfigLoader` nor `build_agent_config`; `create()` does both with the same message shape.
- The REQ-001 restriction test and the config-error tests pass against `create()`.

## Out of Scope
The `AppServices` class, which config file is restricted, config reload, `session.py`'s fallback config build.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit `AgentContext` (Method 1-5) in `scripts/agent/context.py` | Completed | 20261215-115149 | 20261215-115149 | REQ-001, REQ-002 Method 1-5 applied: AgentConfig added to the TYPE_CHECKING block before agent.diagnostic_store; __init__ takes cfg: AgentConfig with a docstring stating it stores a ready config and performs no I/O; the restrict_to call and the try/except block moved verbatim into create(), including the noqa BLE001 justification; the class docstring line now reads create() restricts ConfigLoader to agent.toml before loading cfg; __init__ performs no I/O. The order of the rest of __init__ is unchanged and AgentSession(db_config=self.cfg.db) stays, so create() is the only place that reads config |
| 2 | Update the companion tests `tests/agent/test_context.py` and `tests/agent/test_startup_config_error.py` | Completed | 20261215-115149 | 20261215-115149 | REQ-004 companion tests applied: TestRestrictToUnconditional now calls AgentContext.create() and its class and node docstrings name create(); the new node test_init_with_config_performs_no_config_io is added. Two deviations recorded. First, the procedure asserts none of the three mocks was called, which cannot hold for AgentSession because __init__ constructs it with cfg.db per the Plan Assumptions, so the node asserts session.assert_called_once_with(db_config=cfg.db) and keeps the no-I/O assertions for restrict_to, load_all, and build_agent_config, with load_all added as the Plan T-001 spy. Second, the node is placed in a new class TestInitPerformsNoConfigIo rather than inside TestRestrictToUnconditional, because that class carries a skipif requiring an agent.toml file and the patched node needs no config file, so it would be skipped on a host without one |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-115149 | 20261215-115149 | needs procedures 02 and 05 applied ruff check passes on the changed test files and modules, mypy --no-namespace-packages reports no issue in 732 source files, bandit on scripts/agent/context.py reports 0 findings at every severity. Targeted runs: tests/agent/test_context.py 20 passed with the new node, test_repl.py 99 passed at the unchanged node count, test_startup.py -k BuildAgentConfigErrorPath 3 passed, test_startup_config_error.py 3 passed, test_config_permission_cross_server.py 5 passed, 160 passed together with -p no:randomly. The full -n logical run reported 1 failed, 19715 passed, 1 skipped in 305.49 s at tests/mcp_servers/test_mcp_dispatch_concurrency.py::TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs, labelled passes alone, recorded as the second occurrence of the fifth node in issues/20261215-064740_flaky001_flaky-full-suite-nodes.md; no node was added to the baseline. radon shows no function above B in the changed modules, and the fast gates including generate_reference_table --check pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (companion tests)
- **Source issue**: issues/20261214-092813_startuprev007_context-config-io-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175236_startuprev007_context-config-io-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191432
- **Related target files**: `scripts/agent/context.py`, `tests/agent/test_context.py`, `tests/agent/test_startup_config_error.py`
