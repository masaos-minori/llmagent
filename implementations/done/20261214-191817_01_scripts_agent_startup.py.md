## Goal
`REQ-001`, `REQ-002`, `REQ-003`: delete the five pass-through private methods of `StartupOrchestrator`, call the collaborators directly, and repoint every test that calls or patches a wrapper, with unchanged stage order, shutdown checks and rollback.

## Scope
**Release unit**: inline-and-repoint

## Assumptions
- Overlap judgment (Plan Assumptions): sequencing dependency with the startuprev001 Plan (import lines of `startup.py` and `tests/agent/test_startup_rollback.py`); compatible overlap with the startuprev009 and startuprev011 Plans on `startup.py` and `tests/agent/test_startup.py` (different regions). Cite statements, not line numbers.
- Patching `orch._mcp_starter.start_servers` (an instance-attribute assignment on the collaborator) fails at the same sequence point as the removed wrapper, because `run()` awaits it at the same position.
- The historical docstring of `tests/agent/test_repl.py` (names `_start_servers()` as past history) and `tests/agent/test_startup_prompt_setup.py` are not changed (Plan Out-of-Scope).
- The wrappers are not called from outside `startup.py` and the test files below (Plan Step 2/3 `rg`); re-run the scan before deleting.
- Released together: after Method 1-2 every test still calling a wrapper fails, so the production edit and the three companion files land in one change.

## Design decisions
- Call the collaborator attribute directly: `self._mcp_starter.start_servers()`, `self._mcp_starter.verify_health()`, `self._reporter.display_pipeline_results(pipeline)`, `self._reporter.report_readiness(pipeline)`, `self._prompt_setup.setup_prompt()`.
- In tests, assign or call the same collaborator attribute on the instance (per-instance patches, as today), not class-level patches.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (keep the wrappers; class-level `patch.object`).

## Implementation
### Target file
`scripts/agent/startup.py`

### Procedure
Edit the call sites and delete five methods of `StartupOrchestrator` in `scripts/agent/startup.py`; then repoint the companion tests.

### Method
1. Run `rg "_start_servers|_verify_mcp_health|_display_pipeline_results|_report_readiness|_setup_prompt" scripts tests` and confirm the users are `startup.py` and the three test files below (plus the allowed historical mentions).
2. In `run()` replace `await self._start_servers()` with `await self._mcp_starter.start_servers()`, `await self._verify_mcp_health()` with `await self._mcp_starter.verify_health()`, and `self._setup_prompt()` (argument of `self._run_stage("prompt setup", ...)`) with `self._prompt_setup.setup_prompt()`.
3. In `_finish_validation_stage` replace `self._display_pipeline_results(pipeline)` with `self._reporter.display_pipeline_results(pipeline)` and `self._report_readiness(pipeline)` with `self._reporter.report_readiness(pipeline)`.
4. Delete the methods `_start_servers`, `_verify_mcp_health`, `_display_pipeline_results`, `_report_readiness` and `_setup_prompt` (including docstrings). Keep `_check_config` and `_check_services`, which are not pass-throughs. Remove imports left unused (for example `subprocess` if only the deleted `_start_servers` annotation used it; check with `uv run ruff check`).

### Details
- Do not change stage order, `_raise_if_shutdown_requested` calls, `_run_stage`, or the rollback branches.
- Do not rename collaborator methods.
- `PromptSetup` may move into this file (startuprev009); `self._prompt_setup` stays the attribute either way.

### Companion test files
- `tests/agent/test_startup_rollback.py`
  - Procedure: Replace `orch._start_servers` with `orch._mcp_starter.start_servers`, `orch._verify_mcp_health` with `orch._mcp_starter.verify_health` and `orch._setup_prompt` with `orch._prompt_setup.setup_prompt` in every assignment (`= AsyncMock(...)`, closures such as `_setting_start`, `_setting_verify`, `_blocked_prompt`, `_start`, `_verify`) and every assertion (`assert_not_called`, `assert_awaited...`); update the module and test docstrings that name the removed wrappers as current behavior (`_start_servers()` becomes `McpServerStarter.start_servers()`). Test names stay.
  - Validation: `uv run pytest tests/agent/test_startup_rollback.py`; same node ids before and after; the rollback tests still assert `shutdown_all()`.
- `tests/agent/test_startup_mcp_lifecycle.py`
  - Procedure: Replace `startup._start_servers()` with `startup._mcp_starter.start_servers()` and `startup._verify_mcp_health()` with `startup._mcp_starter.verify_health()` (about 27 references); update the module docstring, the `_make_startup` docstring, the section comments and the class docstrings that name `StartupOrchestrator._start_servers()` / `_verify_mcp_health()`, and the two inline docstrings that mention `_start_servers()` as the method under test.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_lifecycle.py`; same node ids before and after.
- `tests/agent/test_startup.py`
  - Procedure: Replace `startup._setup_prompt()` with `startup._prompt_setup.setup_prompt()` and `startup._report_readiness(pipeline)` with `startup._reporter.report_readiness(pipeline)` (three places); update the header comments and docstrings that name the removed wrappers as current behavior (the module header, the `_setup_prompt()` regression section header and class docstring, the `TestStartupMemoryFailures` section header and the `_report_readiness()` class docstring); keep the historical sentence about migrated tests.
  - Validation: `uv run pytest tests/agent/test_startup.py`; same node ids before and after.

## Compatibility considerations
The wrappers are private; no import or public contract changes. A test that patched a wrapper by string (`patch.object(..., "_setup_prompt")`) would silently stop injecting its failure; the rollback tests assert the rollback outcome, so a lost injection fails them.

## Security considerations
N/A: no input, credential or permission handling changes.

## Rollback considerations
N/A: revert the commit; the production edit and the three test files revert together.

## Validation plan
Before editing: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_rollback.py tests/agent/test_startup_mcp_lifecycle.py --collect-only -q > before.txt` (scratch file); after: same command and compare (identical node ids), then run without `--collect-only`. `uv run ruff check scripts/agent/startup.py tests/agent && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/startup.py -c pyproject.toml`; `rg "_start_servers|_verify_mcp_health|_display_pipeline_results|_report_readiness|_setup_prompt" scripts tests` leaves only the allowed historical mentions.

## Completion criteria
- `StartupOrchestrator` defines none of the five wrappers and calls the collaborators directly.
- The three test files reference no removed wrapper in code, keep their node ids, and pass; the rollback tests still prove `shutdown_all()` after a post-server-start failure.

## Out of Scope
Stage reordering, rollback semantics, `McpServerStarter` internals (startuprev003), the prompt-setup merge (startuprev009), the historical docstrings of `tests/agent/test_repl.py` and `tests/agent/test_startup_prompt_setup.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the baseline node ids, then edit `run()` and `_finish_validation_stage` and delete the five wrappers (Method 1-4) in `scripts/agent/startup.py` | Completed | — | — | REQ-001 verified at HEAD fc655ba52: the five wrappers were defined at startup.py:164-222 before the edit; the Method 1 scan confirmed the users were startup.py and the three companion test files. Baseline collect-only recorded 78 node ids. Finding: one allowed-historical mention not in the Assumptions list, scripts/agent/shared/retry_helper.py module docstring, past-tense consolidation note naming _start_servers/_verify_mcp_health as the source of the merged retry logic; not a target row, not changed. The subprocess import was used only by the deleted _start_servers annotation, so it was removed (ruff confirmed). Deviation, line wrapping: the replaced docstring names exceed the 88-char guide at the original wrap width, so those replaced lines were re-wrapped; E501 is ignored in ruff config, the wrap is style-only. |
| 2 | Repoint the companion tests `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup.py` | Completed | — | — | REQ-002, REQ-003 repointed in code: test_startup_rollback.py 24 + 10 + 19 assignments and assertions (instance-attribute patches on the collaborators), test_startup_mcp_lifecycle.py 13 + 8 call sites, test_startup.py 1 prompt call and 3 readiness calls. Module, class, and inline docstrings that named the wrappers as current behavior were updated to the collaborator names, the migrated-tests sentence in test_startup.py was kept as the procedure requires, and the two section comments in the lifecycle file were renamed. Test names stayed, so node ids are preserved. |
| 3 | Run the validation sequence (`rules/toolchain.md`), compare node ids, run the scans | Completed | — | — | node ids: before and after collect-only sets are identical, 78 nodes each; pytest-randomly orders them differently per run, so the comparison is on the sorted set, and the procedure's same-node-ids claim holds. The three files pass (78 passed); the full filtered suite passes, 19,736 passed 1 skipped in 328 s, and the rollback tests still assert shutdown_all() after post-server-start failures. ruff pass on scripts/agent/startup.py tests/agent; bandit 0 findings. mypy as configured (its files scope excludes tests/agent) is green, 732 source files. Finding: an explicit mypy run over the changed test files reports 97 method-assign findings, all pre-existing at the pre-edit HEAD, not introduced by this cycle; the repo convention for new such sites is an inline type: ignore, and these files carry none because they are outside the configured scope; no suppression added because no finding is new. run_validation_gates.py green on the four changed files. Deploy handoff: no deploy executed in this memo3 cycle; the scripts/ change is committed for the next deploy sync. |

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
- **Requirement ID**: `REQ-001` (wrappers removed), `REQ-002` (tests repointed), `REQ-003` (comments; rollback still proven)
- **Source issue**: issues/20261214-092808_startuprev002_remove-startup-wrapper-methods.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174830_startuprev002_remove-startup-wrapper-methods.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191817
- **Related target files**: `scripts/agent/startup.py`, `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup.py`
