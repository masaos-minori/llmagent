Generated at: 20261129-183033

# Record the 2026-11-29 INV-04 gate decision in ADR-002's Approval Record

## Priority
Medium

## Summary
Add one bullet to the `### Approval Record` of `docs/10_adr/adr_02_01_002_platform-config-isolation.md` that records the maintainer decision promoting the ADR-002 INV-04 verification row to `Blocking` / `Partial`, committed in the same change as the row flip it approves.

## Background
Filed by the decision recorded in `issues/20261129-170033_adrr015_adr002-inv04-ledger-entry.md` (GitHub #20). Confirmed facts (verified 2026-11-29):
- ADR-002 `### Approval Record` ends with three `Current Decision Approval` bullets: `docs/10_adr/adr_02_01_002_platform-config-isolation.md:305` (decision text as of 2026-10-13), `:306` (AAL-030, the amended INV-04 contract), `:307` (AAL-032, the INV-04 verification row "as Non-Blocking and Not Verified until a complete automated test proves the amended contract").
- The gate-promotion Plan (work item id `adrr013`) froze the flip of that row to `Blocking` / `Partial` with three boundary-test citations; the maintainer decision is recorded in its Background (2026-11-29). Its Plan names this follow-up as the owner of the ADR-side approval record.
- Governance rule: `docs/00_governance/governance_01_documentation-policy.md:329` — "an edit that changes the decision needs a new approval record in the same change". The task-level approval form it uses is defined at `docs/00_governance/governance_01_documentation-policy.md:292-307`.
- No Part 5 ADR Approval Ledger entry is required: AAL entries register decision text already written into an ADR that still awaits approval (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:448-458`), and a `- **Current Decision Approval (pending)**:` bullet MUST cite an AAL entry (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:460`, enforced by `tools/check_adr_structure.py`). Here the approval was stated before the text is written, so the non-pending form is the correct one.
- The Part 1 Known Issue ledger question this item came out of was answered "no entry" on 2026-11-29 in the `adrr015` cycle; no Part 1 entry is added for the INV-04 gap.

## Problem
Once the flipped row lands, ADR-002's own Approval Record still names the `Non-Blocking` / `Not Verified` state as the approved row state, so the document's approval evidence contradicts the matrix row it approves.

## Reason for Change
`docs/00_governance/governance_01_documentation-policy.md:329` requires a new approval record inside the same change as a decision-changing edit. The gate-promotion Plan is that edit and carries no ADR-side approval record row, so the requirement is currently unmet.

## Implementation Intent
Append exactly one bullet after the AAL-032 bullet in `### Approval Record`, in the same non-pending form as the three existing bullets: a task-level approval decision by the repository owner, recorded through the plan and issue trail on 2026-11-29, covering the INV-04 verification row as `Blocking` / `Partial` with the landed boundary-test citations and the named remaining verification scope, and stating that it supersedes the row-state claim of the AAL-032 bullet. The three existing bullets stay untouched. No AAL entry, no `(pending)` bullet, no approval date (the trail records none).

## Target Files or Areas
- docs/10_adr/adr_02_01_002_platform-config-isolation.md (one `### Approval Record` bullet)

## Required Changes
- Add the one bullet described above.
- Land it in the same commit as the gate-promotion Plan's release unit (the flipped INV-04 row, its body row, manifest regeneration, size ceiling, and pinned count) so the approval record and the row it approves are one change.

## Constraints
- The bullet MUST NOT use the `- **Current Decision Approval (pending)**:` form: a pending bullet requires an AAL ledger entry and this approval is already given.
- Do not edit, rewrite, or delete the existing bullets at `:305`, `:306`, and `:307`: they remain the record of what was approved at those dates.
- Do not touch the invariant text, `## Known Deviations`, front matter, the ADR invariant matrix, `docs/10_adr/adr_01_index.md`, or `registry/manifests/invariant_coverage.yaml`: those belong to the gate-promotion Plan.
- `tools/check_adr_preservation.py` reports ERROR for changed `## Approval` text. This is an intentional decision record: follow the established policy of recording the expected ERROR in the commit message (precedent: `implementations/done/20261019-095521_01_docs_10_adr_adr_02_008_sqlite-4db-separation.md.md:53` and `:74`, which record the expected ERROR and note that no pre-commit hook runs this checker). Do not suppress the checker or run it with a bypass flag.
- The ADR-002 document is 25082 B against the 32768 B default size ceiling (`MAX_SIZE`, `tools/check_docs_structure.py:41`; size measured 2026-11-29), so one bullet needs no size-exception change; confirm the measured size at implementation.

## Acceptance Criteria
- `### Approval Record` carries one new bullet after `:307` and the three existing bullets are byte-identical.
- `uv run python tools/check_adr_structure.py` and `uv run python tools/check_adr_reference.py` exit 0.
- `uv run python tools/check_adr_preservation.py` reports only the expected `## Approval` findings, and the commit message names them.
- The commit containing the flipped ADR-002 INV-04 row also contains this bullet.

## Testing Expectations
No new test file. Run the existing checker tests plus the two gate commands above:
- `uv run pytest tests/tools/test_check_adr_structure.py tests/tools/test_check_adr_preservation.py -q`

## Documentation Impact
ADR-002 `### Approval Record` only. No other `docs/*.md` change.

## Out of Scope
The matrix row, body evidence row, manifest entry, size ceiling, and pinned citation count (the gate-promotion Plan `adrr013`); the Agent payload behavioral test (`adrr016`); any Part 1 Known Issue ledger entry (decided "no entry" 2026-11-29).

## Dependencies
- adrr013 gate-promotion Plan (work item id, not a path) -- same-commit requirement: its release unit and this bullet must be committed as one change; this issue's procedure is generated before that commit is made.

## Unresolved Questions
- N/A: none. Both the gate decision and the ledger decision were recorded by the maintainer on 2026-11-29.

## AI Implementation Instruction
Schedule through issue-to-plan, then generate its procedure before the gate-promotion Plan's procedures are executed, and commit this bullet together with that Plan's release unit in a single commit. Do not commit this bullet on its own: a commit that flips the row without the approval record violates `docs/00_governance/governance_01_documentation-policy.md:329`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: issues/20261129-170033_adrr015_adr002-inv04-ledger-entry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md (its Background defers the ADR-side approval record to the ledger-entry decision that filed this issue)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Related target files**: docs/10_adr/adr_02_01_002_platform-config-isolation.md
