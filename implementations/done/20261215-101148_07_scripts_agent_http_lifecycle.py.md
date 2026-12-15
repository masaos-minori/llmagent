## Goal
Delete `HttpServerLifecycleManager.get_process_snapshot` and the `asdict` import (`REQ-005`), after its two test files are migrated to `get_process_info` (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the method, the unused `from dataclasses import asdict`, and the two companion test files. Not in scope: `get_process_info`, `_build_snapshot`, and the capability resolver edits of another Plan in this file.

## Assumptions
- `asdict` is used only at `:241` (`rg -n asdict scripts/agent/http_lifecycle.py`); `:248` uses `get_process_info`, not the dict.
- Companion tests: `TestSnapshotLogicalIdentifier` reads dict keys at `tests/agent/test_http_lifecycle.py:541-561`, and `tests/agent/test_http_lifecycle_integration.py:603-619` and `:1836-1842` use the dict accessor.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans and on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Migrate the tests to attribute access on `ProcessInfoSnapshot` before deleting the accessor, so the deletion cannot break collection.

## Alternatives considered
Keeping the dict accessor as a documented serialization surface was rejected: no consumer, manifest entry, or document names it.

## Implementation
### Target file
`scripts/agent/http_lifecycle.py`

### Procedure
1. In `tests/agent/test_http_lifecycle.py`, make `_seed` return `mgr.get_process_info("test")` and the three tests assert `snap.stderr_log`. 2. In `tests/agent/test_http_lifecycle_integration.py`, delete `test_get_process_snapshot_returns_info` and `test_get_process_snapshot_none_for_unknown`, and change the retained-record test to `info = mgr.get_process_info("test")` asserting `info.termination_outcome`; fix its docstring. 3. Delete `get_process_snapshot` and the `asdict` import from the source. 4. Run the tests.

### Method
Keep `get_process_info`. After the edit `rg -n "get_process_snapshot|asdict" scripts/agent/http_lifecycle.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py` returns no match.

### Details
`get_process_info` tests at `tests/agent/test_http_lifecycle_integration.py:622-640,1823-1827` stay unchanged.

### Companion test files
- `tests/agent/test_http_lifecycle.py`
  - Procedure: Make `_seed` return `get_process_info("test")` and assert `.stderr_log` in the four logical-identifier tests that use it.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle.py` passes.
- `tests/agent/test_http_lifecycle_integration.py`
  - Procedure: Delete the two dict-accessor tests and move the retained-record assertion to `get_process_info(...).termination_outcome`; correct the docstring that names the asdict snapshot.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_integration.py` passes.

## Compatibility considerations
N/A: the dict accessor has no remaining consumer.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
Revert the commit; the accessor and tests return together.

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py`
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent tests/agent`
- `uv run pytest tests/agent`

## Completion criteria
- No `get_process_snapshot` or `asdict` remains in the manager or its two test files (`REQ-004`, `REQ-005`).
- All migrated tests pass with the same assertions on the field values.

## Out of Scope
- The redundant cast, the `cfg` parameter, and the uninterpreted probe in `mcp_status.py` (separate Plans).
- `ProcessInfoSnapshot` field set (including making `termination_outcome` an enum).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Migrate `tests/agent/test_http_lifecycle.py` to `get_process_info` and attribute access (companion) | Completed | — | — | verified against HEAD before editing: _seed at tests/agent/test_http_lifecycle.py:536 returned the dict accessor and the three key reads were at :548,:554,:560 (the plan cites :541,:549,:555,:561, off by one at HEAD); the fourth test that uses _seed, test_writer_and_tail_reader_keep_the_real_path at :567, only calls it for the side effect and reads no key, so the procedure wording 'the four logical-identifier tests that use it' means three assertions plus one side-effect use. _seed now returns mgr.get_process_info("test") and the three assertions read snap.stderr_log. Finding, the annotation needed a new import, ProcessInfoSnapshot from agent.services.models, which the procedure did not name; ruff format wrapped the _seed signature because the annotation exceeded 88 columns, applied as ruff formatted. |
| 2 | Delete the dict tests and migrate the retained-record test in `tests/agent/test_http_lifecycle_integration.py` (companion) | Completed | — | — | verified against HEAD: the two dict tests were at tests/agent/test_http_lifecycle_integration.py:603-613 and :616-619, and the retained-record dict assertion at :1842, matching the plan evidence. Both dict tests deleted; the retained-record test now reads mgr.get_process_info("test").termination_outcome and its docstring no longer names asdict. Finding, the node name test_retained_record_appears_in_snapshot_dict now mismatches the body; the name was kept so the junit node id stays stable, per the rowself001 and startuprev002 precedent. Finding, the migrated test overlaps the coverage of test_retained_record_appears_in_process_reads at :1804-1814, which already asserts termination_outcome on the same fixture drive; the procedure chose migration over deletion so the two classes keep one node each, and the duplication is recorded here rather than resolved. |
| 3 | Delete `get_process_snapshot` and the `asdict` import in `scripts/agent/http_lifecycle.py` | Completed | — | — | verified against HEAD: the accessor was at scripts/agent/http_lifecycle.py:236-241 and the asdict import at :31 used only at :241, matching the plan evidence; :248 uses get_process_info. Both removed. Completion scan for this row: rg get_process_snapshot or asdict over the source file and its two test files returns no match. Finding, after this step alone mypy reported 2 errors at scripts/agent/lifecycle_router.py:145 because the router still delegated to the deleted accessor; that is the state procedure 08 exists to remove, so the gate was re-run after row 8 and is green. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | validation green for the row together with row 8, the two rows are one deletion sequence: the three test files plus the source, 174 passed over test_lifecycle + test_http_lifecycle + test_http_lifecycle_integration, tests/agent 5747 passed, mypy scripts/agent clean (173 source files, after row 8 removed the router delegation that was the only error), ruff clean, ruff format check pass, lint-imports 10 contracts kept, check_module_size all under 32768 B, generate_reference_table --check no drift. Full filtered suite confirmation: 19,754 passed, 1 skipped, junit testcases 19,755, the two deleted nodes accounted against the previous run; no flaky occurrence in this run. |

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
- **Requirement ID**: `REQ-004`, `REQ-005` (migrate tests, then delete the dict accessor)
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095035_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101148
- **Related target files**: `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`
