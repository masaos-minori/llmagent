# Decide the nominal ingester.toml-to-RagConfigImpl contract pairing

## Priority
Medium

## Summary
Decide whether to keep, narrow, or remove the `config/ingester.toml` to `RagConfigImpl` entry in `tools/_contract_manifests.py`. After piprev009 removed `embed_retry` and `embed_workers` from `RagConfigImpl`, the entry pairs only five keys, and its `excluded_keys` frozenset now covers 21 of the DTO's 23 fields.

## Background
Filed as the follow-up named in `REQ-016` of `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` (verification finding 19, UNK-05). piprev009 UNK-05 already decided the in-plan option: keep the contract and the new exclusion rather than delete a contract no code enforces, and open this issue for the long-term decision.

## Problem
No production code builds `RagConfigImpl` from `config/ingester.toml`: `rg -n "RagConfigImpl" scripts/rag/ingestion` returns nothing, and `scripts/rag/ingestion/ingester.py:169-173` reads the raw TOML dict (Explicit in code). Measured at HEAD ecf433273 the remaining pairing is only `embed_url`, `rag_db_path`, `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms`; a contract that excludes 21 of 23 DTO fields is a signal that the pairing no longer describes a real DTO construction path.

## Reason for Change
The value the entry still provides is narrow but real: it forces any new `config/ingester.toml` key to be explicitly classified and keeps the five shared keys name-matched against the DTO. Leaving the entry undecided keeps a nominal pairing in a manifest whose other entries all describe real construction paths, and the decision is cheapest now while piprev009's measurement is fresh.

## Implementation Intent
Recommendation: keep the entry as it is. The guard costs nothing, `tools/check_contract_drift.py` stays untouched, and the five-key shared-name check is the only mechanism that flags a rename of `rag_db_path`, `sqlite_vec_so`, or the timeout keys between `config/ingester.toml` and the DTO. Narrowing (Option B) would need new checker logic the manifest design deliberately avoids; removal (Option C) is only acceptable if the owner also gives up the shared-name guard. Present the three options with this measurement and record the owner's decision.

## Target Files or Areas
- `tools/_contract_manifests.py` (`CONFIG_DTO_CONTRACTS`, the `config/ingester.toml` entry)
- `tests/rag/test_removed_rag_config_fields.py` (the exclusion guard, if the entry changes)

## Required Changes
- Re-confirm the measured pairing (five keys) and the 21-entry `excluded_keys` set.
- Record the owner's keep / narrow / remove decision with its rationale.
- On keep: no code change. On removal: delete the entry, then rework `test_ingester_contract_excludes_both_embedding_keys` in `tests/rag/test_removed_rag_config_fields.py`, which pins the exclusion and would fail against a removed entry.

## Constraints
- No `config/*.toml` file and no `RagConfigImpl` field may change.
- `tools/check_contract_drift.py` logic stays untouched (Option B is out of this issue's scope if chosen: it would need its own plan).
- The `config/rag_pipeline_mcp_server.toml` and `config/chunk_splitter.toml` contracts stay byte-identical.

## Acceptance Criteria
1. The decision and its rationale are recorded (issue comment or plan note), citing the measured five-key pairing.
2. `uv run python tools/check_contract_drift.py` passes and `uv run pytest tests/tools/test_check_contract_drift.py -q` is green.
3. If the entry was removed: `tests/rag/test_removed_rag_config_fields.py` was updated in the same change and `uv run pytest tests/rag -m contract -q` is green.

## Testing Expectations
No behavior change on the keep path; run `uv run pytest tests/tools/test_check_contract_drift.py tests/rag -m contract -q` to confirm the gate state. On removal, the guard module and `tests/tools/test_check_contract_drift.py` carry the regression proof.

## Documentation Impact
None required. If the entry is removed, the documented-exception comment block in `tools/_contract_manifests.py` must be updated in the same change so it does not describe a deleted contract.

## Out of Scope
- The other two `CONFIG_DTO_CONTRACTS` entries.
- `tools/check_contract_drift.py` logic and manifest schema changes.
- Any `config/*.toml` or DTO field edit.

## Dependencies
- Source plan: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` (done; filed from its REQ-016).
- `tests/rag/test_removed_rag_config_fields.py` exclusion guard (must be reworked together if the entry is removed).

## Unresolved Questions
- Whether the five shared-key name-match guard is worth keeping for the owner is the decision this issue exists to get; all measurements needed for it are recorded above.

## AI Implementation Instruction
Change nothing before the owner's decision is recorded. On removal, delete the entry and update the guard module and the manifest comment block in one commit; re-run `tools/check_contract_drift.py`, `tests/tools/test_check_contract_drift.py`, and `tests/rag -m contract`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` (REQ-016, UNK-05)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261216-192752
- **Related target files**: `tools/_contract_manifests.py`, `tests/rag/test_removed_rag_config_fields.py`

## Owner Decision (recorded 20261217)
- **Decision**: keep (Option A). No code, config, or test change.
- **Rationale**: the entry still pairs five keys (`embed_url`, `rag_db_path`, `sqlite_vec_so`, `sqlite_timeout`, `sqlite_busy_timeout_ms`) and is the only guard that flags a rename of them between `config/ingester.toml` and `RagConfigImpl`; it forces any new `config/ingester.toml` key to be classified; narrowing needs new checker logic outside this issue's scope.
- **Measurement correction**: `excluded_keys` has 21 entries, but 3 of them (`embed_retry`, `embed_workers`, `rag_src_dir`) are toml-side keys, not DTO fields; of the 23 `RagConfigImpl` fields, 18 are excluded and 5 are paired.
- **Verification**: `tools/check_contract_drift.py` reports no drift; `tests/tools/test_check_contract_drift.py` and `tests/rag/test_removed_rag_config_fields.py` pass. Unrelated pre-existing failure in the same marker run: `tests/rag/test_removed_rag_names.py::test_rag_mcp_package_removed` (DID NOT RAISE ModuleNotFoundError); this issue changes nothing, so it is not addressed here.
- **Plan**: none generated (no implementation work remains on the keep path).
