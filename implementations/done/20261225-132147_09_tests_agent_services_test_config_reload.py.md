## Goal

- Satisfy REQ-010: replace the three trivial `assert result is not None` assertions in
  `tests/agent/services/test_config_reload.py` (`test_valid_masked_fields_does_not_raise`
  at `:83`, `test_empty_request_does_not_raise` at `:96`,
  `test_empty_llm_url_does_not_raise` at `:967`) with assertions on the forwarded
  request dict and the outcome identity (`AC-3`, `AC-7`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- `apply_config` converts the typed request via `_req_to_dict` and delegates to
  `apply_config_dict` (`scripts/agent/services/config_reload.py:227-238`), so patching
  `type(svc).apply_config_dict` captures the forwarded dict.
- The Plan's probe shows that for `llm={"llm_url": ""}` the outcome is
  `ConfigReloadOutcome(applied=['runtime_tools'], stage=ReloadStage.COMMITTED)` while
  `ctx.cfg.llm.llm_url` is unchanged.
- `ReloadStage` is defined at
  `scripts/agent/services/config_reload_transaction.py:29`; the module already imports
  from that module at `:19`
  (`from agent.services.config_reload_transaction import PreparedStep`).

## Design decisions

- Defs 1-2: name the forwarded request —
  `assert_called_once_with({"masked_fields": ["api_key", "token"]})` for def 1 and
  `assert_called_once_with({})` for def 2 — and assert `result is outcome` (the patched
  outcome object, bound as `outcome = ConfigReloadOutcome()`).
- Def 3: assert only `isinstance(result, ConfigReloadOutcome)` and
  `result.stage is ReloadStage.COMMITTED`. The `applied` list is NOT pinned there:
  pinning it would freeze an implementation detail rather than a contract (the Plan's
  Design; the Plan's risk note on contract-vs-detail).
- Def 3 keeps its unpatched `apply_config` call (the real transaction path); only the
  assertion changes.

## Alternatives considered

- Pin `result.applied == ['runtime_tools']` in def 3 — rejected: implementation
  detail, not contract; the Plan excludes it explicitly.
- Patch `apply_config_dict` in def 3 — rejected: the def's value is that the empty
  `llm_url` survives the real path to a COMMITTED outcome.

## Implementation

### Target file
`tests/agent/services/test_config_reload.py` (Modify)

### Procedure

1. Defs 1-2: bind `outcome = ConfigReloadOutcome()`, patch with
   `return_value=outcome`, then assert the forwarded dict via the mock's
   `assert_called_once_with` and `assert result is outcome`.
2. Def 3: following the file's local-import style, import `ConfigReloadOutcome` from
   `agent.services.config_reload` and `ReloadStage` from
   `agent.services.config_reload_transaction`; assert `isinstance(result,
   ConfigReloadOutcome)` and `result.stage is ReloadStage.COMMITTED`.

### Method

Test-side only; the `svc` fixture (`ConfigReloadService(_make_ctx())`) and the request
construction stay unchanged.

### Details

The three assertions are 3 of the 11 strengthenings that move the repo-wide bare-
`is not None` count from 34 to 23 (`AC-3`). The `type(svc)` patch shape in defs 1-2 is
the existing one; only the return-value binding and the assertions change.

## Compatibility considerations

- No symbol is removed or renamed; the consumer scan is not triggered.
- The `ConfigReloadRequest(masked_fields="not-a-list")` def above def 1 is untouched.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/agent/services/test_config_reload.py` restores the module. The
strengthening lands in the Phase 4 commit, separate from the deletions (`AC-13`).

## Validation plan

- `uv run pytest tests/agent/services/test_config_reload.py -q` → 87 defs pass
  (87 collected at the plan-time HEAD); the three assertions fail under their named
  mutations.
- Mutation (`AC-7`, scratch copies inside the same directory): e.g. change the
  forwarded-dict expectation or the asserted stage → each def fails; unlink every
  scratch copy after the run.
- `uv run ruff check tests/agent/services/test_config_reload.py` and
  `uv run ruff format --check tests/agent/services/test_config_reload.py` → clean.

## Completion criteria

- `AC-3`: the three bare-`is not None` assertions are gone (3 of the 11 strengthenings,
  repo-wide count 34 → 23).
- `AC-7`: each of the three assertions fails under its named mutation.

## Out of Scope

- No other def in the module is touched.
- The `applied` list of `ConfigReloadOutcome` is not pinned anywhere in this row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-151030 | 20261225-151104 | Files: tests/agent/services/test_config_reload.py REQ-010: three assertions strengthened (forwarded dict + outcome identity; stage COMMITTED); ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-151104 | 20261225-151104 | Module: 87 collected/87 passed; AC-7 scratch mutations (dict expectation x2, stage flip) each failed its def, scratch unlinked |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-010
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/agent/services/test_config_reload.py`
