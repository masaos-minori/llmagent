## Goal
- Keep the manifest gate green after the DTO deletion: add `"embed_retry"` and `"embed_workers"` to the ingester contract's `excluded_keys` in `tools/_contract_manifests.py` (`:109-131`) and rewrite the `:91-96` documented-exception comment so it records why the two keys now sit in an exclusion rather than in the DTO (REQ-008).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: the documented-exception comment spans `:91-96`, with `:92-93` stating that `[dedup]` and `[control]` have no `RagPipelineConfig` counterpart and that "use_search/embed_retry/embed_workers are fixed in MCP mode", and `:94-96` stating that `rag_src_dir` is consumed directly rather than through the DTO and that `RagConfigImpl` keys outside `ingester.toml` come from `resolve_rag_config` layering; the rag_pipeline contract spans `:98-104` with `excluded_keys=frozenset({"use_search", "embed_retry", "embed_workers"})` at `:102`; the ingester contract spans `:105-131` with `dto_class="RagConfigImpl"` at `:107` and a 19-entry `excluded_keys` frozenset at `:109-131` that starts with `"rag_src_dir"` at `:111` and contains neither embedding key (row Repository Evidence).
- `config/ingester.toml:53-54` ships `embed_retry = 3` and `embed_workers = 1`; `tools/check_contract_drift.py`'s `_config_dto_drift` (`:214-233`) reports a config key that is neither a DTO field nor excluded, so after seq 07 deletes both fields the checker produces two findings unless this row adds the exclusion (REQ-008, Reason for Modification).
- Baselines recorded before any edit (REQ-001): `uv run python tools/check_contract_drift.py` reports `No drift found`; `uv run pytest tests/tools/test_check_contract_drift.py -q` collects 11 cases; `rg -n "RagConfigImpl" scripts/rag/ingestion` returns no match, the finding behind the Plan's UNK-05.
- No cross-plan `Gated` overlap applies to this file: the Plan's nine recorded overlaps do not include `tools/_contract_manifests.py` (Plan Assumptions, Step 8b).

## Design decisions
- Exclusion rather than contract deletion: `config/ingester.toml` still ships both keys and the ingestion code still reads them from the raw dict (`scripts/rag/ingestion/ingester.py:169-170`), so the honest statement is "a config key with no DTO counterpart", which is exactly what `excluded_keys` records (REQ-008, AC-5).
- The comment rewrite states three facts: the two keys are ingestion-dict keys with no DTO counterpart, `RagConfigImpl` no longer declares them, and the rag_pipeline contract already excluded them at `:102` (REQ-008).
- The contract itself is not deleted, even though after this Plan it pairs only a minority of `RagConfigImpl`'s 23 fields: UNK-05 records keeping it and opening the REQ-016 follow-up issue instead of removing a contract no production code enforces (UNK-05, REQ-016).

## Alternatives considered
- Delete the ingester contract from `CONFIG_DTO_CONTRACTS`: rejected - the Plan's Validation plan requires `check_contract_drift.py` to report `No drift found` with the exclusion in place, and deletion would also remove the pairing of `rag_db_path`, `sqlite_vec_so`, `sqlite_timeout`, `sqlite_busy_timeout_ms`, and `embed_url`, a larger decision the Plan assigns to the follow-up issue (UNK-05, REQ-016).
- Add `excluded_keys` entries only and leave the comment claiming the keys "are fixed in MCP mode": rejected - that sentence describes the MCP pairing this Plan removes, and a stale comment in the file that documents exceptions is the failure mode the repository's stale-claim checks exist for (REQ-008).
- Remove the keys from `config/ingester.toml` instead: rejected - the Issue's Constraints forbid editing `config/`, and `ingestrev005` owns the ingestion-side value questions (Plan Scope Out-of-Scope, UNK-04).

## Implementation
### Target file
`tools/_contract_manifests.py`

### Procedure
1. In the Commit 4 commit, add `"embed_retry"` and `"embed_workers"` to the ingester contract's `excluded_keys` frozenset at `:109-131`, keeping the existing 19 entries and their order, for 21 entries total (REQ-008).
2. Rewrite the `:92-93` clause of the documented-exception comment so it records that `embed_retry` and `embed_workers` are ingestion-dict keys with no `RagConfigImpl` counterpart after this Plan, and that the rag_pipeline contract already excludes them, keeping the `[dedup]`/`[control]` and `rag_src_dir` sentences intact (REQ-008).
3. Leave the rag_pipeline contract (`:98-104`) and its `excluded_keys` at `:102` byte-identical: it already names both keys, which is the precedent the rewritten comment points at (row Repository Evidence).
4. Leave `ConfigDtoContract`'s dataclass definition (`:52`) and every other contract tuple in the module byte-identical: this row adds no contract and no checker logic (REQ-008, Plan Scope Out-of-Scope).
5. Run `uv run python tools/check_contract_drift.py` and `uv run pytest tests/tools/test_check_contract_drift.py -q`, then `uv run python tools/run_validation_gates.py` (Plan Phase 5, Validation plan).

### Method
- Two set entries and one comment rewrite; the proof is the checker's own report rather than a test edit, because the manifest is data the checker reads.

### Details
- The checker logic (`tools/check_contract_drift.py:214-233`) is untouched: exclusions are data, and the Plan's criterion is that no finding is hard-coded in the checker (row Repository Evidence).
- The guard module (seq 15) asserts this exclusion exists, so a later "cleanup" that drops the entries fails a named contract test rather than producing a drift report at deploy time (REQ-014).
- `tools/` is not rsynced by `deploy.sh`, so no deployment artifact changes in this row (Affected areas).

## Compatibility considerations
- Blast radius is low: the file is read by the drift checker and by the guard test, not at runtime (Affected areas).
- The row must land in the same commit as seq 07: without the exclusion, `check_contract_drift.py` reports two findings the moment the DTO fields disappear, and with the exclusion but without the deletion the entries are simply unused (REQ-008).
- `tests/tools/test_check_contract_drift.py` keeps its 11 cases unchanged; the manifest data it reads is what changes (row Related Tests).

## Security considerations
- Keeping the pairing explicit in a documented exclusion means an undisclosed key cannot silently disappear from the contract: an added key with no DTO counterpart still produces a drift finding (REQ-008, AC-5).

## Rollback considerations
- One revert of this row together with seq 07 restores the pre-change state; reverting only the manifest makes `check_contract_drift.py` report the two findings and makes the guard module's exclusion assertion fail, which is the intended coupling (REQ-008, REQ-014).

## Validation plan
- `uv run python tools/check_contract_drift.py` reports `No drift found` after Commit 4, with the ingester contract's `excluded_keys` naming both keys (REQ-008, AC-5, Validation plan).
- `uv run pytest tests/tools/test_check_contract_drift.py -q` collects 11 and is green (Validation plan).
- The guard module case that asserts both keys appear in the ingester entry's `excluded_keys` (seq 15) passes (REQ-014).
- `uv run python tools/run_validation_gates.py` selects and passes the applicable checkers for a `tools/` edit, and `git diff --stat config/` stays empty (AC-2, AC-8).

## Completion criteria
- Both keys appear in the ingester contract's `excluded_keys`, the `:91-96` comment states the three facts REQ-008 lists, the rag_pipeline contract and the checker logic are byte-identical, and `check_contract_drift.py` plus the drift test suite and the guard case are green (REQ-008; AC-5).

## Out of Scope
- The DTO and protocol deletions (seq 06 to seq 08); the rag_pipeline contract at `:98-104`; `tools/check_contract_drift.py`'s checker logic; `config/ingester.toml:53-54`, which stays (Issue Constraints, UNK-04); the nominal `config/ingester.toml` to `RagConfigImpl` contract question REQ-016 names as a follow-up (UNK-05); the MCP `from_dict` default follow-up (REQ-016).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the `No drift found` baseline and the 11-case drift-test collection before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, REQ-008 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Add both keys to the ingester contract's `excluded_keys` in the Commit 4 commit | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Rewrite the `:91-96` documented-exception comment to record the three REQ-008 facts | Completed | 2026-12-16 | 2026-12-16 | REQ-008 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 4 | Run the drift gate, the drift test suite, and the validation gates | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `tools/_contract_manifests.py`
## Execution Result (2026-12-16)
- Verification at HEAD: the ingester contract's `excluded_keys` held 19 entries and the documented-exception comment block above `CONFIG_DTO_CONTRACTS` explained why the ingester entry pairs only a subset; `tools/check_contract_drift.py` pairs manifest keys against the DTO fields, so the procedure's exclusion requirement is the mechanism that keeps the pairing valid after the DTO deletion (UNK-05 keep decision).
- Executed in Commit 4 (ecf433273): both keys are added to `excluded_keys` (19 to 21) after `"rag_db_path",` and the comment is rewritten. `uv run python tools/check_contract_drift.py` reports `No drift found.` and `tests/tools/test_check_contract_drift.py` is green. The resulting nominal pairing (5 paired fields of 23) is filed as `issues/20261216-192752_contract001_nominal-ingester-contract-pairing.md`.
