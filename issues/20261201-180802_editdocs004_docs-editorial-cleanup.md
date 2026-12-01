# docs(shared): correct Markdown defects and remove residual implementation-history references

## Priority
Low

## Summary
After the three substantive documentation issues land, run one editorial pass over the same documents to fix Markdown defects, replace fixed line-number references, and remove residual implementation-history wording, without changing technical meaning.

## Background
Evidence (Confirmed, 2026-12-01, repository search):
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` line 111 contains `bearing tokens` where `Bearer tokens` is intended.
- The memo reports joined links such as `described in[mcp_02_01]` and `in[agent_10_05]`, malformed separators such as `statistics.\--- Tool Scheduling ---`, identifiers not in code formatting, console output not in code blocks, long paragraphs, inconsistent heading depth, and migration-oriented wording (`old`, `former`, `previously`, `replaced`, `no longer`). A search for the joined-link and separator patterns in the three docs under `docs/10_adr/`, `docs/22_mcp/`, and `docs/41_db/` returned no hit in this session, so these may already be fixed or exist only in generated or concatenated output; treat them as unverified.

## Problem
Residual editorial defects reduce readability and can break Markdown rendering or links; residual history wording violates the current-specification-only rule.

## Reason for Change
These defects are cheapest to fix once, after the substantive rewrites, so the pass does not collide with them. The priority is Low: wording and formatting only.

## Implementation Intent
- One pass after the three substantive issues are complete, limited to editorial fixes. If a defect exists only in generated or concatenated output, fix the generator, not the source Markdown, and never edit generated guard blocks directly.
- Preserve ADR invariant IDs, active schema versions, stable error codes, and current state names.

## Target Files or Areas
- `scripts/shared/tool_registry.py` (comments and docstrings only)
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
- Related generated and aggregate documents and their generator (`Unknown` until located)

## Required Changes
- Add missing whitespace around links; replace fixed line-number references with file and symbol references; correct `bearing tokens` to `Bearer tokens`.
- Format identifiers, paths, state names, and filename patterns as code; format console output as fenced code blocks.
- Split excessively long paragraphs into lists, tables, or shorter sections; repair malformed separators and heading hierarchy.
- Remove residual issue names, plan IDs, internal requirement IDs, change dates, and migration commentary from current-specification sections, keeping governance-approved history sections.

## Constraints
- Technical meaning must not change; no behavior change.
- Do not edit generated guard blocks; follow the current-specification-only rule.
- Run only after the three prerequisite issues are done, to avoid conflicting edits.

## Acceptance Criteria
- Markdown lint and the internal-link check pass on the changed files.
- No joined link/text defects, no fixed source line-number references in current-specification prose, and no obsolete implementation-history references outside governance-approved history sections remain.
- Generated-document drift checks pass and technical meaning is unchanged (reviewed by diff).

## Testing Expectations
Not required for behavior (documentation and comment text only). Run:
- `uv run python tools/check_docs_consistency.py` for the `adr`-adjacent domains touched (`mcp`, `db`, `shared`), `uv run python tools/check_docs_content_policy.py`, and the ADR structure checker.
- `uv run python tools/generate_reference_table.py --check` for generated-block drift.
- `uv run python tools/run_validation_gates.py` for the changed files.

## Documentation Impact
This issue is the documentation change; it records no new information, only corrects form and removes history wording.

## Out of Scope
- Substantive rewrites of routing, dedup, or health content (the three prerequisite issues).
- Editing generated blocks by hand, or changing the Markdown lint configuration.

## Dependencies
- Depends on `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`, `issues/20261201-180800_dedupdocs002_dedup-replay-safety-docs.md`, and `issues/20261201-180801_healthdocs003_mcp-health-doc-rebuild.md`; start after all three are done.

## Unresolved Questions
- 不明: which listed defects still exist; re-scan the target files first and drop any item that no longer applies.
- 不明: whether any defect lives only in aggregate output and so needs a generator fix.

## AI Implementation Instruction
- Make editorial changes only; do not change meaning, and report instead of editing when a fix would need a decision.
- Re-scan before editing; do not "fix" a defect that is not present.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-180802
- **Related target files**: `scripts/shared/tool_registry.py`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
