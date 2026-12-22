# Correct the SQLiteHelper target count in ADR-008 Implementation Notes

## Priority
Medium

## Summary
ADR-008 `## Implementation Notes` states that `SQLiteHelper` resolves four targets,
including `eventbus`. The code accepts only three targets (`rag`, `session`, `workflow`).
Correct that one bullet so the ADR matches the code and `db_01`.

## Background
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` `## Implementation Notes`,
  first bullet: "`SQLiteHelper` resolves one of four targets (`rag`, `session`, `workflow`,
  `eventbus`) to its configured file path ..." (`Documentation only`).
- `scripts/db/helper.py` `DbTarget` declares only `RAG`, `SESSION`, and `WORKFLOW`, and the
  `SQLiteHelper` constructor raises `ValueError` ("target must be 'rag', 'session', or
  'workflow'") for any other string (`Explicit in code`, Confidence: High).
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4 already states
  the current behavior: the Event Bus service owns `eventbus.sqlite`, opens it through
  `open_db()` in `scripts/eventbus/db_conn.py`, and `SQLiteHelper` does not serve it
  (`Documentation only`, consistent with the code above).
- Found while surveying SQLite access conventions under `scripts/` (session of 2026-12-22).

## Problem
The ADR names `eventbus` as a `SQLiteHelper` target. A reader who follows the ADR can expect
`SQLiteHelper("eventbus")` to work, while the constructor refuses it. The ADR and `db_01`
disagree on the same fact.

## Reason for Change
The ADR is the first document a reader consults for store ownership. The companion issue
that documents per-store connection owners cites the helper's target set, so the ADR must
state it correctly first. Nothing else makes this time-sensitive.

## Implementation Intent
- Edit only the first `## Implementation Notes` bullet of ADR-008.
- State the three helper targets and that `eventbus.sqlite` is opened by the Event Bus
  service, not by `SQLiteHelper`, consistent with `db_01` section 4.
- Keep the sqlite-vec part of the sentence: the extension loads by default only for `rag`
  and `session`, never for `workflow`; `eventbus` stays in the "never loaded" statement only
  as far as INV-08 needs it.
- This is a wording/evidence correction under the ADR Change Protocol in
  `docs/00_governance/governance_01_documentation-policy.md`: it does not change the
  decision, so it does not reopen approval.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (`## Implementation Notes`)

## Required Changes
- Rewrite the first `## Implementation Notes` bullet so it names exactly the three
  `SQLiteHelper` targets (`rag`, `session`, `workflow`).
- Add, in the same bullet, that `eventbus.sqlite` is opened by the Event Bus service's own
  connection and is not a `SQLiteHelper` target.

## Constraints
- Documentation is written in English (`rules/skill-runtime.md` Output language).
- No Decision, Invariant, Failure Policy, or Verification text changes.
- No new `### Approval Record` bullet, because the decision does not change.

## Acceptance Criteria
- The ADR-008 `## Implementation Notes` bullet names exactly `rag`, `session`, and
  `workflow` as `SQLiteHelper` targets.
- No sentence in ADR-008 states or implies that `SQLiteHelper` serves `eventbus.sqlite`.
- The sqlite-vec default-load statement in the bullet still matches
  `scripts/db/helper.py` (`rag` and `session` only).
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Testing Expectations
Not required: documentation-only change. Run the documentation gates selected by
`uv run python tools/run_validation_gates.py` (including the ADR structure check).

## Documentation Impact
Yes. ADR-008 `## Implementation Notes` only. The fact to correct is the boundary of
`SQLiteHelper` (which stores it serves). `db_01` section 4 is already correct and needs no
change.

## Out of Scope
- Any other ADR-008 text, including the SHARED-003 wording in the Verification table row for
  INV-08 (if it is stale, file it separately).
- `scripts/db/helper.py` and any code change.
- The per-store connection-owner convention (companion issue).

## Dependencies
- Related: `issues/20261222-092952_dbaccess002_sqlite-connection-owner-rule.md` cites the
  helper target set. This issue has no ordering requirement on it; landing this one first is
  preferred.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
- Change only the first `## Implementation Notes` bullet of ADR-008.
- Verify the target set against `scripts/db/helper.py` at the time of the edit; if the code
  has changed, stop and report.
- Do not edit `### Approval Record`, Decision, Invariant, or Verification text.
- Do not touch other files.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-092911
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
