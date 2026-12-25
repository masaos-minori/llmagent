## Goal
- A memory created in one repository is not recalled in another, and memories from other branches of the same repository are recalled.

## Priority
High

## Scope
- **In-Scope**: a stable repository identity; repository filtering for recall and duplicate detection; branch as a ranking signal; a switch for rows without a repository; tests; documentation; generated manifests.
- **Out-of-Scope**: splitting the session database; rewriting stored rows; schema changes; changing the identity of rows already stored.
- **Dependencies**: The Issue names none. This Plan changes the clause builder that the ltm001 KNN statement uses, so it follows that Plan.
  - **Depends on**: plans/20261225-094749_ltm001_vector-knn-bound-limit.md | phase all | the repository and branch clauses move into the KNN pre-filter there; this change edits the same clauses.

## Background
Filed from a review at `fb87250b3`. Re-verified at HEAD:

- `_build_memory_services` passes only `branch` to injection and ingestion, so `repository` is always empty.
- Retrieval compares `repository` and `branch` exactly. The page and the tests document both as hard filters. The code comment shows that "empty matches only empty" is intentional; an empty repository in production is the result of the factory not resolving one.
- No ADR decides memory scoping: ADR-008 DD-24 delegates ranking to the Agent memory specification.

## Problem
Two repositories with a branch of the same name share memories. Memories made on a merged branch are invisible from the main branch.

## Reason for Change
Cross-project recall leaks information and injects wrong context.

## Implementation Intent
Resolve the identity once at construction, filter by it, and use the branch only to rank inside a repository. Keep stored rows untouched.

## Requirements
- `REQ-001`: the identity MUST be resolved once: `remote:<host>/<path>` from the `origin` URL without credentials; otherwise `path:<directory of the common Git directory's repository>`; outside Git `path:<working directory>`. Stored values MUST never contain URL user information.
- `REQ-002`: when an `origin` identity exists, the path identity MUST also be recalled, so rows stored before the remote was added stay visible. New rows use the primary identity.
- `REQ-003`: recall MUST filter by the identities; the branch MUST NOT filter. The branch boost applies only to a row of the same repository.
- `REQ-004`: rows with an empty repository MUST stay recallable in every repository while `memory_recall_unscoped` is true (the default) and MUST be excluded when it is false. No stored row is changed or deleted.
- `REQ-005`: duplicate detection at ingestion (exact and near) MUST cover all branches of the primary identity and MUST NOT match rows without a repository.
- `REQ-006`: the documentation and generated manifests MUST describe the scoping and the new setting.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/git_helper.py` | Modify: add `resolve_repository_identity` with URL normalization and credential removal. | No function yields a repository identity. | `REQ-001`, `REQ-002` / `AC-1` | `scripts/shared/git_helper.py` `get_repo_info` returns branch and commit only (checked in Step 3) | `tests/shared/test_git_helper.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify `MemoryConfig`: add `memory_recall_unscoped`, default true, and call its validator with the other memory validators. | The switch needs a field. | `REQ-004` / `AC-4` | `scripts/agent/config_dataclasses.py:290` `memory_local_only` pattern (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify the memory key table: add the key. | Unlisted keys are not read. | `REQ-004` / `AC-4` | `scripts/agent/config_section_builders.py:112` `memory_local_only` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify: add the boolean validator. | Every field has a validator. | `REQ-004` / `AC-4` | `scripts/agent/services/config_validators.py:596` `validate_memory_local_only` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify the registry: add the startup-only entry. | The registry lists every field. | `REQ-004` / `AC-4` | `scripts/agent/services/config_field_registry.py:301` `memory_local_only` entry (checked in Step 3) | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Verified |
| `config/agent.toml` | Modify the memory keys: add `memory_recall_unscoped = true` with a comment. | Operators see the switch there. | `REQ-004` / `AC-4` | `config/agent.toml:155` `memory_local_only` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify the clause builder and both search paths: repository `IN` list, no branch clause. | Both are hard equality filters. | `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` | `scripts/agent/memory/retriever.py` `_REPO_FILTER`, `_BRANCH_FILTER`, `_build_query_params` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_regression_memory_branch.py` | Verified |
| `scripts/agent/memory/scoring.py` | Modify `score`: give the branch boost only when the repository matches. | A same-named branch of an unscoped row would outrank a same-repository row. | `REQ-003` / `AC-3` | `scripts/agent/memory/scoring.py` `if branch and event.branch == branch` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify the service: hold the extra recall identities and pass them to the search. | Recall needs the alias and unscoped values. | `REQ-002`, `REQ-004` / `AC-1`, `AC-4` | `scripts/agent/memory/injection.py` `repo=self._repo` (checked in Step 3) | `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify the duplicate index and neighbour search: repository only. | Both filter by branch. | `REQ-005` / `AC-5` | `scripts/agent/memory/ingestion.py` `_build_dedup_index(self._repo, self._branch)`, `knn_search(... branch=self._branch` (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/factory.py` | Modify `_build_memory_services`: resolve the identity and pass it with the recall list; log it. | `repository` is left empty. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-4` | `scripts/agent/factory.py` docstring `repository` stays empty (checked in Step 2) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/shared/test_git_helper.py` | Modify: add identity cases. | New function. | `REQ-001`, `REQ-002` / `AC-1` | `tests/shared/test_git_helper.py` uses temporary repositories (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify the hard-filter and builder cases; add cross-repository, unscoped and branch-ranking cases. | Six cases pin the old filters. | `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` | prototype run: six cases of `TestHardFilters` and `TestQueryBuilder` failed (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Modify the two filtered KNN cases. | They pin the branch filter. | `REQ-003` / `AC-3` | prototype run: `test_knn_search_returns_nearest_with_filters`, `test_knn_widens_the_bound_to_fill_in_scope_hits` failed (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_regression_memory_branch.py` | Modify the branch-filter cases into repository-filter and branch-ranking cases. | They pin the branch filter. | `REQ-003` / `AC-2`, `AC-3` | prototype run: two `TestSearchBranchFilter` cases failed (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify the two ingestion scope cases; add the cross-branch duplicate case. | They pin the branch scope of duplicate detection. | `REQ-005` / `AC-5` | prototype run: `test_exact_hash_match_beyond_a_ten_row_window`, `test_one_scan_for_a_batch` failed (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: add a case for the identities passed to the search. | New argument. | `REQ-002`, `REQ-004` / `AC-4` | `tests/agent/memory/test_injection.py` `_retriever` accepts keyword arguments (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_factory.py` | Modify the memory construction cases: identity patched and asserted. | One case asserts `_repo == ""`. | `REQ-001`, `REQ-004` / `AC-1`, `AC-4` | `tests/agent/test_agent_factory.py` `assert ctx.services.memory.ingestion._repo == ""` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload.py` | Modify the memory field and startup-only sets. | They enumerate the fields. | `REQ-004` / `AC-4` | prototype run: `test_memory_section_fields_are_classified_correctly`, `test_the_startup_only_set_is_the_named_fields` failed (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify the field table. | It must cover every registry entry. | `REQ-004` / `AC-4` | prototype run: `test_every_registry_entry_is_covered_by_the_table` failed (checked in Step 3) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify by regenerating. | A validator is added. | `REQ-006` / `AC-6` | `tools/generate_reference_table.py --check` reported it stale on the prototype (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `registry/manifests/config_ownership.yaml` | Modify by regenerating. | A field is added. | `REQ-006` / `AC-6` | `tools/generate_reference_table.py --check` reported it stale on the prototype (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify by regenerating. | The generated block lists validators. | `REQ-006` / `AC-6` | prototype regeneration changed only this page under `docs/` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify the memory key list and table. | They enumerate the keys. | `REQ-006` / `AC-6` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:227` `memory_local_only` row (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify the memory notes: the switch. | Key behaviour is described there. | `REQ-006` / `AC-6` | `docs/23_agent/agent_08_03_configuration-tools-memory.md:68` `memory_local_only` note (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the construction note: identity resolution. | It says the repository scope stays empty. | `REQ-006` / `AC-6` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md:63` `The repository scope stays empty` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the filtering and duplicate notes. | It states two hard filters. | `REQ-006` / `AC-6` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:55` `two hard filters` (checked in Step 2) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/store.py` | `iter_events` already skips a filter given as `None`; unchanged. | `REQ-005` |
| `scripts/db/schema_sql.py` | `repository` column; unchanged. | `REQ-004` |
| `deploy/start_agent.sh` | The agent starts in the operator's working directory. | `REQ-001` |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | DD-24 delegates ranking; no scoping decision. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): HTTPS, SSH and scp-style URLs of one remote give one identity without user information; a worktree shares the main checkout's path identity; a repository without commits or outside Git still gets an identity.
- `AC-2` (`REQ-003`): a row of another repository is not returned by text, vector or hybrid search, whatever its branch.
- `AC-3` (`REQ-003`): a row of another branch of the same repository is returned, ranked below an otherwise equal same-branch row in text search.
- `AC-4` (`REQ-004`): an unscoped row is returned with the setting true and not returned with it false; the database content is unchanged.
- `AC-5` (`REQ-005`): the same statement repeated on another branch raises `recurrence` and creates no row.
- `AC-6` (`REQ-006`): pages and manifests agree with the code and the gates pass.

## Tests
- `tests/shared/test_git_helper.py` (`REQ-001`, `REQ-002`): URL forms, token in URL, no remote, worktree, unborn repository, non-Git directory.
- `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_regression_memory_branch.py` (`REQ-003`, `REQ-004`): cross-repository, cross-branch, unscoped on and off.
- `tests/agent/memory/test_memory_layer.py` (`REQ-005`); `tests/agent/test_agent_factory.py` and `tests/agent/memory/test_injection.py` (`REQ-002`, `REQ-004`).

## Documentation Impact
Configuration and memory pages under `docs/23_agent/` (`REQ-006`).

## Assumptions
- Decision D-1 (identity): `origin` URL first, then the common Git directory. Rejected: the checkout path alone (two clones split); the commit root hash (changes with shallow clones and forks share it).
- Decision D-2 (branch): ranking signal only. In hybrid mode the vector ranking ignores the branch; the text ranking carries the signal.
- Decision D-3 (rows without a repository): keep them recallable by default and let the operator turn that off. Rejected: hiding them by default (existing memories would silently disappear, against the Constraint); assigning them to a repository (their origin is unknown and the change cannot be undone). Consequence: until the switch is off, old rows can still cross repositories.
- Decision D-4 (duplicates): per repository across branches; a repeat on a merged branch is one memory.
- Overlap judgments (compatible): ltm002 and ltm004 (other functions of the retriever and injection modules), ltm009 (query masking), ltm005 (other pages' sections), ltm010 (factory wiring of position persistence, if it touches the same function).
- ctxasm001 and cmdrm001 have only completed execution rows, so their overlaps on shared files are already in the verified source. agentcfg001, taudit002, ltm002, ltm004, ltm005, ltm009 and ltm010 edit other keys, functions or sections of the shared files.- Adversarial verification (2026-12-25): no counter-evidence.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How many stored rows have an empty repository in production. | Production databases were not read. | All rows written so far have an empty value by construction; the default keeps them visible. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/git_helper.py` | Modify | Medium: memory scope | 0 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium: memory scope | 11 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/scoring.py` | Modify | Medium: memory scope | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Medium: memory scope | 9 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium: memory scope | 10 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Medium: memory scope | 19 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | Medium: memory scope | 23 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium: memory scope | 14 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Medium: memory scope | 14 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium: memory scope | 10 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium: memory scope | 18 | High (98% single author) | existing cp line at deploy/deploy.sh:156; no change needed |
| `tests/shared/test_git_helper.py` | Modify | Low: test only | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: test only | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low: test only | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_regression_memory_branch.py` | Modify | Low: test only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low: test only | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low: test only | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low: test only | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low: test only | 10 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: documentation or generated | 90 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/config_ownership.yaml` | Modify | Low: documentation or generated | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: documentation or generated | 51 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low: documentation or generated | 20 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low: documentation or generated | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation or generated | 17 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low: documentation or generated | 6 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: configuration, retrieval and ingestion change together.

- `resolve_repository_identity(path) -> tuple[str, ...]`, primary first. It does not read `HEAD`, so an unborn repository works. Any Git error falls back to the working directory.
- URL normalization: drop scheme, user information, port defaults and a trailing `.git`; lower-case the host; a local-path remote becomes its real path.
- The retriever keeps `repo` and takes `extra_repos` (alias and, when enabled, the empty value). A caller that passes neither keeps today's behaviour for the empty value. `branch` stays in `search` for ranking and leaves both `knn_search` signatures.
- The setting is startup-only because the memory services are built once.

Consumer scan: `HybridRetriever.search` (injection), `knn_search` (ingestion), `score` (retriever and tests). `MemoryStore.iter_events` is unchanged. `/context` calls `get_repo_info`, which is unchanged.

Verification: a prototype on a scratch copy (filters relaxed, field and validator added) produced exactly the test failures listed in the target rows; regenerating the references changed two manifests and one page.

Persisted-schema checklist: no DDL change. Item 7: the meaning of an empty `repository` changes from "global-scope write" to "unscoped legacy row"; rows are kept (D-3, recorded as the owner decision).

Predictable fallout: `config_validators.py` is 28430 B of the 32768 B gate and gains about 300 B.

## Implementation steps
1. **Phase 1: Identity and setting**
   - [ ] Add the function to `scripts/shared/git_helper.py` (`REQ-001`, `REQ-002`).
   - [ ] Add the setting to `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py` and `config/agent.toml` (`REQ-004`).
2. **Phase 2: Scoping**
   - [ ] Update `scripts/agent/memory/retriever.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/ingestion.py` and `scripts/agent/factory.py` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`).
3. **Phase 3: Tests**
   - [ ] Update `tests/shared/test_git_helper.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_regression_memory_branch.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`, `tests/agent/test_agent_factory.py`, `tests/agent/services/test_config_reload.py` and `tests/agent/services/test_config_reload_parity.py` (`REQ-001`..`REQ-005`); confirm the cross-repository case fails before Phase 2.
4. **Phase 4: Manifests and documentation**
   - [ ] Run `tools/generate_reference_table.py` to update `registry/manifests/agent_api.yaml`, `registry/manifests/config_ownership.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (`REQ-006`).
   - [ ] Update `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md` and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (`REQ-006`).
5. **Phase 5: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision. State in the hand-off that old rows stay shared until `memory_recall_unscoped` is set to false.

### Release units
**Unit**: scoping | **Phases**: 1, 2, 3, 4 | **Reason**: the setting, filters, pinned tests and manifests fail validation when changed separately.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/` | Unit and integration | `uv run pytest tests/agent/memory tests/agent/test_session_memory_boundary.py` | pass | 366 passed before the change |
| config and factory | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/services tests/agent/test_agent_factory.py tests/shared tests/tools/test_generate_reference_table.py` | pass | Failures observed only on the prototype |
| `scripts/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs and manifests | Gates | `uv run python tools/generate_reference_table.py --check && uv run python tools/run_validation_gates.py` | pass | Not run: no change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: a remote URL with a token is stored in the database. → **Mitigation**: user information is removed; a test pins it.
- **Risk**: a changed remote URL or a moved checkout without a remote hides its memories. → **Mitigation**: the path identity is recalled too; the identity is logged at startup; rows are kept.
- **Risk**: old unscoped rows keep crossing repositories. → **Mitigation**: documented switch; retention removes unprotected rows over time.
- **Risk**: two projects run from one non-Git directory share a scope. → **Mitigation**: the identity is logged; same as running them as one project.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Identity and setting | In Progress | — | — |  |
| 2 | Scoping | In Progress | — | — |  |
| 3 | Tests | In Progress | — | — |  |
| 4 | Manifests and documentation | In Progress | — | — |  |
| 5 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123437_01_scripts_shared_git_helper.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123437_02_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123437_03_scripts_agent_config_section_builders.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123437_04_scripts_agent_services_config_validators.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123437_05_scripts_agent_services_config_field_registry.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123437_06_config_agent.toml.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123437_07_scripts_agent_memory_retriever.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123437_08_scripts_agent_memory_scoring.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123437_09_scripts_agent_memory_injection.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123437_10_scripts_agent_memory_ingestion.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123437_11_scripts_agent_factory.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123437_13_tests_agent_memory_test_memory_retriever.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123437_21_registry_manifests_agent_api.yaml.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123437_22_registry_manifests_config_ownership.yaml.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123437_23_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123437_24_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123437_25_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123437_26_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123437_27_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-100148
- **Evidence revision**: 07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a
- **Related target files**: `scripts/shared/git_helper.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/factory.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml`, `tests/shared/test_git_helper.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_regression_memory_branch.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`, `tests/agent/test_agent_factory.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `registry/manifests/agent_api.yaml`, `registry/manifests/config_ownership.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/shared/git_helper.py` | 1 | AC-1 | `tests/shared/test_git_helper.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/shared/git_helper.py` | 1 | AC-1 | `tests/shared/test_git_helper.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `scripts/agent/config_dataclasses.py` | 1 | AC-4 | `tests/agent/test_config_dataclasses.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `scripts/agent/config_section_builders.py` | 1 | AC-4 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `scripts/agent/services/config_validators.py` | 1 | AC-4 | `tests/agent/test_config_dataclasses.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `scripts/agent/services/config_field_registry.py` | 1 | AC-4 | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `config/agent.toml` | 1 | AC-4 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `scripts/agent/memory/retriever.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_regression_memory_branch.py` | Explicit in issue |
| REQ-004 | Required Changes, Constraints | `scripts/agent/memory/retriever.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_regression_memory_branch.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `scripts/agent/memory/scoring.py` | 2 | AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/agent/memory/injection.py` | 2 | AC-1, AC-4 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `scripts/agent/memory/injection.py` | 2 | AC-1, AC-4 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-005 | Step 3 consumer check | `scripts/agent/memory/ingestion.py` | 2 | AC-5 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `scripts/agent/factory.py` | 2 | AC-1, AC-4 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/agent/factory.py` | 2 | AC-1, AC-4 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `scripts/agent/factory.py` | 2 | AC-1, AC-4 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `tests/shared/test_git_helper.py` | 3 | AC-1 | `tests/shared/test_git_helper.py` | Explicit in issue |
| REQ-002 | Constraints | `tests/shared/test_git_helper.py` | 3 | AC-1 | `tests/shared/test_git_helper.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-004 | Required Changes, Constraints | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `tests/agent/memory/test_memory_vec_session.py` | 3 | AC-3 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/agent/memory/test_regression_memory_branch.py` | 3 | AC-2, AC-3 | `tests/agent/memory/test_regression_memory_branch.py` | Explicit in issue |
| REQ-005 | Step 3 consumer check | `tests/agent/memory/test_memory_layer.py` | 3 | AC-5 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-002 | Constraints | `tests/agent/memory/test_injection.py` | 3 | AC-4 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `tests/agent/memory/test_injection.py` | 3 | AC-4 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-001 | Implementation Intent | `tests/agent/test_agent_factory.py` | 3 | AC-1, AC-4 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-004 | Required Changes, Constraints | `tests/agent/test_agent_factory.py` | 3 | AC-1, AC-4 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `tests/agent/services/test_config_reload.py` | 3 | AC-4 | `tests/agent/services/test_config_reload.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Constraints | `tests/agent/services/test_config_reload_parity.py` | 3 | AC-4 | `tests/agent/services/test_config_reload_parity.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-6 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `registry/manifests/config_ownership.yaml` | 4 | AC-6 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123437 -->
