# Merge `memory/types.py` into the embedding client module

## Priority
Low

## Summary
`scripts/agent/memory/types.py` is a small leaf module with one production importer.

## Background
ADR-019 makes a small leaf module a merge candidate when it has exactly one production importer, subject to per-candidate approval. Earlier records counted two importers, before the package re-export surface was removed (`memrev013`).

Verification 2026-12-23: **Confirmed** by `tools/scan_import_graph.py`: `agent.memory.types` fan-in 1 (930 B), so it now meets the ADR-019 rule; `memrev016` recorded fan-in 2 before `memrev013`. ADR-019 has no inventory row for it yet. Many more tests import from `agent.memory.types` than the one originally listed.

## Problem
Only `embedding_client.py` imports `types.py` in production; `ingestion.py` already takes the same names through `embedding_client` (Explicit in code).

## Reason for Change
The embedding outcome types belong to the client that produces them.

## Implementation Intent
Move the two types into `embedding_client.py` and delete `types.py`.

## Target Files or Areas
- `scripts/agent/memory/types.py`
- `scripts/agent/memory/embedding_client.py`
- `registry/manifests/memory_api.yaml`
- `tests/agent/memory/` (`test_memory_types.py`, `test_memory_layer.py`, `test_injection.py`, `test_memory_docs_examples.py`, `test_embedding_client.py`, `test_memory_injection_security.py`)
- `tests/agent/test_capacity_monitor.py`
- `tests/integration/test_rag_llm_integration.py`
- `scripts/agent/memory/__init__.py` (module list docstring)
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

## Required Changes
- Obtain the ADR-019 approval.
- Move the types, update test imports, regenerate the manifest/reference table and add the ADR inventory row.

## Constraints
ADR-019 approval gate; module size limit; behavior-neutral.

## Acceptance Criteria
- `types.py` is gone and no import refers to it.
- Import graph and size checks pass.

## Testing Expectations
Memory tests, the RAG/LLM integration test that imports the type, import-linter, docs checks.

## Documentation Impact
Update the ADR-019 record and generated reference.

## Out of Scope
`enums.py` and `exceptions.py` (several importers).

## Dependencies
N/A: none

## Unresolved Questions
Owner approval for this candidate (Needs confirmation).

## AI Implementation Instruction
Do not execute the merge without recorded approval.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003122
- **Related target files**: `scripts/agent/memory/types.py`, `scripts/agent/memory/embedding_client.py`, `registry/manifests/memory_api.yaml`, `tests/agent/memory/test_memory_types.py`
