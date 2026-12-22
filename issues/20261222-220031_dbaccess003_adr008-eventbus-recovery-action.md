# Correct the ADR-008 `recover_corruption()` result for `eventbus`

## Priority
Low

## Summary
ADR-008 states that `recover_corruption()` rejects `eventbus` with `no_recovery_allowed`. The code returns `unsupported_target` for `eventbus`; `no_recovery_allowed` is returned for `workflow` only. Correct the ADR so its wording matches the code and the test that already pins the real behavior.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22 at HEAD `f521ff4fd`.

- `Explicit in code`: `recover_corruption()` first resolves `getattr(db_config, f"{target}_db_path", None)`; a `None` result returns `action="unsupported_target"` (`scripts/db/recovery.py`, start of the function body). `DbConfig` has no `eventbus_db_path`, so `eventbus` takes this branch.
- `Explicit in code`: the `no_recovery_allowed` branch is guarded by `if target == "workflow"` and its detail text names only the target given.
- `Explicit in test`: `tests/db/test_db_recovery.py::test_recover_eventbus_target_is_unsupported` asserts `action == "unsupported_target"` and that `_run_integrity_check` is not called.
- `Explicit in docs`: ADR-008 `## Implementation Notes`, second bullet, says `recover_corruption()` rejects `workflow` and `eventbus` with `no_recovery_allowed` before any integrity check. The Recovery Policy Matrix row "Supported diagnosis path" repeats that for the `eventbus.sqlite` column.
- `Explicit in docs`: the same action vocabulary is already correct in `recover_corruption()`'s own docstring (`unsupported_target`: not one of rag/session/workflow; `no_recovery_allowed`: prohibited for workflow).
- Found while executing the `dbaccess001` procedure (`implementations/done/20261222-175253_01_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md`), which left the second bullet out of scope.

## Problem
Two ADR statements give the wrong action for `eventbus`. An operator or agent reading the ADR expects `no_recovery_allowed` and would misread the real `unsupported_target` result as a different failure.

## Reason for Change
The ADR is the canonical recovery policy, and the safety outcome is the same (no restore happens) but the documented result code is wrong. It is a documentation correction with no behavior impact.

## Implementation Intent
- Rewrite the two statements so that `workflow` maps to `no_recovery_allowed` and `eventbus` maps to `unsupported_target`, with the reason: the Event Bus service owns `eventbus.sqlite`, and the Agent-side recovery has no path for it.
- Keep the policy statements (DD-20, INV-18: no automatic restore for `workflow` and `eventbus`) as they are; only the result code changes.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: `## Implementation Notes` second bullet; Recovery Policy Matrix row "Supported diagnosis path" (`eventbus.sqlite` column)
- Review only, change if inaccurate: the Verification row for INV-18 (it already cites both tests).

## Required Changes
- Replace "rejects `workflow` and `eventbus` with `no_recovery_allowed`" with a statement that separates the two results.
- Change the `eventbus.sqlite` cell of the "Supported diagnosis path" row to say the Agent-side call returns `unsupported_target` before any check.
- Run the ADR gates; if `check_adr_preservation.py` reports a changed Implementation References or Decision item, rerun with `--expect-change` and a `--reason`.

## Constraints
- Decision text and the Approval Record do not change: this is an evidence and wording correction under the ADR Change Protocol (`docs/00_governance/governance_01_documentation-policy.md`).
- Documentation under `docs/` is written in English.

## Acceptance Criteria
- No ADR-008 sentence says `eventbus` returns `no_recovery_allowed` from `recover_corruption()`.
- The `workflow` result stays `no_recovery_allowed`, the `eventbus` result is `unsupported_target`, and both match `scripts/db/recovery.py` and `tests/db/test_db_recovery.py`.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
Not required: documentation-only. Verify by `rg -n "no_recovery_allowed" docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` and by comparing each hit with `scripts/db/recovery.py`.

## Documentation Impact
ADR-008 only. Check whether `docs/` operations or DB documents repeat the same claim (`rg -n "no_recovery_allowed" docs`) and list any hit as a follow-up in the Plan rather than editing it here.

## Out of Scope
- Any change to `scripts/db/recovery.py` or its tests.
- Adding an `eventbus` recovery path or changing the recovery policy.
- The first `## Implementation Notes` bullet (already corrected by `dbaccess001`).

## Dependencies
N/A: none. The first bullet's correction (`dbaccess001`) is already merged.

## Unresolved Questions
N/A: none.

## AI Implementation Instruction
Edit only the two ADR-008 statements named above. Keep the policy wording of DD-20 and INV-18. Do not touch code or tests. Run `uv run python tools/run_validation_gates.py` after `git add -N` for any new file.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261222-164649_dbaccess001_adr008-helper-target-count.md
- **Source implementation procedure**: implementations/done/20261222-175253_01_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md
- **Generated at**: 20261222-220031
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
