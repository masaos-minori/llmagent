# Re-measure the trigger-set and scan-set counts in governance_04's compatibility section

## Priority
Low

## Summary
The trigger-set versus scan-set counts stated in present tense in governance_04 section 4 have drifted from the current repository; re-measure them at the current HEAD and add a dated revision anchor matching the measurement-paragraph convention already used in the same section.

## Background
`docs/00_governance/governance_04_documentation-checks.md` L131-L134 states, in present tense, that the `check-compat-shims` hook regex matches 1,467 tracked paths, 1,466 are scanned files, the default scan set is 1,641 files, so 175 scanned files never trigger the hook, including 173 `tools/*.py`. A measurement on 2026-12-23 approximated the current values at about 1,472 / 1,471 / 167 / 166 and a scan set of about 1,639. The same section already dates and revision-anchors its measurements (L106: "Measured 2026-12-14 at `62bfeb160`"), but the trigger-set paragraph carries no date and reads as a current fact.

## Problem
Undated present-tense counts in a governance document go stale silently as files are added or removed; the current numbers already disagree with the repository.

## Reason for Change
The counts are used to argue that the CI scan is the broader gate than the hook, a claim whose strength depends on the actual difference; the numbers must be reproducible and clearly anchored.

## Implementation Intent
Re-measure using the tool's own definitions (the hook `files:` regex against `git ls-files`, and `check_compat_shims.py` `main()`'s default scan set), update the four counts, and add the measurement date plus revision anchor in the same style as the dated measurement paragraphs of the section.

## Target Files or Areas
- `docs/00_governance/governance_04_documentation-checks.md`

## Required Changes
- Update L131-L134 counts to current measurements.
- Add a date and revision anchor to the trigger-set paragraph.

## Constraints
- Counts must come from the tool definitions, not from an ad hoc shell filter, so the numbers are reproducible.
- governance-class document change requires RACI approval per governance_05.

## Acceptance Criteria
- The paragraph's counts match a reproducible measurement at the anchor revision.
- The paragraph is clearly labeled as a dated measurement, consistent with the section's convention.
- `uv run python tools/check_docs_consistency.py --domain governance` passes.

## Testing Expectations
Documentation-only: one reproducible re-measurement command recorded in the issue's execution notes; no code tests.

## Documentation Impact
Only the governance document's measurement paragraph changes; no policy statements are altered.

## Out of Scope
- Changing the hook regex or the tool's scan set.
- Re-verifying the per-checker scope percentages earlier in the section, which are already dated and anchored.

## Dependencies
- N/A: none

## Unresolved Questions
- N/A: none

## AI Implementation Instruction
Implement the measurement using `check_compat_shims.py`'s own scan-set construction and the exact hook regex from `.pre-commit-config.yaml`; do not approximate with `grep`/`rg` filters. Keep the analytical sentence ("the hook's set is the narrower one") intact unless the re-measurement changes its truth.

## Verification Results (2026-12-23, HEAD 8259fc6f7)
- Measured at HEAD `8259fc6f7` with the hook regex over `git ls-tree` and the scan rules of `check_compat_shims.py` `main()`: regex matches 1,476; scanned by the hook 1,475; default scan set 1,643; never trigger the hook 168 (166 `tools/*.py`, `scripts/eventbus/README.md`, `tools/TOOL_DESCRIPTIONS.md`).
- Confirmed: the document's 1,467 / 1,466 / 1,641 / 175 / 173 are stale. The Background's "about" values are already stale too, so the implementation must re-measure.
- Confirmed: "the hook's set is the narrower one" still holds.
- The scan set is a filesystem glob: an untracked file changes it. Measure at a revision (`git ls-tree`) so the number is reproducible.
- Refuted: the acceptance command `check_docs_consistency.py --domain governance` cannot run; `governance` is not a `--domain` choice. Use `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `uv run python tools/run_validation_gates.py` instead.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003418
- **Related target files**: docs/00_governance/governance_04_documentation-checks.md
