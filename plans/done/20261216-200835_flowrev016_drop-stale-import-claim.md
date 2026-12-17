## Goal
- Remove the false "lazy to avoid circular import" claim from `check_workflow_definition()` in `scripts/agent/services/workflow_schema.py` by moving the `agent.workflow.workflow_loader` import to module level (default outcome), or, only if a measurement shows the move breaks something, by replacing the comment with the measured reason.

## Priority
Low

## Scope
- **In-Scope**: The function-local import and its comment at `scripts/agent/services/workflow_schema.py:23`; a measurement run (import closure, `lint-imports`, startup and workflow tests) that decides between the Issue's three outcomes; preserving the `except (WorkflowLoadError, ValueError, TypeError, AttributeError)` tuple and both `RuntimeError` messages byte for byte.
- **Out-of-Scope**: The second deferred import at line 83 (`from db.schema_sql import build_workflow_schema_sql`, no comment today); `check_workflow_schema()` and `SchemaCheckResult` behavior; the verify-stage documentation item (flowrev015); the session-area lazy-import claims (sessrev009); the three sibling "avoids an import cycle" comments (`services/session_restore.py`, `bg_task_monitor.py`, `commands/cmd_config_display.py`); any repository-wide audit of `# lazy` comments; changing `check_workflow_definition()` validation behavior.
- **Dependencies**: N/A: none. The Issue states it is independent of the other flowrev items and touches only `scripts/agent/services/`. Sequencing note only: flowrev015 (verify-stage docs) also corrects a stale claim about `workflow_loader`; the two edit different files and land in either order.

## Background
- `scripts/agent/services/workflow_schema.py:22-27`: `check_workflow_definition()` opens with `from agent.workflow.workflow_loader import (  # lazy to avoid circular import` (names `WORKFLOWS_DIR`, `WorkflowLoader`, `WorkflowLoadError`). The module's top-level imports are `os`, `dataclasses`, `pathlib`, `db.config.DbConfig`, `shared.logger.Logger`, `shared.schema_fingerprint.assert_matches`. A second function-local import sits at line 83 (`from db.schema_sql import build_workflow_schema_sql`), uncommented.
- Re-measured in Step 3 (HEAD db23b905): importing only `agent.workflow.workflow_loader` loads 19 `db` modules, 15 `shared` modules and zero `agent.services` modules. `rg "agent.services|agent\.orchestrator" scripts/agent/workflow` returns no match, so the edge a cycle needs does not exist. `agent/workflow/__init__.py` re-exports models, `StateStore`, the engine and the loader eagerly.
- The only production importer is `scripts/agent/startup_component_init.py:16-19` (top-level `from agent.services.workflow_schema import check_workflow_definition, check_workflow_schema`), after `from agent.orchestrator import Orchestrator` at line 14. Importing `agent.startup_component_init` leaves `agent.workflow.workflow_loader` in `sys.modules` (measured), so at runtime the deferral saves nothing on the startup path.
- Correction of the Issue's wording: importing `agent.services.workflow_schema` alone (without the startup module) loads NO `agent.workflow.*` module today (measured: empty list). The deferral therefore does keep the workflow package unloaded for an importer that never calls `check_workflow_definition()`; this is a real, but unstated and unused, effect and is the one reason a module-level move could change anything observable.
- Test callers of `check_workflow_definition`: `tests/agent/test_repl_health.py:500-563` (calls with `workflows_dir=tmp_path`) and `tests/agent/workflow/test_workflow_loader.py:475-486`; startup tests patch `agent.startup_component_init.check_workflow_definition`. No test patches `agent.workflow.workflow_loader.WORKFLOWS_DIR` or the local import.
- Sibling phrasing exists at `scripts/agent/services/session_restore.py:171`, `scripts/agent/bg_task_monitor.py:82`, `scripts/agent/commands/cmd_config_display.py:221` (line 221 re-verified in Step 3); they are not measured or changed here.
- `uv run lint-imports` currently reports `Contracts: 10 kept, 0 broken`.

## Problem
- The comment is the only documentation of why the import is hidden inside a function and asserts a constraint that does not hold, so a maintainer must re-derive the dependency graph and would naturally leave the deferral alone. It also hides the only plausible real reason (import weight) and sits in a repeating pattern of unverified cycle claims in the services layer.

## Reason for Change
- flowrev014 and flowrev015 clean claims about `workflow_loader`; this is the same category in the services layer and the cheapest to settle because the import graph is directly measurable.

## Implementation Intent
- Measure first, then say the truth. Default (adopted from the Issue's AI Implementation Instruction): outcome 1, move the import to module level and delete the comment, provided `lint-imports` stays at 10 kept / 0 broken, the startup and workflow tests stay green, and a scratch run of the module-level variant raises no `ImportError` or partially-initialized-module failure.
- Fallback: if any of those fail, apply outcome 2 (keep the deferral, replace the comment with the reason the measurement supports, such as "deferred so importing this module does not load the workflow package") rather than outcome 3, because a verified reason is more useful to the next reader than silence.
- Corrected understanding (replaces the Issue's stale claim): the deferral does avoid loading the workflow package for an importer that only imports `workflow_schema`; it is moot on the startup path. This is why the measurement step exists and why the default is conditional.

## Requirements
- `REQ-001`: Before any edit, run the measurement and record its result in the Plan's execution notes: import closure of `agent.workflow.workflow_loader` lists no `agent.services` module, and a scratch import of the module-level variant of `agent.services.workflow_schema` succeeds.
- `REQ-002`: `scripts/agent/services/workflow_schema.py` no longer contains the text "lazy to avoid circular import"; the loader import is at module level (default) or, under the fallback, the remaining deferred import carries a comment whose claim the measurement verified.
- `REQ-003`: `check_workflow_definition()` behavior is unchanged: the exception tuple `(WorkflowLoadError, ValueError, TypeError, AttributeError)`, the "Workflow definition file not found: ... Deploy config/workflows/default.json to fix this." message and the "Workflow definition invalid: ..." message stay byte-identical; startup order (`_check_workflow_definition()` before `_init_orchestrator()`) is untouched.
- `REQ-004`: `PYTHONPATH=scripts uv run lint-imports` still reports 10 kept, 0 broken, and the startup and workflow test suites pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/workflow_schema.py` | Move the `agent.workflow.workflow_loader` import (lines 22-27) to module level and delete the "lazy to avoid circular import" comment; under the fallback, keep it deferred with a measured-reason comment. Do not touch the line-83 import, the exception tuple, or the `RuntimeError` messages | The comment asserts a cycle that does not exist | REQ-001, REQ-002, REQ-003, REQ-004 / AC-1, AC-2, AC-3, AC-4 | Lines 22-27 hold the comment; lines 35-38 hold the exception tuple; line 83 is the uncommented second deferred import; `rg` over `scripts/agent/workflow` finds no `agent.services` or `agent.orchestrator` import; `agent.workflow.workflow_loader` closure has zero `agent.services` modules (checked in Step 3) | `tests/agent/test_repl_health.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/test_startup_workflow_preflight.py`, `tests/agent/test_startup_component_init.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_component_init.py` | Sole production importer; import order (orchestrator before `workflow_schema`) and the `_check_workflow_definition()` call order at lines 66-70 | REQ-003 |
| `scripts/agent/workflow/workflow_loader.py` | Loader imports (lines 12-20) and `WORKFLOWS_DIR` evaluated at import time (line 55) | REQ-001, REQ-002 |
| `scripts/agent/workflow/__init__.py` | Eager re-exports that make any entry into the package load all submodules | REQ-001 |
| `.importlinter` | The 10 contracts that must stay kept; none forbids `agent.services -> agent.workflow` | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): the scratch measurement shows zero `agent.services` modules in the closure of `agent.workflow.workflow_loader`, and a scratch import of the module-level variant of `agent.services.workflow_schema` completes without error.
- `AC-2` (REQ-002): `rg "lazy to avoid circular import" scripts/agent/services/workflow_schema.py` returns no match, and any remaining deferred import in that file has a comment whose claim the measurement verified.
- `AC-3` (REQ-003): `git diff` of `scripts/agent/services/workflow_schema.py` shows no change to the exception tuple, the two `RuntimeError` message strings, `check_workflow_schema()` or `SchemaCheckResult`, and no change in `scripts/agent/startup_component_init.py`.
- `AC-4` (REQ-004): `PYTHONPATH=scripts uv run lint-imports` reports `Contracts: 10 kept, 0 broken`; `uv run pytest tests/agent -k "startup or workflow_schema or workflow_loader"`, `uv run pytest tests/agent/workflow` and `uv run pytest tests/agent` pass.

## Tests
- No new test is required (comment and import placement only; REQ-002, REQ-003). Existing coverage: `tests/agent/test_repl_health.py` `TestCheckWorkflowDefinition` (missing file, valid file, malformed JSON message wording) and `tests/agent/workflow/test_workflow_loader.py:475-486` (loader shape error wrapped as `__cause__`) pin the behavior of REQ-003; `tests/agent/test_startup_workflow_preflight.py` pins the startup wrapper.
- Order (REQ-004): `uv run pytest tests/agent -k "startup or workflow_schema or workflow_loader"`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Pre-change proof (REQ-001): scratch run that imports `agent.workflow.workflow_loader` and lists `agent.services` modules in `sys.modules` (expected: none).

## Documentation Impact
N/A: no `docs/*.md` states that `workflow_schema.py` defers the loader import to break a cycle (`rg "lazy to avoid circular" docs tools tests scripts` matches only the target line in Step 3), so no prose change is driven by REQ-001 to REQ-004.

## Assumptions
- A-1: The owner accepts the Issue's stated default (move to module level when the measurement is green; otherwise a verified-reason comment). Recorded because the Issue's "owner's choice" among three outcomes has no owner decision in the Issue. Falsifiable: a failing measurement flips the outcome to the fallback, and the owner may instead choose outcome 3 at implementation time with no change to the target row.
- A-2: Outcome 2 is preferred over outcome 3 in the fallback (verified reason over silence). Falsifiable by the owner's preference at implementation time; the target file is the same either way.
- A-3: No repository policy forbids `agent.services` importing `agent.workflow` at module level beyond the import-linter contracts. Evidence: none of the 10 contracts names that direction and `.importlinter` header comments state agent may import `rag`, `db`, `shared`. Falsifiable by `lint-imports` after the change.
- A-4: Module-level import evaluates `WORKFLOWS_DIR = resolve_config_dir() / "workflows"` when `agent.services.workflow_schema` is first imported instead of at first call. Judged harmless because the sole production importer already imports the orchestrator (hence the loader) first, and the test callers pass `workflows_dir=tmp_path`. Falsifiable by the test runs in REQ-004.
- A-5: The Step 8b post-freeze overlap report found no other Frozen Plan sharing the target file, so no overlap judgment is needed. Falsifiable by re-running `finalize_plan.py --stage post-freeze`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the deferral was intended to control import weight or startup ordering rather than a cycle | No comment, doc or commit message states a weight or ordering reason (`不明`) | The measurement in REQ-001 shows the deferral only matters for importers that never call the function; the owner may confirm at implementation time. Either answer changes only the comment wording, not the target row | False |
| UNK-02 | Whether the repository has an architectural rule that `agent.services` must not import `agent.workflow` at module level | No rule or contract states one | `lint-imports` after the change (REQ-004) and owner review | False |
| UNK-03 | Whether the three sibling "avoids an import cycle" comments are verified | Only the `agent.workflow` direction was measured | Out of scope; recorded here for the owner to file separately or fold into the sessrev009 policy decision | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/workflow_schema.py` | Modify | Low: one import statement and comment, one production importer (`startup_component_init.py`) | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (1 target file, no public or runtime-facing interface change, no schema change). Direct verification only: the file's imports and its single production importer were checked in Step 3; no architecture, dependency-graph, historical or operational analysis was required beyond the churn figure above.
- Consumer scan: not applicable (no persisted schema, public API, shared constant, or symbol removal or rename; `check_workflow_definition` keeps its name and signature). Predictable fallout check: module size not affected (file is 4002 B, far below the 32768 B gate); `tools/check_docstrings_baseline.txt` lists this file as `missing separator`, which the change does not alter (no docstring edit); skill size, pinned counts, tool inventory and generated blocks not affected.
- Validation quality baseline for the target (Step 5): `radon cc` reports grades A only (`check_workflow_schema` A 5, `check_workflow_definition` A 4, `SchemaCheckResult` A 1); `vulture --min-confidence 80` reports no finding; `bandit` reports no finding; moving an import adds no executable branch, so no coverage work is planned beyond the `rules/toolchain.md` section 7 threshold (90% on changed lines), which a one-line import move meets through the existing tests.
- Decision rule (REQ-001, REQ-002): the measurement decides. If the scratch module-level import, `lint-imports`, and the three pytest runs are all green, apply outcome 1; otherwise apply outcome 2 with the comment text the failure supports.

## Implementation steps
1. **Phase 1: Measure**
   - [ ] Run the scratch import-closure measurement and a scratch module-level import of the variant, then record the result (REQ-001; `scripts/agent/services/workflow_schema.py`)
2. **Phase 2: Apply the outcome the measurement supports**
   - [ ] Move the loader import to module level and delete the comment, keeping the exception tuple and both `RuntimeError` messages byte-identical; under the fallback, keep the deferral and replace the comment with the measured reason (REQ-002, REQ-003; `scripts/agent/services/workflow_schema.py`)
3. **Phase 3: Validation and deployment hand-off**
   - [ ] Run `PYTHONPATH=scripts uv run lint-imports`, `uv run mypy scripts/agent/services`, `uv run ruff check scripts/agent/services`, `uv run pytest tests/agent -k "startup or workflow_schema or workflow_loader"`, `uv run pytest tests/agent/workflow`, `uv run pytest tests/agent` (REQ-004; `scripts/agent/services/workflow_schema.py`)
   - [ ] Deploy hand-off: the change touches `scripts/`, so hand off to `skills/deploy/SKILL.md`; prerequisite is that the change is committed and pushed first, and deploying is the user's decision (approval gate) (REQ-002; `scripts/agent/services/workflow_schema.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/services/workflow_schema.py` | Scratch import measurement before the edit | `PYTHONPATH=scripts uv run python` scratch listing `agent.services` modules in `sys.modules` after importing `agent.workflow.workflow_loader` | Empty list |
| `scripts/agent/services/workflow_schema.py` | Phrase search | `rg "lazy to avoid circular import" scripts/agent/services/workflow_schema.py` | No match |
| `scripts/agent/services/workflow_schema.py` | Architecture contracts | `PYTHONPATH=scripts uv run lint-imports` | 10 kept, 0 broken |
| `scripts/agent/services/workflow_schema.py` | Unit and startup integration | `uv run pytest tests/agent -k "startup or workflow_schema or workflow_loader"`, `uv run pytest tests/agent/workflow`, `uv run pytest tests/agent` | All pass |
| `scripts/agent/services/workflow_schema.py` | Lint and types | `uv run ruff check scripts/agent/services`, `uv run mypy scripts/agent/services` | Clean |

## Risks
- **Risk**: A module-level import changes import-time behavior for importers that never call `check_workflow_definition()` (the workflow package would now load with this module) → **Mitigation**: the only production importer already loads it earlier (measured); REQ-001 measures a scratch import and REQ-004 runs the full `tests/agent` suite; the fallback keeps the deferral with a true comment.
- **Risk**: A module-level import introduces a cycle at an entry point other than startup (for example a test importing `agent.services.workflow_schema` first) → **Mitigation**: the closure has zero `agent.services` modules, so no cycle is possible through `agent.workflow`; the scratch import in REQ-001 and the test runs confirm it.
- **Risk**: `lint-imports` contracts `agent-mcp-config-models` or `agent-no-mdq` are disturbed by the new top-level edge → **Mitigation**: run `lint-imports` before declaring the change done (AC-4); revert to the fallback on any break.
- **Risk**: Narrowing the exception tuple or rewording a message while editing the function silently changes startup failure output → **Mitigation**: AC-3 requires the diff to show no change to the tuple or message strings.
- **Risk**: A comment-only or import-only edit in `scripts/` triggers a deploy expectation → **Mitigation**: the deploy hand-off step states the commit-and-push prerequisite and leaves the decision to the user.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the import closure and a module-level scratch import (`scripts/agent/services/workflow_schema.py`) | Completed | — | 20261217-221052 |  |
| 2 | Apply the outcome the measurement supports, default module-level import (`scripts/agent/services/workflow_schema.py`) | Completed | — | 20261217-221052 |  |
| 3 | Run lint-imports, type, lint and test suites, then hand off deployment (`scripts/agent/services/workflow_schema.py`) | Completed | — | 20261217-221052 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-191350_01_scripts_agent_services_workflow_schema.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135116_flowrev016_drop-stale-import-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-200835
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/services/workflow_schema.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Testing Expectations (measurement); Background (closure measured) | `scripts/agent/services/workflow_schema.py` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_repl_health.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/test_startup_workflow_preflight.py`, `tests/agent/test_startup_component_init.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 2; Implementation Intent outcomes 1-3; Acceptance Criteria 1 | `scripts/agent/services/workflow_schema.py` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_repl_health.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/test_startup_workflow_preflight.py`, `tests/agent/test_startup_component_init.py` | Explicit in issue |
| REQ-003 | Issue Required Changes 3; Constraints (exception tuple, startup ordering) | `scripts/agent/services/workflow_schema.py` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_repl_health.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/test_startup_workflow_preflight.py`, `tests/agent/test_startup_component_init.py` | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria 2-4; Testing Expectations | `scripts/agent/services/workflow_schema.py` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_repl_health.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/test_startup_workflow_preflight.py`, `tests/agent/test_startup_component_init.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-191350 -->
