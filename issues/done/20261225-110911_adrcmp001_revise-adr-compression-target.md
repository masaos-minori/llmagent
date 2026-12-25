# Revise the ADR compression size target (30-40%) and decide how checker protection is handled

## Priority
Medium

## Summary
The ADR compression work prompt set a 30-40% size reduction target for `docs/10_adr/`. The Phase 1 pilot on ADR-008 achieved 1.1% (46343 -> 45846 bytes) without changing any design decision. Phase 2 (the other ADRs) was not started. Decide whether to redefine the target as duplicate removal only, or to review the checker rules that protect most of the ADR text.

## Background
The first prompt version (`memo-issue.md` at the repository root) required compression without changing Status, Decisions, Invariants, Approval evidence, or Known Deviations, and set Phase 1 (ADR-008 only) as a validation step before Phase 2. Phase 1 was done and committed as `47b603145` (pushed). Measured evidence (Explicit in code):

- Baseline: 20 ADR files, 485623 bytes in total; the largest are ADR-008 (46343), ADR-006 (42668), and ADR-004 (36713). Command: a per-file byte count over `docs/10_adr/adr_02_*.md`.
- ADR-008 section sizes before the change: Decision 17137 (37%), Verification 8775 (19%), Approval 4653, Invariants 3133, Known Deviations 861, Implementation References 1327.
- `tools/check_adr_preservation.py`: `_ERROR_SECTIONS = ("Known Deviations", "Approval")`, `_WARNING_SECTIONS = ("Decision", "Failure Policy", "Data Ownership and Persistence", "Invariants")`; an Invariant text change, a Related ADRs or Implementation References item change, and any added or removed `path.py::test` citation are ERRORs; the attribution of each decision-item citation (`ADR-008 DD-26`) is compared per occurrence.
- `tools/check_adr_invariant_matrix.py` requires the ADR body to record test evidence for each Invariant (an `### Automated Tests` row or equivalent).
- Reductions made in Phase 1: identical Store Lifecycle Matrix cells replaced by `same`, two duplicated test citations in Manual Review replaced by a table reference, one rejection reason pointed at DD-24. One further replacement (a cell holding `(ADR-008 DD-26)`) was reverted because the preservation checker reported an ERROR.
- Final checks on the committed state: structure, reference, invariant matrix, authority, authority generation, known-deviation sync, docs quality, content policy, docs structure, and the validation gates passed; `check_adr_preservation` reported one WARNING (Decision text changed) and no ERROR.

Verification update (issue-to-plan Step 2, adversarial check on 20261225):

- `memo-issue.md` is not an untracked repository file but an ignored one (`.gitignore:2` matches `memo*.md`; `git ls-files memo-issue.md` is empty). It is user-owned and not a repository artifact.
- The owner replaced it after this issue was filed (file time 11:18, 679 lines). The new version keeps the 30-40% target as an effort goal, but changes the method: it classifies ADR content (A: decisions and invariants, B: implementation detail, C: verification evidence, D: common management information) and migrates B to existing design documents under `docs/23_agent/`, `docs/41_db/`, and the EventBus documents, leaving references in the ADR. The Phase 1 pilot measured only duplication removal, so its 1.1% does not bound the migration method. (Explicit in code: `memo-issue.md` sections 1, 2.1, and 4.)
- The checker limits that remain valid for any method: `tools/check_adr_preservation.py` reports ERROR for a change in `## Approval`, `## Known Deviations`, an Invariant text, Related ADRs and Implementation References items, and any added or removed `path.py::test` citation; the `## Decision` section is WARNING only (a sentence-level mapping is required). `tools/check_adr_invariant_matrix.py` states that the ADR body Verification section is the canonical evidence record and the index matrix mirrors it, which conflicts with the new prompt's work 05 (turn ADR test lists into references to the matrix).
- Per-store capacity policy, owner, role, and backup-rotation detail already exist in `docs/41_db/db_08_active_databases.md` and `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`; the `Fail-Fast` rows and the WAL-before-backup rule of the ADR-008 matrix have no counterpart there (checked with `rg` on `docs/41_db/`).

## Problem
The 30-40% target cannot be met by duplication removal alone under the current rules, and the new migration method is untested and partly blocked by the Verification and Approval protections. Most of an ADR's bytes sit in sections that the checkers and `governance_01` (an ADR cleanup does not delete Approval text) protect, so the achievable reduction is only the literal duplication left between them, which was a few percent at most in the pilot. Running Phase 2 against an unreachable target would either produce a similar small gain or push implementers to weaken protected content.

## Reason for Change
Not time-sensitive, but the prompt remains in the repository root and states a target that no compliant change can reach. A decision is needed before anyone proceeds to Phase 2 or relaxes a checker to chase the number.

## Implementation Intent
Decide between two directions, and record the decision before any further compression:

- Option B: redefine the goal as removing literal duplication only, with no size percentage, and apply the Phase 1 method (same-cell notation, references to a single citation, references to the owner ADR) to the remaining ADRs one file at a time, largest first, each verified independently.
- Option C: review the protection rules themselves (per-occurrence citation comparison in `check_adr_preservation`, the body-level test-evidence requirement in `check_adr_invariant_matrix`) as a separate policy change. This weakens verifiability and needs a maintainer decision under `governance_01`.

The recommendation given in the report was to not run Phase 2 and to revise the target (Option B direction); Option C is only a candidate for a separate issue.

## Target Files or Areas
- `docs/10_adr/` (only if Option B is chosen and executed)
- `tools/check_adr_preservation.py` and `tools/check_adr_invariant_matrix.py` (only if Option C is chosen; Unknown whether the owner wants this)

## Required Changes
- Record the maintainer's choice between Option B, Option C, and Option D (pilot the new migration method on the ADR-008 matrix rows whose detail is owned by `db_06` or `db_08`, measure the result, then decide Phase 2 and Option C).
- If Option D: change only `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, keep the `(ADR-008 DD-26)` and `(ADR-008 DD-10)` citation tokens, and report the size change.
- Treat `memo-issue.md` as owner-owned and ignored: no repository change to it is required.
- If Option C: file a separate issue per checker rule, with the governance approval it needs.

## Constraints
- Decisions, Decision IDs, Invariants and their IDs, Status, Approval text, Known Deviations, and Review Triggers must not change (`governance_01` ADR Change Protocol and Pending Amendment Form).
- Test citations may not be added or removed (`check_adr_preservation`), and each Invariant keeps body-level test evidence (`check_adr_invariant_matrix`) unless Option C is separately approved.
- Implementation code and tests are not changed.

## Acceptance Criteria
- The decision (Option B, Option C, or other) is recorded in the prompt, in an issue, or in the maintainer's instruction.
- The compression goal no longer states a percentage that the rules cannot reach, or the rules change has its own approved issue.
- If Phase 2 is run, every changed ADR passes `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`, `check_adr_authority`, `generate_adr_authority --check`, `check_known_deviation_sync`, `check_docs_quality`, `check_docs_content_policy --strict`, and `check_docs_structure`, and `check_adr_preservation` reports no ERROR.

## Testing Expectations
- Documentation-only for Option B: the checker list above, plus `uv run python tools/run_validation_gates.py`.
- Option C would change tool behavior and then needs tests under `tests/tools/` for `check_adr_preservation` and `check_adr_invariant_matrix`; that is out of scope here.

## Documentation Impact
The prompt document's goal section is affected if Option B is chosen (intent and completion conditions). No ADR design content changes. If Option C is chosen, `governance_04` (documentation checks) and the checker descriptions in `tools/TOOL_DESCRIPTIONS.md` would need updating under that separate issue.

## Out of Scope
- Starting Phase 2 before the goal is decided.
- Editing the checkers in this issue.
- Design defects or implementation defects found in ADRs or code (reported separately).
- ADR-010 (Withdrawn) history handling, which has no defined destination for moved history (candidate for a separate issue).

## Dependencies
N/A: none. The sibling check (`uv run python tools/view_workitem.py list --dir all --since 20261101 --grep "check_adr_preservation|adr_preservation|ADR compression|adramd"`) found only archived work items under `implementations/done/` that use the preservation checker; no open issue or plan overlaps.

## Unresolved Questions
- 不明: which option the maintainer prefers (B, C, D, or none). Recommended: Option D, because the prompt now uses a method the pilot did not test, and no checker change is justified before a measurement.
- 不明: whether the Verification consolidation of the new prompt (work 05) is intended to override the checker's rule that the ADR body is the canonical evidence record. Recommended: exclude it from the pilot and decide it as a separate policy issue.
- 不明: whether the per-occurrence citation comparison and the body-level test-evidence requirement are intended to stay as they are.

## AI Implementation Instruction
Do not compress further or edit any checker until the decision is recorded. If Option B is chosen, change one ADR per commit, keep protected sections byte-identical, run the acceptance checks, and revert any edit that makes `check_adr_preservation` report an ERROR. Stop and report if a reduction requires touching Approval, Known Deviations, Invariants, or test citations.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-110911
- **Related target files**: `memo-issue.md`, `docs/10_adr/`, `tools/check_adr_preservation.py`, `tools/check_adr_invariant_matrix.py`
