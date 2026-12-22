# Correct the `eventbus` recovery result code in the operations and DB docs

## Priority
Low

## Summary
Three docs say `recover_corruption()` returns `no_recovery_allowed` for `eventbus`. The code returns `unsupported_target` for `eventbus` and `no_recovery_allowed` for `workflow` only. Correct the four statements so they match the code and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 93, which already states it correctly.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 20261222 at HEAD `fe919dd57`.

- `Explicit in code`: `recover_corruption()` returns `unsupported_target` when `DbConfig` has no `{target}_db_path` (`eventbus` has none), and `no_recovery_allowed` only inside `if target == "workflow"` (`scripts/db/recovery.py`).
- `Explicit in test`: `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` pins `unsupported_target`.
- `Explicit in docs`: ADR-008 was corrected for the same defect under `dbaccess003` (`issues/20261222-220031_dbaccess003_adr008-eventbus-recovery-action.md`, commit `fe919dd57`); that issue left these docs out of scope.
- `Explicit in docs`, statements to correct (found with `rg -n "no_recovery_allowed" docs --glob '!docs/10_adr/**'`):
  - `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:106`: "`recover_corruption()` returns `no_recovery_allowed` for both" (workflow and eventbus).
  - `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:64` (section 7.1): "returns `action="no_recovery_allowed"` for both".
  - `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:111` (Step 6): "it only returns `no_recovery_allowed`" for these domains.
  - `docs/41_db/db_07_api_and_operations-recovery-and-reference.md:95`: "returns `no_recovery_allowed` for `workflow`/`eventbus` targets".
- `Explicit in docs`: `db_07` line 93 already says `recover_corruption(target='eventbus')` returns `unsupported_target`, so `db_07` contradicts itself today.

## Problem
An operator following these runbooks expects `no_recovery_allowed` for `eventbus` and may read the real `unsupported_target` result as a different failure. The `db_07` page gives both answers.

## Reason for Change
The safety outcome is the same (no restore happens), but the documented result code is wrong in operational runbooks. It is a documentation correction with no behavior impact.

## Implementation Intent
- In each statement, map `workflow` to `no_recovery_allowed` and `eventbus` to `unsupported_target` (the Event Bus service owns `eventbus.sqlite`, and the Agent-side call has no path for it).
- Keep the surrounding policy and procedure wording (ADR-008 INV-18, manual restore from a rotation archive).
- For Step 6 in `db_06`, keep the point that `recover_corruption()` has no reinitialization path for either domain, and name each result code.

## Target Files or Areas
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

## Required Changes
- Rewrite the four statements above.
- Re-run `rg -n "no_recovery_allowed" docs --glob '!docs/10_adr/**'` and confirm every remaining hit names `workflow` only.
- Run `uv run python tools/run_validation_gates.py`.

## Constraints
- Documentation under `docs/` is written in English.
- Do not change anchors or headings that other pages link to (`#71-manual-restoration-of-workflowsqlite-and-eventbussqlite-from-a-rotation-archive`).

## Acceptance Criteria
- No page under `docs/` outside the ADRs says `eventbus` returns `no_recovery_allowed` from `recover_corruption()`.
- Every statement matches `scripts/db/recovery.py` and `tests/db/test_db_recovery.py`.
- `db_07` no longer contradicts itself.
- The validation gates pass.

## Testing Expectations
Not required: documentation-only. Verify with the `rg` check above and by comparing each hit with `scripts/db/recovery.py`.

## Documentation Impact
The three pages above only. If `rg` finds a further page, add it to this issue's scope before editing.

## Out of Scope
- `scripts/db/recovery.py`, its tests, and the recovery policy.
- ADR-008 (done under `dbaccess003`).
- Adding an `eventbus` recovery path.

## Dependencies
Follows `dbaccess003` (ADR-008 wording, already merged). Independent otherwise.

## Unresolved Questions
N/A: none.

## AI Implementation Instruction
Edit only the four statements named above. Keep policy wording and link anchors. Do not touch code or tests. Run `uv run python tools/run_validation_gates.py` after `git add -N` for any new file.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-220347
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
