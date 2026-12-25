# Classify the three context-assembly test modules for the test-taxonomy gate

## Priority
Medium

## Summary
Three test modules added under `tests/agent` carry neither a taxonomy marker nor a baseline entry, so `tools/check_test_taxonomy.py` exits 1 on `master`. Classify each module (or track it in the baseline) so the `check_test_taxonomy` gate passes again.

## Background
- Commit `1350d356b` (`feat(agent): assemble the LLM context from an append-only record`) added `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, and `tests/agent/test_reduction_state.py` (`git show --stat 1350d356b`).
- The taxonomy rule is documented in the docstring of `tools/check_test_taxonomy.py`: in the classified areas (`tests/agent`, `tests/shared`) every module is either marked `contract` or `characterization` through `pytestmark`, or tracked in `tools/test_taxonomy_baseline.txt` with a reason that names an issue.
- The gap was found during the post-sync validation of the `auditrec001` push (`git-commit-and-sync`, base `ORIG_HEAD`). It was not caused by that change: `uv run python tools/check_test_taxonomy.py --changed tests/agent/test_lifecycle_audit_best_effort.py` reports no finding.
- The plan that introduced the modules is `plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md`. A search of that plan for `taxonomy`, `characterization`, and `pytestmark` finds nothing (`grep -n -i "taxonomy\|characterization\|pytestmark"`), so classification was not planned there.

Evidence (all `Explicit in code` / `Operationally observed`, confidence High):

- `uv run python tools/check_test_taxonomy.py` on `master` at `f3c3ff82e` reports 3 findings, all `unclassified-module`: `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_reduction_state.py` ("no taxonomy marker and no baseline entry").
- `uv run python tools/check_test_taxonomy.py --changed <the three modules>` exits 1 with the same three findings.
- `rg -l "test_context_assembly|test_context_payload|test_reduction_state" issues plans implementations` matches only the `ctxasm001` plan, so no open issue, plan, or procedure already covers the classification.

## Problem
The `check_test_taxonomy` validation gate (`tools/_validation_gate_defs.py`) fails for any change set that includes these modules, so a later change that touches them, or a gate run against a base that contains them, reports a `Fail` that its author did not cause. This blocks a clean `Pass` from `tools/run_validation_gates.py --base ORIG_HEAD` right after a sync and makes the gate unreliable as a signal.

## Reason for Change
The failure is already on `master`, so every later sync or validation run that diffs against it reports it. It is not time-critical for runtime behavior; it only costs validation signal. Fixing it early avoids each session having to classify the failure as "unrelated" by hand.

## Implementation Intent
Classify each module under the rule in the checker's docstring, one module at a time:

- A module whose assertions trace to a requirement source (a `REQ-NNN`, an Accepted ADR path such as the ADR-021 context assembly decision, an archived issue path, or a Canonical Source Registry path) is marked `contract` and carries that citation.
- Any other module is marked `characterization`.
- Use the baseline file only if a module cannot be classified now, with a reason that names an issue, because the baseline is meant to shrink.

Keep the change to the test modules' marker declarations (and the baseline only if needed). Do not change test behavior or the checker.

## Target Files or Areas
- `tests/agent/test_context_assembly.py`
- `tests/agent/test_context_payload.py`
- `tests/agent/test_reduction_state.py`
- `tools/test_taxonomy_baseline.txt` (only if a module is deferred)

## Required Changes
- Decide for each of the three modules whether it is `contract` or `characterization`, based on whether its assertions are traceable to a requirement source.
- Add the module-level `pytestmark` for the chosen kind; for a `contract` module, add the requirement citation form the checker accepts.
- If a module is deferred, add a baseline entry whose reason names an issue path.
- Re-run the checker and the gate to confirm no finding remains.

## Constraints
- The classification unit is the module (`pytestmark` decides the kind); mark individual tests only if a module truly mixes both kinds.
- The two taxonomy markers must stay registered in `pyproject.toml` (already the case; checker finding 5 covers this).
- A module must not claim both kinds at module level.

## Acceptance Criteria
- `uv run python tools/check_test_taxonomy.py` reports no finding and exits 0.
- `uv run python tools/check_test_taxonomy.py --changed tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py` exits 0.
- `uv run python tools/run_validation_gates.py` reports `check_test_taxonomy` as `Pass` for a change that includes the three modules.
- The three modules' test results are unchanged (same tests collected and passing, `uv run pytest tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_reduction_state.py -q`).
- Any `contract` module carries a citation the checker accepts; any baseline entry names an issue path.

## Testing Expectations
- Run the three test modules before and after the change and compare the collected test counts.
- Run `uv run python tools/check_test_taxonomy.py` (whole repository) and the changed-files form above.
- Run `uv run ruff format --check` and `uv run ruff check` on the touched modules.
- No new test is required: the checker is the verification.

## Documentation Impact
No documentation update is required. The taxonomy rule is already recorded in `docs/00_governance/governance_01_documentation-policy.md`; this issue applies it to three modules.

## Out of Scope
- Changing `tools/check_test_taxonomy.py` or its baseline format.
- Reclassifying or editing any other test module.
- Changing the behavior or assertions of the three modules, or the production code they test.
- Reviewing whether the `ctxasm001` implementation itself is correct.

## Dependencies
N/A: none. The `ctxasm001` plan (`plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md`) introduced the modules but does not touch their classification, so it neither blocks nor is blocked by this issue.

## Unresolved Questions
- Which requirement source, if any, do the three modules' assertions trace to (for example the ADR-021 context assembly decision)? This decides `contract` versus `characterization` and is `不明` until the modules are read against that source.
- Does the owner of the `ctxasm001` work prefer to classify these modules there or here? Assumed here, because the failure is already on `master`.

## AI Implementation Instruction
- Change only the marker declarations (and a baseline entry if a module is deferred); do not rewrite tests or touch other modules.
- Read each module against its requirement source before choosing `contract`; if no source can be confirmed, use `characterization` rather than inventing a citation.
- Do not edit the checker or add a global suppression to make the gate pass.
- Stop and report if the classification of a module is unclear.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-090753
- **Related target files**: `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_reduction_state.py`, `tools/test_taxonomy_baseline.txt`
