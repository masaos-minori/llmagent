# Plan: Confirm the shell-mcp production sandbox preconditions and record them in the contract and the checklist

## Goal
- Record the five maintainer-confirmed production facts (NC-016 version policy, NC-017 capability settings, NC-018 host-path isolation mechanism, NC-019 managing service mechanism, NC-020 Landlock runtime support) in their Resolution Target locations: the contract module and its owning documents state the confirmed policy, mechanism and operator preconditions, the contract carries the argument group for the confirmed mechanism, tests assert that group, and each resolved ledger entry is removed from the governance inventory.

## Priority
Medium

## Scope
- **In-Scope**: recording the five confirmed facts in their Resolution Target locations; adding the confirmed `--blacklist=` isolation argument group to the contract's argument builder with configuration-passed paths only; stating the confirmed enforcement level and operator preconditions in the sandbox document, the checklist and the deployment document; adding or adjusting tests for the confirmed argument group; removing the five resolved ledger entries.
- **Out-of-Scope**: writing a service unit, setting capabilities, or changing the host; changing the Firejail option or compile-time-support sets that are already decided; the unconfirmed elements not named by any NC (loopback, Unix-socket and read-only-root enforcement mechanisms, execution-identity privileges) stay with their existing stated skip reasons; other ledger entries (including the audout001 entries NC-011 and NC-012); config-key or service wiring that passes deployed path values at runtime (see Design).
- **Dependencies**: internal order NC-020 before NC-018, captured by `Implementation Target Files` row order; external dependency on maintainer confirmations is satisfied — the five facts were confirmed by maintainer-approved probes on 2026-12-10 (owner decision recorded this session). Related, no overlap: the audout001 issue (by id only).
  - **Depends on**: N/A: none

## Background
The five open Needs-Confirmation entries NC-016 to NC-020 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (rows at lines 495-583, status open, assigned maintainer) each ask the maintainer to confirm a production-host fact the shell-mcp sandbox contract depends on. Verified on the current tree (2026-12-10): the contract declares `MIN_SUPPORTED_VERSION: str | None = None` with no value; no `setcap`, `CAP_*` or unit-file capability directive and no `*.service` file exist anywhere in the repository; the contract names the isolated host paths as requirement names with no mechanism argument (`CWD_ARGS = ()`); the checklist "Shell Readiness Recovery" items for the service unit and the host-path mechanism carry inline Needs-confirmation markers; the contract lists `landlock` only as compile-time support. `shellmcp005` (isolation and readiness) is already archived, so the contract and checklist wait only on these five facts.

## Problem
The sandbox contract states requirements nothing in the repository can prove or enforce: the version requirement stays reported as unobserved, host-path isolation has no executable argument group so no test can assert a path is hidden, the privilege requirement is an unverifiable operator precondition, and the crash-recovery checklist item cannot name the mechanism that manages the service.

## Reason for Change
The five entries are maintainer decisions, they are now confirmed facts, and they share the contract module, three documents and one ledger; NC-018 cannot be decided before NC-020. The facts are time-sensitive because the deployed `mcp_shell` binary at `/opt/llm/bin/mcp_shell` predates the contract module (build-info source commit `6e1e5b4946`, deployed 2026-11-24), so production currently runs without the contract at all and the next deployment will be the first to enforce it. No runtime defect is claimed.

## Implementation Intent
Record each confirmed fact in the location its Resolution Target names, in the ledger order NC-020, NC-018, then NC-016, NC-017 and NC-019 (rows 1-8 of `Implementation Target Files`): the checklist records the Landlock and service-management answers and the confirmed wording for the version and privilege items; the contract module then carries the confirmed isolation argument group and the confirmed version-policy outcome, with `mcp_05_02_auth-profiles-and-sandboxing.md` stating the same policy, mechanism and enforcement level in the same change (no partial update); the deployment document records the operator privilege precondition; the two shell test modules assert the confirmed argument group; the five ledger rows are removed last, only after every Resolution Target is met. No fact is invented: every recorded value comes from the maintainer-confirmed probe record of 2026-12-10.

## Requirements
- `REQ-001`: Record the NC-020 confirmation in the checklist: the production kernel does not provide Landlock runtime support (`/sys/kernel/security/landlock` absent; Firejail reports "Landlock is disabled or not supported"), so no mechanism may depend on it; remove the inline Needs-confirmation marker on the host-path item.
- `REQ-002`: Record the NC-019 confirmation in the checklist: no service unit manages the shell service; it runs as an agent-managed subprocess (`startup_mode = "subprocess"` in `config/agent.toml`), an operator-owned mechanism outside the repository; remove the inline Needs-confirmation marker.
- `REQ-003`: Carry the confirmed NC-018 mechanism in the contract module: a `--blacklist=<path>` argument group built from the configuration-passed paths, declared through a code-owned argument form so no deployed absolute path enters the contract (AC-10); the confirmed enforcement level (the real file is replaced inside the sandbox by a `nobody`-owned zero-byte placeholder whose content cannot be read or written through) is recorded in the module comments together with the NC-020 dependency.
- `REQ-004`: Record the NC-016 outcome: the maintainer confirmed that no version policy applies, so `MIN_SUPPORTED_VERSION` stays `None` and the contract comment records the confirmed outcome instead of an open question; no host version value is copied (AC-10).
- `REQ-005`: State the confirmed facts in `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`: the version policy paragraph (no policy applies, version check stays not-applicable), the isolated-host-paths paragraph (the `--blacklist=` mechanism and its enforcement level), and the operator privilege precondition paragraph (capabilities are an operator-provided precondition with no repository source); remove the three inline Needs-confirmation markers; this document and the contract module change in the same approved change (no partial update).
- `REQ-006`: Record the NC-017 confirmation in `docs/90_deployment/deployment_01_deployment.md`: the no-root and identity-switching privileges are an operator-provided precondition with no repository-defined capability setting.
- `REQ-007`: Update the wording that presents a confirmed fact as open: the checklist version-policy and privilege items, the contract `MIN_SUPPORTED_VERSION` and `COMPILE_TIME_SUPPORT` comments, and `scripts/mcp_servers/shell/shell_service_static_helpers.py` `_version_policy_error` docstring state the confirmed outcomes; behavior is unchanged (a policy with no value still cannot be satisfied or violated by any observed version).
- `REQ-008`: Remove each of the five ledger rows only when its Resolution Target has been met, and no resolved entry remains in the ledger while its inline marker remains in a source document (and the reverse), verified by `tools/check_needs_confirmation_inventory.py`.
- `REQ-009`: Add or adjust tests for the confirmed argument group: a unit case asserting the blacklist group the builder returns for case-supplied path names, and the integration case that runs the contract's own argument vector and asserts the confirmed enforcement level; skip reasons that cited an unconfirmed mechanism state the confirmed facts.
- `REQ-010`: Preserve decided behavior: the fail-closed posture, `CONTRACT_ARGS`, `REQUIRED_OPTIONS`, `COMPILE_TIME_SUPPORT`, `ISOLATED_HOST_PATHS` names and the executed vector for callers that pass no isolation paths are unchanged; the existing version-check and option-check reason codes are unchanged.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 Implementation Target Files Validation passed at `uv run python tools/finalize_plan.py --stage pre-freeze`; every row `Verified`, 20261210).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Modify: record the NC-020 Landlock confirmation and the NC-019 service-management confirmation in the "Shell Readiness Recovery" items, restate the version-policy and privilege items with the confirmed outcomes, and remove the inline Needs-confirmation markers | Resolution Target of NC-019 and NC-020; the items at lines 43, 47, 51 and 52 currently present confirmed facts as open questions | REQ-001, REQ-002, REQ-007, REQ-008 / AC-01, AC-02, AC-04 | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` items at lines 43, 47, 51, 52 carry `see NC-016`, `see NC-017`, `Needs confirmation; see NC-019` and `Needs confirmation; see NC-018` | `tests/deploy/` gate coverage via `uv run python tools/run_validation_gates.py` | Verified |
| `scripts/mcp_servers/shell/shell_sandbox_contract.py` | Modify: carry the confirmed blacklist isolation argument group (code-owned `--blacklist=` form plus builder parameter for configuration-passed paths) and record the confirmed NC-016 "no version policy" outcome and the NC-018/NC-020 decision in the module comments; values of `CONTRACT_ARGS`, `CWD_ARGS`, `ISOLATED_HOST_PATHS`, `REQUIRED_OPTIONS`, `COMPILE_TIME_SUPPORT` and `MIN_SUPPORTED_VERSION` stay as decided | Resolution Target of NC-016 and NC-018: "the confirmed mechanism recorded in `scripts/mcp_servers/shell/shell_sandbox_contract.py`"; the Required Action states the contract then carries the argument group | REQ-003, REQ-004, REQ-007, REQ-010 / AC-01, AC-03 | `scripts/mcp_servers/shell/shell_sandbox_contract.py` — `CONTRACT_ARGS` line 40 with the no-mechanism comment, `CWD_ARGS = ()` line 45, `ISOLATED_HOST_PATHS` names line 57, `COMPILE_TIME_SUPPORT` comment line 75-78 citing `UNK-04`, `MIN_SUPPORTED_VERSION: str | None = None` line 82 citing `UNK-01` Needs-Confirmation | `tests/mcp_servers/shell/test_shell_sandbox_contract.py`, `tests/integration/test_shell_firejail_isolation.py` | Verified |
| `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` | Modify: state the confirmed version policy, the confirmed isolation mechanism with its enforcement level, and the confirmed operator privilege precondition in the "Sandbox Argument Contract (shell-mcp)" section, and remove the three inline Needs-confirmation markers | Resolution Target of NC-016 and NC-018 (shared with the contract module) and Source File of NC-017; the paragraphs at lines 76, 80 and 82 present confirmed facts as unconfirmed | REQ-004, REQ-005, REQ-007 / AC-01, AC-03 | `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` section "Sandbox Argument Contract (shell-mcp)" at line 68, isolated-host-paths paragraph line 76, version-policy paragraph line 80, privilege paragraph line 82 | none: prose contract stated by the same change as `tests/mcp_servers/shell/test_shell_sandbox_contract.py` asserts | Verified |
| `scripts/mcp_servers/shell/shell_service_static_helpers.py` | Modify (comment/docstring wording only): state the confirmed NC-016 outcome in `_version_policy_error`'s docstring; the comparison behavior itself is unchanged | The docstring asserts the policy is awaiting owner confirmation, a stale claim once NC-016 is recorded; the helper consumes `MIN_SUPPORTED_VERSION`, `REQUIRED_OPTIONS` and `COMPILE_TIME_SUPPORT` from the contract | REQ-007 / AC-03 | `scripts/mcp_servers/shell/shell_service_static_helpers.py` `_version_policy_error` at line 419 with the `UNK-01` awaiting-confirmation docstring at lines 421-423; consumption at lines 427-431, 443-444, 530 | `tests/mcp_servers/shell/test_shell_security_validation.py` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Modify: record the NC-017 operator privilege precondition (no repository-defined capability setting; the operator provides the no-root and identity-switching privileges) as an explicit operator precondition | Resolution Target of NC-017: "the confirmed setting recorded in the deployment document, or an explicit record that the privilege is operator-provided" | REQ-006 / AC-01, AC-02 | `docs/90_deployment/deployment_01_deployment.md` section 2.3 "Starting Services" (line 157) already states operator-managed service boundaries and is the document that owns operator preconditions; no `setcap` or `CAP_*` directive exists anywhere in the repository (verified 2026-12-10) | none: documentation-only record | Verified |
| `tests/mcp_servers/shell/test_shell_sandbox_contract.py` | Modify: add a case asserting the blacklist argument group the builder returns for case-supplied path names and that no deployed path value enters the contract; keep the existing no-value policy pins and state the confirmed outcome in the policy case docstring | Testing Expectations of the source Issue: "If a mechanism or version value is added to the contract, add or adjust a test for the argument group" | REQ-009, REQ-010 / AC-03, AC-05 | `tests/mcp_servers/shell/test_shell_sandbox_contract.py` argument-vector case at lines 72-84, policy case pinning `MIN_SUPPORTED_VERSION is None` at line 121, isolated-names case at lines 141-146 | this file | Verified |
| `tests/integration/test_shell_firejail_isolation.py` | Modify: flip the isolated-host-paths case from the naming-only skip to a real-Firejail run of the contract's own vector asserting the confirmed enforcement level on a case-provided probe path, and update the skip-reason constants that cited the unconfirmed Landlock runtime and unconfirmed mechanism | The case docstrings state they skip because the mechanism and Landlock support are unconfirmed; both are now confirmed facts | REQ-001, REQ-003, REQ-009 / AC-03, AC-05 | `tests/integration/test_shell_firejail_isolation.py` `LANDLOCK_RUNTIME` constant at line 41, naming-only host-path case with skip at lines 194-199, `real_firejail_binary` skip-shape contract in the module docstring | this file | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: remove the five resolved NC-016 to NC-020 entries from the Part 2 inventory once every Resolution Target is met | Required Action "Remove each ledger entry only when its Resolution Target is met"; the inventory must not keep a resolved entry nor contradict an inline marker removal | REQ-008 / AC-02, AC-04 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` entries NC-016 at line 495, NC-017 at line 513, NC-018 at line 531, NC-019 at line 549, NC-020 at line 567, all Status open | `uv run python tools/check_needs_confirmation_inventory.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze) for the full validation procedure): applied — one row per existing file, exact repository-relative paths, tests and docs each on their own row, row order is the implementation sequence.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/shell/subprocess_runner.py` | Only caller of `build_child_args` (line 20, injected contract callable at line 42); its executed vector must stay byte-identical when no isolation paths are passed, which is how REQ-010 preservation is verified | REQ-010 |
| `tests/mcp_servers/shell/test_subprocess_runner.py` | Pins `contract.CWD_ARGS` (line 393) and the executed vector; must keep passing unchanged | REQ-010 |
| `tests/mcp_servers/shell/test_shell_security_validation.py` | Pins `MIN_SUPPORTED_VERSION is None` (line 429) and iterates `REQUIRED_OPTIONS` and `COMPILE_TIME_SUPPORT` (lines 395-465); must keep passing unchanged | REQ-010 |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Cross-document reference (line 104) that states the contract declares the argument contract and the integration module is its executing evidence; its wording must remain accurate after the target edits | REQ-005, REQ-009 |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Owns the closed reason-code vocabulary (`REASON_SANDBOX_VERSION_BELOW_POLICY`, `REASON_SANDBOX_OPTION_UNSUPPORTED`); no code is added or renamed by this Plan | REQ-010 |
| `config/agent.toml` | Source of the NC-019 record: `[mcp_servers.shell] startup_mode = "subprocess"` at lines 300-306 | REQ-002 |
| `config/shell_mcp_server.toml` | Source of the configuration-owned path shape (`shell_cwd_allowed_dirs`, `default_cwd` at lines 25-29) that Design cites for where path values live; unchanged by this Plan | REQ-003, Design |
| `docs/90_deployment/deployment_01_deployment.md` section 2.3 | Already states MCP servers auto-start as agent-managed subprocesses (no init script for any MCP server), the fact the NC-019 checklist record must agree with | REQ-002 |
| `tools/check_needs_confirmation_inventory.py` | Gate that cross-checks inline markers in `docs/` against the ledger inventory; run before and after the ledger removal | REQ-008 |
| `tests/conftest.py` | Collection-time Firejail shim the integration module docstring distinguishes its skip decision from; the flipped case must keep using `real_firejail_binary` | REQ-009 |

## Acceptance Criteria
- `AC-01` (REQ-001..REQ-006): Each of NC-016 to NC-020 is recorded in its Resolution Target location with the maintainer-confirmed fact, or the Plan reports it blocked and keeps the entry open; no entry is half-recorded.
- `AC-02` (REQ-008, REQ-010): No unit file, capability setting, version value or absolute isolation path appears anywhere that the maintainer did not confirm; a resolved entry is removed from the ledger, a blocked one stays; `tools/check_needs_confirmation_inventory.py` exits 0.
- `AC-03` (REQ-003..REQ-005, REQ-007): The contract module and `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` agree on the version policy (no policy applies) and the isolation mechanism (`--blacklist=`, enforcement level, paths configuration-passed), and changed in the same approved change.
- `AC-04` (REQ-008): The ledger removal is the last target row to change, and each removal names the Resolution Target change that met it.
- `AC-05` (REQ-009, REQ-010): `uv run pytest tests/mcp_servers/shell tests/integration/test_shell_firejail_isolation.py` passes, the new argument-group case passes on the real Firejail 0.9.76 host, every previously passing test still passes, and `uv run python tools/run_validation_gates.py` exits 0.

## Tests
- `tests/mcp_servers/shell/test_shell_sandbox_contract.py` (REQ-009): assert `build_child_args` with case-supplied path names returns the contract binary, the CWD group, the blacklist group (one `--blacklist=` entry per passed name), the contract arguments, the separator and the command unchanged; assert passing no paths yields the current vector byte-for-byte (REQ-010); assert the argument form carries no absolute path value (AC-10 shape rule, matching the existing isolated-names case).
- `tests/integration/test_shell_firejail_isolation.py` (REQ-001, REQ-003, REQ-009): the isolated-host-paths case runs the contract's own vector (`build_child_args` with a case-provided probe file and directory under the test-owned path) through `real_firejail_binary` and asserts the confirmed enforcement level: the probe path is present as an unreadable placeholder and its content is not readable; a failing isolation case is a finding, not a reason to weaken the vector (Issue constraint: no mechanism is chosen by which one makes a test pass).
- Skip-reason constants (REQ-007): reasons that cited the unconfirmed Landlock runtime or mechanism state the confirmed facts; cases for elements no NC covers (loopback, Unix socket, execution identity) keep skipping with their stated reasons.
- Regression pins (REQ-010): `tests/mcp_servers/shell/test_subprocess_runner.py` and `tests/mcp_servers/shell/test_shell_security_validation.py` run unchanged.
- Gates (Testing Expectations of the Issue): `uv run python tools/run_validation_gates.py` (after `git add -N` for any new file), `uv run pytest tests/mcp_servers/shell`, `uv run python tools/check_needs_confirmation_inventory.py`; record the actual commands and exit codes.

## Documentation Impact
Yes. `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` and `docs/90_deployment/deployment_01_deployment.md` record the confirmed policy, mechanism boundaries and operator preconditions (REQ-001, REQ-002, REQ-005, REQ-006); `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (Part 2 inventory in `docs/00_index.md`) removes the five entries on resolution (REQ-008). All four are rows of `Implementation Target Files`, so no additional document is named here.

## Assumptions
- The maintainer-approved probes run on 2026-12-10 on this production host (owner decision "proceed with the recommended options", recorded this session) are the maintainer confirmations for the five facts; the recorded facts are: no Firejail version policy applies; capability settings are an operator-provided precondition with no repository source; the confirmed isolation mechanism is `--blacklist=` with the placeholder enforcement level; the shell service is managed by the agent as a subprocess with no unit file; the production kernel does not provide Landlock runtime support.
- The probe host and the production host are the same machine (`/opt/llm` on this host); if the maintainer later separates them, the recorded mechanism and Landlock fact must be re-confirmed for the new host.
- The recorded mechanism is the argument-group shape only: the configuration keys that carry deployed path values for runtime enforcement are a follow-up (see Design and Risks); no config key is added by this Plan.
- `docs/90_deployment/deployment_01_deployment.md` section 2.3 is the owner of service-management facts, so the NC-019 checklist record must not contradict it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | NC-016: production Firejail version policy value | None: maintainer confirmed on 2026-12-10 that no version policy applies | Rows 2 and 3 record the confirmed outcome; `MIN_SUPPORTED_VERSION` stays `None` | False |
| UNK-02 | NC-017: where capability settings are defined | None: maintainer confirmed on 2026-12-10 they are operator-provided with no repository source | Rows 3 and 5 record the precondition | False |
| UNK-03 | NC-018: the host-path isolation mechanism | None: maintainer confirmed `--blacklist=` on 2026-12-10 after the probe showed `--exclude` is an invalid option and the placeholder enforcement level | Rows 2, 3, 6 and 7 carry and assert the argument group | False |
| UNK-04 | NC-019: the service unit managing the shell service | None: maintainer confirmed on 2026-12-10 there is no unit file; the agent manages the service as a subprocess | Row 1 records it consistent with `config/agent.toml` and `docs/90_deployment/deployment_01_deployment.md` section 2.3 | False |
| UNK-05 | NC-020: Landlock runtime support on the production kernel | None: maintainer confirmed on 2026-12-10 it is absent (securityfs Landlock file absent; Firejail reports "Function not implemented") | Row 1 records it; rows 2 and 7 state the dependency consequence | False |
| UNK-06 | Whether the placeholder enforcement level is sufficient for the audit-writer store specifically (the store is a SQLite file a running writer holds open) | No production run under the contract yet: the deployed binary predates the contract | The integration case asserts the general placeholder rule; production verification after the next deploy is an operational follow-up to report to the maintainer, not a repository blocker | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Modify items at lines 43, 47, 51, 52 | Low: prose items read by operators and `tools/check_needs_confirmation_inventory.py` | 5 | 2 | None: no deploy script reads the checklist |
| `scripts/mcp_servers/shell/shell_sandbox_contract.py` | Add argument-group shape and confirmed records | Medium: consumed by `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/shell/shell_service_static_helpers.py` and four test modules (consumer scan 2026-12-10) | 1 | 1 | None: contract is built into the `mcp_shell` binary by `deploy/build_binaries.sh` unchanged |
| `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` | Modify section lines 76, 80, 82 | Low | 2 | 2 | None |
| `scripts/mcp_servers/shell/shell_service_static_helpers.py` | Docstring wording only | Low | 3 | 2 | None |
| `docs/90_deployment/deployment_01_deployment.md` | Add one operator-precondition record | Low | 13 | 2 | None |
| `tests/mcp_servers/shell/test_shell_sandbox_contract.py` | Add/adjust cases | Low | 1 | 1 | None |
| `tests/integration/test_shell_firejail_isolation.py` | Flip one case to enforcement, update reason constants | Low: host-dependent integration layer | 1 | 1 | None |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Remove five inventory entries | Low: inventory read by the conformance checkers | 65 | 2 | None |

## Design
Decision record (maintainer-confirmed 2026-12-10, owner-approved): the five facts are recorded as confirmed, not re-derived. Mechanism choice reasoning kept auditable: candidates were profile-based blacklist, `--bind` and Landlock; the profile-style exclusion argument (`--exclude`) is an invalid option on this backend, Landlock runtime support is confirmed absent (NC-020), so `--blacklist=<path>` is the confirmed mechanism; the choice was not made by which one makes a test pass (Issue constraint) — probes ran before any test was written.

Contract shape under AC-10 and the pure-leaf import contract: `ISOLATED_HOST_PATHS` stays a set of configuration-owned names with no deployed path; the contract gains a code-owned argument-form constant (the `--blacklist=` prefix) and `build_child_args` gains an optional, defaulted isolation-paths parameter supplied by the service, emitting one blacklist entry per passed path inside the contract's declared order (binary, CWD group, contract arguments, isolation group, separator, command). With no paths passed the vector is unchanged, which keeps `scripts/mcp_servers/shell/subprocess_runner.py` and its tests byte-compatible (REQ-010). Version policy: value stays `None`; the confirmed outcome is that no policy applies, so the startup version check keeps reporting not-applicable and `REASON_SANDBOX_VERSION_BELOW_POLICY` stays defined but unreachable, exactly as `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` enumerates it.

Consumer-scan classification (`tools/scan_change_consumers.py`, seeds `shell_sandbox_contract`, `ISOLATED_HOST_PATHS`, `REQUIRED_OPTIONS`, `MIN_SUPPORTED_VERSION`, `COMPILE_TIME_SUPPORT`, `CWD_ARGS`, run 2026-12-10, testmon state `used`): target rows — the contract module, its two test modules, `scripts/mcp_servers/shell/shell_service_static_helpers.py` (stale docstring claim), the three docs and the ledger. Reference-only, not affected — `scripts/mcp_servers/shell/subprocess_runner.py` (defaulted parameter keeps its call), `tests/mcp_servers/shell/test_subprocess_runner.py` and `tests/mcp_servers/shell/test_shell_security_validation.py` (pins stay true under unchanged values), `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (its wording stays accurate: the contract still declares the contract and the integration module still reports observed evidence), `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (no code changes). No ADR test citation or inventory baseline names the seeds (scan categories `adr-test-citation` and `inventory` empty).

Predictable-fallout check: module size gate — the contract module grows by one constant and one parameter, far below any size ceiling; no pinned document counts name the five NC rows outside the ledger and the four checklist/doc paragraphs on the target rows; `tools/check_needs_confirmation_inventory.py` is the tool inventory that reads the markers and ledger; no generated block or tool inventory table names the seeds.

Deferred (explicitly out of scope): the config key and service wiring that passes deployed path values to `build_child_args` at runtime, and re-deploying `mcp_shell` (the deployed binary predates the contract). This Plan makes the mechanism declared, testable and documented; runtime enforcement follows the next deploy after the wiring is filed separately.

## Implementation steps
Each step cites rows of `Implementation Target Files`; the step sequence matches the table's row order.

1. **Phase 1: Record the confirmed NC-020 and NC-019 facts (row 1)**
   - [ ] Record the Landlock runtime confirmation on the host-path item and the no-unit/agent-managed confirmation on the service-unit item; restate the version-policy and privilege items with the confirmed outcomes; remove the inline Needs-confirmation markers (REQ-001, REQ-002, REQ-007; `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`)
   - [ ] Run `uv run python tools/check_needs_confirmation_inventory.py` and record the result (REQ-008 interim gate)
2. **Phase 2: Record NC-016 and NC-018 in the contract and its document, in one change (rows 2, 3, 4)**
   - [ ] Add the code-owned blacklist argument form and the defaulted isolation-paths parameter to the builder; record the confirmed mechanism, enforcement level and NC-020 dependency in the module comments; record the confirmed no-version-policy outcome in the policy comment (REQ-003, REQ-004, REQ-007; `scripts/mcp_servers/shell/shell_sandbox_contract.py`)
   - [ ] State the same version policy, mechanism, enforcement level and operator privilege precondition in the sandbox section and remove the three inline markers (REQ-004, REQ-005, REQ-007; `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`)
   - [ ] Update `_version_policy_error`'s docstring to the confirmed outcome, behavior unchanged (REQ-007; `scripts/mcp_servers/shell/shell_service_static_helpers.py`)
   - [ ] Commit rows 2-4 as one approved change (no partial update) and run `uv run pytest tests/mcp_servers/shell`
3. **Phase 3: Record NC-017 in the deployment document (row 5)**
   - [ ] Add the operator privilege precondition record consistent with section 2.3's service-management wording (REQ-006; `docs/90_deployment/deployment_01_deployment.md`)
4. **Phase 4: Assert the confirmed argument group in the contract unit tests (row 6)**
   - [ ] Add the blacklist-group case (case-supplied names, unchanged default vector, no absolute path value) and state the confirmed policy outcome in the policy case (REQ-009, REQ-010; `tests/mcp_servers/shell/test_shell_sandbox_contract.py`)
5. **Phase 5: Flip the integration host-path case to enforcement (row 7)**
   - [ ] Run the contract's own vector with a case-provided probe path through `real_firejail_binary` and assert the confirmed placeholder enforcement level; update the Landlock and mechanism skip-reason constants to the confirmed wording (REQ-001, REQ-003, REQ-007, REQ-009; `tests/integration/test_shell_firejail_isolation.py`)
6. **Phase 6: Remove the resolved ledger entries (row 8)**
   - [ ] Remove the NC-016 to NC-020 entries only after every Resolution Target row above has landed; run `uv run python tools/check_needs_confirmation_inventory.py` and `uv run python tools/run_validation_gates.py` and record exit codes (REQ-008; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)

### Release units
**Unit**: contract-doc-pair | **Phases**: 2 | **Reason**: rows 2, 3 and 4 must land in one approved change (the Issue's "no partial update" constraint); a contract-only commit would leave the document and the contract disagreeing on the mechanism, which the validation of AC-03 cannot pass alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/shell/shell_sandbox_contract.py` | Unit | `uv run pytest tests/mcp_servers/shell/test_shell_sandbox_contract.py` | New blacklist-group case passes; default vector unchanged; policy pins pass |
| `scripts/mcp_servers/shell/subprocess_runner.py` and `scripts/mcp_servers/shell/shell_service_static_helpers.py` | Unit regression | `uv run pytest tests/mcp_servers/shell/test_subprocess_runner.py tests/mcp_servers/shell/test_shell_security_validation.py` | All existing pins pass unchanged |
| `tests/integration/test_shell_firejail_isolation.py` | Integration (real Firejail 0.9.76 host) | `uv run pytest tests/integration/test_shell_firejail_isolation.py` | Host-path case enforces and passes; remaining cases skip with confirmed-wording reasons; a failure is a finding reported to the maintainer, not a vector change |
| All `docs/` target rows | Gate | `uv run python tools/run_validation_gates.py` after `git add -N` for new files | Pass |
| Ledger and inline markers | Gate | `uv run python tools/check_needs_confirmation_inventory.py` | Exit 0, no stale marker or resolved-entry finding |
| Import layer | Gate | `uv run lint-imports` | All contracts KEPT (contract stays a pure leaf) |

## Risks
- **Risk**: the recorded enforcement level (nobody-owned zero-byte placeholder, content unreadable) is a host-observed property of the confirmed mechanism, and production has never run the contract (the deployed binary predates it) → **Mitigation**: the integration case asserts the placeholder rule with a case-provided path on every run, and the plan reports production post-deploy verification of the audit-writer store specifically as a maintainer follow-up (`UNK-06`); no deployed path value is recorded in policy.
- **Risk**: intermediate commits where a document marker is removed while its ledger row is still open could trip the inventory checker → **Mitigation**: the ledger removal is the last phase and the checker runs at both ends; if an intermediate run reports a finding, the affected marker and row are reconciled in the same commit.
- **Risk**: the flipped integration case depends on the installed backend's blacklist behavior (host drift would break it) → **Mitigation**: the module's existing skip-shape rules stay in force (skip only for what the host cannot provide, reason names the requirement and the missing precondition); a real failure is a finding escalated to the maintainer, never a weakening of the argument vector.
- **Risk**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` line 104 could become stale if the integration module's skip wording changes materially → **Mitigation**: it cites the integration module as observed evidence generally, which stays true; the docs gate is run after the flip and any wording drift is corrected within the target-row set.
- **Risk**: Governance Docs Consistency CI is already red from the ci004 procedure queue, so gate results after this Plan must be read against that baseline → **Mitigation**: run `uv run python tools/run_validation_gates.py --base <pre-plan HEAD>` to compare against the pre-plan state and record both exit codes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: checklist records (row 1) | Pending | — | — | |
| 2 | Phase 2: contract + sandbox doc + helper wording (rows 2-4) | Pending | — | — | release unit contract-doc-pair |
| 3 | Phase 3: deployment document record (row 5) | Pending | — | — | |
| 4 | Phase 4: contract unit tests (row 6) | Pending | — | — | |
| 5 | Phase 5: integration enforcement case (row 7) | Pending | — | — | |
| 6 | Phase 6: ledger removal (row 8) | Pending | — | — | gated on rows 1-7 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-235105
- **Evidence revision**: da4753e8a7fa18f8ab6f58fe57f89328a84a18b3
- **Related target files**: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `scripts/mcp_servers/shell/shell_sandbox_contract.py`, `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, `scripts/mcp_servers/shell/shell_service_static_helpers.py`, `docs/90_deployment/deployment_01_deployment.md`, `tests/mcp_servers/shell/test_shell_sandbox_contract.py`, `tests/integration/test_shell_firejail_isolation.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background NC-020 bullet; Dependencies "NC-020 before NC-018" | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | 1 | AC-01 | `uv run python tools/run_validation_gates.py` | Planned |
| REQ-002 | Background NC-019 bullet | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | 1 | AC-01, AC-02 | `uv run python tools/check_needs_confirmation_inventory.py` | Planned |
| REQ-003 | Background NC-018 bullet; Constraints "contract module and its document change together" | `scripts/mcp_servers/shell/shell_sandbox_contract.py` | 2 | AC-03 | `tests/mcp_servers/shell/test_shell_sandbox_contract.py` | Planned |
| REQ-004 | Background NC-016 bullet | `scripts/mcp_servers/shell/shell_sandbox_contract.py`, `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` | 2 | AC-01, AC-03 | `tests/mcp_servers/shell/test_shell_sandbox_contract.py` | Planned |
| REQ-005 | Constraints; Acceptance Criteria bullet 3 | `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` | 2 | AC-03 | `uv run python tools/run_validation_gates.py` | Planned |
| REQ-006 | Background NC-017 bullet; Target Files deployment row | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-01, AC-02 | `uv run python tools/run_validation_gates.py` | Planned |
| REQ-007 | Constraints "existing option and support sets stay as they are" (wording-only status updates) | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `scripts/mcp_servers/shell/shell_service_static_helpers.py`, `tests/integration/test_shell_firejail_isolation.py` | 1, 2, 5 | AC-03 | `uv run pytest tests/mcp_servers/shell` | Planned |
| REQ-008 | Required Changes bullet 4 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 6 | AC-02, AC-04 | `uv run python tools/check_needs_confirmation_inventory.py` | Planned |
| REQ-009 | Testing Expectations | `tests/mcp_servers/shell/test_shell_sandbox_contract.py`, `tests/integration/test_shell_firejail_isolation.py` | 4, 5 | AC-03, AC-05 | `uv run pytest tests/mcp_servers/shell tests/integration/test_shell_firejail_isolation.py` | Planned |
| REQ-010 | Constraints; Out of Scope | `scripts/mcp_servers/shell/shell_sandbox_contract.py`, `tests/mcp_servers/shell/test_shell_sandbox_contract.py` | 2, 4 | AC-05 | `tests/mcp_servers/shell/test_subprocess_runner.py`, `tests/mcp_servers/shell/test_shell_security_validation.py` | Planned |
