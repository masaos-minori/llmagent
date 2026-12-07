# Remove legacy memory contracts and harden embedding validation, retrieval fallback and exact dedup

## Priority
High

## Summary
Keep only live Episodic Memory APIs and settings, reject malformed embeddings, distinguish optional vector degradation from DB failures, and make repository/branch-scoped exact dedup independent of a top-k window.

## Background
- Source: consolidated review memo `memo-issue.md` (MEM-C02, covering GOV-H02 and GOV-H03), checked against current source in this session.
- `scripts/agent/config_dataclasses.py` still defines `memory_max_inject_semantic`; `memory_type` is still an argument of the vector KNN path in `scripts/agent/memory/retriever.py`, kept "for the caller shape". Evidence label: `Explicit in code`.
- The legacy names `ConsistencyReport` and `MemoryMaintenanceResult` still appear in several `scripts/` modules (counted by `rg`). Whether each is compatibility-only is `Needs confirmation`.
- `scripts/agent/memory/retriever.py` catches `sqlite3.OperationalError` from KNN and falls back to FTS-only, regardless of the error cause. Evidence label: `Explicit in code`.
- `_find_exact_hash_duplicate` in `scripts/agent/memory/ingestion.py` scans `search_events` with the accessor's default candidate window, so an exact duplicate outside that window is missed. Evidence label: `Explicit in code`.
- No finite-value, boolean or dimension check was found in `scripts/agent/memory/embedding_client.py` by `rg` for `isfinite`, `bool` and `embed_dim`. Evidence label: `Strongly implied by code`; confirm by reading the module.

## Problem
Malformed embeddings can reach vector storage, database defects can be reported as normal FTS fallback, and exact duplicates can be missed when ranking limits hide them. Compatibility-only interfaces add confusion about the live contract.

## Reason for Change
Correctness of stored memory and of dedup depends on this. The files overlap with MEM-C01 (DB reports) and MEM-C05/06 (documentation), so the contract must be settled before the documentation work.

## Implementation Intent
- Reuse the authoritative embedding dimension validation instead of adding parallel logic.
- Narrow the fallback: treat missing optional vector capability as degradation, and schema, SQL or integrity failure as an error.
- Do exact-hash existence checking over the full approved scope, not the default top-k window.
- Define FTS-only versus RRF score semantics explicitly.
- Delete only confirmed compatibility-only interfaces; keep live `embed_dim` and unknown-key fail-closed validation.

## Target Files or Areas
- `scripts/db/models.py`
- `scripts/agent/config_dataclasses.py`
- `scripts/agent/services/config_validators.py`
- `scripts/agent/services/config_field_registry.py`
- `scripts/agent/memory/models.py`, `types.py`, `__init__.py`
- `scripts/agent/memory/embedding_client.py`, `mapper.py`, `ingestion.py`, `retriever.py`, `store.py`, `rrf.py`, `scoring.py`
- Tests under `tests/agent/memory/`
- Read-only: `scripts/db/session_consistency.py`, `scripts/db/recovery_verification.py`, `scripts/agent/memory/write_ops.py`

## Required Changes
- Inventory production callers, serializers and tests of the legacy names and `memory_max_inject_semantic`; delete only confirmed unused ones.
- Coordinate removal of old DB report fields with the MEM-C01 issue, which owns the DB files.
- Reject non-finite values, booleans and wrong dimensions before vector use.
- Replace the broad `OperationalError` fallback with a cause-aware decision.
- Implement an exact-hash lookup over the full repository/branch scope.
- Verify repository/branch filtering against KNN candidate selection (post-KNN scoping can drop eligible hits).
- Add regression tests for malformed embeddings, false negatives, duplicate hashes and DB errors.
- Hand API and setting description changes to MEM-C05 and generated reference updates to MEM-C06.

## Constraints
- A removed config key must stay rejected by unknown-key validation; check the blast radius of the config dataclass change with the `rules/toolchain.md` impact-radius `rg` counts.
- Preserve the approved operational fallback when the vector capability is absent by design.
- The post-KNN scoping claim is `Needs confirmation`; verify it before changing retrieval.

## Acceptance Criteria
- No confirmed unused legacy interface remains, and current callers, serializers and tests pass.
- Invalid embedding responses never reach storage, and DB corruption is not reported as a normal fallback.
- Exact duplicates are detected within the approved scope independently of ranking limits.
- Commands and exit codes of the executed regression tests and documentation checks are recorded.
- Any blocked or unapproved change is reported.

## Testing Expectations
- Unit tests for embedding validation, fallback classification, exact-hash lookup and filtering.
- Regression tests across the existing memory and config tests; run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
API and setting description changes are handed to MEM-C05; generated reference changes to MEM-C06. Do not hand-edit generated blocks.

## Out of Scope
- DB DDL, schema mode and recovery (MEM-C01).
- Retention recurrence step and scheduler (MEM-C03).
- Context budget and injection safety (MEM-C04).
- Creating new service modules.

## Dependencies
- Depends on: `issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md` for the vector-mode contract; the caller inventory can begin in parallel.
- Blocks: `issues/20261207-160243_memc005_memory-design-reconcile.md`, `issues/20261207-160244_memc006_memory-docs-gate-regen.md`.
- Receives config and validator handoff from `issues/20261207-160241_memc003_retention-recurrence-ledger.md` after owner approval.

## Unresolved Questions
- `不明`: whether each legacy name is truly compatibility-only (needs the caller inventory).
- `不明`: whether post-KNN repository/branch scoping actually loses eligible hits.
- `不明`: the approved scope of exact dedup (repository, branch, session).

## AI Implementation Instruction
Keep changes minimal; delete only confirmed unused interfaces. Do not suppress all OperationalError. Do not duplicate dimension validation. Stop and report unclear scope. Report actual commands, outcomes and changed files.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-160240
- **Related target files**: the files listed under Target Files or Areas above
