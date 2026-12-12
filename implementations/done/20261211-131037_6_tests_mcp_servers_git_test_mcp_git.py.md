## Goal
Move the direct `git_server._cfg` field mutation in the `client` fixture into an isolated per-test fixture, keep the `autouse` audit fixture, and read condition codes in the response and recorded payload instead of `[DENIED]` text (REQ-004, REQ-005, REQ-009; AC-4, AC-5, AC-9).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the condition codes it reads are registered by the completed policy-config-contract plan, so the module cannot be certified apart from that plan's landing and the documentation rows.

## Assumptions
- The completed policy-config-contract plan's condition codes (path_not_allowed for the allowlist denial at `:86,103`) are members of the closed vocabulary; this row reads them as values, not message text, and registers nothing.
- The existing `client` fixture (`:421-431`) already restores through a `finally`, but it mutates fields on the shared module-level config object, which AC-4 forbids; isolation requires binding a fresh per-test config object to the service reference instead of mutating the shared one.
- The `autouse` audit fixture at `:27-31` is the recorded-payload source and stays unchanged; the completed policy-config-contract plan documents that deep-copying the shared config would silently detach the service (`tests/mcp_servers/git/test_git_security_compliance.py:69-73`), so this row follows that discipline.
- The dispatch-contract cases at `TestDispatchContract` (`:402`) are owned by the completed dedup plan's row (`implementations/20261211-104653_10_tests_mcp_servers_git_test_mcp_git.py.md`); this row does not touch them.
- The module carries no size ceiling (`tools/check_module_size.py` covers `scripts/` only).
- Measured at implementation time: the module now carries three `client` fixtures (`TestDispatchContract` `:484`, `TestAttributedOutcomeConsistency` `:653`, `TestCallToolAuditBranches` `:923`) plus two inline mutations (`:211-220`, `:979`), all of which mutate the module-level config object, so the isolated fixture replaces all of them; REQ-004 is a module-level rule and the completion criterion ("no module-level config object is mutated by this module") does not hold for a partial conversion.
- Measured at implementation time: the containment check reads the resolved list `GitService._allowed_repo_paths` (`scripts/mcp_servers/git/git_service.py:125`), not the config object, so a fresh config bound to the boundary alone leaves the service's view unchanged. The fixture therefore takes a `rebuild_service` switch: the two outcome-asserting classes rebuild the service from the fresh config, while `TestDispatchContract` keeps the module's service because its reachability probe is designed to fail for an unrelated reason once the boundary accepts the target, and rebuilding the service made the probe's branch-switch case reach git and return a body with no result key in a case this row does not own.

## Design decisions
- Per-test isolation by reference binding: the fixture binds a fresh `GitConfig` built from the test's values to the service reference and restores the original reference at teardown, so no other test can observe a mutated shared object and the service keeps reading the config through the same reference it captured at startup.

## Alternatives considered
- Keeping field mutation with restore: rejected — restore-after-mutation still exposes the shared object to tests running between mutate and restore, which is the order dependence AC-9 and AC-4 remove.
- Deep-copying the shared config: rejected — the completed plan's recorded comment shows a restored copy silently detaches the service from the object identity the boundary holds.

## Implementation
### Target file
`tests/mcp_servers/git/test_mcp_git.py`
### Procedure
- Replace the field assignments in the `client` fixture (`:421-431`) with a new isolated per-test fixture `_isolated_config (new)`: build a fresh `GitConfig` carrying the test's `allowed_repo_paths` and `read_only` values, bind it to the service reference, yield, and restore the original reference in `finally`; keep `TestClient` construction and `MCP_TEST_AUTH_HEADERS` unchanged. Landed form: the fixture builds the fresh config with `dataclasses.replace` over the loaded config and swaps `git_server._cfg` (and, by default, `git_server._service` through `build_service`), restoring both references in `finally`; the three `client` fixtures and the two inline mutation sites call it instead of assigning fields.
- Align the `[DENIED]`-text pins at `:86` and `:103`: assert the condition code for the case (path_not_allowed) in the response and in the recorded payload read through the kept `autouse` audit fixture at `:27-31`; keep the positive pin at `:89` (`err == ""`) as the pair. Landed form: those two pins and the positive pin were already converted by the completed policy-config-contract row (`reason.code == "path_not_allowed"`, `reason is OK_REJECTION`), so this row removed the one `[DENIED]` pin left in the module (the recorded-payload case, module `:225`) and kept the code pair that case already reads.
### Method
In-place fixture replacement using the module's existing `_svc` and `AuditClientFixture` patterns; no existing test is renamed or reordered.
### Details
Sites at HEAD `31b542d65`: `client` fixture at `:421-431`; `[DENIED]` pins at `:86,103`; `autouse` audit fixture at `:27-31`; the pins are in `test_empty_allowed_denies_all` (`:82`) and the recorded-payload pin at `:103`.

## Compatibility considerations
Tests that take `client` keep their signatures; only the config object behind the service changes shape. Read the landed form before editing: the completed dedup row added cases in this module and the completed policy-config-contract plan owns the condition-code registration; this row touches only the sites listed above.

## Security considerations
None added: the change isolates configuration state; no real network or socket access is introduced.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_mcp_git.py` | Unit | `uv run pytest tests/mcp_servers/git/test_mcp_git.py` | No `[DENIED]`-text pin remains; the pins read the condition code in response and recorded payload |
| `tests/mcp_servers/git/test_mcp_git.py` | Integration | `uv run pytest tests/mcp_servers/git/test_mcp_git.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9); no test observes a config mutated by another test |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
No module-level config object is mutated by this module, per-test configuration is isolated and restored by fixture teardown, the audit fixture is kept, and the module passes in isolation and in shuffled order.

## Out of Scope
The dispatch-contract cases owned by the completed dedup plan's row in this module; the condition-code registration owned by the completed policy-config-contract plan; the compliance module's fixture, which is a separate row of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | `_isolated_config` added; the three `client` fixtures and the two inline mutations now rebind a fresh config instead of assigning fields on the shared one; the residual `[DENIED]`-text pin is removed. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | No test added; two tests gained the `_isolated_config` parameter to rebind instead of mutate. No test is renamed or reordered. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Module run ordered and shuffled (two seeds): 46 passed every way; ruff check passes. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-12 | 2026-12-12 | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-004`, `REQ-005`, `REQ-009`
- **Source issue**: `issues/done/20261207-121311_gitreview007_git-tests-docs-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-084333_gitreview007_git-tests-docs-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-131037
- **Related target files**: `tests/mcp_servers/git/test_mcp_git.py`
