# Reconcile curated Memory design pages with the live code and remove obsolete narratives

## Priority
Medium

## Summary
Correct confirmed live-versus-retired contradictions in the curated Memory design pages and refocus them on intent, ownership, trust boundaries, guarantees, constraints and operational cautions.

## Background
- Source: consolidated review memo `memo-issue.md` (MEM-C05, covering GOV-H04, GOV-L01 and GOV-L02).
- `docs/23_agent/agent_11_03_memory-module-reference.md` says "`embed_dim` is not in `MemoryStore` itself", but `scripts/agent/memory/store.py` has an `embed_dim` constructor argument and property. Evidence label: `Explicit in code`.
- The same page says the manual-write module is retired by ADR-008, while `scripts/agent/memory/write_ops.py` exists and defines `save_event`, which the generated reference lists. Evidence label: `Explicit in code`. Whether ingestion calls it is `Strongly implied by code` (the generated reference lists it; the call site was not traced).
- Claims about old tables, retention periods and an unrelated NC reference are `Needs confirmation` until read per page.
- Priority note: the mismatches mislead understanding but were not shown to cause a wrong operator action, so this is Medium under the Phase 7 tie-breaking rule, not the High of the source memo.
- Adversarial verification (2026-12-08): confirmed contradictions in `docs/23_agent/agent_11_03_memory-module-reference.md`: line 51 says `embed_dim` is not in `MemoryStore` and is passed by `agent/factory.py`, but `store.py:29-44` owns the constructor argument and property and `scripts/agent/factory.py` has no memory reference; line 46 names the removed `memories_vec` table (the live one is `episodic_events_vec`); lines 89-95 list `jsonl_store.py`, `import_ops.py`, `rebuild_ops.py`, `pin_ops.py` as existing "until SHARED-003 is resolved" although SHARED-003 records them absent from `scripts/agent/memory/`, and list `write_ops.py` as retired although `ingestion.py:142` calls its `save_event`. `agent_11_01:121` and `agent_08_01:213` cite the wrong `NC-005` (see the ledger issue).
- `uv run python tools/check_docs_consistency.py --domain agent` exits 0 ("No issues found") on the current tree, so these stale statements are not detected by the current checks (input to MEM-C06).
- Runtime wiring of the Memory layer is `Needs confirmation` (no production construction site); pages must not claim it either way.

## Problem
Curated pages contradict current code, and duplicate function lists, DTO fields, DDL and configuration defaults that go stale.

## Reason for Change
Contradictions mislead implementers. The edits touch the same files and should be done once, after the contracts in the dependency issues are settled.

## Implementation Intent
Fix contradictions against current code, remove implementation inventories and obsolete narratives only after confirming no active invariant or caution is lost, and link to canonical or generated references instead of copying catalogs.

## Target Files or Areas
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`
- `docs/23_agent/agent_11_03_memory-module-reference.md`
- `docs/23_agent/agent_09_01_data-layer-session-db.md`
- `docs/23_agent/agent_08_03_configuration-tools-memory.md`
- Read-only: `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/00_governance/governance_01_documentation-policy.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

## Required Changes
- Correct the `write_ops.py` and `MemoryStore.embed_dim` statements against current code.
- Remove claims that old memory tables exist; distinguish indexed FTS columns from query terms.
- Separate approved retention periods from the pending recurrence step, using the corrected ledger ID from the ledger issue.
- Remove resolved issue names, migration narratives, obsolete comparisons and mechanical inventories.
- Preserve ADR alternatives, approval records, withdrawn records, decisions, invariants and pending approval markers.
- Check terminology, typos, cross-document consistency and the per-file diffs.

## Constraints
- Documents under `docs/` are written in English.
- Follow `skills/DESIGN.md` "Avoid implementation-reference duplication" and "Docs content policy — remove"; do not add file trees, signature tables, location mappings or literal port numbers.
- Do not hand-edit generated reference blocks.

## Acceptance Criteria
- No curated design page contradicts live write operations, `embed_dim` or the current schema.
- Prose keeps purpose, boundaries, decisions and operational cautions, without obsolete narratives.
- ADR-protected evidence is intact.
- Documentation checks have been executed, with commands and exit codes recorded.
- Blocked changes are reported.

## Testing Expectations
Not required: documentation-only. Run `uv run python tools/run_validation_gates.py` and `uv run python tools/check_docs_consistency.py --domain agent`.

## Documentation Impact
The five curated pages above; kind of information: intent, boundaries, constraints, failure behavior, operational cautions, Known Issues, Needs Confirmation items.

## Out of Scope
- Generated reference body and ADR Index blocks (MEM-C06).
- Code changes, config values and ledger edits.
- Deleting governance-protected ADR evidence.

## Dependencies
- Depends on: `issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md`, `issues/20261207-160240_memc002_memory-contract-embedding-dedup.md`, `issues/20261207-160241_memc003_retention-recurrence-ledger.md`; `issues/20261207-160242_memc004_injection-final-payload-safety.md` results where relevant.
- Blocks: `issues/20261207-160244_memc006_memory-docs-gate-regen.md`.
- Re-verify the claims above against current source after the dependencies land.

## Unresolved Questions
- `不明`: the final contract after the dependency issues; some statements may change again (re-verify at execution).
- `不明`: which obsolete narratives are protected by ADR governance; handled by keeping every ADR file untouched (only the five curated pages are edited).
- Confirmed in scope: the wrong `NC-005` citations in `agent_11_01` and `agent_08_01` (the latter is the five-page list's neighbor; it is handed to the owner of `agent_08_01`, outside this issue's five pages).

## AI Implementation Instruction
Edit only the five listed pages. Verify each claim against current code before changing it. Do not delete evidence that governance protects. Report per-file diffs and check results.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-160243
- **Related target files**: the files listed under Target Files or Areas above
