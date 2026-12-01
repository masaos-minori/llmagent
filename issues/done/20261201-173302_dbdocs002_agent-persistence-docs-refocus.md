# docs(agent): refocus persistence documentation and align cross-document references

## Priority
Medium

## Summary
Refocus `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` on Agent-facing persistence access boundaries, delegate inventory, schema, recovery, and Workflow retry detail to their canonical documents, and clean up links, counts, terminology, and Markdown formatting across the affected Agent and DB documents in one pass. Documentation only.

## Background
`agent_04_03_state-and-persistence-platform-databases.md` (8.7 KB) holds two kinds of content (Explicit in docs, 2026-12-01):

- Agent-specific content: ownership by `AgentSession`, `MemoryStore`, and `StateStore` (line 46); the logical ownership split inside `session.sqlite` (line 50); the RAG boundary of `AgentSession` (line 54); the Agent-level lifecycle of `tool_call_state` (line 78); and the prohibition of direct cross-database access (lines 89-95).
- Content owned elsewhere: a four-row database inventory with purposes and schema references (lines 35-44) and the statement "operates across four SQLite databases" (line 35, also line 29), which is not the system-wide count (`db_08` lists six active stores); configuration-source notes (line 44); the maintenance service split (lines 56-66, rotation and maintenance owned by `db_06`); `StateStore` task, attempt, and idempotency detail (line 72, owned with `agent_03_03_turn-processing-flow-workflow-engine.md`); and stale-attempt recovery with `RecoveryReport` counts (line 102, which cites `db_07` section 9.7 for the same narrative). `agent_03_03` and `db_07` also describe lease and stale-attempt recovery.

The memo this issue comes from (`memo-issue.md`) lists suspected editorial defects: missing whitespace around Markdown links (for example `described in[agent_04_03]`), adjacent words joined to links, related links without separation, command blocks joined to prose, unqualified database-count statements, and possibly stale file names, heading anchors, and `related` metadata. A search of the source Markdown under `docs/23_agent/` and `docs/41_db/` found no link joined to a preceding word (2026-12-01), so those defects may exist only in generated or concatenated output; no concatenation or aggregate-generation script was found under `tools/` (only `tools/generate_reference_table.py`).

## Problem
- The Agent document duplicates inventory, schema, configuration, maintenance, and recovery content that the DB documents own, and duplicates Workflow Engine detail that `agent_03_03` owns; the same behavior is described in several independently edited places.
- Its stated scope ("the four SQLite databases used by the Agent layer") reads as the system-wide database count.
- Editorial defects across the affected documents are suspected but not confirmed at their source.

## Reason for Change
After `dbdocs001` fixes the canonical model, the Agent document is the largest remaining copy of it. Doing the structural refocus and the editorial pass together touches each file once and applies the new vocabulary and scoped counts consistently. The priority is Medium: no behavior depends on it, but drift will return if the copies stay.

## Implementation Intent
- Restate the purpose of `agent_04_03` as Agent-facing persistence access boundaries and use the structure: Purpose; Agent-facing persistence domains; Direct and indirect access paths; Ownership boundaries from the Agent perspective; Session and Episodic Memory logical ownership; Workflow execution state and `tool_call_state`; Prohibited direct access; Canonical DB documentation references (or a materially better equivalent).
- Replace the four-database statement with scoped wording such as "The Agent runtime directly or indirectly participates in four persistence domains", drop the full inventory, and link to `db_08_active_databases.md`.
- Delegate: separation rationale to ADR-008 and `db_01`; task status, attempt leases, retries, and stale-attempt recovery to `agent_03_03`; physical corruption, backup, restore, and archive-and-recreate to `db_07`; schema and table detail to the DB schema documentation; configuration keys, backup, and rotation to `db_08` and `db_06`.
- Keep the Agent-level meaning of `tool_call_state` (pending and terminal state of side-effecting calls, its relation to idempotency and reconciliation, its separation from audit evidence) and the logical ownership split inside `session.sqlite`.
- State the future-domain rule: once an `audit.sqlite` domain is approved, this document may describe the Agent-to-Audit-Writer access boundary but not audit schema, recovery, retention, or capacity.
- Run the editorial pass: confirm where each suspected defect originates (source or generated output) before editing; fix only confirmed source defects in the source; fix a generator defect in the generator; apply the `dbdocs001` vocabulary; qualify counts; standardize Agent-to-DB links and keep DB-to-Agent links to Agent-specific runtime behavior; correct whitespace around links, blank lines around command blocks, table column counts, file names, anchors, and `related` entries; correct spelling, grammar, and punctuation without changing normative meaning.

## Target Files or Areas
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
- `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
- `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
- `docs/41_db/db_08_active_databases.md`
- generated or aggregate documentation and its generator, only if a defect is confirmed to originate there

## Required Changes
- Refocus `agent_04_03` as described, keeping every Agent-specific item listed under Implementation Intent.
- Remove from `agent_04_03` the complete database inventory, canonical DDL sources, configuration-key lists, archive-and-recreate procedures, backup rotation, corruption restore sequences, `SQLiteHelper` PRAGMA details, and detailed Workflow lease columns, replacing each with a link to its canonical document.
- Make sure each delegated topic is stated in its canonical document (`agent_03_03`, `db_07`, `db_08`, `db_06`); add a statement there only if it is missing, and do not duplicate it back.
- Complete the editorial pass listed above across the files under Target Files or Areas, after confirming each defect's origin.
- Update `related` metadata of the changed documents to the files they now link to.

## Constraints
- Documentation only: no Agent runtime, Workflow retry, `session.sqlite` schema, `tool_call_state`, or Episodic Memory design change.
- Do not edit generated guard blocks by hand; do not change approved architectural decisions.
- Do not describe `audit.sqlite` as implemented; update `db_08` first and then the reference documents once it is approved.
- Keep front matter, heading levels, tables, and invariant identifiers valid; preserve inbound anchors or update their referrers (`agent_04_03` is linked from `db_04`, `db_09`, `agent_04_01`, `agent_04_02`, `agent_07_07`, and `agent_07_10`).
- Do not request content that `skills/DESIGN.md` "Avoid implementation-reference duplication" and "Docs content policy" forbid.

## Acceptance Criteria
- `agent_04_03` no longer maintains a system-wide database inventory and does not independently describe the inventory, canonical DDL sources, configuration-key lists, archive-and-recreate procedures, backup rotation, corruption restore sequences, `SQLiteHelper` PRAGMA details, or detailed Workflow lease columns.
- It retains the Agent access paths, runtime ownership, the logical ownership split inside `session.sqlite`, the Agent-level meaning of `tool_call_state`, the prohibited direct access, and the explicit boundary for a future approved `audit.sqlite` domain.
- Workflow retry, lease, and logical recovery detail is canonical in `agent_03_03`; physical recovery detail is canonical in `db_07`; schema authority, configuration source, backup, and rotation are not duplicated in the Agent document.
- Every database-count statement in the affected documents names its scope, and the `dbdocs001` vocabulary is used.
- Every link in the affected documents resolves, is separated from adjacent text, and points to the canonical document; every inbound link to `agent_04_03` still resolves.
- Each editorial defect that was fixed is recorded with its origin (source or generated output); none was fixed in the wrong place.
- Command blocks, tables, headings, and front matter remain valid, and the documentation checks pass.
- The diff contains only documentary, editorial, or referential changes.

## Testing Expectations
- Run `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift`.
- Run the documentation checks by name: `tools/check_docs_structure.py`, `tools/check_docs_consistency.py` (agent and db-related domains), `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_adr_reference.py`, `tools/check_metadata_field_policy.py`, the internal-link check, and the generated-reference check.
- Search `docs/` for `agent_04_03` before and after, and confirm every referrer's link and anchor still resolve.
- Review the diff for non-documentary changes.

## Documentation Impact
This issue is the documentation change. If a defect is confirmed in a generator, the generator's own description in `tools/TOOL_DESCRIPTIONS.md` is updated in the same change.

## Out of Scope
- Agent runtime changes, Workflow retry changes, `session.sqlite` schema changes, `tool_call_state` implementation changes, and Episodic Memory design changes.
- Approval or implementation of `audit.sqlite`.
- Changes to approved architectural decisions and manual editing of generated sections.
- The canonical model itself (Issue `dbdocs001`).

## Dependencies
- Depends on: issues/20261201-173301_dbdocs001_db-canonical-responsibility-model.md, which defines the canonical model, vocabulary, and scoped counts that this issue applies.

## Unresolved Questions
- 不明: where the memo's joined-link and similar formatting defects occur. They were not found in the source Markdown of `docs/23_agent/` and `docs/41_db/`; they may exist only in a concatenated or generated output whose script was not found. The first step of the editorial pass is to locate the origin; if none exists, record that and make no edit for it.
- 不明: which generated or aggregate documents and which generator the memo means by "Related generated and aggregate documentation" and "Aggregate-document generation script".
- 不明: which spelling or terminology defects exist; the memo gives categories, not instances.
- Assumption: the canonical vocabulary and scoped counts of `dbdocs001` are final before this issue is planned.

## AI Implementation Instruction
- Edit only the listed documents, in the order Agent document, then DB documents, then the editorial pass.
- Locate the origin of each suspected formatting defect before editing; do not edit the source for a defect that exists only in generated output.
- Keep the change documentary and do not alter normative meaning; stop and report when a delegation would leave a topic without a canonical home.
- Run the checks of Testing Expectations and the inbound-link check before reporting done.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-173302
- **Related target files**: `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
