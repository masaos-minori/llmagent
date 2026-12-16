## Goal
- Delete `embed_retry` and `embed_workers` from the MCP process's only configuration object and rewrite the comment that attributes their values to `resolve_rag_config`: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:72-73` and the `:69-70` comment (REQ-007).

## Scope
**Release unit**: embedding-field surface removal

## Assumptions
- Verified at HEAD 146f02001: `@dataclasses.dataclass(frozen=True)` at `:36` and `class RagPipelineConfig:` at `:37`; `auth_token: str = ""` at `:68`; the comment at `:69-70` reads "# Fixed in MCP mode: search is always on, and the embedding retry and worker counts / # are not MCP settings (they carry the resolve_rag_config defaults)."; `use_search: bool = True` at `:71`, `embed_retry: int = 3` at `:72`, `embed_workers: int = 4` at `:73`; `from_dict` spans `:79-113` and carries no `embed_retry` or `embed_workers` line - it fills `sqlite_timeout` and `sqlite_busy_timeout_ms` through `get_typed(... default=30)` at `:83-85` and `get_typed(... default=30000)` at `:86-88` and ends with `auth_token=get_str(d, "auth_token")` at `:113`; `load()` spans `:116-130` and its validation block `:120-127` runs `RagConfigValidator` before `cls.from_dict(raw_cfg)` (row Repository Evidence, Plan Assumptions).
- The Issue's inherited claim that `from_dict` fills both embedding keys is false at HEAD and the Plan corrects it: the MCP-side edit is the two field declarations plus the comment, with no `from_dict` edit (Plan Assumptions, verification correction).
- `non_secret_view()` and the fingerprint region carry `sqlite_timeout` and `sqlite_busy_timeout_ms` as values and never carry either embedding key, so the posture fingerprint and health payload are unaffected by this deletion (row Repository Evidence, `:150-153`).
- `tools/_contract_manifests.py:102` already lists both keys in the rag_pipeline contract's `excluded_keys`, so no manifest change is needed for this contract - the manifest edit is only for the ingester contract (seq 09, row Repository Evidence).
- Baseline (REQ-001): `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` collects 39 cases; `rg -n "embed_retry|embed_workers" scripts/mcp_servers` returns 2 matches, both in this file.

## Design decisions
- Delete the fields rather than keep them as MCP-local settings: the shipped `config/rag_pipeline_mcp_server.toml` states neither key, the manifest already excludes them for this contract, and keeping them after the protocol drops them would break the parity case at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:243-249`, which iterates `RagConfig.__annotations__` and asserts `hasattr` on the DTO (REQ-007, row Reason for Modification).
- Rewrite the `:69-70` comment instead of deleting it: the sentence "search is always on" is still true and worth keeping, while the clause "they carry the resolve_rag_config defaults" describes a pairing this Plan deletes, so the replacement states that MCP mode fixes search and carries no embedding retry or worker setting (REQ-007).
- `from_dict`'s own `30` and `30000` defaults stay: REQ-016 records the MCP DTO's `from_dict` default restatements as a follow-up shared with the `piprev007` hand-off, and adding a range check here is forbidden by Design decision 5 (REQ-007, REQ-016).

## Alternatives considered
- Import the db-layer constants into `from_dict`'s defaults in this commit: rejected - REQ-016 records that cleanup as a separate follow-up covering all thirteen MCP-side keys, and mixing it into a field-deletion commit widens Commit 4's diff (REQ-016).
- Keep the fields with a comment that they are unused: rejected - a frozen DTO field with no reader still forces the manifest exclusion, the parity test, and every fixture to account for it (REQ-007).
- Add `sqlite_timeout` range validation inside `from_dict`: rejected - Design decision 5 keeps range rules in `RagConfigValidator` and the typed path, and `from_dict` is documented as the no-validation mapping layer (Design decision 5, AC-3).

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`

### Procedure
1. In the Commit 4 commit, delete the `embed_retry: int = 3` and `embed_workers: int = 4` lines, keeping `auth_token`, `use_search`, and the surviving default-carrying fields byte-identical and in order (REQ-007).
2. Rewrite the `:69-70` comment above `use_search` so it states that MCP mode fixes search on and carries no embedding retry or worker setting, removing the clause that attributes values to `resolve_rag_config` (REQ-007).
3. Confirm the `from_dict` mapping body (`:79-113`) needs no edit at all: no embedding line exists to delete, and the `sqlite_timeout`, `sqlite_busy_timeout_ms`, and other `get_typed` fills stay byte-identical (REQ-007, Plan Assumptions).
4. Confirm the `load()` validation block (`:120-127`) is byte-identical: seq 03's map entry is what makes it reject a `sqlite_timeout = 0` payload, and this row adds no validation here (REQ-003, AC-3).
5. Confirm `non_secret_view()` and the fingerprint keys stay byte-identical, so the posture fingerprint input set does not change (row Repository Evidence, AC-5).
6. Run `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q`, `uv run mypy scripts`, and `uv run python tools/check_contract_drift.py` (Plan Phase 5, Validation plan).

### Method
- Two field deletions and one comment rewrite in a frozen dataclass; the executable proof is the parity case and the new no-embedding-field case in seq 14, plus the guard module's `RagPipelineConfig.__dataclass_fields__` assertion in seq 15.

### Details
- Deleting the last two fields keeps the default-ordering rule intact: a frozen dataclass still has no non-default field after a default one, so no field reordering is needed (REQ-007).
- The manifest already excludes both keys for this contract (`tools/_contract_manifests.py:102`), so `check_contract_drift.py` stays green for the rag_pipeline pair without any change in this row (row Repository Evidence).

## Compatibility considerations
- This is the MCP process's only configuration object, also read by the posture fingerprint and the health payload; the fingerprint set is unchanged because it never included either key (Affected areas).
- An operator who today writes `embed_retry` or `embed_workers` into `config/rag_pipeline_mcp_server.toml` will still not fail: the manifest excludes them, `from_dict` ignores unknown keys, and the validator only bounds them when present (`scripts/shared/config_validator.py:34-35`), so the key remains accepted-and-dropped rather than rejected (AC-5, seq 22 documentation).
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py:243-249` fails if this row lands without seq 06, because the protocol would still require both fields while the DTO no longer has them (REQ-007).

## Security considerations
- The MCP config object stops carrying two settings that its own shipped TOML never states and that no MCP code reads, which removes two values from the surface the health payload and posture fingerprint reviewers must reason about (AC-5).
- No change to `load()`'s fail-fast behavior or to the `Secret` handling of `auth_token` (row Repository Evidence).

## Rollback considerations
- Commit 4 reverts this file with seq 06, seq 07, seq 09, seq 14, and seq 15: reverting alone makes the parity case and the guard-module assertion fail, so the coupling is detected by the suite rather than by review (REQ-014).

## Validation plan
- `mcp_servers.rag_pipeline.rag_pipeline_models.RagPipelineConfig.__dataclass_fields__` contains neither name, asserted by seq 15, and seq 14's no-embedding-keys DTO case passes (AC-5).
- `test_the_dto_satisfies_the_rag_config_protocol_and_search_is_on` (`:243-249`) stays green after seq 06 lands, proving protocol and DTO moved together (AC-5, row Related Tests).
- `rg -n "embed_retry|embed_workers" scripts/mcp_servers` returns no match, and `uv run python tools/check_contract_drift.py` reports `No drift found` (AC-5, AC-8).
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -q` green, `uv run mypy scripts` green, and the flipped `sqlite_timeout = 0` case raises naming the key through `load()` (AC-3, AC-8).

## Completion criteria
- Both fields are deleted, the comment no longer attributes values to `resolve_rag_config`, `from_dict`, `load()`, and `non_secret_view()` are byte-identical, the parity and no-embedding-field cases pass, and the MCP suite, mypy, and the contract-drift gate are green (REQ-007; AC-3, AC-5).

## Out of Scope
- The protocol and DTO deletions (seq 06, seq 07); the ingester-contract manifest exclusion (seq 09); the MCP test edits (seq 14); `from_dict`'s `30` and `30000` default restatements, which REQ-016 hands to the follow-up issue with `piprev007`'s hand-off; the `sqlite_timeout = 0` rejection mechanism, which lives in `RagConfigValidator` (seq 03); `config/rag_pipeline_mcp_server.toml`, which ships neither key (Plan Scope Out-of-Scope).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the `rg -n "embed_retry\|embed_workers" scripts/mcp_servers` baseline (2 matches) and the 39-case MCP suite before editing | Completed | 2026-12-16 | 2026-12-16 | REQ-001, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 2 | Delete the two fields and rewrite the `:69-70` comment in the Commit 4 commit with seq 06 and seq 07 | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 3 | Confirm `from_dict`, `load()`, and `non_secret_view()` are byte-identical | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-5 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |
| 4 | Run the MCP model suite, the flipped `sqlite_timeout` case, mypy, and the contract-drift gate | Completed | 2026-12-16 | 2026-12-16 | AC-3, AC-5, AC-8 ; executed in Commit 4 ecf433273; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`
## Execution Result (2026-12-16)
- Verification at HEAD confirmed the DTO carries both keys with defaults and that the module comment block names an embedding setting among the MCP-mode statements; `from_dict` restates code defaults for 13 keys including the two embed keys - the collapse of those restatements is the REQ-016 follow-up already filed as `issues/20261216-173747_mcpdto001_collapse-from-dict-default.md`, so this procedure left `from_dict` untouched.
- Executed in Commit 4 (ecf433273): both fields are deleted and the comment is rewritten to state that MCP mode fixes search on and carries no embedding setting. `tests/mcp_servers/rag_pipeline` collects 244 and is green after the commit.
