## Goal
Confirm the two mock-config sites keep configuration isolated per test and align the module's `[DENIED]`-text pins with the condition codes (REQ-004, REQ-005, REQ-009; AC-4, AC-5, AC-9).

## Scope
**Release unit**: contract synchronization

This row is one member of the synchronization unit: the condition codes it reads are registered by the completed policy-config-contract plan, so the module cannot be certified apart from that plan's landing and the documentation rows.

## Assumptions
- Re-verified at HEAD `31b542d65`, the issue's shared-mock-config claim does not hold for this module: the `mock_cfg` objects at `:1268-1269` and `:1300-1301` are per-test local `MagicMock` instances created inside `test_config_injection_format_pull_uses_passed_cfg` (`:1264`) and `test_config_injection_format_push_uses_passed_cfg` (`:1296`) and passed as arguments to `format_pull` and `format_push`; they are not bound to any service-level config object, so the module is already isolated and this row keeps that form rather than converting it.
- The condition codes the aligned pins read are members of the closed vocabulary registered by the completed policy-config-contract plan (path_not_allowed, protected_branch_denied, dirty_worktree_denied, detached_head_denied among them); this row reads them as values, not message text, and registers nothing.
- The nineteen `[DENIED]` pins are message-text pins inside dispatch assertion lists, the first at `:111,164,221,274`; the conversion to code assertions is executed here because the completed policy-config-contract plan's own row owns `tests/mcp_servers/git/test_git_security.py`, not this module. Measured at implementation time: fifteen of those nineteen already carry code assertions at the landed HEAD, and the five occurrences left are not assertion pins — they are the rejection text inside `snap.verify_preconditions.return_value` mocks in the read-only-bypass cases (module `:148,203,262,317,532`), where the read path never reads the value. The row converts them to the delivered `(False, Rejection)` shape, which is what the module's own mock contract should carry.
- The module carries no size ceiling (`tools/check_module_size.py` covers `scripts/` only).

## Design decisions
- The two mock-config sites are recorded as confirmed-isolated, not refactored: a per-test local mock passed as an argument satisfies AC-4 by construction, and replacing it with a fixture would add indirection without changing the isolation.
- Each `[DENIED]` pin becomes the condition code for its case, so a failure names the rule the pin describes; pins that assert a refusal list keep their shape and swap the text for the code.

## Alternatives considered
- Rebuilding the mock-config sites as an injected fixture: rejected — the sites are already isolated per test; AC-4 requires isolation, not a particular fixture shape.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_service_dispatch.py`
### Procedure
- Read the two sites before editing and confirm the `mock_cfg` objects remain per-test local mocks passed as arguments; record the confirmation in the two tests' docstrings and keep the shape unchanged. Landed sites: `:1511-1512` and `:1548-1549` (drifted from the frozen `:1268-1269,1300-1301` through sibling landings); both are confirmed local per-test mocks, and each docstring now records that.
- Align the `[DENIED]`-text pins, the first at `:111,164,221,274`, with the condition codes for their cases: the allowlist pins read path_not_allowed, the protected-branch pins read protected_branch_denied, the dirty-worktree pins read dirty_worktree_denied, and the detached-HEAD pin at `:221` reads detached_head_denied, following the recorded-payload shape the completed policy-config-contract plan's rows use. Landed form: the three dirty-worktree sites and the two detached-HEAD sites that were left carry the delivered typed pair instead of legacy text — `Rejection` with `dirty_worktree_denied` or `detached_head_denied` and the guard's own detail — and the module now holds no rejection-message text at all.
### Method
In-place text-to-code substitution using the module's existing dispatch and mock patterns; no new imports and no fixture change. No existing test is renamed or reordered.
### Details
Sites at HEAD `31b542d65`: confirmed per-test local `mock_cfg` at `:1268-1269,1300-1301`; `[DENIED]` pins at `:111,164,221,274` and the remaining fifteen pins in the module; the module is 1563 lines and carries no size ceiling.

## Compatibility considerations
Read the landed form before editing: the completed write-outcome-evidence row owns the dispatch pins for the outcome and reconciliation contracts, and the completed dedup plan removed the Git write tools from the retryable set, which the compliance module's fixture comment recorded as the order-dependence source; this row touches only the pins listed above and the two confirmed mock sites.

## Security considerations
None added: the change substitutes assertion values; no real network or socket access is introduced.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py` | No `[DENIED]`-text pin remains; every pin reads the condition code for its case |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Integration | `uv run pytest tests/mcp_servers/git/test_git_service_dispatch.py -p no:randomly` and a shuffled-order run | Order-independent, deterministic results (AC-9) |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The two mock-config sites are confirmed per-test isolated, no `[DENIED]`-text pin remains in the module, and the module passes in isolation and in shuffled order.

## Out of Scope
The `[DENIED]` pins in `tests/mcp_servers/git/test_git_security.py`, owned by the completed policy-config-contract plan's own row; the outcome and reconciliation pins owned by the completed write-outcome-evidence row in this module; the condition-code registration owned by the completed policy-config-contract plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-12 | 2026-12-12 | Five mock payloads now carry the delivered `Rejection` pair with the case's condition code; both config-injection docstrings record the confirmed per-test isolation. No test renamed or reordered. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-12 | 2026-12-12 | No test added: the row substitutes assertion values and records confirmations. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-12 | 2026-12-12 | Module run ordered and shuffled: 105 passed both ways; ruff check passes; no rejection-message text remains in the module. |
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
- **Related target files**: `tests/mcp_servers/git/test_git_service_dispatch.py`
