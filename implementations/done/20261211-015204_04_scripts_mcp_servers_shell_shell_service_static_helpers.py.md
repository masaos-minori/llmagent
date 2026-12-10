## Goal
- Update `_version_policy_error`'s docstring in the shell static helpers to state the confirmed NC-016 outcome — no version policy applies — instead of an awaiting-confirmation claim, with the comparison behavior byte-for-byte unchanged.

## Scope
**Release unit**: contract-doc-pair

- The stale-docstring correction for the confirmed version policy (`REQ-007`), and the behavior preservation of the comparison the helper performs (`REQ-010` preservation of existing reason codes).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: `scripts/mcp_servers/shell/shell_service_static_helpers.py:419` defines `_version_policy_error`, its docstring at `:421-423` states the policy "carries no value yet ... until the owner confirms the policy", and the function body at `:426-431` consumes `MIN_SUPPORTED_VERSION` from the contract; the consumption at `:443-444` and `:530` named by the Plan row is the surrounding startup validation that already treats a `None` policy as not-applicable.
- Row 2 (the contract module) lands in the same approved change; its `MIN_SUPPORTED_VERSION` comment records the confirmed outcome, and this docstring must agree with it rather than assert the question is still open.
- `tests/mcp_servers/shell/test_shell_security_validation.py` pins `MIN_SUPPORTED_VERSION is None` at `:429` and the version-check statuses; those pins must keep passing unchanged.

## Design decisions
- Docstring-only change (`REQ-007`): the sentence "until the owner confirms the policy" is replaced by the confirmed fact — the maintainer confirmed no version policy applies, the declared value stays `None` for that confirmed reason, and the comparison therefore cannot be satisfied or violated by any observed version — while the dotted-numeric-segment sentence stays as the explanation of what the comparison would do under a value (`AC-03` behavior wording).
- The `UNK-01` provenance tag is kept but reframed from an open question to a recorded outcome, because the module's comment style cites its unknowns and the contract module's paired comment does the same; removing the tag would disconnect the record from the shellmcp requirement lineage the surrounding comments use.
- No code change: the `None` short-circuit and the reason code are already correct under "no policy applies" — a policy with no value yields no failure today exactly as the Plan's Design states the version check stays not-applicable (`REQ-010`).

## Alternatives considered
- Deleting the docstring paragraph about the policy: rejected because the function's no-value behavior is non-obvious (why a version check that cannot fail is kept), and the Plan asks for confirmed outcomes stated, not claims removed into silence.
- Raising or logging when the policy is `None`: rejected — behavior change is out of this row (Plan row 4 "comment/docstring wording only"), and the startup path already reports the state as not-applicable.
- Also rewording the `_contract_state_check` docstring: rejected as unrelated — no confirmed fact makes any claim in it stale (`REQ-007` names only `_version_policy_error` in this file), and the Plan's out-of-scope rule forbids opportunistic edits.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service_static_helpers.py`

### Procedure
- In `_version_policy_error`'s docstring (`:421-423`), replace "until the owner confirms the policy" wording with the confirmed outcome: the maintainer confirmed (NC-016) that no version policy applies, the contract's declared value stays `None` for that confirmed reason, and no observed version can satisfy or violate a policy with no value (`REQ-007`).
- Keep the dotted-numeric-segment sentence and the function body at `:426-431` byte-for-byte unchanged (`REQ-010`).

### Method
- One docstring sentence replacement. No code, no signature, no import change.

### Details
- The `UNK-01` tag stays at the start of the paragraph as the provenance reference to the shellmcp unknown that NC-016 resolves, matching how the paired contract comment records the same outcome.
- The helper's consumption of `REQUIRED_OPTIONS` and `COMPILE_TIME_SUPPORT` (rows of the contract edited in row 2) is untouched here; its behavior against those unchanged values is exactly what the regression pins assert.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_security_validation.py` and `tests/mcp_servers/shell/test_shell_sandbox_contract.py` drive this function through `validate_sandbox_contract`; their version-policy pins (`NOT_APPLICABLE` for an unobserved policy, `FAILED` only under a monkeypatched value) pass unchanged because the body does not move (Plan row 4 related tests).
- The function is consumed inside this module only (`:443-444`, `:530`); no signature or return-shape change ripples anywhere.

## Security considerations
- Removing the stale "awaiting confirmation" claim keeps the startup validator's documented meaning aligned with the confirmed posture, so a reviewer cannot conclude the version gate is undecided and paper over it with a host version — the AC-10 rule the contract keeps.

## Rollback considerations
- A single docstring sentence restores the file; it pairs with the contract-doc release unit's commit, so a rollback reverts the three paired rows together. No data or configuration migration is involved.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_security_validation.py tests/mcp_servers/shell/test_shell_sandbox_contract.py -q` — all version-policy pins pass unchanged (`REQ-010`).
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean; a docstring edit produces no finding.
- `uv run python tools/check_module_size.py` — no finding; the file grows by one sentence.

## Completion criteria
- AC-01: the confirmed NC-016 outcome is recorded in this docstring with its provenance tag, replacing the awaiting-confirmation claim.
- AC-03: this docstring agrees with the contract module's paired version-policy comment in the same approved change.
- AC-05: every previously passing version-policy test still passes.

## Out of Scope
- The contract module's version comment (`scripts/mcp_servers/shell/shell_sandbox_contract.py`, row 2).
- The startup validation logic and reason codes (`REQ-010`; owned with `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, reference-only).
- Every other docstring or comment in this file that no confirmed fact makes stale (`REQ-007`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-042908 | 20261211-042908 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-042908 | 20261211-042908 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-042908 | 20261211-042908 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-042908 | 20261211-042908 |  |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `scripts/mcp_servers/shell/shell_service_static_helpers.py`
