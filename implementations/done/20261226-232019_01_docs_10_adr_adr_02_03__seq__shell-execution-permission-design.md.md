## Goal
Write the approved decision record (ADR-022) for shell execution in a target repository — threat model, chosen execution form, directories, identity, network, limits, approval model, profile selection, refuse-on-missing behavior, and the executed isolation evidence — and register it: ADR List row, index front matter, authority model edges, decision target, graph refresh, and the four follow-up issues (`REQ-001..REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new ADR file, its registration in `docs/10_adr/adr_01_index.md` and `config/adr_authority.toml`, the matrix out-of-matrix sentence, and the four `issues/` files.

## Assumptions
- The owner decision is to adopt the Plan Design's recommended option (task-level approval): the execution form is Option B (a dedicated verification tool running only operator-declared commands), the approval model is per-declared-command, network stays `--net=none`, and the coding profile is a separate profile off by default. No permission setting, argument contract, or approval rule changes; the ADR records the design, follow-up issues implement it.
- ADR number: ADR-022 (`adr_01_index.md`: highest assigned is ADR-021; ADR-011/ADR-019 stay unassigned and numbers are not reused). File name follows `adr_00_document-guide.md` File Naming `adr_02_<GG>_<NNN>_<group>-<topic>.md`, so the Plan row's `<slug>` resolves to the group word plus topic: `adr_02_03_022_mcp-shell-execution-permission-design.md`.
- Status `Accepted` with the task-level approval decision form (governance_01 ADR Acceptance Evidence Standard form 2): the repository owner's standing instruction in this task adopts the Plan Design's recommended decisions; individual reviewer names are not recorded.
- Python repositories first (Plan Assumption); other languages are a later extension recorded as a Review Trigger.
- The 2026-12-26 production-host probe results (below) are the isolation ground truth the design relies on; the integration-test skip shapes stay as they are (their mechanism confirmation belongs to a follow-up issue).

## Design decisions
- Probe results recorded in the ADR `## Verification` (executed, not skipped; UNK-01 resolved; REQ-002): enforcement signal — a sandboxed run gets its own mount namespace (`mnt:[4026532414]` vs the caller's), so the sandbox is created; `external_network` — connect to the reserved address `198.51.100.1:80` fails (`not_reachable`); `dns` — resolving `example.invalid` fails (`not_resolved`); inherited file descriptors — a parent-passed pipe fd is `not_usable` inside; host-path isolation — probe file/dir passed through `--blacklist=` appear inside as zero-byte unreadable placeholders (listing the directory raises) while the host-side sentinel stays intact (NC-018 mechanism reproduced); `loopback` — a host loopback listener is unreachable from inside (`host_loopback_unreachable` (new)), and a loopback listener binds and connects inside the sandbox (`loopback_works_inside` (new)), so host services stay out of reach while a test-local server inside the sandbox works; the probes ran through the contract's own vector (`firejail --private --net=none --noroot -- python3 -c ...`, built by `build_child_args`).
- Elements the probes show unenforced, so the design does not rely on them (each recorded as a Known Deviation and a Needs Confirmation item): `read_only_root` — a user-owned directory visible inside the sandbox and the private home are writable (writing `/` fails only on root ownership, the same as unsandboxed as the same user; no read-only mechanism, Landlock runtime absent NC-020); `unix_socket` — a host Unix socket under `$XDG_RUNTIME_DIR` is reachable from inside; `execution_identity` — the run keeps the caller's uid/gid (1000/1000, the process user), so `--noroot` drops privileges but performs no identity switch. `authorized_cwd_writable` was observed to hold (the sandbox saw the requested cwd and a write inside stayed host-visible), but the contract still declares no mechanism for it (`CWD_ARGS` empty), so it is recorded as Needs Confirmation too.
- UNK-02 resolved: the running `mcp_shell` process carries `LLMAGENT_CONFIG_DIR=/opt/llm/config` in its environment (`/proc/<pid>/environ`), `shared/runtime_paths.py::resolve_config_dir` resolves the config directory from that value, and `diff` of the production and repository `shell_mcp_server.toml` is empty — the service reads the deny-by-default shipped config.
- UNK-03 resolved by the probe: `--net=none` stays (no external network); in-sandbox loopback works, so a test-local server is viable inside the run; results reach the caller through captured stdout/files, never through a socket, so no loopback exception is adopted and no Needs Confirmation item is opened for it.
- UNK-04 resolved with the Plan recommendation: per-declared-command approval — the operator declares the verification commands per repository; enabling the coding profile approves them; per-call approval is rejected because it blocks the edit-test loop.
- Authority model (`config/adr_authority.toml`): new `[[authority]]` decision target `mcp.shell-execution-permission` with primary `ADR-022` and no supplemental ADRs; `[[adr_edge]]` Reference edges ADR-022 → ADR-002, ADR-007, ADR-018 (mirror the ADR-021 pattern; `Reference` is informational, no direction claim); `tools/generate_adr_authority.py` refreshes both guarded graph blocks in `adr_01_index.md`.
- Invariants are design constraints without tests yet: they stay out of the Invariant Verification Matrix, named as Non-Blocking in the ADR and in the matrix's out-of-matrix sentence (precedent: ADR-004 INV-11/INV-12); automated coverage arrives through the follow-up issues.
- Follow-up issues (REQ-007), one per implementation unit named in the Plan, filed under `issues/` with the Plan's Phase 3 list: `shellverify001` (the verification tool), `shellprofile001` (coding-profile selection in `tool_policy.py`), `shellrepo001` (target-repository directory layout), `shellisolation001` (enforcement mechanisms turning today's skipped isolation cases into executed ones).

## Alternatives considered
- Execution form Option A (widen the `shell_run` argument contract for test invocations): rejected — model-written code would reach more of the shell server's OS permissions and the general contract stops being narrow.
- Execution form Option C (run verification outside the Agent and read results): rejected — no in-loop edit-test-fix path for the Agent.
- Status `Proposed` instead of `Accepted`: rejected — the Plan deliverable is an approved decision record and the owner's instruction adopts the recommended design; the follow-up issues, not the ADR status, gate implementation.

## Implementation
### Target file
`docs/10_adr/adr_02_03_<seq>_shell-execution-permission-design.md` (new) (resolved by `adr_00_document-guide.md` File Naming to `adr_02_03_022_mcp-shell-execution-permission-design.md`)

### Procedure
1. Create the ADR file with front matter (`title` `ADR-022: Shell Execution Permission Design for Target Repositories`, `area: governance`, tags, `related` naming `mcp_05_01_access-control-and-allowlists.md`, `mcp_05_02_auth-profiles-and-sandboxing.md`, `mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `governance_01_documentation-policy.md`, `governance_03_issue-and-uncertainty-management.md`, and the three cited ADR files `adr_02_01_002_platform-config-isolation.md`, `adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`, `adr_02_01_018_platform-audit-writer-process-boundary.md`) and the heading order `check_adr_structure.py` requires (Keywords, Status, Summary, Context, Assumptions, Decision, Rationale, Alternatives Considered, Consequences, Invariants, Failure Policy, Verification, Implementation Notes, Known Deviations, Review Triggers, Approval, Related ADRs, Implementation References, Completion Checklist) (`REQ-001..REQ-007`).
2. Write the Decision Details as numbered items each carrying its matching `DD-NN` (`DD-01` execution form Option B with a restricted target selector and `shell_run` contract unchanged; `DD-02` threat model naming credential-shaped environment variables, the audit writer store, server configuration, the index directory, the host root, and the external network; `DD-03` isolation reliance limited to the probed elements with the unenforced ones not relied on; `DD-04` a dedicated operator-declared target-repository root, not `/opt/llm/storage`, with reads confined to the target repository; `DD-05` a dedicated non-root execution identity required before the coding profile is enabled, noting today's observed no-switch behavior; `DD-06` resource limits and timeout follow the shipped `max_memory_mb`/`max_timeout_sec` bounds; `DD-07` network policy `--net=none` with in-sandbox loopback usable and host services unreachable; `DD-08` per-declared-command approval recorded in the audit; `DD-09` a separate coding profile selected by explicit operator action, off by default, general-purpose profile gains no right; `DD-10` refuse-on-missing-sandbox with backend `none` never permitted; `DD-11` the self-modification guard: permission settings, the argument contract, and approval rules stay outside any directory the execution path can write).
3. Write `## Verification` as the executed-probe evidence table (element, probe command run through the contract vector, observed result, relied on yes/no) with the recorded probe vocabulary and the UNK-02 config-path evidence, and state that the invariants stay out of the matrix as Non-Blocking with coverage delivered by the follow-up issues.
4. Write `## Known Deviations` naming the three unenforced elements (`read_only_root`, `unix_socket`, `execution_identity` identity switch) plus the `authorized_cwd_writable` mechanism gap, each pointing at its NC entry created by the companion procedure (this procedure only cites the NC IDs); `## Approval` records the task-level approval decision (Approved By: task-level approval decision — repository owner, individual names not recorded; Approval Date 2026-12-26; Approval Reference: this Plan plus the governance_01 ADR Acceptance Evidence Standard).
5. Register in `docs/10_adr/adr_01_index.md`: add the file to the front matter `related` navigation list, add the ADR List row `| ADR-022 | Shell Execution Permission Design for Target Repositories | Accepted | 03 mcp | ... |`, and extend the matrix out-of-matrix sentence to name `ADR-022 INV-01..INV-04` as Non-Blocking out-of-matrix invariants.
6. Append to `config/adr_authority.toml`: one `[[authority]]` (`decision_target = "mcp.shell-execution-permission"`, `primary_adr = "ADR-022"`, `supplemental_adrs = []`) and three `[[adr_edge]]` Reference rows (ADR-022 to ADR-002, ADR-007, ADR-018); then run `uv run python tools/generate_adr_authority.py` so both guarded graph blocks in `adr_01_index.md` refresh (`ADR-022 → ADR-002, ADR-007, ADR-018` appears in the reference graph).
7. File the four follow-up issue files in `issues/` (`20261226-<ts>_shellverify001_verification-tool-declared-commands.md`, `20261226-<ts>_shellprofile001_coding-profile-selection.md`, `20261226-<ts>_shellrepo001_target-repository-directory-layout.md`, `20261226-<ts>_shellisolation001_sandbox-enforcement-mechanisms.md`), each stating Priority, Summary, Background (cites ADR-022 and this Plan), Problem, Required Changes, Constraints, Acceptance Criteria, Testing Expectations, Dependencies (`ADR-022`; `shellisolation001` also the NC items), and Out of Scope, and stating that no shipped setting changes until its unit is approved and implemented (`REQ-007`).

### Method
- Markdown authored against the ADR exemplars (`adr_02_03_012`, `adr_02_02_021`) and the constants in `tools/check_adr_structure.py`; the authority model edited as TOML rows mirroring the ADR-021 block.

### Details
- No `AAL-NNN` citation (the acceptance uses the task-level approval form, not a pending ledger entry); no global `INV-NNN` form (invariants are `INV-01..INV-04` local); Decision Details carry their own `DD-NN` and no attributed citation of another ADR's decision item appears.
- The ADR states no deployed host path as a value for the isolated paths (contract AC-10 language) — probe paths are named as `$XDG_RUNTIME_DIR`-relative, and the isolated-path set stays configuration-owned.
- `## Implementation References` names the contract, service startup, and isolation-test files the follow-up issues will touch, marked as design references (no implemented module is claimed).

### Companion test files
N/A: design-only Plan (`Tests` section); the isolation evidence is the recorded manual probe, and code tests belong to the follow-up issues.

## Compatibility considerations
- No runtime behavior changes: the shipped allowlist, argument contracts, cwd allowlist, and sandbox backend stay exactly as `shellmcp001` froze them; the ADR adds a decision record and follow-up issues only.

## Security considerations
- The design treats repository code, test configuration, and plugins as untrusted input; the threat model names credential-shaped environment variables, the audit writer store, server configuration, the index directory, the host root, and the external network as unreachable; refuse-on-missing-sandbox (backend `none` never permitted) and the self-modification guard (permission settings stay outside any directory the execution path can write) are decision items, not implementation afterthoughts.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py`: all exit 0 with the new ADR, edges, and matrix sentence (`REQ-001..REQ-007`).
- Then the standard gate sequence (`rules/toolchain.md`).

## Completion criteria
- The ADR exists with the required heading order, executed-probe evidence, `Accepted` status with the task-level approval record, Known Deviations naming the unenforced elements; the index row, authority edges, and refreshed graphs are consistent; the four follow-up issue files exist.

## Out of Scope
- Any change to `config/*.toml`, `scripts/mcp_servers/shell/`, `scripts/agent/tool_policy.py`, or approval rules (the follow-up issues change them; this Plan preserves deny-by-default).
- Code tests for the new execution path (follow-up issues).
- The integration-test skip shapes (unchanged; `shellisolation001` targets them).
- Languages other than Python.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the ADR file with the required heading order and content | Completed | 20261226-234347 | 20261226-234347 | ADR-022 written at docs/10_adr/adr_02_03_022_mcp-shell-execution-permission-design.md with the required heading order (check_adr_structure No issues found), DD-01..DD-11 numbered decision items, the executed-probe evidence table, the task-level approval record, and Known Deviations labeled MCP-001..MCP-004 |
| 2 | Register in the index and authority model; refresh graphs | Completed | 20261226-234347 | 20261226-234347 | adr_01_index.md gained the front matter entry, the ADR List row, and the extended out-of-matrix sentence naming ADR-022 INV-01..INV-04 as Non-Blocking; config/adr_authority.toml gained the mcp.shell-execution-permission authority and three Reference edges; generate_adr_authority.py refreshed three guarded sections; the document guide table row added |
| 3 | File the four follow-up issues | Completed | 20261226-234347 | 20261226-234347 | four follow-up issues filed: 20261226-233101_shellverify001, 20261226-233102_shellprofile001, 20261226-233103_shellrepo001, 20261226-233104_shellisolation001, each citing ADR-022 and this Plan in Background and Dependencies |
| 4 | Run the ADR checkers and gate sequence | Completed | 20261226-234347 | 20261226-234347 | check_adr_structure, check_adr_reference, and check_adr_invariant_matrix all exit 0; the fast validation gates all Pass including check_known_deviation_sync after the MCP-001..MCP-004 ledger entries were added |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`
- **Source issue**: issues/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-101126_shellexec001_execution-permission-design.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-232019
- **Related target files**: `docs/10_adr/adr_02_03_<seq>_shell-execution-permission-design.md`
