# Record ConfigLoadError's no-cause path as an unreachable defensive branch

## Priority
Low

## Summary
`ConfigLoadError`'s no-cause message path is the only uncovered statement in the audited config modules,
because no production call site constructs the class without a cause. The maintainer decided on 2026-12-09
that it is a defensive branch: it is recorded as unreachable from any production call site, and no pin is
added.

## Background
- `scripts/shared/config_errors.py` line 56 is `full_message = message`, the `cause is None` branch of
  `ConfigLoadError.__init__` (Evidence: `Explicit in code`, Confidence High).
- Measured coverage is 90% both from `tests/shared/test_config_loader.py` alone and from the config test set,
  with line 56 missing; the chained-cause path (lines 51-54) is exercised (Evidence: `Verified by test`,
  Confidence High).
- The only construction site under `scripts/` passes a cause: `scripts/agent/config_builders.py:132`
  (`raise ConfigLoadError(f"Config load failed: {e}", cause=e) from e`), so line 56 cannot be reached through
  the public API (Evidence: `Explicit in code`, Confidence High).
- No test module named for `config_errors.py` exists under `tests/shared/`; its coverage comes from pins of
  other modules, and the earlier 60% figure for this module was produced against that nonexistent file and is
  withdrawn (Evidence: `Explicit in code`, Confidence High).
- The message format is asserted by `tests/agent/test_config_builders.py:746`, which matches the cause form;
  no pin in that module asserts `__cause__` itself. `__cause__` is asserted in
  `tests/agent/test_context.py:73-88` and `tests/agent/test_orchestrator.py:3131`, for other error paths
  (Evidence: `Explicit in code`, Confidence High).
- Neither `config_errors.py` nor `config_builders.py` is omitted from coverage measurement
  (`pyproject.toml:158-184`), and CI has no total-coverage threshold, only `diff-cover --fail-under=90`
  (`.github/workflows/ci.yml:114`) (Evidence: `Explicit in code`, Confidence High).
- This finding is `F-004` of `docs/test_audit_report.md`, Task `T-004`.

## Problem
The message a caller receives when the class is constructed without a cause is asserted by no pin, and the
reason it is uncovered cannot be told from the suite alone: it is either a supported construction form with
missing coverage, or dead code kept for a caller that does not exist. The audit could not tell which, so the
answer has to be recorded.

## Reason for Change
This is the only measured coverage gap in the audited modules and the cheapest of the audit's tasks to close.
It is deferrable, so it does not compete with the harness issues; the value is that the answer is recorded
rather than left as an unexplained uncovered line.

## Implementation Intent
Keep the class behavior unchanged. Record the decision where a reader of the code will find it: the
`ConfigLoadError` docstring states that construction without a cause is a defensive branch unreachable from
any production call site, and that no pin covers it by design. No pin is added, per the maintainer's
decision. Do not add a production call site that raises without a cause, and do not change the message format,
which existing pins assert.

## Target Files or Areas
- `scripts/shared/config_errors.py` (docstring only; no behavior change)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (only if the owner wants the record
  as a Known Issue entry rather than the code docstring)

## Required Changes
- State the decision in the class docstring: the no-cause form is a defensive branch, unreachable from any
  production call site, and intentionally untested.
- Do not add a pin. The module stays at 90% and line 56 stays uncovered.
- Keep `tools/TOOL_DESCRIPTIONS.md` and `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:32`
  as they are; neither claims the no-cause path is reachable.

## Constraints
- No behavior change is permitted: the message format, the base class, and the `cause` default are frozen,
  because existing pins assert the message shape.
- A docstring change must satisfy `uv run python tools/check_docstrings.py` and the module-size gate for
  `scripts/` (`rules/tool-gates.md`).
- If a governance entry is added instead of the docstring record, it must use the 17-field Known Issue
  template with Type `design-gap` and Area `Shared/DB`, and it must not restate the decision as an unresolved
  `Needs Confirmation` item, since the decision is recorded here.
- Do not restate the decision as an active inventory item after the code record exists; `governance_03`
  removes resolved items rather than keeping them closed.

## Acceptance Criteria
- The decision is recorded, and the record matches what the suite does: the branch is uncovered and stated as
  unreachable from production.
- `scripts/shared/config_errors.py` stays at 90% with line 56 uncovered, and no new pin exists.
- Existing pins that assert the message format still pass.
- `uv run python tools/run_validation_gates.py` reports nothing for the changed file after `git add -N`.

## Testing Expectations
- No new pin, per the decision. Run `uv run pytest tests/shared/ -q` and the existing pins of
  `tests/agent/test_config_builders.py` that assert the message format.
- Re-measure the module once to confirm the record is accurate:
  `uv run pytest tests/shared/test_config_loader.py --cov=scripts/shared --cov-report=term-missing` must still
  show line 56 uncovered.
- `git add -N` for the changed file, then `uv run python tools/run_validation_gates.py`.

## Documentation Impact
No `docs/*.md` content gain: no module description, no symbol table, no implementation-location mapping (per
`skills/DESIGN.md` Docs content policy — remove). The record is the code docstring; a governance entry is only
added if the owner prefers the inventory as the record of the decision. The existing pins remain the record of
the message format.

## Out of Scope
- Changing `ConfigLoadError`'s message format, its base class, or its `cause` parameter.
- Adding a production path that raises without a cause.
- Coverage work on any other config module, which measures 100% today.
- The skip-marker rule, the conftest fixture, and the embedding-dimension issues.

## Dependencies
- Depends on the maintainer's decision, which is recorded in Unresolved Questions; no open issue or plan
  touches `scripts/shared/config_errors.py`.
- No execution order is required with the other audit issues; it can land independently.

## Unresolved Questions
- Is construction without a cause a supported form of this class, or only a fallback kept for a caller that
  does not exist. Resolved by the maintainer on 2026-12-09: a defensive branch — it is recorded as unreachable
  from any production call site, and no pin is added.
- Whether the audited modules' 100% figures are the responsibility of the coverage gate at all, since CI has
  no total-coverage threshold and only `diff-cover --fail-under=90` (`rules/toolchain.md` section 6).
  `不明`; the audit measured coverage as information, not as a gate failure.

## AI Implementation Instruction
Do not add a pin and do not change the class behavior. Write the decision as the class docstring record named
above. Do not change the message format, the base class, or the `cause` default, and do not touch pins that
assert them. Keep the record neutral: no configuration value or token in the asserted message.

## Traceability
- **Workflow phase**: issue-creator (from test-audit Tasks)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-180647
- **Related target files**: scripts/shared/config_errors.py, docs/00_governance/governance_03_issue-and-uncertainty-management.md
