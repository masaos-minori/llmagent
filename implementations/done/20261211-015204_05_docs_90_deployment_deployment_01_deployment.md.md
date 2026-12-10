## Goal
- Record the confirmed NC-017 fact in the deployment document: the no-root and identity-switching privileges the shell sandbox depends on are an operator-provided precondition with no repository-defined capability setting, stated where the document already owns operator preconditions.

## Scope
**Release unit**: N/A: not part of a release unit

- The operator privilege precondition record (`REQ-006`) and its placement consistent with the section that owns service-management facts.

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: `docs/90_deployment/deployment_01_deployment.md` section 2.3 "Starting Services" begins at `:157` and already states the service-management posture — MCP servers auto-start as agent-managed subprocesses with no separate init script, and the script owns the deploy-time service boundaries — and the repository-wide search confirms no `setcap`, `CAP_*` directive or `*.service` file exists (the only capability mention anywhere is the `CAP_SETUID` type-annotation comment at `scripts/shared/protocols/shell.py:47`, not a setting).
- The maintainer confirmed on 2026-12-10 that capability settings are operator-provided with no repository source (Plan Assumptions); this row records that fact, it does not define or apply any capability.
- Plan Assumption: section 2.3 is the owner of service-management facts, so this record must agree with its existing wording rather than introduce a parallel account.

## Design decisions
- The record is one precondition paragraph inside section 2.3, after the MCP-server auto-start paragraph, because that paragraph is the sentence that establishes the shell service as an agent-managed subprocess and the privilege precondition is a property of running that service (`REQ-006`, Plan row 5: "section 2.3 ... already states operator-managed service boundaries and is the document that owns operator preconditions").
- The paragraph states the boundary in both directions: the repository defines no capability setting and sets none, and the no-root and identity-switching behavior depends on privileges the operator provides on the host — so an operator who moves the service to another host re-establishes the precondition there (the Plan Assumption about host separation).
- No command, unit, or capability value is written: recording "operator-provided" with no concrete setting is exactly the Resolution Target's alternative the ledger entry for NC-017 names ("an explicit record that the privilege is operator-provided"), and AC-02 forbids any setting the maintainer did not confirm.

## Alternatives considered
- Adding the record to `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` (which already states the privilege as a precondition): rejected for this row — that page states the requirement inside the sandbox contract; the ledger's Resolution Target for NC-017 is the deployment document, and the operator-facing "what you must provide on the host" fact belongs to the document that owns service startup.
- Adding a `setcap` command example: rejected outright — AC-02 forbids a capability setting the maintainer did not confirm, and an illustrative command is a setting a reader may copy.
- A new "Operator preconditions" section: rejected because section 2.3 already owns service-management facts (Plan Assumption) and a new section would compete with it for the same facts.
- Recording the fact in the checklist only (row 1 already restates the identity item): rejected because the checklist is the per-state recovery inventory and the ledger's Resolution Target names the deployment document for this entry (`REQ-006`).

## Implementation
### Target file
`docs/90_deployment/deployment_01_deployment.md`

### Procedure
- After the MCP-server auto-start paragraph in section 2.3 (the paragraph at `:159` stating MCP servers auto-start as agent-managed subprocesses), add one paragraph recording the confirmed privilege precondition: the shell-mcp sandbox's no-root and identity-switching behavior depends on host privileges the operator provides; the repository defines no capability setting, records none, and applying no capability is not a defect this deployment fixes — it is the confirmed shape of the precondition (`REQ-006`).
- Keep the wording consistent with the section's existing service-management sentences (subprocess startup, no init script for any MCP server) and with `config/agent.toml`'s `startup_mode = "subprocess"` fact the checklist row records (`REQ-002` consistency, no restatement of the config itself).
- Leave section 2.3's pre-flight bullets, the commands, and every other section of the document byte-for-byte unchanged.

### Method
- One inserted paragraph. No new heading, no command block, no change to any existing sentence.

### Details
- The paragraph carries no path, user name, or capability token; it names the precondition at the level the maintainer confirmed it, which is what keeps AC-02 satisfied (nothing the maintainer did not confirm appears).
- This is the document-side complement of the sandbox document's privilege paragraph (row 3): that page states the requirement inside the contract, this page states the operator obligation at the deployment boundary; neither states a setting.

## Compatibility considerations
- The Plan affected-areas records churn 13 for this file (recent active document); the insertion is additive and touches no existing sentence, so the merge risk is textual adjacency only.
- No test asserts this page's content; the `Event Bus`/service string assertions in `tests/deploy/` read `deploy/setup_services.sh` output, not this page. Documentation gates (`check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py`) read structure, links and length only.
- deploy.sh impact is None (Plan affected-areas): no deploy script reads the document.

## Security considerations
- Recording the precondition where operators run the deployment prevents the failure mode of assuming the sandbox's no-root/identity behavior appears without the host privileges — the fact that stays true when the service moves hosts (Plan Assumption 2).
- Writing no capability value keeps the document from becoming an accidental capability recipe that contradicts the confirmed "no repository source" fact.

## Rollback considerations
- A single paragraph deletes cleanly; no other document links to it, and the ledger removal at row 8 assumes this record landed, so rollback order matters only if row 8 already landed.

## Validation plan
- `uv run python tools/run_validation_gates.py` — applicable documentation gates pass on this page.
- `uv run python tools/check_docs_structure.py` scoped to `docs/90_deployment` — passes; headings, links and tail sections unchanged.
- `uv run python tools/check_docs_quality.py` — no finding; one added paragraph does not breach page length or density rules.

## Completion criteria
- AC-01: NC-017 is recorded in this document with the confirmed fact, in the section the Plan names.
- AC-02: no capability setting, unit file or host value appears in the record, and the ledger entry remains open until row 8 removes it after every Resolution Target landed.

## Out of Scope
- Any capability application, unit file, or service wiring (Plan Out-of-Scope: writing a service unit or setting capabilities).
- The privilege wording inside the sandbox contract page (`docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`, row 3).
- The checklist identity item (`docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, row 1).
- The NC-017 ledger removal (row 8).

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
- **Requirement ID**: `REQ-006`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `docs/90_deployment/deployment_01_deployment.md`
