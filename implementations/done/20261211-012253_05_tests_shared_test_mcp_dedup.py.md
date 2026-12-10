## Goal
- Pin the facade surface and the vocabulary contract in `tests/shared/test_mcp_dedup.py`: the eight removed names are no longer facade names while their definitions stay reachable from the modules that own them, every remaining listing entry resolves as a module attribute, and each state vocabulary is asserted against the values its producer actually returns.

## Scope
**Release unit**: facade surface and its pins

- The removal regression pin and the surface-parity pin (`REQ-006`), the per-producer membership pins for `RESULT_CLASSES`, `ACQUISITION_STATES` and `TERMINAL_STATES` (`REQ-004`), and the constraint that no existing pin changes (`REQ-005`, `REQ-012`).

## Assumptions
- The existing harness keeps working for the new classes: the `store` fixture (`:65-71`) builds a `DedupStore` on a `tmp_path` file, `_SNAP` is the module's snapshot literal, and the row-reading calls `get_execution`, `record_completed`, `record_failed` and `mark_interrupted` are already used by the classes the new pins sit next to.
- The facade row (Phase 1) lands before this row's validation: the absence pins cannot pass against the pre-change facade, which is why the Plan groups Phases 1 and 3 into one release unit.
- The membership pins import the vocabularies from their owning modules directly, the pattern `tests/deploy/test_init_db_schema_gate.py` already uses, because after the removal the names are not reachable through the facade.

## Design decisions
- Two new classes, one per contract: one for the surface (`TestFacadeSurfaceContract` (new)) and one for the vocabularies (`TestVocabularyMembership` (new)). The surface class proves what the facade row removed; the membership class proves that the definitions the removal left behind are the values the store produces.
- Absence is asserted twice, because two different mistakes produce a stale surface: a name missing from the listing while its import stays, and a name the listing still claims. The class asserts the name is not in the listing and that the module has no such attribute, the same shape `tests/mcp_servers/test_config_isolation_import.py:366-378` uses for the former loader names.
- Parity is asserted as a property of the listing rather than as a name list: every entry resolves through `getattr`, mirroring `tests/db/test_db_public_api.py:38-45`. A name in the listing with no import fails, and a name nobody imports cannot be in the listing because the assertion is written against the listing itself, not against a copied list.
- Membership is asserted per producer through the store's own paths rather than by calling internal helpers: the result classes come from stored `result_class` values, the acquisition statuses from `try_acquire_execution` returns, and the terminal states from read-back row statuses after each terminal write. That keeps the pin on the contract the callers see.
- The `pending` gap is pinned as a negative fact and reported, not fixed: the live-lease classification returns `pending`, `pending` is a member of none of the three vocabularies, and the assertion names that gap so the contract owner sees it (`UNK-04`).

## Alternatives considered
- A parametrized table of name and vocabulary: rejected because the surface assertion needs no fixture while each membership assertion needs a different producer path, and one table would hide which producer broke.
- Asserting the removal by counting the listing entries: rejected because no test may depend on the entry count — the Plan records that none does today — and a count would fail for an unrelated legitimate surface change.
- Importing the vocabularies through the facade in the membership class: rejected because the facade row removes them, and a contract test that depends on the facade having them would re-couple the definition owner to the surface it no longer carries.
- Extending a vocabulary so `pending` has a home: rejected for this Plan (`UNK-04`); extending a vocabulary changes what the refusals and the replay paths compare.

## Implementation
### Target file
`tests/shared/test_mcp_dedup.py`

### Procedure
- Add `TestFacadeSurfaceContract` (new):
  - Assert that each of the eight names removed by the facade row is absent from the facade module's `__all__` and that the facade module has no attribute of that name.
  - Assert that every entry in the facade's `__all__` resolves as a module attribute, so a listing whose import was removed fails with the offending name in the failure message.
  - Assert that the eight definitions stay importable from their owning modules — the three vocabularies and the preview cap from the schema module, the pending-timeout default from the config module, and the two result records plus `classify_result` from the rows module — which pins that the change removed a listing and not a definition.
- Add `TestVocabularyMembership` (new), importing `ACQUISITION_STATES` and `TERMINAL_STATES` from the schema module and `RESULT_CLASSES` from the call-state contract module directly:
  - Result classes: complete a call with a small result and with an oversized payload, read back `result_class` for each, and assert both values are members of `RESULT_CLASSES`.
  - Acquisition statuses: drive the first acquisition, a second caller's acquisition, a completed replay and a recovery attempt refused for lack of permission, and assert each returned status is a member of `ACQUISITION_STATES`.
  - Terminal states: after `record_completed`, `record_failed` and `mark_interrupted`, read back the stored statuses and assert each is a member of `TERMINAL_STATES`.
  - The `pending` gap: classify a live-lease row and assert the classification returns `pending` while `pending` is a member of none of the three vocabularies, naming the gap in the assertion message for the handoff.
- Do not modify any existing class, helper, fixture or pin in the file, including the `_USER_VERSION` import in the existing import block and the start-state, result-metadata, lease-classification and cross-process classes.

### Method
- Additive test classes only, reusing the `store` fixture, `_SNAP` and the existing import block; two direct module imports are added for the vocabularies the facade no longer carries.

### Details
- The new pins are the executable record of `AC-02` and `AC-05`: the first names exactly the eight removed entries and the second names the vocabularies that must stay load-bearing.
- The oversized-result case uses a payload above the stored-result cap so the `redacted_preview` class is produced by the store's own classification path rather than constructed in the test.
- The refused-recovery case is the one that produces the reconciliation status without a lease-expiry race, because the existing recovery-permission pins show it is deterministic in a single process.
- The membership assertions read the vocabularies from the owning modules, so they also pin the ownership statement the schema row writes in its docstring.

## Compatibility considerations
- Every existing pin must keep passing unchanged (`REQ-005`), including the `_USER_VERSION` read through the facade at `:36`, the terminal immutability pins at `:144` and `:153` and the stored `user_version` pin at `:317`.
- `tests/shared/test_mcp_dedup_metrics.py` pins two metrics names through the facade and must keep passing; `tests/mcp_servers/test_config_isolation_import.py` pins the former loader names are not exported and must keep passing.
- Coverage: the new classes are new covered lines, which the diff-coverage gate counts; the removed facade lines add no uncovered branch.

## Security considerations
- The pins assert that a name nobody imports is not on the surface, which is what keeps a future contributor from treating the facade listing as an authority for a contract the code no longer offers.
- No safety refusal is weakened: the new cases exercise acquisition, finalization and the recovery-permission refusal, which must produce no state change beyond what the contract states.

## Rollback considerations
- The two classes are self-contained and delete cleanly; they pair with the facade row, so a rollback of that row must also remove the absence pins or they would fail against the restored listing.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup.py` — passes; existing pins unchanged, new pins green (`AC-04`, `AC-07`).
- `uv run pytest tests/shared/test_mcp_dedup_metrics.py tests/mcp_servers/test_config_isolation_import.py` — passes unchanged.
- `uv run pytest tests/db/test_schema_validation_per_database.py tests/deploy/test_init_db_schema_gate.py tests/tools/test_check_db_separation.py` — passes; the private names read through the facade still resolve.
- `uv run ruff format && uv run ruff check && uv run mypy` — clean.
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the new pin lines are covered (`AC-11`).

## Completion criteria
- AC-04: no current caller, tool, test or shell entry point breaks, proven by the unchanged pins and the full suite.
- AC-05: each of the three vocabularies is asserted against the values its producer returns, and the schema module stays the definition owner.
- AC-07: the refusal states, immutability and reconciliation pins still pass unchanged.
- AC-11: the commands above are run and reported with exact results.

## Out of Scope
- The facade removal itself (`scripts/shared/mcp_dedup.py`, its own row).
- The `START_STATES` membership pin through the refusal fixtures (`tests/shared/test_mcp_dedup_identity.py`, its own row).
- The `pending` vocabulary gap, which is a handoff to the call-state contract owner (`UNK-04`).
- The config-layer value-type rule for `tool_concurrency_limits` and its own test file, which belong to the shared003 plan's owner.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-035508 | 20261211-035508 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-035508 | 20261211-035508 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-035508 | 20261211-035508 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-035508 | 20261211-035508 |  |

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
- **Requirement ID**: `REQ-004`, `REQ-005`, `REQ-006`, `REQ-012`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `tests/shared/test_mcp_dedup.py`
