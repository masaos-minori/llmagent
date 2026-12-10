## Goal
- State which names of the durable dedup store's public facade are load-bearing, remove only the entries a complete consumer search proves unused, and make the remaining public surface and the family docstrings agree with what the code actually does, so that the fail-closed safety boundary is not weakened while the surrounding surface stops misleading readers.

## Priority
High

## Scope
- **In-Scope**: `__all__` and the top-level import block of `scripts/shared/mcp_dedup.py`; the module docstrings of `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_schema.py`, `scripts/shared/mcp_dedup_config.py` and `scripts/shared/mcp_dedup_ledger.py`; the requirement-style identifiers in the comments of those four files; the facade-surface and vocabulary-membership pins in `tests/shared/test_mcp_dedup.py` and `tests/shared/test_mcp_dedup_identity.py`; the canonical-source pointer and the health-state statement in the shared documentation page this issue owns.
- **Out-of-Scope**: approved ADRs, the call-state contract, and the audit store design; `scripts/shared/mcp_dedup_rows.py`, `scripts/shared/mcp_dedup_claim.py`, `scripts/shared/mcp_dedup_metrics.py`, `scripts/shared/mcp_call_state_contract.py` and every caller, which are read-only here; `scripts/mcp_servers/dedup_gate.py`; `tools/` and `deploy/` files; the aggregate and generated documents; any safety refusal. A needed change in a read-only file is recorded as a handoff to its owner.
- **Dependencies**: one ordering dependency, already satisfied, and one forward order this Plan blocks.
  - **Depends on**: `issues/done/20261210-143845_shared001_config-isolation-secret-safety.md` | phase all | the issue's stated order keeps configuration ownership and the error-text rule settled before this Plan restates the inject-only configuration contract in the family docstrings; no target file is shared. The dependency is satisfied: that Plan is Frozen.

## Background
The dedup store is an independent persistence and replay safety boundary: its start-state classification decides whether a store may be used at all, terminal rows are immutable evidence, and a lost, replaced, legacy-or-unverified, schema-mismatch or identity-mismatch store is refused until an operator resolves it. Its facade mixes three different kinds of name — the current API, private names kept because a tool or a test reads them, and entries that a call-site and test search shows are imported for nothing — plus docstring prose that contradicts the module's own contract and cites a size-gate value the tool no longer uses.

The evidence behind this Plan was verified at HEAD `7e51d963b` with `tools/scan_reexport_usage.py`, `tools/scan_change_consumers.py`, `tools/sweep_history_comments.py --dry-run`, `tools/check_module_size.py`, `tools/generate_reference_table.py --check`, `tools/check_db_separation.py`, `radon`, `vulture`, `bandit` and `diff-cover`, and with a read of `deploy/` for consumers a Python-only search cannot see.

## Problem
Removing the wrong name can break a current caller or weaken a safety refusal; leaving the stale prose in place misleads a reader about configuration discovery and about the size gate that caused the module split. The two failure directions have opposite safeguards, so the change needs a per-name classification with caller and test evidence rather than a bulk cleanup.

## Reason for Change
The safety behavior is already in place and tested; what is unstable is the surface around it. Eight `__all__` entries have no consumer anywhere in `scripts/`, `tests/`, `tools/` or `deploy/`, so they are carried only by the facade's own listing, and the docstrings state two facts that the code contradicts. This is the issue's own contribution to the drift risk around a high-impact boundary; no incident is cited.

## Implementation Intent
Classify every facade entry with a complete consumer search, act only on the class the search proves, and pin the result. Names with a consumer stay. Names with no consumer are removed as entries together with the import that carried them. The state vocabularies are not removed: they are the definitions the store's contract names, and they become load-bearing through a test that asserts membership between a vocabulary and the values its producer returns. Stale factual claims in the family docstrings are corrected, and requirement-style identifiers are removed by the repository's sweep tool, which never touches the protected docstring header line. Documentation stays at the level of authority and boundaries, with a pointer to the page that owns the dedup contract instead of a list of names.

## Requirements
- `REQ-001`: Classify every facade entry as current API, consumer-kept private name, or no-consumer re-export using `tools/scan_reexport_usage.py` over `scripts/`, `tests/` and `tools/` plus a separate read of `deploy/`, and record every candidate in `Design` as a target row, a reference row or `not affected: {reason}`.
- `REQ-002`: Remove only the eight no-consumer `__all__` entries and the top-level imports that carry them; no entry with a consumer, no name the facade body uses, and no private name is removed.
- `REQ-003`: Keep every name a tool, a test or the shell entry point reads through the facade, including the private names read by `tools/check_db_separation.py` and `tests/db/test_schema_validation_per_database.py`, and keep the names the facade body itself uses.
- `REQ-004`: Keep the three state vocabularies as definitions in `scripts/shared/mcp_dedup_schema.py`, the named owner, and make them load-bearing by testing membership between each vocabulary and the values the producer that owns that vocabulary returns.
- `REQ-005`: The fail-closed start states, the fingerprint reopen gate, terminal-row immutability, lease-expiry reconciliation and the operator resolution path are unchanged; every existing pin keeps passing.
- `REQ-006`: `__all__` describes the facade's actual public surface: every entry resolves as a module attribute, and every entry has a recorded consumer. The removal is pinned by a regression test, and the existing pin that the former loader names are not exported keeps passing.
- `REQ-007`: Correct the stale factual claims in the family docstrings — the module-size gate value, and the sentence that says the config file is located through `resolve_config_dir` and parsed once per process while the same docstring states no discovery and no cache.
- `REQ-008`: Remove the requirement-style identifiers from the docstrings and comments of the four owned files using `tools/sweep_history_comments.py`, and record the `mcpdl` prefix as a handoff because that tool's identifier list does not cover it.
- `REQ-009`: Documentation: report that the page the issue names contains no dedup section, so its expectation cannot be met as written; the owned page gains a canonical-source pointer to the page that owns the dedup contract, gains no symbol list, and its health-state statement is corrected per the handoff received from `issue-to-plan` shared003.
- `REQ-010`: Every file this Plan does not own is recorded as a handoff to its owner; no generated or aggregate block is hand-edited.
- `REQ-011`: The module-size gate stays satisfied and the import-layer contract is respected: `scripts/shared/mcp_dedup.py` is 21035 B against the tool's 32768 B default, and `shared` remains a leaf layer.
- `REQ-012`: Validate the change with the targeted tests, the full suite, the static gates, the module-size and db-separation checks, the generated-reference check, the documentation gates and `diff-cover`, and report exact commands and results.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once `Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream `plan-to-implementation-procedure` document MUST reference file paths only from this table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | modify | Remove the eight `__all__` entries with zero consumers and the top-level imports that carry them; state in the docstring that the listed surface is the consumer-based public surface, correct the size-gate value, and remove the sentence that contradicts the inject-only configuration contract | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`, `REQ-007`, `REQ-008`, `REQ-011`; AC-01, AC-02, AC-03, AC-04, AC-06, AC-09, AC-11 | `scripts/shared/mcp_dedup.py:18-19`, `scripts/shared/mcp_dedup.py:22`, `scripts/shared/mcp_dedup.py:30-32`, `scripts/shared/mcp_dedup.py:47-94`, `scripts/shared/mcp_dedup.py:98-128`; `tools/check_module_size.py:43`; `tools/scan_reexport_usage.py` scan of `scripts/shared/mcp_dedup.py` at HEAD `7e51d963b` | `tests/shared/test_mcp_dedup.py` | Verified |
| `scripts/shared/mcp_dedup_schema.py` | modify | Correct the size-gate value in the docstring and state the consumer-based re-export rule; the three state vocabularies stay as definitions in this owning module | `REQ-004`, `REQ-007`; AC-05, AC-06 | `scripts/shared/mcp_dedup_schema.py:1-7`, `scripts/shared/mcp_dedup_schema.py:13-35`, `scripts/shared/mcp_dedup_schema.py:42-43`, `scripts/shared/mcp_dedup_schema.py:45-46`; `tools/generate_reference_table.py:628` | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `scripts/shared/mcp_dedup_config.py` | modify | Remove the `REQ-` tokens from the docstrings and comments and correct the size-gate value; `DEFAULT_PENDING_TIMEOUT_MINUTES` stays because this module's own defaults table uses it | `REQ-002`, `REQ-003`, `REQ-007`, `REQ-008`; AC-03, AC-06, AC-07 | `scripts/shared/mcp_dedup_config.py:1-10`, `scripts/shared/mcp_dedup_config.py:28`, `scripts/shared/mcp_dedup_config.py:41`; `tools/sweep_history_comments.py --dry-run` reports 10 lines for this file | `tests/shared/test_mcp_dedup_config.py` | Verified |
| `scripts/shared/mcp_dedup_ledger.py` | modify | Remove the `REQ-` tokens from the docstrings and comments and correct the size-gate value; no behavior change | `REQ-007`, `REQ-008`; AC-06, AC-07 | `scripts/shared/mcp_dedup_ledger.py:1-8`, `scripts/shared/mcp_dedup_ledger.py:48`, `scripts/shared/mcp_dedup_ledger.py:65-71`, `scripts/shared/mcp_dedup_ledger.py:116`; `tools/sweep_history_comments.py --dry-run` reports 11 lines for this file | `tests/shared/test_mcp_dedup.py` | Verified |
| `tests/shared/test_mcp_dedup.py` | modify | Add the facade-surface regression test for the eight removed names and the parity check that every remaining entry resolves as a module attribute, plus the vocabulary-membership pins for the values each vocabulary governs | `REQ-004`, `REQ-005`, `REQ-006`, `REQ-012`; AC-04, AC-05, AC-07, AC-11 | `tests/shared/test_mcp_dedup.py:36`, `tests/shared/test_mcp_dedup.py:144`, `tests/shared/test_mcp_dedup.py:153`, `tests/shared/test_mcp_dedup.py:317`; `tests/db/test_db_public_api.py:38-45` (the existing parity pattern) | `tests/shared/test_mcp_dedup.py` | Verified |
| `tests/shared/test_mcp_dedup_identity.py` | modify | Add the start-state membership pin through the existing refusal fixtures, so `START_STATES` is asserted rather than narrated | `REQ-004`, `REQ-005`; AC-05, AC-07 | `tests/shared/test_mcp_dedup_identity.py` (refusal-state and `resolve_store` pins), `scripts/shared/mcp_dedup.py:212`, `scripts/shared/mcp_dedup.py:250`, `scripts/shared/mcp_dedup.py:450` | `tests/shared/test_mcp_dedup_identity.py` | Verified |
| `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | modify | Correct the health-state statement received as a handoff, and add a canonical-source pointer to the page that owns the dedup contract; no symbol list, no mechanical inventory | `REQ-009`, `REQ-010`; AC-08, AC-10 | `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md:19-27`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md:43-49`; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:63-66` | N/A: documentation row; documentation gates in `Validation plan` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same one-file-per-row discipline as `Implementation Target Files` above — no directories, glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_dedup_rows.py` | Defines `AcquisitionResult`, `StoredResult`, `classify_result` and `classify_interrupted`, the names whose `__all__` entries are candidates, and the prose that names `ACQUISITION_STATES` | `REQ-001`, `REQ-002`, `REQ-004`; `scripts/shared/mcp_dedup.py` row |
| `scripts/shared/mcp_dedup_claim.py` | The producer of the acquisition statuses that `ACQUISITION_STATES` governs | `REQ-004`; `scripts/shared/mcp_dedup_schema.py` row |
| `scripts/shared/mcp_dedup_metrics.py` | Defines the names pinned by `tests/shared/test_mcp_dedup_metrics.py::TestFacadeReExport`, which stay in `__all__` | `REQ-006`; `scripts/shared/mcp_dedup.py` row |
| `scripts/shared/mcp_call_state_contract.py` | Owns `RESULT_CLASSES`, the vocabulary that governs the result classes `classify_result()` returns, which is not `ACQUISITION_STATES` | `REQ-004`; `tests/shared/test_mcp_dedup.py` row |
| `scripts/mcp_servers/dedup_gate.py` | A consumer of three facade names and a family-adjacent file whose docstring repeats the stale size-gate claim; its docstring is a handoff to its owner | `REQ-007`, `REQ-010` |
| `scripts/mcp_servers/control_api.py` | Consumer of the current API through the facade; no removed name is read here | `REQ-001` |
| `scripts/mcp_servers/dispatch.py` | Consumer of `DedupStoreError` and the safety taxonomy through the facade | `REQ-001` |
| `scripts/mcp_servers/health_response.py` | Consumer of `collect_dedup_metrics`, which has consumers and stays | `REQ-001` |
| `scripts/shared/execution_snapshot.py` | Consumer of `read_store_identity`, the store-identity read, through the facade | `REQ-001` |
| `tools/check_db_separation.py` | Reads `_CANONICAL_DDL` through the facade, so that import stays; the tool is not edited here | `REQ-003` |
| `tools/generate_reference_table.py` | Reads `_USER_VERSION` from `scripts/shared/mcp_dedup_schema.py` by AST, a contract independent of the facade entry | `REQ-003`, `REQ-012` |
| `tools/check_module_size.py` | The current gate default, `DEFAULT_LIMIT = 32768`, that the corrected docstring must state | `REQ-007`, `REQ-011` |
| `tools/sweep_history_comments.py` | The tool that removes `REQ-` tokens from the four owned files; its `PROVENANCE_PREFIXES` and identifier list decide what it will not remove | `REQ-008`; `scripts/shared/mcp_dedup_schema.py` row |
| `tools/scan_reexport_usage.py` | The committed planning aid that produced the per-name consumer classification this Plan acts on | `REQ-001` |
| `tests/db/test_schema_validation_per_database.py` | Imports private facade names (`_CANONICAL_DDL`, `_USER_VERSION`, `_INDEXES`) that stay; pins the per-database schema check | `REQ-003` |
| `tests/deploy/test_init_db_schema_gate.py` | Imports `_USER_VERSION` directly from `scripts/shared/mcp_dedup_schema.py`, the pattern the new membership test follows | `REQ-003`, `REQ-004` |
| `tests/mcp_servers/test_config_isolation_import.py` | Pins that the former loader names are not exported through the facade; this pin must keep passing after the removal | `REQ-006` |
| `tests/shared/test_mcp_dedup_metrics.py` | Pins two facade entries through `TestFacadeReExport`; those names have consumers and stay | `REQ-006` |
| `tests/shared/test_mcp_dedup_concurrency.py` | Cross-process pins for the safety behavior that must not change | `REQ-005` |
| `tests/tools/test_check_db_separation.py` | Pins the tool's per-database separation check, which reads `_CANONICAL_DDL` through the facade; run unchanged | `REQ-003`, `REQ-012` |
| `tests/tools/test_generate_reference_table.py` | Pins the generated-reference contract that reads `_USER_VERSION` from `scripts/shared/mcp_dedup_schema.py` by AST; run unchanged | `REQ-003`, `REQ-012` |
| `deploy/init_db.sh` | The only non-Python consumer of the family: it imports `open_dedup_store`, `DedupStoreError`, `load_dedup_section`, `_INSTALL_MARKER_NAME` and `_USER_VERSION` through an embedded Python block, none of which is a removed name | `REQ-001`, `UNK-02` |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | The page that owns the dedup contract, including the family split and the state-vocabulary ownership this Plan points to | `REQ-009` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | The approved ADR that keeps the store a disposable cache with the archive-and-recreate rule; read only, never edited | `REQ-005`, Assumption |

## Acceptance Criteria
- AC-01 (`REQ-001`): every facade name has a recorded classification with its consumer evidence, and no name is acted on without it.
- AC-02 (`REQ-002`): exactly the eight names `ACQUISITION_STATES`, `AcquisitionResult`, `DEFAULT_PENDING_TIMEOUT_MINUTES`, `RESULT_PREVIEW_CHARS`, `START_STATES`, `StoredResult`, `TERMINAL_STATES` and `classify_result` are removed from `__all__` together with their imports; every other entry is unchanged.
- AC-03 (`REQ-003`): the imports read by `tools/check_db_separation.py`, `tests/db/test_schema_validation_per_database.py` and `deploy/init_db.sh` still resolve, and `RESULT_MAX_CHARS`, `DEFAULT_LEASE_SECONDS` and `DEFAULT_MAX_ATTEMPTS` are not removed.
- AC-04 (`REQ-006`): no current caller, tool, test or shell entry point is broken; the full suite passes.
- AC-05 (`REQ-004`): the three vocabularies are asserted by a membership test that maps each vocabulary to its producer, and `scripts/shared/mcp_dedup_schema.py` stays the definition owner.
- AC-06 (`REQ-007`): the family docstrings state the tool's current gate value and no longer contain a config-discovery statement that contradicts the inject-only contract.
- AC-07 (`REQ-005`): the lost, replaced, legacy-or-unverified, schema-mismatch and identity-mismatch refusals, and `resolve_store`, still behave as before, and the existing pins pass unchanged.
- AC-08 (`REQ-009`): the implementation-versus-design conflict about which page owns the dedup design statement is reported separately, and the owned page contains no symbol list.
- AC-09 (`REQ-011`): `tools/check_module_size.py` reports no finding for `scripts/shared/mcp_dedup.py` at the default limit, with no baseline entry added.
- AC-10 (`REQ-009`, `REQ-010`): the documentation gates pass for the touched page, and every file outside this Plan's ownership is recorded as a handoff.
- AC-11 (`REQ-012`): the targeted tests, the static gates, the module-size check, the db-separation check, the generated-reference check and `diff-cover` are run and reported with exact results.

## Tests
- `REQ-002`, `REQ-006`: `tests/shared/test_mcp_dedup.py` — the eight removed names are no longer `__all__` entries and are not importable through the facade, and every remaining entry resolves as a module attribute; the existing pins at `tests/shared/test_mcp_dedup.py:36` and `tests/shared/test_mcp_dedup.py:317` keep passing.
- `REQ-004`: `tests/shared/test_mcp_dedup.py` — each result class `classify_result()` returns is a member of `RESULT_CLASSES`; each acquisition status the claim path returns is a member of `ACQUISITION_STATES`; each terminal row status the ledger writes is a member of `TERMINAL_STATES`; the `pending` value `classify_interrupted()` can return is asserted outside every vocabulary rather than folded into one.
- `REQ-004`, `REQ-005`: `tests/shared/test_mcp_dedup_identity.py` — each start state the identity classifier returns through the existing refusal fixtures is a member of `START_STATES`, including the healthy path and the first-initialization path.
- `REQ-003`: `tests/db/test_schema_validation_per_database.py` and `tests/deploy/test_init_db_schema_gate.py` — the private-name imports through the facade and the direct schema-module import both keep resolving, unchanged.
- `REQ-006`: `tests/mcp_servers/test_config_isolation_import.py` — the pin that the former loader names are not exported keeps passing.
- `REQ-005`: `tests/shared/test_mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_mcp_dedup_concurrency.py` — terminal immutability, `test_failed_terminal_is_replay_unavailable`, the refusal states, `resolve_store` and the cross-process behavior pins are unchanged.
- `REQ-008`: `tests/tools/test_sweep_history_comments.py` — run unchanged; the sweep is comment-only, so no test assertion changes.
- `REQ-012`: the full suite plus `tools/check_module_size.py`, `tools/check_db_separation.py`, `tools/generate_reference_table.py --check`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_consistency.py --domain shared` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`.

## Documentation Impact
Target doc named through `docs/00_index.md` "Document References by Task" → Shared infra spec row: `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` is the shared-layer page this issue owns. Driven by `REQ-009`. The issue's expectation cannot be met as written: that page contains no dedup section at all, so there is no stale dedup statement in it to correct, and the design statement the issue describes already exists in the page that owns the dedup contract, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, which is accurate at HEAD. The change is therefore a canonical-source pointer from the owned page to that owner, plus the health-state correction received as a handoff from the shared execution-contract plan. No symbol list, signature table, file tree or implementation-location mapping is added, per `skills/DESIGN.md` Docs content policy; the corrected size-gate fact lives in the code docstrings, not in a document. `Needs confirmation` items stay registered per `docs/00_governance/governance_03_issue-and-uncertainty-management.md`. The canonical-sources registry entry for the dedup contract is a handoff to the documentation owner.

## Assumptions
- The repository is single-author for every row in `Affected areas`, so the bus factor is 1 for each; no reviewer handoff is assumed.
- `deploy/` is shell-only and no launcher template exists, so the only non-Python consumer path is the embedded Python block in `deploy/init_db.sh`.
- ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) is not changed by this Plan; the memo's older file name is stale, as the issue states.
- `tools/check_db_separation.py` and `tests/db/test_schema_validation_per_database.py` continue to read private names through the facade, so those imports stay in `scripts/shared/mcp_dedup.py`.
- Text-based consumer search cannot see a name reached through a mock, a config key, a dynamic attribute or a string; the full suite is the backstop for that gap.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | `tools/sweep_history_comments.py` does not remove `mcpdl005`, because its identifier list covers `REQ-<number>` and the prefixes in `PROVENANCE_PREFIXES` only; two occurrences remain in the family after the sweep | The tool's identifier list does not include `mcpdl`, and the tool is not owned by this Plan | Recommended option: run the sweep for the `REQ-` tokens, and hand the `mcpdl` prefix to the tool's owner to add to its identifier list; do not hand-edit the sweep result | False |
| UNK-02 | Whether a deployed binary or the `uv run` path reaches a dedup name through a route a text scan cannot see | No dynamic or string-based reference is detectable by `grep`; `deploy/` has no launcher template, only shell scripts | Recommended option: read `deploy/init_db.sh` as evidence (done: it imports five names, none removed) and rely on the full suite in Phase 5 | False |
| UNK-03 | Whether the private names with no consumer outside the family should be dropped from the facade import block | None remains: all five (`_ATTEMPT_HISTORY_SCHEMA`, `_STORE_META_SCHEMA`, `_SCHEMA_FINGERPRINT`, `_LEASE_SECONDS_RANGE`, `_MAX_ATTEMPTS_RANGE`) are used inside the facade body and are not `__all__` entries | Recommended option: keep them; the facade body uses them, so removing them changes the module's own behavior, not only its listing | False |
| UNK-04 | No vocabulary covers the `pending` row state that `classify_interrupted()` can return, so a parity test as the issue phrases it cannot assert membership for that value | The vocabularies name acquisition statuses, terminal states and start states; `pending` belongs to none | Recommended option: assert membership only for the values each vocabulary governs and report the `pending` gap to the contract owner instead of extending a vocabulary here | False |
| UNK-05 | Which document owns the dedup design statement: the issue names the shared caching page, which has no dedup content, while the contract's content lives in the DB area's dedup page and `config/documentation_canonical_sources.toml` registers no dedup entry | The registry has no `dedup` row, and `docs/00_index.md` has no task row naming either page for the facade surface | Recommended option: report as an implementation-versus-design conflict, add the pointer in the owned page, and leave the registry entry to the documentation owner | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns. The `File` column here MUST be a subset of `Implementation Target Files`' rows — this table analyzes change-impact risk for those same files; it is not a separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | Modify | High (100% single author); grimp fan-in 6, fan-out 7: 6 production importers, 21 test files. The change is the listing plus the imports that carry it, so the radius is the consumers that read names through the facade, including `tools/check_db_separation.py:191` and `deploy/init_db.sh:154`, which a `scripts/`-only scan cannot see | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup_schema.py` | Modify | High; grimp fan-in 2, fan-out 0: `mcp_dedup.py` and `mcp_dedup_rows.py`, plus `tests/deploy/test_init_db_schema_gate.py`. The vocabularies stay, so the radius is docstring text only; the AST contract `tools/generate_reference_table.py` has on this file is unaffected by a comment change | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup_config.py` | Modify | High; grimp fan-in 3, fan-out 1 (`shared.config_errors`): `execution_snapshot.py`, `mcp_dedup.py`, `mcp_dedup_metrics.py`, and 3 test files. Comment-only change, no contract change, so the radius is the readers of the docstring | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/shared/mcp_dedup_ledger.py` | Modify | High; grimp fan-in 3, fan-out 4 and part of the recorded import cycle through `mcp_dedup.py`: `mcp_dedup.py`, `mcp_dedup_metrics.py`, `mcp_dedup_rows.py`, 1 test file. Comment-only change, so no cycle or import edge changes | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup.py` | Modify | Low; a test row, and the file that carries the existing pins the new tests must not disturb | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup_identity.py` | Modify | Low; a test row, asserted through the existing refusal fixtures | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | Modify | Medium; a documentation file, single owner, reached by `docs/00_index.md` and the documentation gates rather than by an import graph edge | 0 | High (100% single author) | not applicable (rsynced) |

- **Step 3a citation verification (20261211).** `uv run python tools/check_plan_citations.py` resolves every cited `path:LINE` in this Plan (exit 0, 44 citations). Freshness: `git diff --name-only 7e51d963b..21ba64110` over the seven target files and over `tools/check_module_size.py`, `tools/sweep_history_comments.py` and `tools/scan_reexport_usage.py` is empty, so every cited line position still resolves at the current HEAD. Re-verified at HEAD: `__all__` holds 29 entries; each of the eight names appears only inside the import block (`scripts/shared/mcp_dedup.py:58`, `:70`, `:75`, `:77`, `:88`, `:90`, `:91`, `:92`) and the listing (`:99-122`), with no use in the facade body; a search over `scripts/` (outside the family), `tests/`, `tools/` and `deploy/` reports no consumer for any of the eight. `DEFAULT_PENDING_TIMEOUT_MINUTES`'s only near-match outside the family is the distinct module-private `_DEFAULT_PENDING_TIMEOUT_MINUTES` at `scripts/agent/workflow/workflow_engine.py:42`, which is not a consumer. `DEFAULT_LIMIT = 32768` is confirmed at `tools/check_module_size.py:43` and `scripts/shared/mcp_dedup.py` measures 21035 B. The stale `24576 B` sentence also occurs in two read-only family files the `Design` sentence does not name — `scripts/shared/mcp_dedup_rows.py:5` and `scripts/shared/mcp_dedup_claim.py:7` — and `scripts/mcp_servers/mdq/mdq_models_audit.py:9` states that value as history at the evidence revision; per `REQ-010` all three are recorded as handoffs to their owners beside the `scripts/mcp_servers/dedup_gate.py:7` handoff. `tools/sweep_history_comments.py --dry-run` now reports 12 removed content lines in `scripts/shared/mcp_dedup.py`, 10 in `scripts/shared/mcp_dedup_config.py`, 11 in `scripts/shared/mcp_dedup_ledger.py` and none in `scripts/shared/mcp_dedup_schema.py`; the `Design` figures (13, 10, 11) count that tool's diff header line for the first file, and the decision to review `--dry-run` before applying the sweep is unchanged. The owned page contains no occurrence of "dedup", so the issue's expectation cannot be met as written, and the `UNKNOWN` statements are at `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md:21` and `:27`; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:63-66` owns the dedup contract, the family split and the vocabulary ownership. `deploy/init_db.sh:151-155` imports `DedupStoreError`, `open_dedup_store`, `load_dedup_section`, `_INSTALL_MARKER_NAME` and `_USER_VERSION`, none of which this Plan removes; `tools/check_db_separation.py:191` reads `_CANONICAL_DDL` through the facade; `scripts/shared/mcp_dedup_rows.py:160` uses `RESULT_PREVIEW_CHARS`; `scripts/shared/mcp_dedup_config.py:28` and `:41` keep `DEFAULT_PENDING_TIMEOUT_MINUTES` in that module's own defaults table. Existing pins are confirmed at `tests/shared/test_mcp_dedup.py:36` (`_USER_VERSION` read through the facade), `tests/shared/test_mcp_dedup_metrics.py:226-227` (two metrics names in `__all__`) and `tests/mcp_servers/test_config_isolation_import.py:366-378` (three former loader names are not exported); none asserts a name this Plan removes. `tools/check_plan_target_rows.py` lists `tests/shared/test_mcp_dedup_identity.py` as a companion only because its own `Related Tests` cell names itself: no other row names it, and the row carries a design decision of its own (the `START_STATES` membership pin asserted through the refusal fixtures, imported from the schema module), so under `skills/plan-to-implementation-procedure/SKILL.md` Core Execution Rules conditions (2) and (3) it is not a companion and this cycle generates one document per row.

## Design

### Name classification and the action taken on each class

The scan (`tools/scan_reexport_usage.py`, `--include-imported`, the family excluded as the owning scope) reports 47 names for `scripts/shared/mcp_dedup.py`: 29 `__all__` entries and 18 names imported but not listed. The classification is the basis for every row below.

- Current API — an entry with consumers outside the owning module. `CONTROL_ERROR_CODES` (11), `CallStateView` (4), `DEFAULT_DB_PATH` (2), `DEFAULT_RETENTION_DAYS` (3), `DedupLeaseConflict` (24), `DedupRow` (2), `DedupStore` (134), `DedupStoreConfig` (68), `DedupStoreError` (27), `METRICS_SCHEMA_VERSION` (5), `RECONCILE_OUTCOMES` (10), `RESULT_CLASSES` (9), `RESULT_MAX_CHARS` (1), `classify_interrupted` (4), `collect_dedup_metrics` (16), `load_dedup_section` (31), `open_dedup_store` (29), `read_store_identity` (5), `resolve_store` (6). Not affected: every entry has a named consumer.
- Body-used by the facade itself — `DEFAULT_LEASE_SECONDS` and `DEFAULT_MAX_ATTEMPTS`, which have no outside consumer but are used in the facade's own default handling, and `open_dedup_store`, `read_store_identity`, `resolve_store`, `DedupStore`, `DedupStoreConfig`, `DedupStoreError`. Not affected: removing them would change the module's behavior, not its listing.
- Private names kept for a tool or a test — `_CANONICAL_DDL` (`tools/check_db_separation.py:191`, `tests/db/test_schema_validation_per_database.py:42`), `_USER_VERSION` (11 consumers, including `tools/generate_reference_table.py` reading it by AST from `scripts/shared/mcp_dedup_schema.py`), `_INDEXES` (test), `_INSTALL_MARKER_NAME` (`deploy/init_db.sh:154`; the occurrence at `scripts/audit_store/identity.py:46` is that file's own definition, not a consumer, confirming the issue's correction), `_config_fingerprint` (6, test-only). Not affected: these are current callers, so the imports stay. They are not `__all__` entries, so nothing is removed from the listing.
- Zero-consumer private names — `_ATTEMPT_HISTORY_SCHEMA`, `_STORE_META_SCHEMA`, `_SCHEMA_FINGERPRINT`, `_LEASE_SECONDS_RANGE`, `_MAX_ATTEMPTS_RANGE`. Not affected: each is used inside the facade body (`UNK-03`), so the scan's zero-consumer count does not make them removable.
- No-consumer entries — the eight this Plan removes: `ACQUISITION_STATES`, `AcquisitionResult`, `DEFAULT_PENDING_TIMEOUT_MINUTES`, `RESULT_PREVIEW_CHARS`, `START_STATES`, `StoredResult`, `TERMINAL_STATES`, `classify_result`. Their definitions stay in the owning family modules, where they are used inside the module: `DEFAULT_PENDING_TIMEOUT_MINUTES` by the config module's own defaults table, `RESULT_PREVIEW_CHARS` by `scripts/shared/mcp_dedup_rows.py:160`, `AcquisitionResult` and `StoredResult` by the claim and finalize paths, `classify_result` by `_cap_result`. Only the facade entry and the import that carries it are removed.

The removal decision is therefore about the facade's listing, not about the definitions: `__all__` should describe the facade's actual public surface, and a name nobody imports cannot be part of that surface. The state vocabularies are the exception the issue itself names, and the recommended option is to keep them as definitions in the owning module and make them load-bearing through a contract test rather than delete them.

### Vocabulary membership, with the producer mapping corrected

The issue's suggested parity test does not hold as phrased. `classify_result()` returns `complete` and `redacted_preview`, which are members of `RESULT_CLASSES` in `scripts/shared/mcp_call_state_contract.py`, not of `ACQUISITION_STATES`; `ACQUISITION_STATES` governs `AcquisitionResult.status`, produced by the claim path. `classify_interrupted()` returns the row's status unchanged for a non-pending row, `"interrupted"` for an expired lease, and `"pending"` for a live lease; `pending` is in no vocabulary (`UNK-04`). The test therefore asserts membership per producer:

- `RESULT_CLASSES` against the result classes `classify_result()` returns.
- `ACQUISITION_STATES` against the statuses the claim path returns.
- `TERMINAL_STATES` against the terminal row statuses the ledger writes.
- `START_STATES` against the states the identity classifier returns through the existing refusal fixtures.

Membership is asserted by importing from `scripts/shared/mcp_dedup_schema.py` directly, the pattern `tests/deploy/test_init_db_schema_gate.py:41` already uses, because after the removal these names are no longer reachable through the facade.

### Surface parity pin

There is no `__all__` parity test for the shared facade today; the only parity test in the repository is `tests/db/test_db_public_api.py:38-45` for the db package. The new pin mirrors that pattern: every entry in the facade's `__all__` must resolve as a module attribute, which catches a listing whose import was removed. The existing pins that constrain the change are `tests/shared/test_mcp_dedup_metrics.py:226-227` (two metrics names), `tests/mcp_servers/test_config_isolation_import.py` (the former loader names are not exported), and `tests/db/test_schema_validation_per_database.py:42-44` (private names read through the facade). None of them asserts a name this Plan removes.

### Predictable fallout

- Module size: `scripts/shared/mcp_dedup.py` is 21035 B against `tools/check_module_size.py`'s `DEFAULT_LIMIT = 32768`; the change only shrinks it, so the gate stays satisfied (`UNK-03` in the issue is answered, no baseline entry is added). The seven family docstrings that cite `24576 B` are the stale claim, including `scripts/mcp_servers/dedup_gate.py`, which is a handoff.
- Tool inventory: `tools/TOOL_DESCRIPTIONS.md` needs no row; `tools/scan_reexport_usage.py` is already registered and gains no change.
- Generated blocks: `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD, and no generated block lists facade names, so nothing is regenerated by hand.
- Pinned counts: no test asserts the number of `__all__` entries.
- Static baseline at HEAD: `uv run ruff --select F401` on the family passes; `vulture --min-confidence 80` reports nothing; `radon cc` is A on `scripts/shared/mcp_dedup_schema.py`, average A (3.85) on `scripts/shared/mcp_dedup_ledger.py` with B (10) on `load_dedup_section`, and C (17) on `resolve_store` in `scripts/shared/mcp_dedup.py` only; `bandit -lll` reports no finding in the family (one Low `B101` at `scripts/shared/mcp_dedup.py:385`); `uv run lint-imports` reports 10 contracts kept with `shared-is-leaf` KEPT.
- Coverage baseline: `scripts/shared/mcp_dedup_schema.py` 1.0, `scripts/shared/mcp_dedup_config.py` 0.9773, `scripts/shared/mcp_dedup_rows.py` 0.9441, `scripts/shared/mcp_dedup.py` 0.9343, `scripts/shared/mcp_dedup_ledger.py` 0.9167. `diff-cover` reports no covered line in the diff at HEAD, so the gate applies to the new test lines only; the change itself adds no executable branch.
- Historical identifiers: `tools/sweep_history_comments.py --dry-run` reports 13 lines in `scripts/shared/mcp_dedup.py`, 11 in `scripts/shared/mcp_dedup_ledger.py` and 10 in `scripts/shared/mcp_dedup_config.py`; it reports nothing for `scripts/shared/mcp_dedup_schema.py`, whose stale paragraph is a factual correction, not a provenance note, so that paragraph is reworded by hand. The tool never touches the protected docstring header line.

### Handoffs

- `scripts/mcp_servers/dedup_gate.py:7` repeats the `24576 B` gate claim: handoff to its owner.
- `scripts/shared/mcp_dedup_rows.py:5` and `scripts/shared/mcp_dedup_claim.py:7` repeat the same gate claim in read-only family files (confirmed at HEAD by the Step 3a note above): handoff to each file's owner. `scripts/mcp_servers/mdq/mdq_models_audit.py:9` states the same value as history at the evidence revision: handoff to its owner.
- `config/documentation_canonical_sources.toml` has no dedup entry for the contract this Plan points to: handoff to the documentation owner (`UNK-05`).
- `tools/sweep_history_comments.py` identifier list for `mcpdl`: handoff to the tool's owner (`UNK-01`).
- The `pending` state gap in the vocabularies: handoff to the call-state contract owner (`UNK-04`).

## Implementation steps

1. **Phase 1: Facade surface**
   - [ ] Remove the eight zero-consumer entries and their top-level imports from `scripts/shared/mcp_dedup.py`, and restate the docstring's public-surface sentence as the consumer-based surface (REQ-001, REQ-002, REQ-006; `scripts/shared/mcp_dedup.py` row)
   - [ ] Correct the size-gate value and remove the config-discovery sentence that contradicts the inject-only contract in the same docstring (REQ-007; `scripts/shared/mcp_dedup.py` row)

2. **Phase 2: Family docstrings**
   - [ ] `scripts/shared/mcp_dedup_schema.py` — correct the gate value and state the consumer-based re-export rule; keep the three vocabularies as definitions in this owner (REQ-004, REQ-007; `scripts/shared/mcp_dedup_schema.py` row)
   - [ ] `scripts/shared/mcp_dedup_config.py` — apply `tools/sweep_history_comments.py` and correct the gate value; keep `DEFAULT_PENDING_TIMEOUT_MINUTES` (REQ-003, REQ-007, REQ-008; `scripts/shared/mcp_dedup_config.py` row)
   - [ ] `scripts/shared/mcp_dedup_ledger.py` — apply `tools/sweep_history_comments.py` and correct the gate value; no behavior change (REQ-007, REQ-008; `scripts/shared/mcp_dedup_ledger.py` row)

3. **Phase 3: Pins**
   - [ ] `tests/shared/test_mcp_dedup.py` — the removal regression pin, the `__all__` parity pin, and the per-producer membership pins for `RESULT_CLASSES`, `ACQUISITION_STATES` and `TERMINAL_STATES` (REQ-004, REQ-006; `tests/shared/test_mcp_dedup.py` row)
   - [ ] `tests/shared/test_mcp_dedup_identity.py` — start-state membership through the existing refusal fixtures (REQ-004, REQ-005; `tests/shared/test_mcp_dedup_identity.py` row)

4. **Phase 4: Documentation**
   - [ ] `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` — the health-state correction received as a handoff and the canonical-source pointer to the dedup contract's owner, with no symbol list (REQ-009; `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` row)
   - [ ] Record the four handoffs and the implementation-versus-design conflict, and edit no file outside this Plan's rows (REQ-010, AC-08)

5. **Phase 5: Verification**
   - [ ] Deployment check: every target is rsynced by `deploy/deploy.sh`; no `cp` line is added or removed, so no `deploy.sh` change is required (`rules/skill-runtime.md` Change-impact table; `deploy/init_db.sh` is re-read to confirm its five imports are unaffected)
   - [ ] Run the targeted tests, then the full suite, `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `uv run python tools/check_db_separation.py`, `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py`; report exact results and any blocked check (REQ-011, AC-09, AC-11)
   - [ ] Run `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` and report the result against the recorded baselines (REQ-012, AC-11)

### Release units
**Unit**: facade surface and its pins | **Phases**: 1, 3 | **Reason**: the pin that asserts the eight names are no longer exported cannot pass until Phase 1 removes them, so Phase 3 cannot be validated alone; Phase 1 alone cannot show that the removal is pinned rather than assumed.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/mcp_dedup.py` | unit | `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_config_isolation_import.py` | passes; the eight entries are gone, every remaining entry resolves, the metrics pins and the not-exported pin keep passing |
| `scripts/shared/mcp_dedup_schema.py` | unit | `uv run pytest tests/deploy/test_init_db_schema_gate.py tests/db/test_schema_validation_per_database.py` | passes; `_USER_VERSION` and `_INSTALL_MARKER_NAME` still resolve, the vocabularies are asserted by the membership test |
| `scripts/shared/mcp_dedup_config.py` | unit | `uv run pytest tests/shared/test_mcp_dedup_config.py` | passes; the defaults table and the fail-closed value validation are unchanged |
| `scripts/shared/mcp_dedup_ledger.py` | unit | `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_concurrency.py` | passes; terminal immutability and the reconciliation pins are unchanged |
| `tests/shared/test_mcp_dedup.py` | unit | `uv run pytest tests/shared/test_mcp_dedup.py` | passes; existing pins unchanged, new pins added |
| `tests/shared/test_mcp_dedup_identity.py` | unit | `uv run pytest tests/shared/test_mcp_dedup_identity.py` | passes; every start state is a member of `START_STATES` |
| `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | documentation gate | `uv run python tools/run_validation_gates.py` and `uv run python tools/check_docs_consistency.py --domain shared` | no finding; content policy reports no implementation-detail content in the page |
| consumer set | integration | `uv run pytest tests/mcp_servers/ tests/db/ tests/tools/` plus the `tools/scan_change_consumers.py` candidates for the eight removed names | no regression; no consumer exists for a removed name, which is what the scan recorded |
| full suite | integration | `uv run pytest` | no regression beyond the new pins |
| every target | static | `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` | clean; `ruff --select F401` stays clean after the import removal, bandit stays at the recorded baseline |
| import layer | architectural | `uv run lint-imports` | 10 contracts kept, `shared-is-leaf` KEPT |
| module size | gate | `uv run python tools/check_module_size.py` | no finding for `scripts/shared/mcp_dedup.py` at the 32768 B default |
| coverage | gate | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | the new test lines are covered; the removed lines are not counted |
| test quality | per `rules/toolchain.md` | `uv run python tools/check_docstrings.py` after touching `scripts/` | no new finding |

## Risks
- **Risk**: a name reached through a mock, a config key, a dynamic attribute or a string is invisible to a text scan, so a removal breaks a hidden consumer → **Mitigation**: `deploy/` is read separately, `tests/deploy/test_init_db_schema_gate.py` and `tools/generate_reference_table.py` are read as the tool contracts, and the full suite in Phase 5 is the backstop (`UNK-02`).
- **Risk**: the vocabularies are treated as dead and deleted, which would remove the definitions the contract names → **Mitigation**: no vocabulary is deleted; the definitions stay in `scripts/shared/mcp_dedup_schema.py` and a membership test makes them load-bearing (`REQ-004`, AC-05).
- **Risk**: the membership test as the issue phrases it fails, because `classify_result()` returns values governed by `RESULT_CLASSES` and `classify_interrupted()` can return `pending` → **Mitigation**: the producer mapping is corrected in `Design`, and the `pending` gap is reported to the contract owner instead of extending a vocabulary here (`UNK-04`).
- **Risk**: removing a private import breaks `tools/check_db_separation.py` or a test that reads it through the facade → **Mitigation**: no private import is removed; each is a recorded current caller (`REQ-003`, AC-03).
- **Risk**: the sweep tool rewrites a docstring paragraph that carries an active constraint, or cannot remove the `mcpdl` identifier → **Mitigation**: the tool is comment-only and never touches the protected header line; `--dry-run` output is reviewed before applying, and the `mcpdl` case is a handoff (`UNK-01`).
- **Risk**: the documentation row is written as a list of the facade's names, which the content policy forbids → **Mitigation**: the row adds only a canonical-source pointer and the health-state correction, and the documentation gates in Phase 5 verify the page (`REQ-009`, AC-08).
- **Risk**: the consumer scan reports `_INSTALL_MARKER_NAME` as having five consumers, one of which is a same-name definition in another module → **Mitigation**: the definition at `scripts/audit_store/identity.py:46` is read and excluded, matching the issue's correction; the name is not removed.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: facade surface | Completed | — | 20261211-035528 |  |
| 2 | Phase 2: family docstrings | Completed | — | 20261211-035528 |  |
| 3 | Phase 3: pins | Completed | — | 20261211-035528 |  |
| 4 | Phase 4: documentation | Completed | — | 20261211-035528 |  |
| 5 | Phase 5: verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-012253_01_scripts_shared_mcp_dedup.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-012253_02_scripts_shared_mcp_dedup_schema.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-012253_03_scripts_shared_mcp_dedup_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-012253_04_scripts_shared_mcp_dedup_ledger.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-012253_05_tests_shared_test_mcp_dedup.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-012253_06_tests_shared_test_mcp_dedup_identity.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-012253_07_docs_40_shared_shared_03_04_runtime_and_execution-caching-and-reference.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-165341
- **Evidence revision**: 7e51d963bdd150c539d7889bbaae091e40094216
- **Related target files**: `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_schema.py`, `scripts/shared/mcp_dedup_config.py`, `scripts/shared/mcp_dedup_ledger.py`, `tests/shared/test_mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`

### Requirement Traceability
Canonical column format: see `templates/requirement-traceability.md`.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` (classify each re-export with caller and test evidence) and `Unresolved Questions` (the complete usage search required before deleting any); per-name scan recorded in `Design` | `scripts/shared/mcp_dedup.py` | 1 | AC-01, AC-02, AC-03 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` (delete only compatibility-only paths after call-site and test review); scan of `scripts/shared/mcp_dedup.py` at HEAD `7e51d963b`, `scripts/shared/mcp_dedup.py:98-128` | `scripts/shared/mcp_dedup.py` | 1 | AC-02, AC-04, AC-06 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Background`, `scripts/shared/mcp_dedup_config.py:41` (the config module's own defaults table uses `DEFAULT_PENDING_TIMEOUT_MINUTES`) | `scripts/shared/mcp_dedup_config.py` | 2 | AC-03, AC-06 | `tests/shared/test_mcp_dedup_config.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` (a private name imported by a tool or a test is a current caller); `tools/check_db_separation.py:191`, `tests/db/test_schema_validation_per_database.py:42-44`, `deploy/init_db.sh:154` | `scripts/shared/mcp_dedup.py` | 1 | AC-03 | `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Background` (`mcp_dedup_schema.py` owns the canonical DDL and the state vocabularies); `scripts/shared/mcp_dedup_schema.py:13-35`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:63-66` | `scripts/shared/mcp_dedup_schema.py` | 2 | AC-05, AC-06 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Testing Expectations` (add a regression test for a removed re-export); the producer mapping corrected in `Design`, `scripts/shared/mcp_call_state_contract.py:18-25`, `scripts/shared/mcp_dedup_rows.py:148-170` | `tests/shared/test_mcp_dedup.py` | 3 | AC-04, AC-05 | `tests/shared/test_mcp_dedup.py` | Derived from confirmed evidence |
| REQ-004 | `Design` (start-state membership asserted through the existing refusal fixtures); `scripts/shared/mcp_dedup.py:212`, `scripts/shared/mcp_dedup.py:250` | `tests/shared/test_mcp_dedup_identity.py` | 3 | AC-05, AC-07 | `tests/shared/test_mcp_dedup_identity.py` | Confirmed by repository evidence |
| REQ-005 | Issue `Constraints` (no safety refusal is removed as legacy cleanup); `Verified by test` at `tests/shared/test_mcp_dedup.py:144`, `tests/shared/test_mcp_dedup.py:153` | `tests/shared/test_mcp_dedup.py` | 3 | AC-07 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-005 | Issue `Background` (`Verified by test`: the refusal states and `resolve_store`); `scripts/shared/mcp_dedup.py:450` | `tests/shared/test_mcp_dedup_identity.py` | 3 | AC-07 | `tests/shared/test_mcp_dedup_identity.py` | Confirmed by repository evidence |
| REQ-006 | Issue `Acceptance Criteria` (every removed entry has recorded no-caller evidence) and `Testing Expectations`; `tests/mcp_servers/test_config_isolation_import.py`, `tests/shared/test_mcp_dedup_metrics.py:226-227` | `scripts/shared/mcp_dedup.py` | 1 | AC-02, AC-04, AC-06 | `tests/mcp_servers/test_config_isolation_import.py` | Confirmed by repository evidence |
| REQ-006 | `Design` Surface parity pin; `tests/db/test_db_public_api.py:38-45` is the only parity pattern in the repository and no shared-facade parity test exists today | `tests/shared/test_mcp_dedup.py` | 3 | AC-04, AC-06 | `tests/shared/test_mcp_dedup.py` | Derived from confirmed evidence |
| REQ-007 | Issue `Background` (the config-discovery sentence contradicts the inject-only contract, and `24576 B` versus `tools/check_module_size.py:43`); `scripts/shared/mcp_dedup.py:18-19`, `scripts/shared/mcp_dedup.py:22` | `scripts/shared/mcp_dedup.py` | 1 | AC-06, AC-09 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-007 | `Design` Predictable fallout (the family docstrings cite the stale gate value); `scripts/shared/mcp_dedup_schema.py:4-6` | `scripts/shared/mcp_dedup_schema.py` | 2 | AC-06 | N/A: comment-only row; documentation and gate checks in `Validation plan` | Confirmed by repository evidence |
| REQ-007 | Issue `Background`; `scripts/shared/mcp_dedup_config.py:7-9` | `scripts/shared/mcp_dedup_config.py` | 2 | AC-06 | `tests/shared/test_mcp_dedup_config.py` | Confirmed by repository evidence |
| REQ-007 | Issue `Background`; `scripts/shared/mcp_dedup_ledger.py:4-5` | `scripts/shared/mcp_dedup_ledger.py` | 2 | AC-06, AC-07 | `tests/shared/test_mcp_dedup.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Required Changes` (remove historical implementation narration from code comments); `scripts/shared/mcp_dedup.py:26`, `scripts/shared/mcp_dedup.py:30-32` | `scripts/shared/mcp_dedup.py` | 1 | AC-06 | `tests/tools/test_sweep_history_comments.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Unresolved Questions` (`UNK-01`: the tool's identifier list does not cover `mcpdl`); `tools/sweep_history_comments.py --dry-run` reports nothing for this file, so the paragraph is reworded by hand | `scripts/shared/mcp_dedup_schema.py` | 2 | AC-06 | N/A: comment-only row; `--dry-run` output is reviewed before applying | Confirmed by repository evidence |
| REQ-008 | `Design` Predictable fallout (`tools/sweep_history_comments.py --dry-run` reports 10 lines for this file) | `scripts/shared/mcp_dedup_config.py` | 2 | AC-06 | `tests/tools/test_sweep_history_comments.py` | Confirmed by repository evidence |
| REQ-008 | `Design` Predictable fallout (`tools/sweep_history_comments.py --dry-run` reports 11 lines for this file) | `scripts/shared/mcp_dedup_ledger.py` | 2 | AC-06 | `tests/tools/test_sweep_history_comments.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Documentation Impact`; `Design` reports that the named page contains no dedup section, so the expectation cannot be met as written; `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md:19-27` | `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | 4 | AC-08, AC-10 | N/A: documentation row; documentation gates in `Validation plan` | Derived from confirmed evidence |
| REQ-010 | Issue `AI Implementation Instruction` (record a handoff instead of editing a read-only file) and `Out of Scope` (no generated or aggregate block is hand-edited); the four handoffs in `Design` | `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | 4 | AC-10 | N/A: documentation row; documentation gates in `Validation plan` | Explicit in issue |
| REQ-011 | Issue `Constraints` (the module-size gate and the import-layer contract); `scripts/shared/mcp_dedup.py` is 21035 B against `tools/check_module_size.py:43`, and `uv run lint-imports` reports `shared-is-leaf` KEPT | `scripts/shared/mcp_dedup.py` | 5 | AC-09, AC-11 | `uv run python tools/check_module_size.py` and `uv run lint-imports` | Confirmed by repository evidence |
| REQ-012 | Issue `Testing Expectations`; `rules/toolchain.md` §7, and the `diff-cover` coverage baselines recorded in `Design` | `tests/shared/test_mcp_dedup.py` | 5 | AC-11 | `uv run pytest` and the gates in `Validation plan` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-012253 -->
