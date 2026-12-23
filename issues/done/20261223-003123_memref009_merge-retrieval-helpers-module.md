# Merge `memory/retrieval_helpers.py` into the retriever

## Priority
Low

## Summary
The listed merge candidate is still unexecuted; obtain approval and merge it or record a rejection.

## Background
ADR-019 records this module as a candidate. `memrev016` re-verified the count and proposed no code change. `memrev009` earlier rejected inlining the two original helpers into the retriever.

Verification 2026-12-23: **Confirmed.** Fan-in 1, 1941 B (limit 2 KB). ADR-019 lists it as an approved *candidate* but states that each merge still needs owner approval; none is recorded.

## Problem
`retriever.py` is the only production importer of the module (Explicit in code).

## Reason for Change
The owner asked for small-file merges to be considered; the candidate needs a final decision.

## Implementation Intent
On approval, move the helpers into `retriever.py` and delete the module; otherwise record the rejection in the ADR inventory.

## Target Files or Areas
- `scripts/agent/memory/retrieval_helpers.py`
- `scripts/agent/memory/retriever.py`
- `tests/agent/memory/test_memory_retriever.py`
- `tests/agent/memory/test_memory_docs_examples.py`
- `tests/agent/test_config_dataclasses.py`
- `scripts/agent/memory/__init__.py` (module list docstring)
- `registry/manifests/memory_api.yaml` and the generated memory reference
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

## Required Changes
- Record approval or rejection.
- On approval: move code, update test imports, manifest and generated reference.

## Constraints
ADR-019 approval gate; module size limit; behavior-neutral.

## Acceptance Criteria
- The candidate has a recorded outcome, and on approval the module no longer exists.

## Testing Expectations
Retriever, docs-example and config tests; import and size checks.

## Documentation Impact
ADR-019 record and generated reference.

## Out of Scope
The RAG-side FTS query and RRF code.

## Dependencies
Do after `issues/20261223-003115_memref001_ingestion-vector-disabled-abort.md` and `issues/20261223-003119_memref005_memory-unused-parameters.md` to avoid conflicting edits in `retriever.py`.

## Unresolved Questions
Owner approval (Needs confirmation).

## AI Implementation Instruction
Do not execute the merge without recorded approval.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003123
- **Related target files**: `scripts/agent/memory/retrieval_helpers.py`, `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/test_config_dataclasses.py`
