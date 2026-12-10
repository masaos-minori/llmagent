## Goal
- Remove the five resolved Needs-Confirmation entries NC-016 to NC-020 from the governance inventory's Part 2 list, after every Resolution Target row of the Plan has landed, and verify the removal with the inventory checker and the validation gates.

## Scope
**Release unit**: N/A: not part of a release unit

- The five entry removals gated on rows 1-7 (`REQ-008`), and the final gate runs that record the Plan's exit codes (`REQ-008`, AC-02, AC-04).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: the five entries occupy a contiguous block at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:495-583` (NC-016 at `:495`, NC-017 at `:513`, NC-018 at `:531`, NC-019 at `:549`, NC-020 at `:567`), each with `Status: open` and a `Resolution Target` naming a row of this Plan; no reference to these five ids exists anywhere in `docs/` outside the ledger block and the four target-page paragraphs rows 1 and 3 edit.
- Rows 1-7 have landed when this row runs (Plan Implementation Intent and row order): the checklist items and the three sandbox-document paragraphs no longer carry the inline markers, the contract carries the mechanism, and the deployment record exists — each removal therefore names a Resolution Target change that met it (`AC-04`).
- The inventory checker reads entry status and fields (`check_needs_confirmation_inventory.py`), not a pinned entry count; the Plan's predictable-fallout check records that no pinned document count names these rows outside the ledger and the four edited paragraphs.

## Design decisions
- Delete whole entry blocks, not status fields (`REQ-008`, AC-02): marking entries `resolved` instead would keep five records the checker must keep consistent and contradict the governance rule the Plan's Required Action states — a resolved entry is removed once its Resolution Target is met, leaving `resolved` entries with met targets in an open inventory is itself the stale state the checker's stale-resolved-marker check exists to catch in the other direction.
- The removal is the last target row (row 8, `AC-04`): each removed entry's met Resolution Target is named by its deletion evidence — NC-016 and NC-018 by rows 2 and 3 (contract comment plus sandbox-document paragraphs in the release-unit commit), NC-020 by row 1 (checklist item), NC-019 by row 1 (checklist item), NC-017 by row 5 (deployment record) and the row 3 privilege paragraph — so no entry is removed before its target lands.
- The blank-line and heading shape of the surrounding inventory is preserved: the deletion takes the five `#### NC-0xx` blocks as a contiguous span, leaving the entries before NC-016 and after NC-020 (if any) separated exactly as the surrounding entries are separated today, so the entry parser at `check_needs_confirmation_inventory.py:186-259` still parses neighbors.

## Alternatives considered
- Flipping `Status: open` to `resolved` and keeping the entries: rejected as above — the Plan's Required Action names removal, the ledger is the open-items inventory, and the checker's own vocabulary treats `resolved` as the state whose artifacts (inline markers) it audits, not as an archival state.
- Editing entries to add a resolution note before deleting them: rejected as unnecessary history — the commit that removes each entry carries the evidence, and the governance document links the source issues (`docs/00_index.md` mapping for Part 2); the Plan's Risk and Unknowns sections already record the probe provenance.
- Removing only the four entries whose inline markers were deleted (NC-016, NC-017, NC-018, NC-019) and keeping NC-020: rejected because NC-020's Resolution Target — the confirmed Landlock fact recorded in the checklist at row 1 — is met; keeping it open would contradict the checklist wording row 1 writes (REQ-008's "and the reverse").
- Also renumbering later NC ids after the deletion: rejected — ids are stable identifiers other documents may cite, the Plan out-of-scope names the audout001 entries NC-011/NC-012 as untouched, and renumbering would create churn the checker does not ask for.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Delete the five contiguous entry blocks `#### NC-016` through the end of the `#### NC-020` block (`:495-583` at HEAD), confirming after the deletion that the Part 2 inventory text before NC-016 and the first entry after NC-020 keep the separation shape the other entries use (`REQ-008`).
- Run `uv run python tools/check_needs_confirmation_inventory.py` and `uv run python tools/run_validation_gates.py` after the deletion and record both exit codes; run the checker once before the deletion as well, to compare against the interim state recorded by rows 1 and 3 (`REQ-008`, Plan Tests gates bullet).
- Report the removals with the named Resolution Target change per entry as listed in Design decisions, and report the two gate exit codes with exact numbers (`AC-04`, `AC-05`).

### Method
- One contiguous span deletion (five entry blocks) plus the recorded gate runs. No heading renumbering, no edits to any other entry.

### Details
- The internal cross-references inside the deleted span (NC-018's and NC-020's `Related NC` pointers to each other) disappear with the span; no surviving entry cites the five ids (Step 3a re-check of the whole `docs/` tree).
- The Plan's Governance-Docs-Consistency baseline risk (Plan Risk 5) applies to this page's gate results: `uv run python tools/run_validation_gates.py --base <pre-plan HEAD>` comparison is recorded alongside the plain run, so a pre-existing red from the ci004 procedure queue is distinguished from anything this Plan changed.

## Compatibility considerations
- The checker's entry parser keys on `#### NC-` blocks and their fields; neighbors are not edited, so `check_missing_nc_fields`, `check_last_reviewed` and `check_priority_valid` see unchanged entries (`REQ-008`).
- `docs/00_index.md` maps the Part 2 inventory by document, not by entry id, so removing five entries moves no mapping; the Plan affected-areas records churn 65 for this file, so the edit stays a pure deletion to minimize merge surface.
- The four source-document paragraphs rows 1 and 3 rewrote no longer point here, so no dangling `see NC-0xx` reference survives anywhere (`AC-02`).

## Security considerations
- An inventory that no longer lists confirmed facts as open keeps the governance register trustworthy: the five entries carried operator-facing questions whose answers are recorded, and a stale open entry invites a maintainer to re-decide a settled safety question (version policy, isolation mechanism, privilege ownership).

## Rollback considerations
- The deletion reverts as one span; it is gated on rows 1-7 having landed, so a rollback of any earlier target row must also restore its entry here — the Plan's row order and `AC-04` make this the only row with that dependency, and reverting row 8 alone is safe at any point.

## Validation plan
- `uv run python tools/check_needs_confirmation_inventory.py` — exit 0 before (interim, entries open, markers removed) and after (entries gone) the deletion, with both results recorded (`REQ-008`).
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py --base <pre-plan HEAD>` — applicable gates pass or the difference against the pre-plan baseline is reported with exact exit codes (Plan Risk 5).
- `uv run python tools/check_docs_structure.py` scoped to `docs/00_governance` — passes; headings and tail sections of the remaining document are valid.

## Completion criteria
- AC-02: no resolved entry remains in the ledger, no removed entry leaves an inline marker anywhere (verified by the checker's exit 0 and the Step 3a whole-tree scan), and the checker exits 0.
- AC-04: this row is the last target row to change, and each removal names the Resolution Target change that met it.
- AC-05: the gate exit codes are recorded with exact numbers, including the baseline comparison named in the Plan's Risks.

## Out of Scope
- Every other ledger entry, including the audout001 entries NC-011 and NC-012 (Plan Out-of-Scope).
- The Resolution Target changes themselves — rows 1-7 — which this row is gated on and does not restate.
- The config-key and service-wiring follow-up and the next-deploy enforcement (`UNK-06` operational follow-up), which stay open questions recorded in the Plan, not ledger entries.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-042908 | 20261211-042908 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-042908 | 20261211-042908 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-042908 | 20261211-042908 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-042908 | 20261211-042908 |  |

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
- **Requirement ID**: `REQ-008`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
