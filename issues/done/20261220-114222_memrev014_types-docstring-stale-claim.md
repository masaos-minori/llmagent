# Correct the stale semantic-layer claim in the memory types module docstring

## Priority
Low

## Summary
`scripts/agent/memory/types.py` still describes itself as the data types of the semantic memory layer,
a layer the package no longer contains. The module holds the embedding result types used by the
episodic retrieval path. Correct the docstring to name what the module owns, and record its current
`ADR-019` status rather than proposing a merge.

## Background
- `scripts/agent/memory/types.py:4` states "Data types for the persistent semantic memory layer."
  (Explicit in code)
- The module defines `EmbeddingErrorKind` (`:12-22`) and `EmbeddingResult` (`:25-29`), both used by the
  embedding path: `scripts/agent/memory/embedding_client.py:19` imports them, and the package
  re-exports them (`scripts/agent/memory/__init__.py:35`). (Explicit in code)
- The memory package is the episodic layer: no semantic-layer module is present in
  `scripts/agent/memory/`, no historical config key is defined in `config/agent.toml`, and the open
  uncertainty record `SHARED-003` states that the retired layers are historical record
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`). (Confirmed by repository
  evidence)
- `ADR-019` candidate rule: a leaf module of 2 KB or less in `scripts/agent/` is a merge candidate only
  with exactly one production importer. Re-verified with `tools/scan_import_graph.py` at HEAD
  `65db5dd16`: `agent.memory.types` is 780 B with fan-in 2 — `scripts/agent/memory/embedding_client.py`
  and the package itself. It is therefore not a candidate at the current count, and the ADR already
  lists this package's candidate (`agent/memory/retrieval_helpers.py`) with its own approval gate.
  (Confirmed by repository evidence)

## Problem
The docstring names a layer that no longer exists, so the module's owner and purpose read as a legacy
artifact. The claim is the only place in the package that still describes a semantic layer as current,
and it is what a reader would use to decide whether the module belongs to the retired surface.

## Reason for Change
The wording is the last active description of a retired design in the memory package. Correcting it
keeps the module's responsibility statement consistent with the canonical memory model, and it keeps
the graph evidence separate from the documentation claim: the module's candidate status is decided by
its importer count, not by its docstring.

## Implementation Intent
Rewrite the module docstring to state the current ownership: the embedding result and failure-kind types
shared by the embedding client and the retrieval path. Keep it as a responsibility statement, not a
symbol list. Do not move the module: its count is outside the candidate rule, so any merge decision
belongs to `ADR-019`'s per-candidate approval, and the count that would change that status is recorded
in the package-surface issue as a consequence of removing the package re-export, not as a current fact.

## Target Files or Areas
- `scripts/agent/memory/types.py` (`:1-6` docstring)
- `scripts/agent/memory/__init__.py` (`:15` the sub-module list entry, read only)
- `scripts/agent/memory/embedding_client.py` (`:19`, the only production importer)

## Required Changes
- Replace the semantic-layer wording with the module's current responsibility.
- Do not change any symbol, import, or file placement in this issue.
- Re-run `tools/scan_import_graph.py` for `agent.memory.types` only if the package-surface decision
  lands first, and report the count rather than acting on it.

## Constraints
- `ADR-019` exempts `__init__.py` package-identity files and governs every merge; no merge may be
  executed here without per-candidate owner approval and a passing `uv run lint-imports` run.
- A leaf module with zero production importers is a dead-code review case, not a merge case; this
  module has two importers, so it is neither.
- Documentation must state current behavior only; do not add a historical note about the retired layer.
- The generated reference table (`docs/23_agent/agent_11_04_memory-module-reference-generated.md`) is a
  derived artifact and must not be hand-edited.

## Acceptance Criteria
- The docstring names the types the module owns and no retired layer.
- The `ADR-019` status recorded for this module matches the scan count at the commit the change lands
  in.
- No source behavior changes and the memory suite stays green.

## Testing Expectations
- Documentation consistency check for the memory domain (`tools/check_docs_consistency.py`).
- No behavior test is required: the change is a docstring correction with no observable behavior.
- Existing memory suite must stay green; no new lint or type-check findings.

## Documentation Impact
No documentation content change: the claim is in the source docstring, which is the place to fix. If a
documentation page restates the memory package's module list, it must stay consistent with the corrected
responsibility statement; the generated reference table is re-checked rather than edited.

## Out of Scope
- The package re-export surface and the graph-count consequence, tracked in the package-surface issue.
- Any merge of `types.py`, `enums.py`, or `exceptions.py`.
- The `RetrievalMode` vocabulary decision recorded as an open item for this package.

## Dependencies
- `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule and
  the approval gate.
- `issues/20261220-114221_memrev013_memory-package-all-surface.md`: the graph count of this module
  depends on that decision, so the re-scan must happen after it.

## Unresolved Questions
- Whether `types.py` should be named for the embedding result types it owns or merged into the module
  that consumes it once the package surface decision lands. The decision cannot be taken from the
  current count. (Needs confirmation; `ADR-019` per-candidate approval is required either way)

## AI Implementation Instruction
Change only the docstring wording in `scripts/agent/memory/types.py`. Do not move code, do not merge
files, and do not edit the generated reference table. State the module's current responsibility in one
line and run the memory domain documentation consistency check plus the memory suite.

## Traceability
- **Workflow phase**: `python-code-review` (memory package review, filed through `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-114222
- **Related target files**: `scripts/agent/memory/types.py`, `scripts/agent/memory/__init__.py`,
  `scripts/agent/memory/embedding_client.py`
