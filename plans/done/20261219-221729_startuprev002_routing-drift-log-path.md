## Goal
- Make `scripts/agent/services/routing_drift.py` build its logger from the named constant `AGENT_LOG_PATH` instead of duplicating the production path as a literal.

## Priority
Low

## Scope
- **In-Scope**:
  - Replace the literal `"/opt/llm/logs/agent.log"` in the module-level logger construction with `AGENT_LOG_PATH` imported from `shared.logger`.
- **Out-of-Scope**:
  - Any change to the drift detection logic.
  - Normalizing the other `scripts/agent/` modules that still pass the literal path; that is a separate convention decision recorded as Unknown UNK-01, not this Plan's work.
  - Restructuring the module (the issue prescribes a single-line change).
- **Dependencies**: N/A: none.

## Background
`scripts/shared/logger.py` defines `AGENT_LOG_PATH` as the production agent log path that the startup modules pass to `Logger`. Within `scripts/agent/`, 7 modules use the constant and 6 pass the literal, including `scripts/agent/services/routing_drift.py`; `scripts/agent/shared/retry_helper.py` uses the constant. No documented convention or tool enforces which form a module uses.

## Problem
`scripts/agent/services/routing_drift.py` duplicates the constant's value as a literal, so it can diverge from `AGENT_LOG_PATH` if the constant changes, and it silently differs from the majority form used by comparable agent modules.

Correction to the Issue's Problem statement: the Issue says test environments and non-default deployments misdirect the module's output. Repository evidence disconfirms that. `scripts/shared/logger.py` `_apply_log_dir_override` redirects any path under `_PRODUCTION_LOG_PREFIX` into `LLMAGENT_LOG_DIR` when the variable is set, so the literal path is redirected in the test configuration exactly as a path built from `AGENT_LOG_PATH` is. The remaining problem is the duplicated literal, not misdirected output.

## Reason for Change
A one-line consistency change removes a duplicated constant and aligns the module with the dominant form, preventing a future value change from applying to only part of the agent modules.

## Implementation Intent
Change only the import line and the logger construction argument. No behavior change: `AGENT_LOG_PATH` currently holds the same value as the literal, and the log-directory override continues to apply through `Logger`.

## Requirements
- `REQ-001`: `scripts/agent/services/routing_drift.py` resolves its log path through `AGENT_LOG_PATH` from `shared.logger`, with no hardcoded path in the module and no other change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/routing_drift.py` | Modify: extend the `shared.logger` import to include `AGENT_LOG_PATH` and pass the constant in the module-level `Logger` call | The module-level logger line passes the literal `"/opt/llm/logs/agent.log"` instead of the constant | REQ-001; AC-1 | `scripts/agent/services/routing_drift.py` module-level `logger` assignment passes `"/opt/llm/logs/agent.log"`, and the module already imports `Logger` from `shared.logger` (checked in Step 3) | `tests/agent/services/test_routing_drift.py`; `tests/shared/test_logger.py` `TestAgentLogPath::test_agent_log_path_is_production_agent_log` (checked in Step 3) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/logger.py` | Defines `AGENT_LOG_PATH` and `_apply_log_dir_override`, which shows the literal and the constant resolve identically under `LLMAGENT_LOG_DIR` | REQ-001 |
| `tests/shared/test_logger.py` | Pins the value of `AGENT_LOG_PATH` against the production prefix; confirms no test depends on the literal form in the target module | REQ-001 |
| `tests/agent/services/test_routing_drift.py` | Existing coverage of the module that must keep passing | REQ-001 |
| `scripts/agent/shared/retry_helper.py` | Comparator for the constant form of the logger construction | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): The module contains no hardcoded log path; the logger is constructed with `AGENT_LOG_PATH`.
- AC-2 (REQ-001): `uv run pytest tests/agent/services/test_routing_drift.py` and `uv run pytest tests/shared/test_logger.py` pass with no change to the resolved path value.

## Tests
- REQ-001: no new test. Existing tests must keep passing: `tests/agent/services/test_routing_drift.py` (module behavior) and `tests/shared/test_logger.py` (constant value and prefix assertion).
- REQ-001: the issue's optional path assertion is not adopted. It cannot distinguish the two forms because `Logger` applies the same override to both, so a new assertion would test the override, not this change.

## Documentation Impact
N/A: no documentation makes a claim about this module's log path; the module docstring names no path, and no `docs/` file cites the literal or the constant for this module (checked in Step 3). Module comments stay as they are.

## Assumptions
- `AGENT_LOG_PATH` keeps its current value, so the change is behavior-neutral at write time.
- The module keeps using `Logger` rather than `logging.getLogger(__name__)`; the library-module guidance in `scripts/shared/logger.py`'s docstring is not applied here because the issue prescribes a single-line change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the repository intends a single canonical logger form: 7 `scripts/agent/` modules use `AGENT_LOG_PATH` and 6 pass the literal, and no rule or tool enforces either | No convention statement in `rules/` or `docs/`; no checker in `tools/` (checked in Step 3) | Owner decision; if normalization is wanted, file a separate issue for the remaining 6 modules. This Plan fixes only the module named by the issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/routing_drift.py` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Path A classification: 1 modification target, no public or runtime-facing interface change, no schema change.
- Import-layer contract holds: `agent` may import `shared`, and the target module already imports `shared.logger`, so no new cross-layer dependency is introduced (`skills/DESIGN.md` Shared Vocabulary, `.importlinter`).
- No consumer scan needed: the change adds no symbol, renames nothing, and modifies no shared constant or persisted schema; the only caller found is `scripts/agent/startup_validation.py`, which uses `check_routing_safety_tiers` and is unaffected.

## Implementation steps
1. **Phase 1: Single-line change**
   - [ ] Extend the `shared.logger` import and pass `AGENT_LOG_PATH` in the module-level logger construction in `scripts/agent/services/routing_drift.py` (REQ-001; row 1).
2. **Phase 2: Verification**
   - [ ] Run the existing module and logger tests, then ruff and the fast validation gates for the changed file (REQ-001; row 1): `uv run pytest tests/agent/services/test_routing_drift.py tests/shared/test_logger.py`, `uv run ruff format --check scripts/agent/services/routing_drift.py`, `uv run ruff check scripts/agent/services/routing_drift.py`, then `uv run python tools/run_validation_gates.py`.
3. **Phase 3: Deployment hand-off**
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate). No `deploy.sh` line change is needed because `scripts/` is rsynced wholesale (REQ-001; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/services/routing_drift.py` | Unit (existing) | `uv run pytest tests/agent/services/test_routing_drift.py` | Pass; no behavior change |
| `scripts/shared/logger.py` constant | Unit (existing pin) | `uv run pytest tests/shared/test_logger.py` | Pass; `AGENT_LOG_PATH` value and prefix assertions hold |
| `scripts/agent/services/routing_drift.py` | Static baseline | `uv run radon cc scripts/agent/services/routing_drift.py -s`; `uv run vulture scripts/agent/services/routing_drift.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/services/routing_drift.py` | Baseline recorded in Step 5: complexity A (2) for `check_routing_safety_tiers`; no vulture or bandit findings on the scanned file |
| Changed lines coverage | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under` | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `003da1d63` (nothing changed yet); the Plan must raise diff coverage to the section 7 threshold of 90 percent, which the changed module-level line reaches because `tests/agent/services/test_routing_drift.py` imports the module |
| Lint and type gates | Static gate | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: A future change to `AGENT_LOG_PATH` alters this module's path while other modules keep the literal, so the fix narrows divergence but does not remove it. → **Mitigation**: Recorded as Unknown UNK-01 with the owner decision on normalizing the remaining modules.
- **Risk**: The changed line is not executed by any test that imports the module, leaving the diff-coverage measure empty. → **Mitigation**: `tests/agent/services/test_routing_drift.py` imports the module, so the module-level assignment executes under the coverage run.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the logger construction in `scripts/agent/services/routing_drift.py` (row 1) | Completed | — | 20261220-003123 |  |
| 2 | Run existing tests, ruff, and the fast validation gates (rows 1) | Completed | — | 20261220-003123 | Targeted 43 passed; ruff clean; coverage suite 20203 passed; diff-cover 100 percent on 2 changed lines; gates Pass |
| 3 | Deployment hand-off to `skills/deploy/SKILL.md` for the `scripts/` change (row 1) | Completed | — | — | User decision; requires commit and push first; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-230220_01_scripts_agent_services_routing_drift.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215114_startuprev002_routing-drift-log-path.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-221729
- **Evidence revision**: 003da1d637776ccbb7073bfa348eb2aaa31662ab
- **Related target files**: `scripts/agent/services/routing_drift.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/routing_drift.py` | 1 | AC-1 | `tests/agent/services/test_routing_drift.py`, `tests/shared/test_logger.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-230220 -->
