## Goal
- Give the sandbox contract the confirmed host-path isolation mechanism — a code-owned `--blacklist=` argument form plus a defaulted isolation-paths parameter on the builder — and record the confirmed no-version-policy outcome and the confirmed Landlock dependency in the module comments, without changing any decided value or the executed vector for callers that pass no isolation paths.

## Scope
**Release unit**: contract-doc-pair

- The confirmed isolation argument group (`REQ-003`), the confirmed version-policy outcome in the policy comment (`REQ-004`), the confirmed-outcome wording of the module comments (`REQ-007`), and the preservation of every decided value and the unchanged default vector (`REQ-010`).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: `CONTRACT_ARGS` at `scripts/mcp_servers/shell/shell_sandbox_contract.py:40`, `CWD_ARGS = ()` at `:45`, `ISOLATED_HOST_PATHS` at `:57-63`, the compile-time-support comment at `:75-78`, `MIN_SUPPORTED_VERSION: str | None = None` at `:82`, and `build_child_args(cwd, argv)` at `:85-107` returning binary, CWD group, contract arguments, separator, command.
- The only caller passes the builder as a two-argument callable (`scripts/mcp_servers/shell/subprocess_runner.py:20`, injected default at `:42`); a defaulted third parameter keeps that call and its type annotation valid, which is how `REQ-010` preservation holds.
- The confirmed facts come from the 2026-12-10 probes recorded in the Plan: `--blacklist=<path>` is the mechanism (`--exclude` is an invalid option on this backend), the enforcement level is a nobody-owned zero-byte placeholder replacing the real file inside the sandbox, content unreadable and unwritable through it, and Landlock runtime support is absent on the production kernel.

## Design decisions
- The contract carries the argument form, not the paths (`REQ-003`, AC-10): a module constant `ISOLATION_ARG_PREFIX` (new) holds the `--blacklist=` prefix with a comment stating that path values are configuration-passed and never declared here, mirroring how `ISOLATED_HOST_PATHS` already keeps names without deployed locations.
- `build_child_args` gains a keyword parameter `isolation_paths` (new), typed `Sequence[str]` with a default empty tuple, and emits one `--blacklist=` entry per passed path inside the declared order — binary, CWD group, contract arguments, isolation group, separator, command — exactly the group position the Plan's Design declares; with the default empty the returned vector is byte-identical to today's (`REQ-010`).
- The mechanism is declared by the contract but supplied by the service: the builder signature is the code-owned shape, and no config key or service call site changes in this Plan (Assumptions: the runtime wiring is a separate follow-up), so the contract becomes declared and testable now while production enforcement follows the next deploy.
- The comments record confirmed facts with their NC provenance (`REQ-007`): the version-policy comment states the maintainer confirmed no policy applies and the value stays `None` for that reason rather than for an open question; the compile-time-support comment states Landlock runtime support is confirmed absent and this set therefore states compile-time capability only, keeping the confirmed `COMPILE_TIME_SUPPORT` value untouched (`REQ-010`).
- The `CONTRACT_ARGS`, `CWD_ARGS` and `build_child_args` comments that today say the mechanism "is unconfirmed" are reworded to the confirmed record; values stay exactly as decided, including `CWD_ARGS = ()` — the isolation group is a separate group, so nothing hides or makes read-only the authorized working directory (`REQ-010`, the CWD-scoped write rule).

## Alternatives considered
- Naming the paths in the contract (a `--blacklist=/opt/llm/...` constant list): rejected outright — AC-10 forbids a deployed absolute path entering the contract, and `ISOLATED_HOST_PATHS` stays names-only; only the prefix is code-owned.
- Reusing `CWD_ARGS` to carry the blacklist entries: rejected because the comment at `:43-44` and the `test_read_only_root_group_cannot_apply_to_the_authorized_cwd` pin establish the CWD group as the working-directory rule; mixing the isolation group into it would blur two decided groups and could hide the CWD (`REQ-010`).
- Placing the isolation group after the separator: rejected because the separator splits contract arguments from the command; blacklist entries placed after it would become child command arguments rather than sandbox arguments.
- Recording the enforcement level as code (a mode or ownership check): rejected because the enforcement level is a host-observed property of the confirmed mechanism; it is recorded in comments here and asserted by the integration case (row 7), not implemented here.
- Deleting the `landlock` entry from `COMPILE_TIME_SUPPORT` since runtime support is absent: rejected because `REQ-010` keeps the decided support set — the set states what must be compiled in, and the confirmed fact is about runtime support on this kernel, which the comment now states.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_sandbox_contract.py`

### Procedure
- Add `ISOLATION_ARG_PREFIX` (new) after `ARG_SEPARATOR` with a comment stating the confirmed mechanism (`--blacklist=<path>`, NC-018), the enforcement level (the real file is replaced inside the sandbox by a `nobody`-owned zero-byte placeholder whose content cannot be read or written through), and the confirmed dependency: Landlock runtime support is absent on the production kernel (NC-020), so no mechanism may depend on it (`REQ-003`).
- Extend `build_child_args` with the keyword parameter `isolation_paths` (new), typed `Sequence[str]` with a default empty tuple, and build the isolation group by prefixing each passed path with `ISOLATION_ARG_PREFIX` (new), inserted between the contract-arguments group and `ARG_SEPARATOR`; update the docstring Args entry for the parameter and the Returns sentence to name the isolation group in the declared order (`REQ-003`).
- Reword the `CONTRACT_ARGS` comment (no mechanism carried while unconfirmed) and the `CWD_ARGS` comment (stays empty until confirmed) to the confirmed record without touching the values (`REQ-007`, `REQ-010`).
- Reword the `COMPILE_TIME_SUPPORT` comment at `:75-78` from "Runtime support ... is unconfirmed" to the confirmed absence (NC-020) with the compile-time-only meaning kept, and the `MIN_SUPPORTED_VERSION` comment at `:81-82` from an open `Needs-Confirmation` to the confirmed outcome: the maintainer confirmed no version policy applies, so the value stays `None` and the startup version check stays not-applicable (`REQ-004`, `REQ-007`).
- Keep `SANDBOX_BINARY`, `ARG_SEPARATOR`, `ISOLATED_HOST_PATHS`, `REQUIRED_OPTIONS`, `REQUIRED_ISOLATION_ELEMENTS`, `CONTRACT_ARGS`, `CWD_ARGS`, `COMPILE_TIME_SUPPORT` and `MIN_SUPPORTED_VERSION` values byte-for-byte unchanged, and keep the return shape identical to today's when the new parameter's default is used (`REQ-010`).

### Method
- One new constant, one defaulted parameter plus its group expression, and four comment/docstring rewordings. No import changes; the module stays a pure leaf.

### Details
- The group emission is a list comprehension over the passed paths inside the existing concatenation, so the only executable path difference a caller can observe is the extra group when paths are passed; the empty default reproduces the current expression exactly.
- `ISOLATED_HOST_PATHS` keeps its names-only meaning (`audit_writer_store`, `server_config`, `index_directory`): the new parameter carries values supplied by the service from configuration, and this row does not add the config keys or the call-site wiring that supplies them (Plan Assumptions; the follow-up is filed separately).
- The startup version-check reachability is unchanged by the comment edit: `REASON_SANDBOX_VERSION_BELOW_POLICY` stays defined and unreachable under a `None` policy, exactly as `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` enumerates it (Plan Design; that document is reference-only).

## Compatibility considerations
- `scripts/mcp_servers/shell/subprocess_runner.py` calls `contract(cwd, argv)` with the injected default callable typed `Callable[[str, Sequence[str]], list[str]]` at `:42`; a function with a defaulted third parameter satisfies that annotation and its executed vector is unchanged, so `tests/mcp_servers/shell/test_subprocess_runner.py` (its `contract.CWD_ARGS` pin at `:393` and vector pins) passes unchanged (`REQ-010`).
- `scripts/mcp_servers/shell/shell_service_static_helpers.py` imports `MIN_SUPPORTED_VERSION`, `REQUIRED_OPTIONS` and `COMPILE_TIME_SUPPORT` from this module; unchanged values keep its startup path and `tests/mcp_servers/shell/test_shell_security_validation.py` passing unchanged.
- The paired document row (row 3) states the same mechanism, enforcement level and version policy in the same approved change — a contract-only commit would leave the document and the contract disagreeing, which is why the Plan declares the release unit (`AC-03`).
- Module size: one constant and one parameter, far below the module-size gate ceiling (Plan predictable-fallout check).

## Security considerations
- The isolation mechanism moves from "named requirement with no executable form" to a declared argument group, which is what lets tests and reviewers assert that a path is hidden instead of trusting a prose claim (`REQ-003`, the Plan's Problem statement).
- Keeping deployed paths out of the contract (prefix-only constant, configuration-passed values) preserves AC-10 and keeps the fail-closed posture: a command runs with the contract's own vector, and no argument here can remove the authorized working directory's visibility or writability.

## Rollback considerations
- The constant, the parameter and the comment edits revert as one unit; a rollback also reverts the paired document row (release unit) and the two test rows that assert the group, because their assertions reference the new prefix constant and the new parameter. No data or configuration migration is involved.

## Validation plan
- `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py` — the new blacklist-group case passes and the existing vector, policy and isolated-names pins pass unchanged (`REQ-009`, `REQ-010`).
- `uv run pytest tests/mcp_servers/shell` — all shell module tests pass unchanged, including `test_subprocess_runner.py` and `test_shell_security_validation.py` (`AC-05`).
- `uv run lint-imports` — all contracts KEPT; the contract module stays a pure leaf (`Plan Validation plan`).
- `uv run ruff check && uv run ruff format --check && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — clean; the new constant and parameter produce no type or unused-name finding.
- `uv run python tools/check_module_size.py` — no finding.

## Completion criteria
- AC-01: NC-016 and NC-018 are recorded in this module's comments with the confirmed facts and their NC provenance; no open-question framing remains in the module.
- AC-02: no absolute isolation path or version value appears in the module — the only new value is the `--blacklist=` prefix (AC-10 shape rule).
- AC-03: this module and `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` agree on the version policy and the mechanism, landed in one approved change (release unit).
- AC-05: the decided values and the no-paths vector are unchanged, evidenced by the pins named in the Validation plan passing unchanged.

## Out of Scope
- The config keys and service wiring that pass deployed path values to the new parameter at runtime (Plan Out-of-Scope; separate follow-up).
- Re-deploying `mcp_shell` (Plan Deferred; the next deploy enforces).
- The document statements of the same facts (`docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, row 3) and the test assertions (rows 6 and 7).
- Any change to `REQUIRED_OPTIONS`, `COMPILE_TIME_SUPPORT`, `REQUIRED_ISOLATION_ELEMENTS` or the reason-code vocabulary owned by `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`.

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-007`, `REQ-010`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `scripts/mcp_servers/shell/shell_sandbox_contract.py`
