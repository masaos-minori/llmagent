## Goal
- Common credential formats are masked before a memory is stored, embedded or injected, while commit hashes and file paths stay readable.

## Priority
High

## Scope
- **In-Scope**: prefixed-token, private-key and access-key patterns in the shared masker; use of the masker by the memory filter; narrowing the generic pattern; masking the text sent to the embedding endpoint for retrieval; tests and documentation.
- **Out-of-Scope**: database encryption, rewriting stored rows, redaction of session message rows, and the LLM request itself.
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD, so no ordering applies. The ltm005 extraction Issue changes the same extractor; implement this Plan first.

## Background
Filed from a review at `fb87250b3`; verified unchanged at the current HEAD by direct calls with synthetic samples:

- Not redacted: a `ghp_` token, an `sk-ant-` key, `password=` and `Bearer` forms, an `AKIA` key id, URL credentials and a PEM private key.
- Redacted although harmless: 40- and 64-character hex hashes, a long source path (`/home/user/...`) and a Java package path.
- The Issue's open question is answered: `secrets_masker.mask_secrets` already covers keyed assignments, `Authorization` and `Bearer`, JWT and URL credentials, but no bare prefixed tokens or private keys, and the memory filter does not call it.

## Problem
Secrets are written to the database, sent to the embedding endpoint and injected into later prompts.

## Reason for Change
The exposure persists beyond the session.

## Implementation Intent
Keep one rule set in `secrets_masker`, have `filter_pii` apply it before the personal-data patterns, and exempt hex hashes and paths from the generic pattern.

## Requirements
- `REQ-001`: `mask_secrets` MUST mask GitHub, Anthropic/OpenAI-style, AWS access key id, Slack and Google API key prefixes, PEM private key blocks, and access-key / secret-key assignments.
- `REQ-002`: `filter_pii` MUST apply `mask_secrets`, so every stored, embedded-from-event and injected memory text passes the shared rules, and MUST report whether and what it redacted.
- `REQ-003`: the generic long-token pattern MUST NOT redact a hex-only run or a path of three or more word-like segments, and MUST keep redacting other runs it matches today.
- `REQ-004`: the retrieval query MUST be masked by `mask_secrets` before it is sent to the embedding endpoint.
- `REQ-005`: the documentation MUST state what is redacted, what is not guaranteed, and that already stored rows are not rewritten.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Modify `SECRET_PATTERNS`: add the prefixed-token, private-key and access/secret-key assignment patterns after the existing ones. | The shared set misses these shapes. | `REQ-001` / `AC-1` | `scripts/agent/secrets_masker.py` `SECRET_PATTERNS`, `mask_secrets`; samples returned unmasked (checked in Step 2) | `tests/agent/test_secrets_masker.py`, `tests/agent/test_diagnostic_store_security.py` | Verified |
| `scripts/agent/memory/snippet_filter.py` | Modify `filter_pii`: call `mask_secrets` first, apply the hex and path exemption to the generic pattern, and return the redacted kinds with the result. | The filter uses only its own patterns. | `REQ-002`, `REQ-003` / `AC-2`, `AC-3` | `scripts/agent/memory/snippet_filter.py:25` `API_KEY`; `filter_pii` (checked in Step 2) | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify: take the event `entities` from the filter result and remove `_redacted_entities`. | It re-runs the raw patterns, so it would record a redaction that did not happen and miss masked secrets. | `REQ-002` / `AC-2` | `scripts/agent/memory/extract.py:145` `_redacted_entities`; `:282` `filter_pii(content)` (checked in Step 3) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify `on_user_prompt`: mask the query before `_embed_client.fetch`; the text search keeps the original query. | The raw query is sent to the embedding endpoint. | `REQ-004` / `AC-4` | `scripts/agent/memory/injection.py` `self._embed_client.fetch(query)` (checked in Step 3) | `tests/agent/memory/test_injection.py` | Verified |
| `tests/agent/test_secrets_masker.py` | Modify: add table-driven synthetic samples and no-op cases, and update the pattern inventory count. | The inventory test pins 14 patterns. | `REQ-001` / `AC-1` | `tests/agent/test_secrets_masker.py:148` `test_pattern_count_matches_inventory` (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_snippet_filter.py` | Modify: update the expected marker of the two keyed-token cases and add hash and path preservation cases. | The keyed form is now masked by the shared rules. | `REQ-002`, `REQ-003` / `AC-2`, `AC-3` | `test_api_key_with_equals_padding`, `test_api_key_without_equals_padding` failed on the prototype (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify: use a non-hex sample for the generic pattern and move the access-key sample out of the known-limit cases. | One case uses a hex-only run and one asserts an `AKIA` id passes through. | `REQ-001`, `REQ-003` / `AC-1`, `AC-3` | `test_api_key_redacted` and `test_filter_pii_does_not_redact_obfuscated_shapes` failed on the prototype (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify: add cases for masked secrets and preserved hashes in stored content, summary and entities. | Persistence-level behaviour needs a pin. | `REQ-002`, `REQ-003` / `AC-2`, `AC-3` | `tests/agent/memory/test_memory_extract.py` `test_secrets_and_personal_data_are_redacted` (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: add a case asserting the embedding call receives the masked query. | No test covers what is sent to the endpoint. | `REQ-004` / `AC-4` | `tests/agent/memory/test_injection.py` `TestStageAtTheCallSite` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the retrieval and injection notes: list what is redacted and what is not guaranteed, and the handling of stored rows. | The page only says PII filtering applies. | `REQ-005` / `AC-5` | `docs/23_agent/agent_11_03_memory-module-reference.md:69` `PII filtering` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify the masked-shape list of the secret masking section. | It enumerates the shapes of the shared set. | `REQ-005` / `AC-5` | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:101` `agent/secrets_masker.py` (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | Embeds `event.content`, which is already filtered; unchanged. | `REQ-002` |
| `scripts/agent/diagnostic_store.py` | `save` refuses content that `detects_secrets` flags without encryption. | `REQ-001` |
| `scripts/agent/repository_context/loader.py` | Rejects a source that `detects_secrets` flags. | `REQ-001` |
| `tests/agent/test_diagnostic_store_security.py` | Guard behaviour over the shared patterns. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): each synthetic sample of the listed formats is masked, and ordinary prose such as a `task-` identifier is unchanged.
- `AC-2` (`REQ-002`): an extracted event built from a message with a `ghp_` token, an `sk-ant-` key, a `password=` assignment and an `AKIA` id holds none of them in content or summary.
- `AC-3` (`REQ-003`): a 40-character commit hash and a long path survive unchanged; an AWS-style secret with slashes is redacted.
- `AC-4` (`REQ-004`): the embedding client receives the masked query.
- `AC-5` (`REQ-005`): the pages describe the behaviour and the documentation gates pass.

## Tests
- `tests/agent/test_secrets_masker.py` (`REQ-001`): one case per format, idempotence, no-op prose; synthetic values only.
- `tests/agent/memory/test_snippet_filter.py` and `tests/agent/memory/test_memory_injection_security.py` (`REQ-002`, `REQ-003`): masked secrets, preserved SHA-1, SHA-256 and paths, AWS-style secret still redacted, `was_filtered` false for unchanged text.
- `tests/agent/memory/test_memory_extract.py` (`REQ-002`, `REQ-003`): stored content, summary, entities.
- `tests/agent/memory/test_injection.py` (`REQ-004`): masked embedding query.

## Documentation Impact
Update the memory module reference and the secret masking section (`REQ-005`).

## Assumptions
- Decision D-1 (stored rows): no automatic or one-off rewrite, because it is irreversible for user data. Stored text is masked again when injected, so old rows stop reaching prompts unredacted. The documentation tells the operator to rotate any credential that was stored, since the database, its backups and already computed embeddings still hold it.
- Decision D-2 (hex runs): a bare hex string is treated as a hash and preserved, even though some API keys are hex. Keyed assignments and prefixed tokens are still masked. The Issue requires commit hashes to survive.
- Decision D-3 (scope of the shared set): the new patterns go into `secrets_masker`, so logs, the diagnostic-store guard and Repository Context screening use them too. They are prefix-anchored, which meets the earlier constraint against broad bare-token matching.
- Decision D-4: a masked keyed value shows `***MASKED***` rather than `[REDACTED_API_KEY]`, because the shared rules run first.- Adversarial verification (2026-12-25): no counter-evidence.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/secrets_masker.py` | Modify | High: every caller of the shared masker | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/memory/snippet_filter.py` | Modify | Medium: extraction and injection | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | Low: one helper | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Low: embedding input only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_secrets_masker.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_snippet_filter.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |

## Design
Path B: more than 3 files and a shared rule set.

- `filter_pii` order: `mask_secrets`, then the personal-data patterns. `was_filtered` is true only when the text changed, so re-filtering masked text reports nothing.
- `FilteredSnippet` gains a `kinds` field with a default; `SECRET` is added when the shared masker changed the text. `PII_PATTERNS` keys are unchanged.
- Generic pattern exemption: hex-only (`[0-9a-f]+` or `[0-9A-F]+`), or at least three `/` segments that each are lower-case/digits or CamelCase words.
- Redaction happens before event creation and chunk splitting, so content, summary, FTS rows and embeddings derive from the masked text.

Verification (prototype on a scratch copy, synthetic samples): all listed credential samples masked; SHA-1, SHA-256, the source path and the Java path preserved. Memory, masker and diagnostic tests: the only failures are the five expectation changes listed in the target rows. No repository document or configuration file matches the new patterns.

Consumer scan: `mask_secrets` / `detects_secrets` callers (diagnostic store, Repository Context loader, log and tool-output paths) keep their contracts and mask more; `filter_pii` is called by `extract.py` and `injection.py` only.

## Implementation steps
1. **Phase 1: Shared rules**
   - [ ] Add the patterns to `scripts/agent/secrets_masker.py` (`REQ-001`).
2. **Phase 2: Memory filter and callers**
   - [ ] Update `scripts/agent/memory/snippet_filter.py` (`REQ-002`, `REQ-003`).
   - [ ] Update `scripts/agent/memory/extract.py` (`REQ-002`) and `scripts/agent/memory/injection.py` (`REQ-004`).
3. **Phase 3: Tests**
   - [ ] Update `tests/agent/test_secrets_masker.py`, `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_extract.py` and `tests/agent/memory/test_injection.py` (`REQ-001`..`REQ-004`).
4. **Phase 4: Documentation**
   - [ ] Update `docs/23_agent/agent_11_03_memory-module-reference.md` and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (`REQ-005`).
5. **Phase 5: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_secrets_masker.py` | Unit | `uv run pytest tests/agent/test_secrets_masker.py tests/agent/test_diagnostic_store_security.py tests/agent/memory` | pass | 508 passed |
| `scripts/agent/` | Unit | `uv run pytest tests/agent` | no new failure against the known baseline | Not run at plan time on the real tree |
| `scripts/agent/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports && uv run bandit -r scripts/agent/memory` | clean | Not run: no source change at plan time |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: wider masking removes harmless text, for example a code annotation after `token:`. → **Mitigation**: the added patterns are prefix- or key-anchored; keyed masking is the behaviour logs already have.
- **Risk**: a secret in an unknown format still passes. → **Mitigation**: the documentation states that redaction is partial.
- **Risk**: old rows truncated in `summary` may keep a cut secret that no pattern matches. → **Mitigation**: rotation guidance in the documentation; no rewrite (D-1).
- **Risk**: the changed text hash of a re-extracted old message creates one redacted event beside the old one. → **Mitigation**: the extraction-position Plan limits re-extraction to once per older session.
- **Risk**: diagnostic saves or Repository Context sources with such tokens are now refused. → **Mitigation**: this is the fail-closed intent of both guards; the error names no content.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared rules | In Progress | — | — |  |
| 2 | Memory filter and callers | In Progress | — | — |  |
| 3 | Tests | In Progress | — | — |  |
| 4 | Documentation | In Progress | — | — |  |
| 5 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123258_01_scripts_agent_secrets_masker.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123258_02_scripts_agent_memory_snippet_filter.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123258_03_scripts_agent_memory_extract.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123258_04_scripts_agent_memory_injection.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123258_10_docs_23_agent_agent_11_03_memory-module-reference.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123258_11_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211821_ltm009_memory-secret-redaction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-095020
- **Evidence revision**: 07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a
- **Related target files**: `scripts/agent/secrets_masker.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/injection.py`, `tests/agent/test_secrets_masker.py`, `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_injection.py`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/secrets_masker.py` | 1 | AC-1 | `tests/agent/test_secrets_masker.py`, `tests/agent/test_diagnostic_store_security.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `scripts/agent/memory/snippet_filter.py` | 2 | AC-2, AC-3 | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `scripts/agent/memory/snippet_filter.py` | 2 | AC-2, AC-3 | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `scripts/agent/memory/extract.py` | 2 | AC-2 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-004 | Problem | `scripts/agent/memory/injection.py` | 2 | AC-4 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/test_secrets_masker.py` | 3 | AC-1 | `tests/agent/test_secrets_masker.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `tests/agent/memory/test_snippet_filter.py` | 3 | AC-2, AC-3 | `tests/agent/memory/test_snippet_filter.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_snippet_filter.py` | 3 | AC-2, AC-3 | `tests/agent/memory/test_snippet_filter.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_injection_security.py` | 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_memory_injection_security.py` | 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-002 | Implementation Intent | `tests/agent/memory/test_memory_extract.py` | 3 | AC-2, AC-3 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `tests/agent/memory/test_memory_extract.py` | 3 | AC-2, AC-3 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-004 | Problem | `tests/agent/memory/test_injection.py` | 3 | AC-4 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_03_memory-module-reference.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123258 -->
