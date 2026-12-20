# Correct three stale shipped claims about the memory store and its wiring

## Priority
Medium

## Summary
Three shipped statements contradict live code: `MemoryStore`'s docstring says `embed_dim` has "no retained consumer reads it" while ingestion writes it into every event row; `memory/__init__.py` lists `store` as a "CRUD layer" while it is read accessors only; and the memory module-reference doc says no production construction site exists while `factory.py` builds the memory facade. `check_docs_consistency.py` catches none of these.

## Background
- `scripts/agent/memory/store.py` `MemoryStore.__init__` docstring: "the write path that validated embeddings against it is gone, so no retained consumer reads it." Live consumer: `scripts/agent/memory/ingestion.py` `_persist_event_with_embedding` passes `embed_dim=self._store.embed_dim` into `write_ops.save_event`, and `scripts/agent/factory.py` `_build_memory_services` supplies the dimension from `db.store_protocols.get_embedding_dims()` at construction.
- `scripts/agent/memory/__init__.py` module list: `store : CRUD layer for the canonical episodic tables` — writes live in `write_ops.py`; `MemoryStore` exposes only read accessors (`iter_events`, `search_events`, `get_event`).
- `docs/23_agent/agent_11_03_memory-module-reference.md`: "No production construction site exists in `scripts/` and this page states no wiring" — false since the memrev001 wiring landed in `factory.py`.
- `uv run python tools/check_docs_consistency.py --domain agent` reported "No issues found" with all three claims stale, confirming this is the tool-invisible stale-claim class `rules/tool-gates.md` warns about.

## Problem
The claims mislead exactly where future changes are decided: an implementer trusting "no consumer reads embed_dim" could delete the accessor and break the write path; a reader of the module list mis-assigns write ownership; a reader of the reference doc believes the memory layer is unwired.

## Reason for Change
Stale claims are this repository's named invisible-failure mode; these three are verified false today against live code, and one is inside a doc page the docs gate is supposed to guard.

## Implementation Intent
Fix the three statements to describe current behavior: state `embed_dim`'s live role (write-path provenance recorded per row), relabel `store` in the module list as the read accessor layer, and update `agent_11_03`'s embed_dim paragraph to name the factory construction site and wiring.

## Target Files or Areas
- `scripts/agent/memory/store.py` (docstring)
- `scripts/agent/memory/__init__.py` (module list)
- `docs/23_agent/agent_11_03_memory-module-reference.md`

## Required Changes
- Three corrected statements, verified against `ingestion.py` and `factory.py` behavior.
- `check_docs_consistency` re-run stays clean (it will not catch the fix; correctness is by inspection).

## Constraints
- Doc content policy: state contracts, not per-call plumbing.
- If the generated reference page (`agent_11_04`) re-derives from manifests, regenerate rather than hand-editing generated content.

## Acceptance Criteria
- None of the three stale sentences remains in the changed files.
- `uv run python tools/check_docs_consistency.py` reports no findings.

## Testing Expectations
None (doc/docstring-only). Targeted pytest not required.

## Documentation Impact
This is the documentation change itself, plus two in-code docstrings.

## Out of Scope
Whether `embed_dim` should move out of `MemoryStore` into the ingestion/config owner (a design question; this issue only makes the docs true).

## Dependencies
- `issues/done/20261214-192201_memrev001_resolve-memory-layer-wiring.md` (landed) — the wiring that falsified the "no construction site" claim.
- `rules/tool-gates.md` stale-claim warning — the failure mode this issue clears.

## Unresolved Questions
- None.

## AI Implementation Instruction
Edit only the three claims plus any generated-page regeneration. If a claim turns out accurate on re-reading, report instead of editing.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-022836
- **Related target files**: `scripts/agent/memory/store.py`, `scripts/agent/memory/__init__.py`, `docs/23_agent/agent_11_03_memory-module-reference.md`
