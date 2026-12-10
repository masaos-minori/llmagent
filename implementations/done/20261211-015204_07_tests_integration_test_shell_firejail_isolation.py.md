## Goal
- Turn the integration module's naming-only host-path case into a real-Firejail enforcement case that runs the contract's own argument vector with a case-provided probe path and asserts the confirmed placeholder enforcement level, and restate the skip-reason constants that cited the unconfirmed Landlock runtime and mechanism with the confirmed facts.

## Scope
**Release unit**: N/A: not part of a release unit

- The flipped enforcement case (`REQ-001`, `REQ-003`, `REQ-009`), the confirmed-wording skip reasons (`REQ-007`), and the unchanged skip shapes for elements no NC covers.

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: the skip-vocabulary constants at `tests/integration/test_shell_firejail_isolation.py:40-46` (`LANDLOCK_RUNTIME` at `:41`, `MECHANISM_UNCONFIRMED` at `:42-44`, `PRIVILEGES` at `:46`), the naming-only host-path case with its skip at `:194-199`, and the `real_firejail_binary` skip shape declared in the module docstring (`:7-12`) and used by the run cases at `:109`, `:122`, `:135`.
- Row 2 (the contract module) landed in Phase 2 with `ISOLATION_ARG_PREFIX` and the `isolation_paths` parameter (row 2's procedure), and row 6 added the unit-level group case; this row is validated against that surface in Phase 5.
- This host satisfies the case's preconditions, re-verified in Step 3a: `firejail --version` reports 0.9.76 and the maintainer probe observed the placeholder enforcement (nobody-owned zero-byte, content unreadable) with the confirmed mechanism on this host.
- `tests/conftest.py`'s collection-time Firejail shim stays as it is: the skip decision remains made through `real_firejail_binary`, per the module docstring and the Plan's reference-file row.

## Design decisions
- The enforcement case is the flipped naming case itself, renamed `test_isolated_host_paths_are_blacklisted_as_unreadable_placeholders` (new): the Plan's row says the case flips from naming-only skip to a real run, and keeping the assertion that the contract's names carry no location value inside the same case preserves the naming evidence while adding the enforcement assertions the confirmation makes possible.
- The probe is a case-owned path built from `tmp_path`: a probe file containing a sentinel token and a probe directory, both passed as `isolation_paths` to `contract.build_child_args` through the module's existing vector helper extended with the same optional parameter; the child probe then asserts, inside the sandbox, that the probe path exists, has size 0, and reading it raises — the three observations that together state the confirmed enforcement level (`REQ-003`, AC-05).
- A failing isolation case is a finding, never a vector weakening: the case builds its vector exclusively through `contract.build_child_args` (module docstring rule at `:4-6`), and the only host-conditional is the existing `real_firejail_binary is None` skip with `MISSING_BINARY` (Plan Tests: "a failing isolation case is a finding, not a reason to weaken the vector").
- `LANDLOCK_RUNTIME` becomes the confirmed statement — runtime Landlock support is confirmed absent on the production kernel (NC-020) — and `MECHANISM_UNCONFIRMED` becomes the confirmed scoping statement — the contract declares a mechanism only for host-path isolation (confirmed, NC-018); the elements behind the remaining skips (authorized working directory, loopback, Unix socket) have no declared mechanism and keep skipping with their recorded host findings (`REQ-007`, Plan Tests bullet 3); `PRIVILEGES` stays as the confirmed operator-precondition wording it already carries.
- A host-side control assertion pins that blacklisting is sandbox-internal: after the run, the probe file on the host still holds its sentinel content — the confirmed enforcement level replaces the file inside the sandbox, not the store outside it (`UNK-06` framing for the audit-writer follow-up).

## Alternatives considered
- Keeping the naming case and adding a second enforcement case: rejected because the naming case's skip line is the artifact the confirmation invalidates; leaving it would keep a skip reason that states a now-false premise (mechanism unconfirmed).
- Probing with one of the real isolated store paths (the audit writer store): rejected — AC-10 and the module's reason rule (`:12`) forbid host path values in the case; a case-owned `tmp_path` probe exercises the same mechanism on a path the test owns and can safely mutate.
- Asserting only "read fails": rejected because the confirmed enforcement level is three observations (present, zero-byte, unreadable); asserting only the read failure would also pass under a full removal of the path, which is a different enforcement level than the one recorded in row 2 and row 3.
- Flipping the read-only-root case because Landlock is now confirmed: rejected — confirming absence removes an unknown but adds no enforcement for that element; no NC confirmed a mechanism for it, so it keeps skipping with the confirmed-wording reason (Plan Tests bullet 3).
- Changing the module's skip decision to use the conftest shim: rejected — the docstring draws the distinction deliberately (Plan reference-file row for `tests/conftest.py`), and the flipped case keeps `real_firejail_binary` as its host gate.

## Implementation
### Target file
`tests/integration/test_shell_firejail_isolation.py`

### Procedure
- Replace the case at `:194-199` with `test_isolated_host_paths_are_blacklisted_as_unreadable_placeholders` (new): skip when `real_firejail_binary is None` with `_reason("host_path_isolation", MISSING_BINARY)`; build a probe file (sentinel content) and probe directory under `tmp_path`; run the child through the vector from `contract.build_child_args(AUTHORIZED_CWD, child, isolation_paths=[...])` (extension below) with the probe assertions `os.path.exists`, `os.path.getsize == 0` and a read attempt, reporting the observed state as the module's JSON state line; assert the state is the placeholder-with-unreadable-content state and, after the run, assert the host-side probe file still contains its sentinel (`REQ-001`, `REQ-003`, `REQ-009`).
- Extend `_executed_vector` at `:54-66` with the same optional `isolation_paths` parameter, pass it to `contract.build_child_args`, and extend its shape assertion to include the `contract.ISOLATION_ARG_PREFIX` group between the contract arguments and the separator only when paths are passed; the no-paths default keeps the existing assertion and vector unchanged (`REQ-010` preservation of the other cases' vectors).
- Reword `LANDLOCK_RUNTIME` at `:41` and `MECHANISM_UNCONFIRMED` at `:42-44` to the confirmed facts described in Design decisions, keeping `_reason` unchanged, so the read-only-root skip at `:165` and the authorized-cwd, loopback and Unix-socket skips at `:159`, `:175` and `:185` state confirmed facts (`REQ-007`).
- Update the module docstring's skip-shape paragraph (`:7-12`) to record that the host-path mechanism is confirmed and enforced by this module while elements with no declared mechanism keep asserting the naming only (`REQ-007`).
- Leave every other case (`:99`, `:109`, `:122`, `:135`, `:152`, `:162`, `:167`, `:177`, `:187`), the `PRIVILEGES` and `MISSING_BINARY` constants, and `tests/conftest.py` unchanged.

### Method
- One renamed and rewritten test function, one optional parameter on an existing helper, two constant rewordings, one docstring paragraph update; no new fixture and no new module.

### Details
- The probe state probe reuses the module's `_probe` shape (`:88-97`) with a compound attempt so one JSON state reports existence, size and readability; the sentinel content is a short token so the host-side control assertion compares exactly.
- The case names both a file and a directory as isolation paths because `ISOLATED_HOST_PATHS` names both store-shaped entries (a file store and directories), and the confirmed enforcement level was observed for the mechanism generally, not for one shape (`REQ-003`).
- The directory probe assertion is existence plus unreadability (listing raises), matching the placeholder rule without asserting the directory's byte size, which the probe record did not state.

## Compatibility considerations
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:104` (reference-only) states the integration module is the contract's executing evidence; after the flip that wording is more accurate than before (real enforcement evidence exists), and the docs gate is run after this row (Plan Risk 4).
- The module keeps its `contract` + `integration` markers and its skip-shape rules; only reasons and one case change, so taxonomy classification is unchanged (`AC-05` environment: run on the real Firejail 0.9.76 host).
- The other cases' vectors are produced through the same helper with the default parameter, so their executed vectors and assertions stay byte-identical (`REQ-010`).

## Security considerations
- The flipped case is the executable evidence that the confirmed mechanism actually hides content on this host class — the fact the Plan's Problem says nothing could previously prove ("no test can assert a path is hidden").
- The host-side control assertion prevents a false sense of enforcement scope: it records that enforcement is sandbox-internal, keeping the audit-writer store verification (`UNK-06`) an explicit production follow-up rather than an implied guarantee.

## Rollback considerations
- The renamed case, the helper parameter and the constant rewordings revert as a unit; they depend on the row-2 contract surface (`ISOLATION_ARG_PREFIX`, `isolation_paths`), so a rollback of row 2 requires this row's rollback too. The naming-only evidence can be restored from git history if the mechanism decision is ever revisited.

## Validation plan
- `uv run pytest tests/integration/test_shell_firejail_isolation.py` — the flipped case passes on the real Firejail 0.9.76 host; a failure is recorded as a finding for the maintainer, not a vector change (`AC-05`, Plan Validation plan row).
- `uv run pytest tests/mcp_servers/shell tests/integration/test_shell_firejail_isolation.py` — the named set passes; previously passing cases pass or skip with confirmed-wording reasons (`AC-05`).
- `uv run python tools/check_mock_patch_targets.py` — clean; the case adds no patch target.
- `uv run ruff check && uv run ruff format --check` — clean.

## Completion criteria
- AC-03: the flipped case asserts the confirmed enforcement level through the contract's own vector, agreeing with row 2's comments and row 3's statements.
- AC-05: the named command set runs on the real host, the new case passes, and every previously passing test still passes or skips with a stated confirmed reason.
- AC-01: the confirmed Landlock absence (NC-020) is recorded in this module's reason vocabulary, and no case skips on an unconfirmed-mechanism premise anymore.

## Out of Scope
- The contract surface the case exercises (`scripts/mcp_servers/shell/shell_sandbox_contract.py`, row 2).
- The unit-level group case (`tests/mcp_servers/shell/test_shell_sandbox_contract.py`, row 6).
- Enforcement for loopback, Unix socket, read-only root and execution identity — no NC confirmed their mechanisms; they keep skipping with confirmed-wording reasons (`REQ-007`).
- Production verification of the audit-writer store after the next deploy, reported to the maintainer (`UNK-06`).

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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-007`, `REQ-009`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `tests/integration/test_shell_firejail_isolation.py`
