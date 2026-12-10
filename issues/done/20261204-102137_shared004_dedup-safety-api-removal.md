# Durable dedup store safety boundary and removal of confirmed-unused compatibility surface

## Priority
High

## Summary
Consolidated issue `SHARED-C04` (original requirement `SHARED-H05`; execution order 4 of 6; depends on `SHARED-C01`). Keep the dedup store's fail-closed safety behavior (owner leases, immutable terminal evidence, store identity, refusal of lost, replaced, legacy-or-unverified and schema-mismatch stores, operator resolution) and remove only compatibility-only entry points and historical or stale narration that a call-site and test review proves unused.

## Background
Source: `memo-issue.md` (Shared Layer consolidated issues). The memo's claims were re-checked against current source; evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: `scripts/shared/mcp_dedup.py` opens a store by classifying its start state; `first_initialization` and `healthy` open, while `lost`, `replaced`, `legacy_or_unverified` and `schema_mismatch` raise a typed `DedupStoreError` and block side-effecting use until `resolve_store()` performs an operator resolution (archive, new generation, logged decision). Terminal rows are immutable and repeats append to the attempt history; lease expiry alone yields `reconciliation_required` and never re-authorizes execution. So the memo is right that legacy-store rejection is an active safety requirement.
- `Verified by test`: `tests/shared/test_mcp_dedup_identity.py` covers the refusal states and `resolve_store`; `tests/shared/test_mcp_dedup.py::test_terminal_rows_are_immutable` and `test_failed_terminal_is_replay_unavailable` cover terminal evidence; cross-process behavior is covered by tests under `tests/integration/`.
- `Explicit in code`: the module family is `scripts/shared/mcp_dedup.py` (store lifecycle and public re-export surface, about 21 KB), `mcp_dedup_ledger.py` (call-ledger state machine), `mcp_dedup_schema.py` (canonical DDL and state vocabularies), `mcp_dedup_config.py` (pure validation of an injected `[dedup]` mapping), plus `mcp_dedup_rows.py`, `mcp_dedup_claim.py` and `mcp_dedup_metrics.py`, which the memo does not list as edit targets.
- Memo claims corrected or narrowed:
  - "old config discovery": `Verified by test` that it is already gone. `tests/mcp_servers/test_config_isolation_import.py` pins that the former loader names (`load_dedup_config`, `get_dedup_config`, `clear_dedup_config_cache`) are not exported by the façade and not referenced under `scripts/mcp_servers/`. What remains is stale prose: the `mcp_dedup.py` module docstring still says the config file is located through `resolve_config_dir` and parsed once per process, while the same docstring and `open_dedup_store()` state that the store performs no config discovery and keeps no cache. The docstring also names the module size gate as 24576 B, but the current gate default is 32768 B (`tools/check_module_size.py`).
  - "unused re-exports": only partly confirmed. `__all__` is pinned for the metrics names by `tests/shared/test_mcp_dedup_metrics.py::TestFacadeReExport`, and the façade also re-exports private names that have callers: `_CANONICAL_DDL` is imported by `tools/check_db_separation.py` and `tests/db/test_schema_validation_per_database.py`, `_USER_VERSION` by tests, `_INSTALL_MARKER_NAME` has no caller outside the module family (it is defined in `scripts/shared/mcp_dedup_schema.py` and used by `scripts/shared/mcp_dedup.py`; `scripts/audit_store/identity.py` defines its own constant of the same name, so it is not a caller; correction of the first draft). `tools/generate_reference_table.py` reads `_USER_VERSION` from `scripts/shared/mcp_dedup_schema.py` by AST (`DEDUP_SCHEMA_SRC`), so that name and file location are a tool contract independent of the façade re-export. Other imported private names (for example the store-meta and attempt-history schema constants and the two validation-range constants) show no caller outside the module family in a first search and are candidates only.
  - Historical identifiers (`REQ-` numbers, issue-series prefixes) remain in code comments and docstrings of the module family, and `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` is the owning design document.
- Re-verification (2026-12-06, memo unchanged): the fail-closed states, the stale docstring statements (config discovery, 24576 B versus the 32768 B gate), the `_CANONICAL_DDL` caller in `tools/check_db_separation.py` and the module sizes hold. Commit 1d90c0ded (2026-12-04) changed two lines of `tools/check_db_separation.py` and renamed ADR-008; re-read the tool before relying on the line numbers above.

## Problem
The dedup store is an independent persistence and replay safety boundary, but its public façade mixes the current API, private names kept for tools and tests, possibly unused re-exports and stale or contradictory prose. Removing the wrong item could break a current caller or weaken a safety refusal, while leaving the stale prose misleads readers about config discovery and the size gate.

## Reason for Change
The safety behavior must stay intact while the surrounding surface is made accurate; doing it after `SHARED-C01` keeps configuration ownership and error-text rules consistent. No incident is cited; the change reduces drift risk around a high-impact boundary, which is why the priority stays High.

## Implementation Intent
Classify every re-export and compatibility entry point as current API, compatibility-only or safety refusal, with caller and test evidence. Delete only compatibility-only paths after call-site and test review; keep fail-closed legacy-store detection and reconciliation requirements untouched. Update the design to describe authority, failure and recovery boundaries rather than historical implementation narration, and correct the stale statements named in Background.

## Target Files or Areas
Primary files to edit (this issue is their only owner):

- `scripts/shared/mcp_dedup.py`
- `scripts/shared/mcp_dedup_ledger.py`
- `scripts/shared/mcp_dedup_schema.py`
- `scripts/shared/mcp_dedup_config.py`
- `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`

Read-only evidence (not edit targets): approved ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, which owns the dedup store as a disposable cache and the archive-and-recreate rule), `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_metrics.py`, callers (`scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/health_response.py`, `scripts/shared/execution_snapshot.py`, `tools/check_db_separation.py`) and the tests under `tests/shared/`, `tests/mcp_servers/`, `tests/db/` and `tests/integration/`. A needed change in a read-only file is recorded as a handoff to its owner, not made here.

## Required Changes
- Trace imports of the public re-exports and any remaining config-discovery references.
- Classify each re-export and entry point as current API, compatibility-only or safety refusal, citing callers and tests.
- Delete only compatibility-only paths after call-site and test review; keep names that tools or tests import, or move those importers to a stable public name only inside this issue's owned files.
- Verify lost, replaced, legacy-or-unverified and schema-mismatch behavior and the operator resolution path with tests.
- Correct the stale docstring statements (config discovery and module size gate) and remove historical implementation narration from code comments and the design document.
- Update the design to authority, failure and recovery boundaries.

## Constraints
- Fail-closed legacy-store detection, store identity checks and reconciliation requirements must stay; no safety refusal is removed as "legacy cleanup".
- The store remains a disposable cache under ADR-008 (no backup, no migration); no approved ADR text is changed here.
- Private names imported by `tools/check_db_separation.py` or tests are current callers; keep them or migrate those callers in an owned file.
- `tools/generate_reference_table.py` reads `_USER_VERSION` from `scripts/shared/mcp_dedup_schema.py` by AST; renaming it or moving it out of that file breaks the generated-reference check, so it stays there unless the tool's owner is handed the change.
- Documentation changes follow `skills/DESIGN.md` Docs content policy: no implementation-location mapping, signature tables, field tables or port numbers.
- The change must respect the scripts module size gate (default 32768 B) and the import-layer contract (`shared` is a leaf).

## Acceptance Criteria
- No current caller (scripts, tools, tests) is broken.
- Lost, replaced, legacy-or-unverified and schema-mismatch stores remain rejected, and operator resolution still works.
- Every removed re-export or entry point has recorded evidence that it had no caller and no safety role; old-only APIs and historical prose are removed.
- The `mcp_dedup.py` docstring no longer contradicts the inject-only configuration contract or cites an outdated size gate.
- The design document states authority, failure and recovery boundaries and contains no obsolete issue names, dates or resolved alternatives unless required for active behavior.
- Any implementation versus design conflict is reported separately, and no unrelated file or generated block is hand-edited.

## Testing Expectations
- Run `tests/shared/test_mcp_dedup*.py`, `tests/tools/test_generate_reference_table.py`, `tests/tools/test_check_db_separation.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/mcp_servers/test_call_state_api.py`, `tests/db/test_schema_validation_per_database.py` and the cross-process tests under `tests/integration/`; add a regression test for any re-export that is removed.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit`, the import-layer check, `uv run python tools/check_module_size.py`, `uv run python tools/check_db_separation.py` and `uv run python tools/generate_reference_table.py --check`.
- `uv run python tools/run_validation_gates.py` for the touched documentation; report exact commands and any blocked check.

## Documentation Impact
`docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` must describe the dedup store's authority, fail-closed start states, operator resolution and recovery boundary as intent and constraints, and drop historical narration and mechanical lists; Needs Confirmation items stay registered per the governance rules.

## Out of Scope
- Changing ADR-008 or any approved ADR, the call-state contract, or the audit store design.
- The intent-before-dispatch work and the audit emission migration, which have their own plans.
- Editing `mcp_dedup_rows.py`, `mcp_dedup_claim.py`, `mcp_dedup_metrics.py` or the callers (read-only here).
- Weakening or removing any safety refusal.
- Generated or aggregate documents (owned by `SHARED-C06`).

## Dependencies
- Depends on: `issues/20261204-102136_shared001_config-isolation-secret-safety.md` (configuration ownership and secret-safe error text settle first). Order: `SHARED-C01` before this issue.
- Blocks: `issues/20261204-102137_shared006_shared-docs-cleanup.md`.
- Overlap: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` names `scripts/shared/mcp_dedup*.py` as a target area, and `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` is its draft plan (it describes the dedup ledger and schema but has no target row for them today); re-read the files and agree one owner per file before either lands.
- Related: `issues/20261201-182230_auditsql005_audit-ops-recovery-query.md` mentions the dedup modules only as capacity-metric evidence; no edit conflict is expected.

## Unresolved Questions
- `不明` (Needs confirmation): which of the façade's remaining private re-exports (store-meta and attempt-history schema constants, fingerprint and range constants) have no caller outside the module family (including `_INSTALL_MARKER_NAME`, where the first search found none); a complete usage search is required before deleting any.
- `不明` (Needs confirmation): whether the `uv run`-only and deployed binaries import any dedup name through a path the tests do not cover (for example the launcher template).
- `不明` (Needs confirmation): whether the size of `scripts/shared/mcp_dedup.py` after the change stays inside the 32768 B gate (about 21 KB today, so only growth matters).
- Assumption: ADR-008 (renamed to `adr_02_05_008_db-seven-sqlite-store-separation.md`) is unchanged by this issue; the memo's old file name is stale.

## AI Implementation Instruction
Edit only the primary files listed above. Do not touch read-only dependencies or approved ADRs; record a handoff instead. Preserve every fail-closed state and the operator resolution path. Delete an item only after a complete caller and test search shows it is compatibility-only; keep anything imported by a tool or test unless you migrate that caller inside an owned file. Keep changes minimal and public behavior unchanged. Stop and report an open question rather than guessing, and report implementation versus design conflicts separately. Run the targeted tests, module-size and documentation gates and report exact results.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-102137
- **Related target files**: `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_ledger.py`, `scripts/shared/mcp_dedup_schema.py`, `scripts/shared/mcp_dedup_config.py`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`
