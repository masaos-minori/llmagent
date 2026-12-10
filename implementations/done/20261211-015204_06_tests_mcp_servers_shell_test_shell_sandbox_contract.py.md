## Goal
- Assert the confirmed blacklist isolation argument group in the contract's unit test module: one case for the group the builder returns for case-supplied path names, one pin that the no-paths vector is unchanged, and one shape assertion that the argument form carries no absolute path value — while the existing no-value policy pins keep passing and their docstring states the confirmed outcome.

## Scope
**Release unit**: N/A: not part of a release unit

- The new argument-group cases (`REQ-009`) and the preservation pins for the unchanged default vector and decided values (`REQ-010`), plus the confirmed-outcome wording of the policy case docstring (`REQ-007` scope on this module's policy case).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: the argument-vector case at `tests/mcp_servers/shell/test_shell_sandbox_contract.py:72-84`, the policy case pinning `MIN_SUPPORTED_VERSION is None` at `:121`, and the isolated-names case at `:141-146`; the module's constants `AUTHORIZED_CWD` and `COMMAND` already exist for vector assembly.
- Row 2 (the contract module) landed in the Phase 2 commit with `ISOLATION_ARG_PREFIX` and the `isolation_paths` parameter (row 2's procedure); this row is validated against that surface, which is why the Plan places it in Phase 4 after Phase 2.
- Case-supplied path names are test-local names (for example a relative probe path), never a deployed path: AC-10 applies to the test file as much as to the contract.

## Design decisions
- One new case `test_blacklist_group_carries_one_entry_per_supplied_path` (new), assembling the vector with case-supplied relative path names and asserting four facts at once: the binary, CWD group and contract arguments keep their positions; the isolation group sits between the contract arguments and the separator with exactly one `ISOLATION_ARG_PREFIX + name` entry per supplied name; the separator and command stay last and unchanged (`REQ-009`, the Tests section of the Plan).
- The unchanged-default pin is an assertion inside the same new case rather than an edit of `test_argument_set_is_the_contract_for_the_authorized_cwd`: the existing case calls the two-argument shape and already pins today's vector, and a second call with the empty default in the new case proves the parameter did not move the group positions for callers that pass nothing (`REQ-010`, the byte-for-byte default-vector requirement).
- The no-absolute-path rule is asserted on the constant, not on the case's own inputs: every supplied name is relative by construction in the test body, and the assertion checks `ISOLATION_ARG_PREFIX` itself carries no `/` and starts with `--`, mirroring how `test_isolated_host_paths_are_names_without_a_deployed_path` at `:141-146` pins the names set (AC-10 shape rule from the Tests section).
- The policy case at `:111-138` keeps every assertion byte-for-byte (the `None` pin, the NOT_APPLICABLE status, the monkeypatched FAILED pair) and only its docstring's `UNK-01` sentence is restated to the confirmed outcome, because `REQ-007` asks the wording to stop presenting the confirmed policy as open while `REQ-010` keeps the pins (`Plan Tests`: "state the confirmed outcome in the policy case").

## Alternatives considered
- Parameterizing the new case over several path-count shapes: rejected — the group rule is uniform (one entry per name), and one case with two names plus the empty-default assertion covers both the non-empty and empty shapes without a table that hides which shape broke.
- Editing the existing vector case at `:72-84` to pass paths: rejected because that case is the decided-surface pin for the no-isolation vector; mixing the new group into it would blur the `REQ-010` evidence (what byte-identity today means) with the new behavior.
- Asserting the blacklist entries reach the child's view (reading a real file): rejected for this module — that is enforcement evidence, owned by the integration module (row 7) through `real_firejail_binary`; this file asserts the builder's returned vector only.
- Asserting deployed path names from `config/shell_mcp_server.toml`: rejected — AC-10 and the isolated-names pin exist exactly to keep deployed values out of contract assertions; case-supplied relative names carry the same shape rule.

## Implementation
### Target file
`tests/mcp_servers/shell/test_shell_sandbox_contract.py`

### Procedure
- Add `test_blacklist_group_carries_one_entry_per_supplied_path` (new): call `build_child_args` with `AUTHORIZED_CWD`, `COMMAND` and two case-supplied relative names; assert the binary first, the CWD group equal to `contract.CWD_ARGS` in place, the contract-arguments group in place, the isolation group as one `contract.ISOLATION_ARG_PREFIX + name` entry per supplied name positioned after the contract arguments and before `contract.ARG_SEPARATOR`, and the command unchanged after the separator; within the same case, call with the default (no isolation paths) and assert the returned vector equals the existing two-argument vector element-for-element (`REQ-009`, `REQ-010`).
- Assert in the same case that `contract.ISOLATION_ARG_PREFIX` contains no `/` and every emitted entry is the prefix concatenated with a relative case name — no absolute path value in the argument form (AC-10 shape rule).
- Restate only the `UNK-01` sentence in the policy case docstring at `:116-119` to the confirmed outcome (no version policy applies, which is why the policy carries no value); keep the case's assertions at `:121-138` byte-for-byte (`REQ-007`, `REQ-010`).
- Leave every other case, helper and constant in the file unchanged, including the isolated-names case and the disjoint-groups case.

### Method
- One new test function reusing the module's existing `AUTHORIZED_CWD` and `COMMAND` constants, plus one docstring sentence edit; no new fixture, no new import.

### Details
- The group-position assertion is written by slicing the returned vector at `len(CONTRACT_ARGS)` offsets after the CWD group, mirroring the existing case's slicing style at `:77-84` so the two vector pins read as one family.
- The case-supplied names are short relative names (two of them), one deliberately containing a subdirectory separator, to show the group is one entry per path regardless of the name's shape while staying path-free of host locations.

## Compatibility considerations
- `tests/mcp_servers/shell/test_subprocess_runner.py` and `tests/mcp_servers/shell/test_shell_security_validation.py` are regression pins that run unchanged (`REQ-010`, Plan Tests); this row touches neither file.
- The existing vector, option-support, policy and isolated-names cases in this module keep their assertions byte-for-byte; only the policy case's docstring wording changes (`AC-03` wording consistency with row 2's comment and row 4's docstring).
- The module's classification (contract pins in an existing test module) is unchanged; no taxonomy baseline entry moves.

## Security considerations
- The new case makes "a supplied host path becomes a sandbox isolation argument" an executed assertion instead of a design claim — the exact gap the Plan's Problem states ("host-path isolation has no executable argument group so no test can assert a path is hidden").
- Keeping deployed values out of the assertion keeps the AC-10 invariant testable: a future change that hardcodes a deployed path into the contract or into this pin fails here.

## Rollback considerations
- The new function and the docstring sentence revert with the paired contract row (whose constant and parameter this case asserts); removing this case alone leaves the contract surface unasserted, so rollback is unit-level with row 2, not case-level.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py -q` — the new case passes on the row-2 surface; all existing cases pass unchanged (`AC-05`).
- `uv run pytest tests/mcp_servers/shell` — the whole shell test set passes, including the `test_subprocess_runner.py` and `test_shell_security_validation.py` regression pins (`REQ-010`).
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean.
- `uv run python tools/check_mock_patch_targets.py` — clean; the case adds no patch target.

## Completion criteria
- AC-03: the new case asserts the group the confirmed mechanism declares, matching the contract and the paired document's statements.
- AC-05: the named command set passes and every previously passing test still passes.
- AC-02: the module records no deployed path or version value — the shape rule is asserted on the prefix constant and relative case names.

## Out of Scope
- The enforcement-level evidence through a real Firejail run (`tests/integration/test_shell_firejail_isolation.py`, row 7).
- The contract surface the case asserts (`scripts/mcp_servers/shell/shell_sandbox_contract.py`, row 2).
- Any config key or service call-site change that supplies real paths to the parameter (Plan Out-of-Scope follow-up).
- The regression pins in `tests/mcp_servers/shell/test_subprocess_runner.py` and `tests/mcp_servers/shell/test_shell_security_validation.py`, which must not change.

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
- **Requirement ID**: `REQ-007`, `REQ-009`, `REQ-010`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `tests/mcp_servers/shell/test_shell_sandbox_contract.py`
