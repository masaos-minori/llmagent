## Goal
- Record in the `ConfigLoadError` class docstring that construction without a `cause` is a defensive
  branch unreachable from any production call site and intentionally untested. Docstring-only edit:
  no behavior change, no new pin, no inventory entry.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: the `ConfigLoadError` class docstring (lines 42-47) of `scripts/shared/config_errors.py`.
- Out of scope: `__init__` (lines 49-57), every other class in the module, `tools/TOOL_DESCRIPTIONS.md`,
  `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` line 32,
  `docs/23_agent/agent_12_reference-api.md` line 201, `docs/00_governance/governance_03_...md`, and
  every test file (the Plan adds no pin).

## Assumptions
- The maintainer's 2026-12-09 decision (Plan Assumptions, recorded in `docs/test_audit_report.md` F-004
  / `T-004` / `TC-006`) is final for this Plan: a defensive branch, no pin. Owner recommendations are
  applied per `rules/skill-runtime.md`: UNK-01 — module coverage percentages stay information, no new
  threshold; UNK-02 — the record lives in the docstring only, no `governance_03` Known Issue entry.
- `tools/check_docstrings.py` inspects only the module-level docstring, so a class-docstring edit
  cannot create a new finding for this file (Plan Assumptions, verified against the tool's checks).
- The sole production construction site is `load_config` in `scripts/agent/config_builders.py` (the
  `raise ConfigLoadError(f"Config load failed: {e}", cause=e)` statement at line 135 today), and it
  always passes a cause — the claim the docstring records.

## Design decisions
- Record where the reader is: the decision joins the existing "Raised by:" list in the class docstring,
  because the uncovered `full_message = message` line (line 56) is the only visible trace of it
  (Plan Design).
- The docstring names the branch, the reason it is unreachable, and the coverage consequence, phrased
  through the symbol `load_config` and the module name `agent.config_builders` — no bare line number,
  no config value, path, or token (Plan Design: wording is neutral).
- Behavior is frozen: `__init__`'s statements, the `RuntimeError` base, and the `cause` default stay
  byte-unchanged; the four `tests/agent/test_config_builders.py` message assertions (lines 728, 734,
  740, 755 today) are the regression proof.

## Alternatives considered
- A `governance_03` Known Issue entry (`Type: design-gap`): rejected per UNK-02 — `governance_03`
  scopes Known Issues to active document-implementation discrepancies, and no document claims the
  no-cause path is reachable, so an entry would file a resolved decision as an open item.
- Adding a pin for the no-cause construction: rejected per REQ-003 and the maintainer decision — the
  branch is unreachable from production, and a pin would cement it as supported API.
- A module-level or `docs/` note instead of the class docstring: rejected — the claim is
  class-specific, and `docs/` content policy forbids adding implementation-location mappings.

## Implementation
### Target file
`scripts/shared/config_errors.py`

### Procedure
- Replace one docstring (lines 42-47); zero changes to any statement in the file.

### Method
1. Replace the `ConfigLoadError` class docstring with:
   ```python
   """Raised when configuration files cannot be loaded.

   Raised by:
       AgentContext.__init__()

   Construction without a cause is a defensive branch. The only
   production construction site (load_config in agent.config_builders)
   always passes a cause, so the no-cause path is unreachable from
   production and intentionally untested.
   """
   ```
2. Leave everything else in the file byte-identical: the module docstring, the four sibling classes,
   `__init__` and its docstring, all imports (there are none).

### Details
- The existing "Raised by:" list stays verbatim; the new sentences append after it.
- The docstring keeps the file far under the 32768 B `scripts/` size gate (1400 B today, no entry in
  `tools/check_module_size_baseline.txt`).
- The wording says "unreachable from production", not "unused": the test surface may construct the
  class without a cause today (`grep -rn "ConfigLoadError(" tests/` re-check), and the record does
  not forbid that.

## Compatibility considerations
- `scripts/agent/config_builders.py` is the sole importer of `ConfigLoadError` (line 24); the five
  other `shared.config_errors` consumers import only the other four classes (Plan Affected areas).
  No import, signature, or message-shape change, so no consumer needs an edit.
- The claim is re-checkable with `grep -rn "ConfigLoadError(" scripts/` — the Plan records the current
  site (`scripts/agent/config_builders.py:135`) so future drift is visible (Plan Risks).
- `docs/test_audit_report.md` lines 46 and 78 carry stale citations (`scripts/agent/config_builders.py:132`
  and `tests/agent/test_config_builders.py:746`); the Plan records them for the owner and this
  procedure must not copy those line numbers into the docstring (Plan Documentation Impact).

## Security considerations
- None: no message shape, exception type, or default changes; the docstring contains no config value,
  path literal, or token.

## Rollback considerations
- `git checkout -- scripts/shared/config_errors.py` restores the pre-edit docstring; no other file was
  touched, so rollback is single-file.

## Validation plan
- `uv run pytest tests/shared/ -q` → no failure (`tests/shared/test_config_loader.py`: 53 passed at the
  evidence revision).
- `uv run pytest tests/agent/test_config_builders.py -q` → 114 passed, including the four
  `tests/agent/test_config_builders.py` `match=` assertions at lines 728-755 (message shape intact).
- `uv run pytest tests/shared/test_config_loader.py --cov=scripts/shared --cov-report=term-missing -q`
  → `scripts/shared/config_errors.py 10 1 90% 56`: the branch stays uncovered, matching the docstring
  claim (AC-003).
- `uv run python tools/check_docstrings.py` and `uv run python tools/check_module_size.py` → no new
  finding (AC-004).
- Full `rules/toolchain.md` sequence, then `uv run python tools/run_validation_gates.py` (the file is
  already tracked, so no `git add -N` is needed).
- Deployment check: `deploy/deploy.sh:76` already rsyncs `scripts/`, so the docstring reaches
  the deployed copy in the normal deploy pass; no new copy line and no service restart.

## Completion criteria
- AC-001: the docstring states the defensive-branch decision; AC-002/AC-003: behavior and coverage
  measurements unchanged (`10 1 90% 56`); AC-004: both gates report nothing new; AC-005:
  `tools/TOOL_DESCRIPTIONS.md`, the two `docs/23_agent` pages, and `governance_03` unchanged.

## Out of Scope
- Any pin or test-module change (REQ-003).
- `governance_03` or any other `docs/*.md` edit (REQ-006, UNK-02).
- Refreshing the stale citations in `docs/test_audit_report.md` (Plan Documentation Impact: recorded
  for the owner, not corrected by this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-025319 | 20261211-025319 | Files: scripts/shared/config_errors.py. The ConfigLoadError class docstring is replaced with the defensive-branch statement; the 'Raised by: AgentContext.__init__()' list stays verbatim and the new sentences append after it. The diff is five added lines and zero changed statements, so the RuntimeError base, the cause default, and the message shape are byte-unchanged. The wording says 'unreachable from production', not 'unused': tests/agent/test_repl.py still constructs a fake ConfigLoadError without a cause, which the record does not forbid. Sole production site re-checked: scripts/agent/config_builders.py raises with cause=e. |
| 2 | Add or update tests per Validation plan | Completed | 20261211-025319 | 20261211-025319 | N/A: no test change (REQ-003, maintainer decision: the branch is untested on purpose). The named pytest files run green with no edits: tests/shared/ 1984 passed; tests/agent/test_config_builders.py 114 passed including the four message assertions. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-025319 | 20261211-025319 | Coverage claim confirmed: tests/shared/test_config_loader.py --cov=scripts/shared --cov-report=term-missing reports scripts/shared/config_errors.py 10 statements, 1 missed, 90 percent. Deviation: the missed line now reports 61 instead of the recorded 56 because the docstring adds five lines and shifts the numbering; the measurement itself is unchanged. Gates pass: ruff format and check clean, mypy clean, bandit clean, check_docstrings no new finding, check_module_size all modules at most 32768 B, run_validation_gates fast Pass. End-of-batch full suite (-n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'): 5 failed / 19032 passed / 1 skipped. Four failures are the untracked out-of-scope tests/tools/test_legacy_memory_surface_inventory.py; the fifth, tests/agent/test_agent_session.py::TestSessionIdConcurrency::test_concurrent_starts_produce_unique_ids, is classified flaky: it passes on an isolated rerun of the same node. diff-cover --fail-under=90 reports no lines with coverage information because the diff is a docstring in scripts/ with no executed statement change. Deployment: no new copy line, deploy.sh already rsyncs scripts/, no service restart. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: the procedure's Out of Scope forbids any docs edit; the stale citations in docs/test_audit_report.md are recorded for the owner and are not corrected here. The two docs/23_agent pages and governance_03 stay byte-identical. |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006
- **Source issue**: issues/done/20261209-180647_test005_config-errors-cause-pins.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-211018_test005_config-errors-cause-pins.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-215608
- **Related target files**: `scripts/shared/config_errors.py` (Plan target-table row 1; its
  `Related Tests` cell names `tests/agent/test_config_builders.py` and `tests/shared/test_config_loader.py`,
  neither of which is a row of this Plan, so per `tools/check_plan_target_rows.py` the row has no
  companion and this document carries none)
