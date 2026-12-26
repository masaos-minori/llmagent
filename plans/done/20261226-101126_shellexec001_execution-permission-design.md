## Goal
- Produce an approved design (a new ADR in `docs/10_adr/`) for how the Agent may run tests and checks
  in a repository it is modifying, and under which isolation, path, argument, and approval rules. This
  Plan records the verified current state, the recommended design decision for each open question, the
  threat model, the isolation-verification procedure on the production host, and the follow-up
  implementation issues. It changes no permission setting, argument contract, or approval rule; the
  shipped policy stays deny-by-default and the general-purpose profile gains no new right.

## Priority
High

## Scope
- **In-Scope**:
  - Write a new ADR (decision record) in `docs/10_adr/` stating the threat model, the chosen execution
    form, the target-repository directory layout (readable/writable), the execution identity, the
    network policy, resource limits and timeout, the approval model, how the coding profile is selected
    and kept off by default, and the refuse-on-missing-sandbox behavior.
  - Verify on the production host which Firejail isolation elements are actually enforced (not skipped)
    and record the executed commands and results in the ADR; for each element the design does not rely
    on, state why.
  - Update `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` to record unverified isolation
    elements as Needs Confirmation items and to state the design's boundaries and failure behavior.
  - File follow-up implementation issues from the approved design (one per implementation unit), or
    record in the ADR that execution is not adopted.
- **Out-of-Scope**:
  - Enabling any command, directory, or approval rule before the design is approved.
  - Editing permission settings, argument contracts, or approval rules (`config/*.toml`,
    `scripts/mcp_servers/shell/`, `scripts/agent/tool_policy.py`) — the design names them, the
    follow-up issues change them.
  - Context assembly, tool result truncation, tool loop limits, git/GitHub write policies.
  - Code tests for the new execution path (they belong to the follow-up implementation issues).
- **Dependencies**: `N/A: none`
  - The `shellmcp001` and `shellprefix001` Plans are done and archived; they established the
    deny-by-default policy this design preserves. The open `taxyrule001`/`impcyc001`/`procmut001`
    Issues concern repository scan and tooling checks, not shell execution.

## Background
An Agent used to implement programs must run tests after it edits code. The current policy is
deny-by-default, and shipped settings deliberately refuse code-executing forms:

- `plans/done/20261207-022245_shellmcp001_shell-fail-closed-policy.md` (REQ-012) removed `pytest`
  from the shipped allowlist and kept its contract at deny-all.
- `plans/done/20261101-145910_shellprefix001_safe-prefix-approves-code.md` removed interpreters and
  test runners from approval auto-accept.

On 2026-12-25 the repository owner put command execution in a target repository on hold and asked for
the permission design to be handled as a separate issue.

## Problem
With the shipped configuration the Agent cannot run tests through `shell_run`. Verified against the
current tree (HEAD `d29dd5ad`):

- `pytest` is not in `command_allowlist` (`config/shell_mcp_server.toml:14` = `["python","python3",
  "git","ruff","mypy"]`) and its argument contract is `deny_all=True`
  (`scripts/mcp_servers/shell/shell_models.py:425-434`, "pytest imports and runs repository code;
  shipped default fails closed").
- `python`/`python3` accept only `--version`, `--help`, `-h`
  (`shell_models.py:403-423`), so `-m` and `-c` are refused.
- The only allowed working directory is `/opt/llm/storage` (`config/shell_mcp_server.toml:26`), also
  the file servers' only write/delete directory; read access covers `/opt/llm`.
- The sandbox arguments are `--private`, `--net=none`, `--noroot` plus `--blacklist=` entries
  (`scripts/mcp_servers/shell/shell_sandbox_contract.py:40,56`). `read_only_root` is a required
  isolation element (`:22-33`) but no argument implements it: `CWD_ARGS` is empty (`:45`) and Landlock
  runtime support is confirmed absent on the production kernel (`:54-55`, NC-020).
- `tests/integration/test_shell_firejail_isolation.py` is a contract test that skips each element the
  host cannot enforce: `external_network`/`dns`/`inherited_file_descriptors` skip on missing binary or
  non-enforcement, `authorized_cwd_writable` skips on `MECHANISM_UNCONFIRMED`, and `read_only_root`
  skips on `LANDLOCK_RUNTIME`; `loopback` states the contract rule with no mechanism behind it.

**Correction to the Issue's Unresolved Question (stale claim):** the Issue records that on 2026-12-25
`/opt/llm/config/shell_mcp_server.toml` differed (listed `pytest`, backend `none`). Verified now: the
production config is byte-identical to the repository config (`diff` empty) — `command_allowlist` has
no `pytest`, `shell_sandbox_backend = "firejail"`. The configuration-content divergence is resolved;
the remaining item is a runtime check of which config path the running shell service resolves, which
the design's isolation verification covers.

## Reason for Change
The next steps for coding use (edit, test, fix loops) cannot be verified without an execution path.
Adding one without a design would give model-written code the shell server's OS permissions, as far as
the isolation above does not stop it. The design must therefore precede any widening.

## Implementation Intent
Design first, then implement in follow-up work. Keep deny-by-default and keep the general-purpose
profile unchanged; any execution right belongs to a separate coding profile that an operator enables
explicitly. Treat repository code, its test configuration, and its plugins as untrusted input. The
preferred execution form is a dedicated verification tool that runs only operator-declared commands per
repository, with no model-supplied arguments beyond a restricted target selector, because it keeps the
general `shell_run` contract narrow.

## Requirements
- `REQ-001`: The ADR states the threat model: what model-written and repository-provided code (including
  test configuration and plugins) must not reach — credential-shaped environment variables, the audit
  writer store, server configuration, the index directory, the host root, and the network.
- `REQ-002`: The ADR records, for each isolation element the design relies on, an executed (not skipped)
  test or probe on the production host with its command and result; for each element the design does
  not rely on, it states why (e.g. `read_only_root` is not relied on because no mechanism exists and
  Landlock is absent).
- `REQ-003`: The ADR decides the execution form among the three options and the commands it may run,
  and shows that the general-purpose profile gains no new right.
- `REQ-004`: The ADR states where a target repository lives and which directories are readable and
  writable, the execution OS user, resource limits, timeout, and network access.
- `REQ-005`: The ADR states the approval model for repeated test runs (per call, per session, or per
  declared command) and how the coding profile is selected and kept off by default.
- `REQ-006`: The ADR states what happens when the sandbox backend or its required support is missing
  (refuse, fail closed; `none` is never permitted).
- `REQ-007`: Follow-up implementation issues exist (one per implementation unit), or the ADR records
  that execution is not adopted.
- `REQ-008`: `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` records unverified isolation
  elements as Needs Confirmation items and states the design's boundaries and failure behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_<seq>_shell-execution-permission-design.md` (new) | The approved decision record: threat model, execution form, directories, identity, network, limits, approval model, profile selection, refuse-on-missing behavior, isolation evidence | The Issue's deliverable is an approved decision record | REQ-001..REQ-007 | ADR convention `adr_02_03_<seq>_<slug>.md` (MCP section); `docs/10_adr/adr_01_index.md` registers it | none (design doc) | Pending |
| `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` | Record unverified isolation elements as Needs Confirmation; state boundaries and failure behavior | The doc lists required isolation elements the host does not yet enforce | REQ-002, REQ-008 | sections "Sandbox Backend (shell-mcp)" `:43`, "Sandbox Argument Contract (shell-mcp)" `:59` | none (doc) | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/shell_mcp_server.toml` | The shipped deny-by-default settings the design preserves | REQ-003, REQ-004 |
| `scripts/mcp_servers/shell/shell_models.py` | `_COMMAND_ARG_CONTRACT` shows `pytest` deny-all and `python` non-executing-only | REQ-003 |
| `scripts/mcp_servers/shell/shell_sandbox_contract.py` | `REQUIRED_ISOLATION_ELEMENTS`, `CONTRACT_ARGS`, empty `CWD_ARGS`, Landlock absence | REQ-001, REQ-002 |
| `scripts/agent/tool_policy.py` | The agent-side permission model (`_EXEC_TOOLS`, shape rules, `allowed_root` confinement); no "coding profile" concept exists yet | REQ-003, REQ-005 |
| `tests/integration/test_shell_firejail_isolation.py` | The skip shapes that show which elements are unenforced on the host | REQ-002 |
| `plans/done/20261207-022245_shellmcp001_shell-fail-closed-policy.md` | REQ-012 deny-all policy the design preserves | REQ-003 |
| `plans/done/20261101-145910_shellprefix001_safe-prefix-approves-code.md` | Removal of interpreters/test runners from auto-accept | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The ADR states the threat model and what model-written/repository-provided code
  must not reach.
- `AC-2` (`REQ-002`): Each isolation element the design relies on has an executed (not skipped) probe
  on the production host recorded in the ADR, or the ADR states why it does not rely on it.
- `AC-3` (`REQ-003`): The ADR records the chosen execution form and shows the general-purpose profile
  gains no new right.
- `AC-4` (`REQ-004`, `REQ-005`, `REQ-006`): The ADR states directories, identity, limits, network
  policy, approval model, profile selection, and the refuse-on-missing-sandbox behavior.
- `AC-5` (`REQ-007`): Follow-up implementation issues exist, or the ADR records that execution is not
  adopted.
- `AC-6` (`REQ-008`): `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` records the unverified
  isolation elements as Needs Confirmation items.

## Tests
`N/A: design-only. No code tests are added by this Plan; the isolation verification is a manual probe
on the production host recorded in the ADR (REQ-002). Code tests for the new execution path belong to
the follow-up implementation issues (Out of Scope here).`

## Documentation Impact
Required: this Plan's deliverable is documentation. The new ADR (`docs/10_adr/`) is the decision record
(REQ-001..REQ-007); `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` records the unverified
isolation elements as Needs Confirmation items and the design's boundaries and failure behavior
(REQ-008). Register the new ADR in `docs/10_adr/adr_01_index.md`. No `docs/00_index.md` task-scope
mapping applies to a design ADR.

## Assumptions
- The owner decision is to proceed with the design (the Issue is filed and High priority); the design
  itself requires owner approval before any follow-up implementation.
- Python repositories are supported first (the Issue's assumption); other languages are a later
  extension.
- The production host runs Firejail; Landlock runtime support is absent (NC-020), so no mechanism may
  depend on it.
- The running shell service resolves a config path whose content is the deny-by-default shipped config
  (verified: production config is byte-identical to the repository config at HEAD).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which Firejail isolation elements the production host actually enforces (the contract test skips them) | An executed probe per element on the production host | Run the host probes the Issue's Testing Expectations describes (loopback bind, host-socket reachability, read-only root, in-sandbox cwd) and record each result; elements that fail enforcement are Needs Confirmation and the design does not rely on them. | False |
| UNK-02 | Which config path the running shell service reads at runtime | The service's resolved config path | During isolation verification, confirm the running service's config path and that it resolves to the deny-by-default shipped config (the content divergence is already resolved). | False |
| UNK-03 | Whether test runs need network or loopback access (e.g. local test servers) | A decision plus, if loopback is needed, a verified loopback enforcement | Recommend: design for no external network (`--net=none` stays); local-test-server cases are a follow-up that first verifies loopback enforcement (currently unconfirmed). Record as Needs Confirmation if adopted. | False |
| UNK-04 | Whether per-call approval is acceptable for an edit-and-test loop | An owner decision on the approval model | Recommend per-declared-command approval: the operator declares the verification commands per repository, and enabling the coding profile approves them; per-call approval would block the edit-test loop. Record the decision in the ADR. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_<seq>_shell-execution-permission-design.md` | New ADR | Design doc only; no runtime effect | n/a (new) | 1 | none |
| `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` | Needs-Confirmation + boundary notes | Doc only; no runtime effect | low | 1 | none |

## Design
- **Task size**: Path A (2 documentation target files; no code, no runtime change). The design work is
  a decision record plus an isolation probe, not a code change.
- **Execution form (resolves the Issue's open option)**: recommend **Option B — a dedicated
  verification tool** that runs only operator-declared commands per repository, with no model-supplied
  arguments beyond a restricted target selector. Rationale: it keeps the general `shell_run` contract
  narrow (Option A, widening the argument contract, would let model-written code reach more of the
  shell server's OS permissions), and Option C (run verification outside the Agent, e.g. CI, and read
  results) does not give the Agent an in-loop edit-test-fix path. Option B is the Issue's stated
  preferred direction.
- **Threat model (REQ-001)**: model-written code, repository test configuration, and repository plugins
  are untrusted. They must not reach: credential-shaped environment variables (already removed by the
  `env_denylist`/name filter), the audit writer store, server configuration, the index directory, the
  host root (no read-only-root mechanism exists — Landlock absent), and the external network
  (`--net=none`). The design relies only on elements verified in UNK-01.
- **Isolation reliance (REQ-002)**: the design relies on `--private`, `--net=none`, `--noroot`, and
  `--blacklist=` host-path masking (the confirmed NC-018 mechanism). It does **not** rely on
  `read_only_root` (no mechanism, Landlock absent) or `loopback` (unenforced) unless UNK-01/UNK-03
  verify them; those stay Needs Confirmation.
- **Directories, identity, limits, network (REQ-004)**: a target repository lives under a dedicated
  writable root the operator declares (not `/opt/llm/storage`, which stays the file servers' directory);
  read access is confined to the target repository; the execution identity is a non-root user (the
  shipped `execution_user = ""` runs as the process user — the design requires a dedicated non-root
  identity for the coding profile); limits and timeout follow the shipped `max_memory_mb`/`max_timeout_sec`
  bounds; network is `--net=none`.
- **Approval model and profile selection (REQ-005)**: per-declared-command approval (UNK-04) — the
  operator declares verification commands per repository; enabling the coding profile approves them.
  The coding profile is a separate profile the operator enables explicitly; it is off by default, and
  the general-purpose profile gains no new right. There is no "coding profile" concept in
  `tool_policy.py` today, so its selection mechanism is a follow-up implementation unit.
- **Refuse-on-missing (REQ-006)**: if the `firejail` backend or a required support is missing, the
  execution refuses (fail closed); `none` is never permitted (the shipped contract already raises
  `RuntimeError` when `firejail` is absent from PATH).
- **Self-modification guard (constraint)**: the Agent must not change its own permission configuration
  by writing files — the design keeps permission settings, the argument contract, and approval rules
  outside any directory the execution path can write, and the coding profile is enabled only by an
  operator action, not by a file write.
- **Predictable fallout** (Step 3): no code file changes, so no module-size, skill-size, pinned-count,
  or diff-cover fallout. The ADR index registration is a doc-sync concern handled in the implementation.

## Implementation steps
1. **Phase 1: Preparation / Isolation verification**
   - [ ] Read the reference files; confirm the running shell service's config path and that it resolves
     to the deny-by-default shipped config (UNK-02). Run the production-host isolation probes for each
     required element (loopback bind, host-socket reachability, read-only root, in-sandbox cwd) and
     record commands and results (UNK-01; `tests/integration/test_shell_firejail_isolation.py` skip
     shapes as the probe template).
2. **Phase 2: Design record**
   - [ ] Write the new ADR `docs/10_adr/adr_02_03_<seq>_shell-execution-permission-design.md` (new; the
     guide File Naming resolves `<seq>` to 022 with the group word: `mcp-shell-execution-permission-design`)
     stating the threat model, the chosen execution form
     (Option B), directories, identity, network, limits, approval model, profile selection, and
     refuse-on-missing behavior, with the isolation evidence and the recommended decisions for UNK-01
     ..UNK-04 (REQ-001..REQ-006); register it in `docs/10_adr/adr_01_index.md`.
   - [ ] Update `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` to record unverified isolation
     elements as Needs Confirmation items and state boundaries and failure behavior (REQ-008).
3. **Phase 3: Follow-up and validation**
   - [ ] File follow-up implementation issues (one per implementation unit: the verification tool, the
     coding profile selection, the target-repository directory layout, the isolation tests that turn
     skipped cases into executed ones), or record that execution is not adopted (REQ-007).
   - [ ] Run `uv run python tools/run_validation_gates.py` and the docs consistency checks for the new
     ADR and the updated mcp doc. No deploy.sh impact (documentation only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Manual/Doc) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| production host isolation | Manual probe | run the per-element probes (loopback, host socket, read-only root, cwd) | each element's enforcement recorded; unenforced ones marked Needs Confirmation | contract test skips these today |
| running service config path | Manual check | inspect the running shell service's resolved config | resolves to the deny-by-default shipped config | production config byte-identical to repo at HEAD |
| new ADR | Doc consistency | `uv run python tools/run_validation_gates.py` | Pass; ADR registered in index | Pass at HEAD |
| mcp_05 doc | Doc consistency | `uv run python tools/run_validation_gates.py` | Pass; Needs Confirmation items recorded | Pass at HEAD |

## Risks
- **Risk**: The design relies on an isolation element the host does not enforce → **Mitigation**: every
  relied-on element has an executed probe (REQ-002/UNK-01); unenforced elements (`read_only_root`,
  `loopback`) are Needs Confirmation and not relied on.
- **Risk**: The design widens the general-purpose profile's rights → **Mitigation**: the execution
  right belongs to a separate coding profile, off by default; the ADR shows the general-purpose profile
  is unchanged (REQ-003/AC-3).
- **Risk**: Model-written code reaches a protected path → **Mitigation**: the threat model confines the
  execution to a dedicated writable root and masks host paths (`--blacklist=`); credential env vars,
  the audit store, server config, and the index stay invisible; the design refuses when the sandbox or
  its support is missing.
- **Risk**: The production config the service reads differs from the shipped config → **Mitigation**:
  verified the production config is byte-identical to the repo at HEAD (the stale divergence is
  resolved); UNK-02 confirms the runtime-resolved path during isolation verification.

## Verification Record

### Verification Record (implementation 20261226-232019)
- **UNK-01 (isolation enforcement)**: resolved by executed probes through the contract's own argument
  vector on the production host: sandbox creation (separate mount namespace), external network and DNS
  absence, inherited-descriptor closure, `--blacklist=` placeholder isolation with the host sentinel
  intact, host-loopback unreachability, and in-sandbox loopback usability all confirmed; `read_only_root`,
  Unix-socket isolation, and the identity switch showed no enforcement, so the design does not rely on
  them (MCP-001 to MCP-004, NC-024 to NC-027). The full command-and-result table is in ADR-022
  `## Verification`.
- **UNK-02 (config path)**: resolved — the running `mcp_shell` process carries
  `LLMAGENT_CONFIG_DIR=/opt/llm/config`, `resolve_config_dir` reads it, and the production and
  repository `shell_mcp_server.toml` are byte-identical (deny-by-default, no `pytest`).
- **UNK-03 (loopback)**: resolved — `--net=none` stays; in-sandbox loopback works and host services are
  unreachable, so no loopback exception is adopted (ADR-022 DD-07).
- **UNK-04 (approval model)**: resolved with the Plan recommendation — per-declared-command approval
  (ADR-022 DD-08).
- **Deliverables**: `docs/10_adr/adr_02_03_022_mcp-shell-execution-permission-design.md` (Accepted via
  the task-level approval record) registered in `adr_01_index.md` (front matter, ADR List row,
  out-of-matrix sentence) and `config/adr_authority.toml` (`mcp.shell-execution-permission` target,
  three Reference edges), graphs refreshed via `generate_adr_authority.py`; the guide's ADR table row
  added. `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` gained the enforcement record with four
  inline markers, the design-boundary paragraph, and the refuse-on-missing statement;
  `governance_03` gained NC-024..NC-027 and MCP-001..MCP-004. Follow-up issues filed:
  `shellverify001`, `shellprofile001`, `shellrepo001`, `shellisolation001`.
- **Gates**: `check_adr_structure`, `check_adr_reference`, `check_adr_invariant_matrix`,
  `check_known_deviation_sync`, `check_needs_confirmation_inventory` (no new warnings attributable to
  these files), `check_issue_inventory_conformance`, `check_docs_structure`,
  `check_docs_consistency --domain mcp`, and all fast validation gates Pass. Documentation-only change:
  no deploy.sh impact.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: reference reads, config-path confirmation, production-host isolation probes | Completed | 20261226-232019 | 20261226-232019 | UNK-02 resolved via the running service's environment and a byte-compare of the production config; UNK-01 resolved by the contract-vector probes; results recorded in ADR-022 `## Verification` |
| 2 | Phase 2: write and register ADR-022; update the sandboxing doc | Completed | 20261226-232019 | 20261226-233104 | ADR-022 created with the executed-probe evidence and MCP-001..MCP-004 Known Deviations; index row, authority edges, graph refresh; enforcement record, design boundary, refuse-on-missing statement, and NC-024..NC-027 added |
| 3 | Phase 3: file follow-up issues; run gates | Completed | 20261226-233104 | 20261226-234209 | four follow-up issues filed; ADR checkers, deviation-sync, inventory conformance, doc consistency, and the fast validation gates all Pass; see the Verification Record |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-232019_01_docs_10_adr_adr_02_03__seq__shell-execution-permission-design.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-232019_02_docs_22_mcp_mcp_05_02_auth-profiles-and-sandboxing.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-160711_shellexec001_execution-permission-design.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-101126
- **Evidence revision**: d29dd5ad07db7421f6d3374c00a9d03daa73e6c4 — the 40-hex HEAD at which the evidence
  was verified
- **Related target files**: `docs/10_adr/adr_02_03_<seq>_shell-execution-permission-design.md`,
  `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-232019 -->
