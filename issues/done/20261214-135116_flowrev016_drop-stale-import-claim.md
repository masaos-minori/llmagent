# Remove the unverifiable circular-import claim from `workflow_schema.py`

## Priority
Low

## Summary
`services/workflow_schema.py` imports `agent.workflow.workflow_loader` inside a function with the comment "lazy to avoid circular import". No import cycle exists between `agent.services` and `agent.workflow`, and by the time this module is imported in production the workflow package is already loaded through another path, so the comment states a reason that the code does not support. Either drop the comment and move the import to module level, or replace it with the real reason if one exists.

## Background
- `scripts/agent/services/workflow_schema.py:22-27`: `check_workflow_definition()` opens with `from agent.workflow.workflow_loader import (  # lazy to avoid circular import\n WORKFLOWS_DIR, WorkflowLoader, WorkflowLoadError)`. The module's own top-level imports are `os`, `dataclasses`, `pathlib`, `db.config.DbConfig`, `shared.logger.Logger`, `shared.schema_fingerprint.assert_matches`. It has a second function-local import at line 83 (`from db.schema_sql import build_workflow_schema_sql`).
- Measured import closure: importing only `agent.workflow.workflow_loader` loads `agent`, `agent.tool_arg_validator`, `agent.tool_preparation`, `agent.workflow` and its nine submodules, the `db` package (22 modules), and 17 `shared` modules - and zero `agent.services` modules (`agent.services` entries in the closure: `[]`). The loader's own imports are `logging`, `pathlib`, `typing`, `orjson`, `shared.runtime_paths`, and `agent.workflow.models` (`workflow_loader.py:12-20`).
- `rg "agent.services|agent\.orchestrator" scripts/agent/workflow` returns no match: nothing in the workflow package imports the services layer, so the direction a cycle would need is absent.
- Importing `agent.services.workflow_schema` first, then `agent.workflow.workflow_loader`, succeeds and leaves all ten `agent.workflow.*` modules loaded (`agent.workflow.models`, `artifact_ops`, `attempt_ops`, `idempotency_ops`, `tool_call_state_ops`, `task_ops`, `state_store`, `workflow_engine`, `workflow_loader`, `agent.workflow`) - i.e. the deferred import does not keep the workflow package unloaded; `agent.workflow/__init__.py:14-29` eagerly re-exports models, `StateStore`, the engine, and the loader, so any entry into the package loads them.
- The only production user of this module is `scripts/agent/startup_component_init.py:16-18` (`from agent.services.workflow_schema import check_workflow_schema` at module top level, called from `_check_workflow_schema()` at lines 69, 138-140), and the same startup module already imports the orchestrator, which constructs `WorkflowEngine` from `agent.workflow` (`startup_component_init.py:119-128`, `orchestrator.py:149-158`). By the time `check_workflow_definition()` runs, `agent.workflow.workflow_loader` is already in `sys.modules`.
- Sibling modules in the same layer use function-local imports with the same phrasing (`services/session_restore.py:171` "lazy import: avoids an import cycle", `bg_task_monitor.py:82` "lazy import: avoids an import cycle", `commands/cmd_config_display.py:221` "lazy: avoids circular import at module level"; the first draft said line 226, re-verified 2026-12-16), so an unverified cycle claim is a repeating pattern in this repository, not a one-off typo. `issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md` (session batch) files the same class of claim for the session area.
(Explicit in code plus measured import closure, Confidence: High.)

## Problem
The comment is the only documentation of why an import is hidden inside a function, and it asserts a constraint that does not hold. A maintainer who wants to add a workflow-related import to `agent.services` - or who wants to move this one to module level - has to re-derive the dependency graph by hand because the stated reason is false, and the natural response to a "circular import" comment is to leave the deferred import alone.

The claim is also misleading about what the deferral accomplishes. Since `agent.workflow/__init__.py` eagerly loads the whole package, and the startup path that reaches this function has already loaded the engine, the deferral saves nothing at the moment `check_workflow_definition()` runs. If the real reason is import weight - the loader's closure pulls 40-odd `db` and `shared` modules - the comment hides that too, and the next reader optimizes the wrong thing.

Left uncorrected, it also poisons the surrounding evidence: three other modules in this repository carry the same "avoids a cycle" phrasing, so a reader cannot tell which deferrals are load-bearing without measuring each one.

## Reason for Change
`flowrev014` and `flowrev015` clean claims about `workflow_loader` in this batch; this is the same category in the services layer, and it is the cheapest to settle because the import graph is directly measurable.

## Implementation Intent
Measure and then say the truth, in one of three forms (owner's choice):
1. Move the import to module level and delete the comment, if a module-level import passes the import-linter contracts and startup behaves identically.
2. Keep the deferred import and replace the comment with the verified reason, for example "deferred so the workflow package is not imported during startup schema checks" - only if measurement shows the deferral actually avoids a load on some path.
3. Keep the deferred import and delete only the cycle claim, leaving the deferral undocumented-as-deferral, if the maintainer prefers minimal prose.
Do the same measurement for the sibling claims listed in the Background only if they are touched; the session-batch issue owns the session-area ones.

## Target Files or Areas
- `scripts/agent/services/workflow_schema.py` (line 23 comment, line 82-83 second deferred import)
- `scripts/agent/startup_component_init.py` (verification only)

## Required Changes
- Run the measurement (import `agent.services.workflow_schema` with the import moved to module level; confirm no `ImportError`/partially-initialized-module failure and no contract breakage).
- Apply one of the three outcomes above.
- If the import moves to module level, keep `WorkflowLoadError` handling identical (`except (WorkflowLoadError, ValueError, TypeError, AttributeError)` at lines 35-38) and keep `check_workflow_definition()`'s `RuntimeError` messages byte-identical, since `startup_component_init.py:138-140` surfaces them at startup.

## Constraints
- `.importlinter` contracts must stay at 10 kept / 0 broken under `PYTHONPATH=scripts uv run lint-imports`. The contracts constrain `shared`, `db`, `rag`, `mcp_servers`, `eventbus`, `mdq`, and the agent MCP-config/models boundary; none forbids `agent.services -> agent.workflow`, but the `agent-mcp-config-models` and `agent-no-mdq` contracts must not be disturbed by a new top-level import.
- Startup ordering must not change: `startup_component_init._check_workflow_definition()` runs before `_init_orchestrator()` (its name and call order in the startup sequence), so a module-level import must not introduce a heavier or earlier failure path than the current lazy one.
- The `except (WorkflowLoadError, ValueError, TypeError, AttributeError)` tuple must not be narrowed while the import is being moved.
- Do not touch the second deferred import at line 83 (`from db.schema_sql import build_workflow_schema_sql`) unless its own comment claims something false; it carries no comment today.
- No change to `check_workflow_schema()` or `SchemaCheckResult` behavior in this issue.

## Acceptance Criteria
- `rg "lazy to avoid circular import" scripts/agent/services/workflow_schema.py` returns no match, and any remaining deferred import in that file has a comment whose claim is verified by measurement.
- `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept, 0 broken.
- Startup preflight behavior is unchanged: `check_workflow_definition()` still raises `RuntimeError` with the same wording for a missing file (`"Workflow definition file not found: ... Deploy config/workflows/default.json to fix this."`) and for an invalid definition.
- `tests/agent/test_startup_component_init.py` (or the startup test module that covers the preflight) and the workflow suite pass.

## Testing Expectations
- Run `uv run pytest tests/agent -k "startup or workflow_schema or workflow_loader"` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Proof of the claim's falsity before changing code: a scratch import run that imports `agent.workflow.workflow_loader` and lists `agent.services` modules in the closure (expected: none).
- `PYTHONPATH=scripts uv run lint-imports`, `uv run mypy scripts/agent/services`, `uv run ruff check scripts/agent/services`.

## Documentation Impact
No narrative doc states that `workflow_schema.py` defers the loader import to break a cycle (`rg` over `docs/` for this phrasing found none in this review), so no prose change is expected. If a services-layer document enumerates import conventions, align its wording with the verified reason and run the doc gates in `rules/tool-gates.md` for the touched domain.

## Out of Scope
- The verify-stage documentation contradiction (`issues/20261214-135115_flowrev015_correct-verify-stage-docs.md`).
- The session-area deferred-import claims (`issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md`).
- Consolidating or auditing all `# lazy` comments repository-wide (12 sites found in `scripts/agent`; only the unverifiable claim naming `agent.workflow` is in scope).
- Changing `check_workflow_definition()`'s validation behavior or its exception tuple.

## Dependencies
- Independent of the other `flowrev` items; it touches only `scripts/agent/services/`.
- Related to the session-batch import-claim issue by pattern; if the owner wants one policy for deferred imports, decide it there and reference it here.

## Unresolved Questions
- Needs confirmation: whether the deferral exists to control import weight or startup ordering rather than cycles. The measured closure is large (40+ `db`/`shared` modules through `agent.workflow`), which makes a weight argument plausible, but no comment or doc states it (`不明`).
- Needs confirmation: whether the repository has a policy that `agent.services` must not import `agent.workflow` at module level for architectural reasons beyond the import-linter contracts. No rule or contract states one today.
- Needs confirmation: whether the three sibling "avoids an import cycle" comments (`services/session_restore.py:171`, `bg_task_monitor.py:82`, `commands/cmd_config_display.py:221`) are verified. Only the `agent.workflow` direction was measured in this review; the others were not checked.

## AI Implementation Instruction
Measure the import graph first and let the measurement decide which of the three outcomes applies. Prefer moving the import to module level only if `lint-imports` and the startup tests stay green; otherwise replace the comment with the verified reason and delete the cycle claim.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135116
- **Related target files**: `scripts/agent/services/workflow_schema.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/workflow/workflow_loader.py`, `scripts/agent/workflow/__init__.py`
