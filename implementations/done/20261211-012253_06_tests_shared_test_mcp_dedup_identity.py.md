## Goal
- Pin `START_STATES` as a load-bearing vocabulary in `tests/shared/test_mcp_dedup_identity.py`: every start state the identity classifier produces through the existing healthy, first-initialization and refusal fixtures is asserted to be a member of the vocabulary imported from the module that defines it.

## Scope
**Release unit**: facade surface and its pins

- The start-state membership pin for `REQ-004` and `REQ-005` (`AC-05`, `AC-07`), asserted through the fixtures the file already owns.

## Assumptions
- The file's existing fixtures produce the six states the fixtures already name: `first_initialization` and `healthy` from the open paths, and `lost`, `legacy_or_unverified`, `replaced` and `schema_mismatch` from the typed refusals. The seventh member, `identity_mismatch`, is produced by the fingerprint reopen gate and is pinned in `tests/shared/test_mcp_dedup.py`; this file asserts the vocabulary membership of what it produces rather than manufacturing a fingerprint-drift fixture.
- The facade no longer lists `START_STATES` after the facade row, so the membership import comes from the module that defines the vocabulary.
- The existing refusal helpers `_store_error`, `_make_healthy`, `_build_legacy_db`, `_marker`, `_user_version` and `_store_meta` are reused; none is redefined.

## Design decisions
- One new class, `TestStartStateMembership` (new), with three tests, one per producer shape: the fresh open, the healthy reopen, and the typed refusals. A failing test names the producer that regressed, which a single parametrized loop over state strings would not.
- Membership is asserted in both directions that matter here: each state produced is a member of the vocabulary, and the produced states cover the six names these fixtures are about. The assertion does not claim the vocabulary equals the produced set, because `identity_mismatch` is produced elsewhere; a claim of equality here would silently move the fingerprint gate's coverage into the wrong file.
- The vocabulary is imported from the schema module directly, matching the pattern the membership pin in the other test row uses and the ownership statement the schema row writes, so the two test files read one definition from its owner (`REQ-004`).
- The existing per-fixture assertions stay exactly as they are: the new class adds membership, it does not replace the refusal pins that already name each state.

## Alternatives considered
- Add the membership assertions to each existing test method: rejected because it edits pins the Plan requires to stay unchanged (`REQ-005`) and scatters one contract across five methods.
- Build a fingerprint-drift fixture here to also produce `identity_mismatch`: rejected because `tests/shared/test_mcp_dedup.py` already owns the fingerprint-gate pins, and duplicating the fixture would fork the evidence for one refusal.
- Import the vocabulary through the facade: rejected because the facade row removes it, and a contract test should read a definition from its owner rather than from a surface that may stop carrying it.
- Assert only that the refusal states are members, skipping the healthy and first-initialization paths: rejected because `REQ-004` asks for membership against the values the producer returns, and the healthy and first-initialization states are the states a normal open returns.

## Implementation
### Target file
`tests/shared/test_mcp_dedup_identity.py`

### Procedure
- Add the direct import of `START_STATES` from the schema module alongside the existing import block.
- Add `TestStartStateMembership` (new):
  - First initialization: open a store on a fresh path, assert `start_state` equals `first_initialization` and that value is a member of `START_STATES`.
  - Healthy reopen: build a healthy store through `_make_healthy`, complete one call, close, reopen and assert `start_state` equals `healthy` and that value is a member of `START_STATES`.
  - Refusal matrix: drive the four refusal shapes the file already builds — delete the database file while the marker stays, delete the marker while the database stays, rewrite the stored store uuid to a foreign value, and build the pre-change legacy database — collect each raised typed store error's state, and assert every collected state is a member of `START_STATES` and that the collected set contains `lost`, `legacy_or_unverified` and `replaced`.
  - Schema drift: add a column to the ledger table of an otherwise valid store, assert the typed refusal's state is `schema_mismatch` and a member of `START_STATES`.
- Do not modify any existing class, helper, fixture or pin, including the operator-resolution class and the pins that assert the removed resolution shapes stay gone.

### Method
- One new import and one additive test class reusing the existing fixtures; no fixture is added, because the states the new class asserts are exactly the ones the existing fixtures produce.

### Details
- The class is the membership half of `AC-05`: the schema row keeps the definition, this class proves the classifier's produced values are inside it, and the other test row proves the same for the acquisition, terminal and result-class vocabularies.
- The collected-set assertion names the three refusal states it expects so a fixture that stops raising — for example a store that silently classifies a deleted database as healthy — fails with the missing state in the message rather than passing a subset check.
- The typed refusal object is reached through the existing `_store_error` helper, so the class keeps reading the taxonomy through the facade the way the rest of the file does.

## Compatibility considerations
- The existing classes — `TestFirstInitialization`, `TestStartStateMatrix`, `TestSchemaMismatch`, `TestOperatorResolution` — must keep passing unchanged (`REQ-005`).
- The file reads `_USER_VERSION` and `resolve_store` through the facade and `DedupStoreError` through `_store_error`; none of those names is a name the facade row removes.
- Coverage: new assertion lines are new covered lines; the file's fixtures are already exercised, so no new uncovered branch appears.

## Security considerations
- The start-state vocabulary is the gate that decides whether a store may be used at all; the pin asserts the classifier cannot produce a state outside the vocabulary, which is what keeps a future classifier change from inventing an ungated state.
- No fixture writes outside `tmp_path`, matching the file's existing rule that no test touches the deployed database directory.

## Rollback considerations
- Deleting the new class and its import restores the file exactly; the class pairs with the facade row's removal of the vocabulary entry, since the direct import is what makes the pin possible after that removal.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup_identity.py` — passes; every state the classifier produces through these fixtures is a member of the vocabulary (`AC-05`, `AC-07`).
- `uv run pytest tests/shared/test_mcp_dedup.py tests/shared/test_mcp_dedup_concurrency.py` — passes unchanged; the fingerprint-gate and cross-process pins stay where they are.
- `uv run ruff format && uv run ruff check && uv run mypy` — clean.
- `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the new pin lines are covered.

## Completion criteria
- AC-05: `START_STATES` is asserted against the states the identity classifier returns through the healthy path, the first-initialization path and the refusal fixtures, with the vocabulary imported from its owning module.
- AC-07: the lost, replaced, legacy-or-unverified and schema-mismatch refusals and `resolve_store` behave exactly as before, proven by the unchanged pins.

## Out of Scope
- The `ACQUISITION_STATES`, `TERMINAL_STATES` and `RESULT_CLASSES` membership pins (`tests/shared/test_mcp_dedup.py`, its own row).
- The `identity_mismatch` fingerprint-gate pin, which `tests/shared/test_mcp_dedup.py` owns.
- The facade removal itself (`scripts/shared/mcp_dedup.py`, its own row).
- Any change to the start-state classification logic in `scripts/shared/mcp_dedup.py`.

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `tests/shared/test_mcp_dedup_identity.py`
