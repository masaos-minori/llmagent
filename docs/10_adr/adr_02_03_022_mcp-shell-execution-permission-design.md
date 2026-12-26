---
title: "ADR-022: Shell Execution Permission Design for Target Repositories"
area: governance
tags:
  - mcp
  - shell-execution
  - permission-design
  - sandbox
  - coding-profile
related:
  - mcp_05_01_access-control-and-allowlists.md
  - mcp_05_02_auth-profiles-and-sandboxing.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - governance_01_documentation-policy.md
  - governance_03_issue-and-uncertainty-management.md
  - adr_02_01_002_platform-config-isolation.md
  - adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
---

# ADR-022: Shell Execution Permission Design for Target Repositories

## Keywords

- shell execution
- permission design
- coding profile
- verification tool
- target repository
- firejail isolation
- approval model
- deny-by-default

## Status

Accepted

## Summary

Running tests and checks in a target repository is designed as a dedicated verification tool that
executes only operator-declared commands per repository, gated by a coding profile that an operator
enables explicitly and that is off by default. The general `shell_run` contract and the shipped
deny-by-default settings gain no new right from this decision. The design relies only on the
isolation elements verified by an executed probe on the production host on 2026-12-26, does not rely
on the elements the probe showed unenforced, and refuses execution whenever the sandbox backend or a
required support is missing.

## Context

### Problem

An Agent used to implement programs must run tests after it edits code. The shipped policy refuses
code execution: `pytest` is absent from `config/shell_mcp_server.toml` `command_allowlist` and its
argument contract is deny-all (frozen by the `shellmcp001` Plan), `python` and `python3` accept only
their non-executing forms, and the only allowed working directory is `/opt/llm/storage`, which is
also the file servers' write and delete directory. An edit-test-fix loop therefore has no execution
path. Widening `shell_run` without a design would give model-written code, repository test
configuration, and repository plugins the shell server's OS permissions as far as the sandbox does
not stop them.

### Constraints

- The sandbox backend stays `firejail`; `none` is never permitted (shell-mcp refuses to bind on a
  missing binary or an unsupported backend, and reports the posture as failed).
- The confirmed host-path masking mechanism (`--blacklist=` placeholders) is the only confirmed
  host-path isolation mechanism; Landlock runtime support is absent on the production kernel.
- Credential-shaped environment variables stay removed from child processes; every execution stays
  audited (ADR-018 audit boundary).
- Configuration ownership stays as ADR-002 assigns it: each server reads only its own config file.
- The Agent must not be able to change its own permission configuration by writing files.

## Assumptions

- Python repositories are supported first; other languages are a later extension (Review Trigger).
- The production host runs the Firejail binary; its isolation behavior is taken from the executed
  probe recorded in `Verification`, not from compile-time support claims.
- The running shell-mcp service resolves its configuration directory from the operator-provided
  environment variable `LLMAGENT_CONFIG_DIR` and reads the deny-by-default shipped
  `shell_mcp_server.toml`; the 2026-12-26 check confirmed the production config is byte-identical to
  the repository config.
- Re-evaluate if the deployment gains a second host, a non-local Agent caller, or a kernel with
  Landlock runtime support.

## Decision

### Decision Details

1. DD-01: The execution form is a dedicated verification tool, not a widened `shell_run`. The tool
   executes only commands the operator declared for the repository, and the caller supplies no
   arbitrary arguments — at most a restricted target selector (for example a test path within the
   target repository) that the tool validates against the declared command's shape. The general
   `shell_run` argument contract stays exactly as `shellmcp001` froze it.
2. DD-02: The threat model treats model-written code, repository test configuration, and repository
   plugins as untrusted input. They must not reach: credential-shaped environment variables (already
   removed by the child-process name filter), the audit writer store, server configuration, the index
   directory, the host root outside the declared target repository, or the external network. The
   audit store, server configuration, and index directory stay invisible through the confirmed
   `--blacklist=` placeholder mechanism.
3. DD-03: The design relies only on isolation elements an executed production-host probe confirmed
   (see `Verification`): sandbox creation, external-network absence, DNS absence, inherited-file-descriptor
   closure, host-path placeholder masking, host-loopback unreachability from the sandbox, and usable
   loopback inside the sandbox. The design does not rely on read-only root, Unix-socket isolation, or
   an identity switch, each of which the probe showed unenforced; they stay open confirmation items
   (NC-024, NC-025, NC-026) and are named in `Known Deviations`.
4. DD-04: A target repository lives under a dedicated writable root the operator declares in the
   shell-mcp configuration (`shell_cwd_allowed_dirs` extension), not under `/opt/llm/storage`, which
   stays the file servers' directory. Reads are confined to the target repository; the authorized
   working directory of a verification run is the target-repository path. The isolated host paths
   (audit writer store, server configuration, index directory) stay configuration-owned and are
   passed to the contract as `--blacklist=` values; the target repository stays the only writable
   directory in scope.
5. DD-05: The execution identity of the coding profile is a dedicated non-root OS user configured by
   the operator (`execution_user`), with the capability grants that identity switching requires as an
   operator privilege precondition. The 2026-12-26 probe shows today's `--noroot` run keeps the
   caller's uid and gid, so the profile's enabling precondition — the dedicated identity actually
   applied — is a follow-up implementation unit (`shellisolation001`), not satisfied by the shipped
   contract.
6. DD-06: Resource limits and timeout follow the shipped bounds: `max_memory_mb` (`RLIMIT_AS`),
   `max_timeout_sec` for the run timeout, `max_output_kb` for captured output, and the existing
   child-process limits on CPU time, open files, process count, and written file size. A verification
   run may not raise its own bounds.
7. DD-07: The network policy stays `--net=none`: no external network and no DNS. The probe shows a
   host loopback service is unreachable from inside the sandbox while a loopback listener binds and
   connects inside it, so a test-local server may run inside the run; verification results reach the
   caller only through captured output and files in the target repository, never through a socket.
8. DD-08: The approval model is per-declared-command. The operator declares the verification commands
   per repository; enabling the coding profile approves exactly those commands for repeated runs.
   Per-call approval is rejected for this path because it blocks the edit-test loop. Every execution
   and its approval basis stay audited.
9. DD-09: The right to execute in a target repository belongs to a coding profile: a separate profile
   that an operator selects by explicit configuration action, off by default, and whose enabling is
   an operator act, not a file write the Agent can perform. The general-purpose profile gains no new
   right from this ADR; no execution, no new allowlist entry, and no new working directory reaches it.
   `scripts/agent/tool_policy.py` has no profile-selection concept today; supplying one is a follow-up
   implementation unit (`shellprofile001`).
10. DD-10: Refusal-on-missing is fail closed: if the `firejail` backend, a required option, or a
    required support is missing, verification execution refuses with a reported environment error and
    the shell-mcp startup posture stays failed. The backend value `none` is never permitted for the
    coding profile in any environment.
11. DD-11: Self-modification guard: permission settings, the argument contract, and approval rules
    stay outside every directory the execution path can write. Because the execution's writable scope
    is the target repository (ADR-022 DD-04) and the servers' config directories are masked
    (ADR-022 DD-02) and never
    inside a target repository, no verification run can edit the configuration that governs it.

### Scope

- **Components**: the future verification tool (a new MCP tool surface), `scripts/mcp_servers/shell/`
  (configuration values it reads: declared commands, target root, execution identity),
  `scripts/agent/tool_policy.py` (coding-profile selection), `config/shell_mcp_server.toml`.
- **Decision target**: `mcp.shell-execution-permission` — how the Agent may execute verification in a
  repository it is modifying.

### Out of Scope

- The concrete tool schema, wire format, and UI of the verification tool (follow-up `shellverify001`).
- The profile-selection mechanism and its configuration keys (follow-up `shellprofile001`).
- The configuration layout of the declared commands and the target root (follow-up `shellrepo001`).
- The enforcement mechanisms for read-only root, Unix-socket isolation, and the identity switch, and
  the integration cases that turn today's skip shapes into executed ones (follow-up
  `shellisolation001`).
- Context assembly, tool result truncation, tool loop limits, and the git/GitHub write policies.
- Languages other than Python.

## Rationale

### 1. Security

Keeping the execution right outside `shell_run` means the general contract stays deny-by-default for
every caller that is not the explicitly enabled coding profile. A dedicated tool that accepts only
operator-declared commands gives model-written code no way to name an interpreter, a flag, or a path:
the command shape is decided by the operator before any repository code exists.

### 2. Correctness and Operational Fit

The edit-test-fix loop needs repeated runs without per-call human approval. Per-declared-command
approval keeps the human decision where it is informative (which commands verify this repository)
and makes the repeated runs mechanical. An external verifier (Option C) removes the loop; a widened
`shell_run` (Option A) moves the risk onto the argument contract for every user of the shell server.

### 3. Verifiability

The design relies only on elements an executed probe confirmed on the production host, and names each
unenforced element with its open confirmation item. An element with no mechanism (read-only root on
a Landlock-absent kernel) cannot be claimed by a design; it is either built by a follow-up unit or
not relied on.

## Alternatives Considered

### Alternative A: Widen the shell_run Argument Contract for Test Invocations

Rejected. `pytest -m`, `python -m`, and their flag space are exactly the shapes that let
model-written code reach the shell server's OS permissions; extending `_COMMAND_ARG_CONTRACT` would
make the general contract, used by every profile, carry the coding risk.

### Alternative B (adopted is ADR-022 DD-01): Dedicated Verification Tool with Operator-Declared Commands

Adopted. The operator declares the verification commands per repository; the tool runs only those.
The general contract stays narrow, and the execution right is a separate, explicitly enabled profile.

### Alternative C: Run Verification Outside the Agent and Read the Results

Rejected. It gives the Agent no in-loop edit-test-fix path: results arrive after the Agent has
finished editing, so failures cannot be fixed in the same turn, and the external runner either needs
its own credential and path setup or reproduces the same permissions question elsewhere.

## Consequences

### Positive Consequences

- The shipped `shell_run` contract, allowlist, and cwd allowlist stay unchanged for every existing
  caller; the general-purpose profile's behavior is byte-for-byte what `shellmcp001` froze.
- A concrete, auditable path to test-running exists without lowering any existing guard.
- The isolation gap becomes explicit: verified elements are relied on, unverified ones are named
  open confirmation items with a follow-up issue attached.

### Negative Consequences

- Four implementation units must be built and approved before any execution right exists; the design
  itself grants none.
- Local test servers that expect host-side reachability cannot talk across the sandbox boundary;
  only test-local servers inside the run are viable.

### Ongoing Risks

- The probe results are host facts, not guarantees: a kernel or Firejail update can change them. The
  `shellisolation001` follow-up converts today's skipped integration cases into executed ones so the
  verification stays automated instead of a one-day manual probe.

### Operational Consequences

- Operators declare verification commands per repository and enable the coding profile explicitly;
  until they do, no execution path exists even after the follow-up units are implemented.
- The dedicated execution identity and its capability grants become a deployment requirement of the
  coding profile (operator privilege precondition, as already stated for sandbox identity behavior).

### Security Consequences

- The untrusted-input boundary now includes repository test configuration and plugins, and the
  threat model names every protected region (credential-shaped environment variables, the audit
  writer store, server configuration, the index directory, the host root, the external network).
- Read-only root, Unix-socket isolation, and identity switching are stated as required-but-unenforced
  until `shellisolation001` supplies mechanisms; designs or operators must not assume them before
  then.

## Invariants

- INV-01: A verification run executes only commands the operator declared for the target repository;
  the caller supplies no arbitrary command and no arbitrary arguments.
- INV-02: The general-purpose profile gains no execution right from this decision; the coding profile
  is off by default and becomes on only through an explicit operator configuration action.
- INV-03: When the sandbox backend, a required option, or a required support is missing, verification
  execution refuses; the backend `none` is never permitted for the coding profile.
- INV-04: No verification run writes permission settings, the argument contract, or approval rules;
  the coding profile's enabling is never a file write the Agent can perform.

These invariants stay out of the `adr_01_index.md` Invariant Verification Matrix as Non-Blocking:
this ADR is a design decision with no implementation yet, and each invariant's automated coverage is
delivered by the follow-up issue that implements its unit.

## Failure Policy

### Fail-Fast Conditions

- The `firejail` binary is missing, the backend value is empty, unrecognized, or `none`, or the
  installed backend does not satisfy the contract's option and compile-time-support sets: startup
  posture failure and refusal to bind (existing behavior), and no verification run executes.
- A requested command is not operator-declared for that repository, or its supplied target selector
  does not validate against the declared shape: the call is refused as an authorization error.
- A coding-profile precondition is unmet (dedicated execution identity not configured, target root
  not declared): the profile stays off and the run refuses.

### Fail-Open or Degraded Conditions

None by design. There is no degraded path: an execution never runs outside the sandbox, and there is
no in-band fallback that narrows isolation instead of refusing.

### Retry Policy

Refusals are not retried in-band. A refused run is a finding for the operator: fix the declaration,
the profile, or the host support, then call again.

### Fallback Policy

The operator may always run verification manually outside the Agent. That path is outside this
decision's authority and changes nothing about the shipped configuration.

## Verification

### Production Host Isolation Probe (2026-12-26)

Each probe ran through the contract's own argument vector built by
`scripts/mcp_servers/shell/shell_sandbox_contract.py::build_child_args` (firejail, `--private`,
`--net=none`, `--noroot`, then `--blacklist=` entries where the probe passed isolation paths, then
the separator and the child), with a throwaway probe script run by hand on the production host; no
probe touched a deployed path, and probe-owned paths are named relative to the operator runtime
directory (`$XDG_RUNTIME_DIR`). The enforcement signal was checked first: a trivial sandboxed run
reported a mount namespace different from the caller's, so a sandbox was created and each case below
runs rather than skipping.

| Element | Probe executed | Observed result | Relied on |
|---|---|---|---|
| sandbox creation | readlink of the run's mount namespace, inside vs the caller | different namespace identifiers | Yes (precondition of every row) |
| external_network | connect to the reserved documentation address 198.51.100.1 | not reached | Yes |
| dns | resolve example.invalid | not resolved | Yes |
| loopback isolation from the host | host-side listener on 127.0.0.1; connect from inside the run | unreachable from inside | Yes |
| loopback usability inside | bind a listener on 127.0.0.1 inside the run and connect to it | bind and connect succeeded inside | Yes (test-local servers stay viable; results never cross the boundary) |
| inherited_file_descriptors | parent opens a pipe, passes the read fd to the sandboxed child, child reads it | not usable inside | Yes |
| host-path isolation | probe file and probe dir passed as `--blacklist=` values; read, write, and directory-listing attempts inside; host-side sentinel re-read after the run | present inside as zero-byte placeholders, unreadable and unwritable, listing the probe directory raises; host-side file intact (the confirmed placeholder mechanism reproduced) | Yes |
| read_only_root | write a probe file into a user-owned directory visible inside the run and into the private home; control: the same writes unsandboxed as the same user succeed; writing `/` fails on ownership inside and out | user-owned directories writable inside; no read-only enforcement observed | No (NC-024) |
| unix_socket | bind a Unix socket on the host under `$XDG_RUNTIME_DIR`; connect from inside the run | reachable from inside | No (NC-025) |
| execution_identity | uid, gid, and euid observed inside the run vs the caller's | identical (no identity switch under `--noroot`) | No (NC-026) |
| authorized_cwd_writable | run with the working directory set to a probe directory; write a file from inside; inspect the directory from the host | the run reported the requested directory as its working directory; the written file appeared on the host; the contract still declares no mechanism group for this element | Observed to hold; mechanism unconfirmed (NC-027) |

### Service Configuration Path (2026-12-26)

The running shell-mcp service process carries `LLMAGENT_CONFIG_DIR=/opt/llm/config` in its
environment, `scripts/shared/runtime_paths.py::resolve_config_dir` resolves the configuration
directory from that value, and a byte-level comparison of the production and repository
`shell_mcp_server.toml` reported no difference: the running service reads the deny-by-default shipped
configuration.

### Verification Coverage of the Invariants

No automated test covers INV-01 to INV-04 yet: this ADR approves a design and files the four
follow-up issues (`shellverify001`, `shellprofile001`, `shellrepo001`, `shellisolation001`) whose
implementation units carry that coverage. Until each unit lands, its invariant is Non-Blocking and
guarded by review, not by a gate.

## Implementation Notes

This ADR implements no module. `Implementation References` names the existing contract, service,
policy, and test surfaces the follow-up issues extend; none of them changes under this decision.

## Known Deviations

- **Known Issue:** MCP-001 — the contract names `read_only_root` as a required isolation element, but
  no mechanism enforces it: the 2026-12-26 probe showed user-owned visible directories writable inside
  the sandbox, and Landlock runtime support is absent on the production kernel (NC-024; the entry
  stays until `shellisolation001` supplies enforced coverage or revises the element list).
- **Known Issue:** MCP-002 — the contract names Unix-socket isolation, but a host Unix socket under
  the operator's runtime directory stayed reachable from inside the sandbox (NC-025; the entry stays
  until `shellisolation001` supplies enforced coverage).
- **Known Issue:** MCP-003 — the contract names execution identity, and `--noroot` drops privileges,
  but no identity switch runs with the shipped settings: the sandboxed run keeps the caller's uid and
  gid (NC-026; the entry stays until `shellisolation001` makes the switch observable in an executed
  test, which is also ADR-022 DD-05's profile precondition).
- **Known Issue:** MCP-004 — the contract keeps `CWD_ARGS` empty so the authorized working directory
  stays writable, and the probe observed it writable and host-visible, but the element has no declared
  mechanism group of its own (NC-027; the entry stays until `shellisolation001` records the mechanism
  or a pinning test).

## Review Triggers

- The production kernel gains Landlock runtime support, or a Firejail update changes the probed
  enforcement behavior (re-run the probe before relying on a new element).
- A verification need arrives for a language other than Python.
- An operational need appears for host-side reachability of a test server (revisit ADR-022 DD-07).
- Any of the four follow-up issues is implemented, approved, or declined (its invariant's
  Non-Blocking status and its NC entry resolve or close).

## Approval

### Required Reviewers
- Architecture Owner
- Security Reviewer

### Approval Record

This ADR's `Accepted` status uses the task-level approval decision defined by
`docs/00_governance/governance_01_documentation-policy.md` (ADR Acceptance Evidence Standard, form 2)
as its acceptance evidence: the repository owner's standing instruction for the documented task
`shellexec001_execution-permission-design` adopts the Plan Design's recommended decisions (execution
form Option B, per-declared-command approval, `--net=none` network policy, separate coding profile
off by default). Individual reviewer names are not recorded.

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: 2026-12-26
- **Approval Reference**: `plans/20261226-101126_shellexec001_execution-permission-design.md` Design section; `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction in the documented task `shellexec001_execution-permission-design`) covers the current decision text as of 2026-12-26.

## Related ADRs

- ADR-002: Per-Process Configuration Ownership and Config Isolation (the config ownership the
  self-modification guard relies on)
- ADR-007: Adoption of HTTP MCP and Non-Support of stdio (the transport the verification tool joins)
- ADR-018: Audit Writer Process Boundary (the audit store every execution stays recorded to and the
  sandbox never sees)

## Implementation References

- `scripts/mcp_servers/shell/shell_sandbox_contract.py` — `REQUIRED_ISOLATION_ELEMENTS`,
  `CONTRACT_ARGS`, `CWD_ARGS`, `ISOLATION_ARG_PREFIX`, `build_child_args` (design reference; unchanged
  by this ADR)
- `scripts/mcp_servers/shell/shell_models.py` — `_COMMAND_ARG_CONTRACT`, `ShellConfig` (design
  reference; unchanged by this ADR)
- `scripts/mcp_servers/shell/shell_security_checks.py` — `init_sandbox` and the startup posture checks
  behind the refuse-on-missing behavior (design reference)
- `scripts/agent/tool_policy.py` — the Agent-side permission model the coding-profile selection
  extends (follow-up `shellprofile001`)
- `config/shell_mcp_server.toml` — the shipped deny-by-default configuration the design preserves
  (follow-up issues add configuration values, never relax the shipped ones)
- Tests — `tests/integration/test_shell_firejail_isolation.py` (the skip shapes
  `shellisolation001` turns into executed cases)

## Completion Checklist

- [x] Approval recorded (task-level approval decision)
- [x] Isolation elements the design relies on verified by executed production-host probes
- [x] Unverified isolation elements recorded as open confirmation items (NC-024 to NC-027)
- [x] Follow-up issues filed (one per implementation unit)
- [x] Registered in the ADR List and the ADR authority model
- [ ] Invariant tests implemented and cited (delivered by the follow-up issues)
