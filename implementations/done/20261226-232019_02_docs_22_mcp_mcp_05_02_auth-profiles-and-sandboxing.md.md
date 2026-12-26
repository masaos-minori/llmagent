## Goal
Record the production enforcement findings and the unverified isolation elements as Needs Confirmation items in the sandboxing doc, and state the ADR-022 design boundaries and failure behavior (`REQ-002`, `REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the "Sandbox Backend (shell-mcp)" and "Sandbox Argument Contract (shell-mcp)" sections of `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, and the Needs-Confirmation inventory entries (NC-024..NC-027) appended to `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2.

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
`docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`

### Procedure
1. In "Sandbox Argument Contract (shell-mcp)", after the required-isolation-elements paragraph, add a "Production enforcement record (2026-12-26)" paragraph: the elements the executed probe confirmed (sandbox creation, external network, DNS, inherited file descriptors, host-path placeholder isolation, host-side loopback unreachability, in-sandbox loopback usability), each with the probe outcome, cited to ADR-022 `## Verification`; and name the unverified elements inline with the doc's marker form "(Needs confirmation; see NC-024)" for `read_only_root`, "(Needs confirmation; see NC-025)" for `unix_socket`, "(Needs confirmation; see NC-026)" for the `execution_identity` switch, "(Needs confirmation; see NC-027)" for the `authorized_cwd_writable` mechanism (`REQ-002`, `REQ-008`).
2. In the same section, extend the design-boundary statement: the target-repository execution design is decided in ADR-022 — a separate coding profile (off by default, no right for the general-purpose profile), operator-declared verification commands with per-declared-command approval, a dedicated target-repository root, `--net=none` network policy, and the shipped contract gaining no new right until the follow-up issues are implemented (`REQ-008`).
3. In "Sandbox Backend (shell-mcp)", extend the refuse-on-missing sentence to name ADR-022 as the decision owner of the refuse-on-missing-sandbox behavior for target-repository execution (`none` never permitted, posture failure at startup) (`REQ-006`, `REQ-008`).
4. Append the four NC entries (NC-024 read-only root mechanism, NC-025 Unix-socket isolation, NC-026 dedicated execution identity/privileges, NC-027 authorized-cwd mechanism) to Part 2 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, each with the full field set (ID, Source File `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, Section "Sandbox Argument Contract (shell-mcp)", Line Number on the marker line inside that section, Question naming the missing enforcement mechanism and the follow-up issue that would supply it, Evidence naming the 2026-12-26 probe outcome, Impact, Required Action pointing at `shellisolation001`, Status open, Assigned To maintainer, Last Reviewed 2026-12-26, Priority Medium, Related NC, Resolution Target, Blocking None), mirroring the NC-021 entry shape.

### Method
- Paragraph and entry additions in the existing section order; NC line numbers read from the final file after the doc edit, so `check_needs_confirmation_inventory.py`'s Line Number check resolves inside the cited section.

### Details
- The doc states no deployed isolated-path value (the existing AC-10 stance): probe paths stay `$XDG_RUNTIME_DIR`-relative; no host backend version value is copied (the version-policy paragraph stays untouched).
- The marker grammar stays the existing one (`Needs confirmation` inline plus the NC id), because the inventory checker pairs inline markers with entries.

### Companion test files
N/A: design-only Plan (`Tests` section).

## Compatibility considerations
- Existing statements (backend table, argument-contract paragraphs, privilege-precondition paragraph) keep their meaning; additions only narrow them with evidence and NC references, so no doc contradicts the shipped code.

## Security considerations
- The design treats repository code, test configuration, and plugins as untrusted input; the threat model names credential-shaped environment variables, the audit writer store, server configuration, the index directory, the host root, and the external network as unreachable; refuse-on-missing-sandbox (backend `none` never permitted) and the self-modification guard (permission settings stay outside any directory the execution path can write) are decision items, not implementation afterthoughts.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_needs_confirmation_inventory.py`: the four new markers resolve to entries, no untracked-marker warning for the doc (`REQ-008`).
- `uv run python tools/check_docs_consistency.py` and `uv run python tools/run_validation_gates.py` (`rules/toolchain.md`).

## Completion criteria
- The doc names the confirmed and unconfirmed isolation elements with the executed 2026-12-26 evidence, carries four inline Needs-confirmation markers paired with NC-024..NC-027 entries, states the ADR-022 boundaries and the refuse-on-missing behavior, and the inventory and consistency checks pass.

## Out of Scope
- Any change to `config/*.toml`, `scripts/mcp_servers/shell/`, `scripts/agent/tool_policy.py`, or approval rules (the follow-up issues change them; this Plan preserves deny-by-default).
- Code tests for the new execution path (follow-up issues).
- The integration-test skip shapes (unchanged; `shellisolation001` targets them).
- Languages other than Python.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the enforcement record paragraph and the four inline markers | Completed | 20261226-234347 | 20261226-234347 | Production enforcement record paragraph added after the required-elements paragraph (line 66): confirmed elements with probe outcomes cited to ADR-022 Verification, and four inline markers (Needs confirmation; see NC-024..NC-027) |
| 2 | Add the design-boundary and refuse-on-missing statements | Completed | 20261226-234347 | 20261226-234347 | target-repository execution design boundary paragraph added (coding profile off by default, operator-declared commands, dedicated root, --net=none, no new shipped right); the backend section gained the ADR-022 refuse-on-missing statement |
| 3 | Append NC-024..NC-027 to the governance inventory with final line numbers | Completed | 20261226-234347 | 20261226-234347 | NC-024..NC-027 appended to Part 2 with the full 15-field set and Line Number 66 resolving inside the cited section; MCP-001..MCP-004 Known Issue entries added to Part 1 so the ADR Known Deviations cite canonical ledger IDs |
| 4 | Run the inventory and consistency checks | Completed | 20261226-234347 | 20261226-234347 | check_needs_confirmation_inventory shows no warning attributable to these files (four markers paired, no section or line warnings); check_issue_inventory_conformance All conformance checks passed; check_docs_consistency --domain mcp No issues found |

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
- **Requirement ID**: `REQ-002`, `REQ-006`, `REQ-008`
- **Source issue**: issues/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-101126_shellexec001_execution-permission-design.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-232019
- **Related target files**: `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
