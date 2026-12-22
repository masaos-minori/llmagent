# Add the Audit Writer process to the Overview topology and deduplicate config isolation text

## Priority
Medium

## Summary
The process Overview does not mention the Audit Writer process, and the per-process configuration isolation rule is stated twice in the same document. Bring the Overview topology in line with the approved architecture.

## Background
Source: `memo-issue.md` (OVR-GOV-06), re-verified on 2026-12-22.
- `docs/01_overview/overview_01_01-arch-process.md`, `overview_01_02-arch-pipelines.md`, `overview_01_03-arch-features.md`, and `overview_00_document-guide.md` contain no Audit Writer reference (the only "audit" hit is the startup security audit). ADR-008 DD-28 names the Audit Writer as the single write owner of `audit.sqlite`; `scripts/audit_store/writer_main.py` and `scripts/agent/audit_event_emitter.py` exist.
- `overview_01_01-arch-process.md` states the config isolation rule near line 74 (reason paragraph) and again near line 84 (Configuration File Isolation Policy).
- The EventBus statement in `overview_02_files.md` (around line 166: no Agent, RAG, or MCP runtime component publishes or subscribes; client modules are used only by unit tests) was checked: no production module under `scripts/agent`, `scripts/mcp_servers`, or `scripts/rag` imports an EventBus client, so that claim stands and must not be changed.

## Problem
A reader of the Overview cannot see that audit evidence has its own writer process and store, and the duplicated isolation text can drift.

## Reason for Change
The Overview is the entry point for new readers; the omission is a documentation structure gap, not a hazard to operators. Do it after the store-recovery wording is settled.

## Implementation Intent
Add the Audit Writer to the process topology as an independent process with IPC clients (Agent and MCP), with a link to ADR-008 and ADR-018 instead of repeating details. Merge the two config isolation passages into one, keeping the fail-closed startup rule and the distinction between `session_vector_enabled` (schema choice) and `memory_embed_enabled`. Do not invent EventBus clients or a direct Agent-to-RAG edge.

## Target Files or Areas
- `docs/01_overview/overview_01_01-arch-process.md`
- `docs/01_overview/overview_02_files.md`
- `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` (evidence)
- `docs/10_adr/adr_02_01_002_platform-config-isolation.md` (link target)
- `scripts/audit_store/writer_main.py`, `scripts/agent/audit_event_emitter.py` (read-only evidence)

## Required Changes
- Verify the Audit Writer process boundary and its clients from code and ADR-018, then add one concise topology entry.
- Consolidate the two config isolation passages into one, linking ADR-002 for rationale.
- Keep runtime call edges separate from start/stop management edges.

## Constraints
- Do not change the EventBus non-use statement; it matches the code search.
- Follow `skills/DESIGN.md` "Avoid implementation-reference duplication" (no config tables repeated from canonical references).
- Docs are written in English.

## Acceptance Criteria
- [ ] The Overview names the Audit Writer as an independent process and links its canonical documents.
- [ ] The config isolation rule appears once in `overview_01_01-arch-process.md`.
- [ ] No unsupported runtime edge is added.
- [ ] Docs structure, quality, consistency, and content-policy checks report no new finding.

## Testing Expectations
Not required (documentation-only). Run `uv run python tools/run_validation_gates.py` after `git add -N` of any new file.

## Documentation Impact
Yes. Process boundaries, ownership, trust boundary between Agent/MCP and the Audit Writer, and config isolation intent.

## Out of Scope
- Recovery wording (see `issues/20261222-113436_overview001_store-recovery-contract-conflict.md`).
- Memory and WAL wording (see `issues/20261222-113439_overview004_overview-memory-wal-accuracy.md`).
- Any code change.

## Dependencies
- Depends on `issues/20261222-113436_overview001_store-recovery-contract-conflict.md` (store ownership wording first).
- Related: `issues/20261222-113439_overview004_overview-memory-wal-accuracy.md` (both edit `overview_01_0x` pages; apply sequentially).

## Unresolved Questions
- Which ADR-018 statements about IPC and trust boundaries may be summarized in the Overview? Unknown until ADR-018 is read during implementation.

## AI Implementation Instruction
Inspect ADR-018 and the Audit Writer code before writing. Keep the added Overview text to a short entry plus links. Do not touch generated guarded blocks.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-113438
- **Related target files**: `docs/01_overview/overview_01_01-arch-process.md`, `docs/01_overview/overview_02_files.md`, `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
