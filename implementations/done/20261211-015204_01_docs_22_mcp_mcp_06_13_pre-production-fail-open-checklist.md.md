## Goal
- Record the confirmed Landlock and service-management facts in the checklist's "Shell Readiness Recovery" items and restate the version-policy and privilege items with the confirmed outcomes, so no item on this page presents a maintainer-confirmed fact as an open question and no inline Needs-confirmation marker remains on the four items.

## Scope
**Release unit**: N/A: not part of a release unit

- The NC-020 Landlock record and NC-019 service-management record (`REQ-001`, `REQ-002`), the confirmed wording of the version-policy and privilege items (`REQ-007`), and the interim run of the inventory checker (`REQ-008`).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110` that the four items sit at `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md:43`, `:47`, `:51` and `:52`, that the two `Needs confirmation` markers are on the `:51` and `:52` items, and that the ledger entries NC-016 to NC-020 stay open in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` until row 8 lands.
- `tools/check_needs_confirmation_inventory.py` flags a `resolved` ledger entry whose Source File still carries a marker and an inline marker in a governance document with no ledger entry; it does not flag an open entry whose source-document marker was already removed, so this row can land while the five entries are still open (Plan Risk 2 mitigation).
- The confirmed facts are those of the 2026-12-10 maintainer-approved probes recorded in the Plan's Assumptions: Landlock runtime support absent; no unit file manages the shell service; no version policy applies; privileges are operator-provided with no repository source.

## Design decisions
- The page records the confirmations as operator-readiness statements with pointers, not as contract restatements: the section intro at `:41` states the section "restates neither the contract nor the disabled reasons", so the host-path item names the confirmed mechanism and points to `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` for the mechanism contract and the enforcement level, instead of restating the argument form here.
- Each edited item keeps its structure (state, condition, recovery) and only swaps open-question wording for confirmed-fact wording (`REQ-007`): the version item states the confirmed outcome "no policy applies" rather than "cannot be decided until the policy value is confirmed"; the privilege item states the confirmed operator-provided precondition and drops its `(see NC-017)` pointer without changing what the operator must confirm.
- The host-path item states the Landlock consequence exactly as confirmed: runtime support is absent on the production kernel, so no mechanism may depend on it (`REQ-001`); the recovery action names the deployment precondition the Plan records — the deployed binary predates the contract, so enforcement begins with the next deploy after the configuration wiring — rather than a runtime fix this Plan does not deliver.
- The service-unit item records the confirmed management fact — the agent manages the shell service as a subprocess (`startup_mode = "subprocess"` in `config/agent.toml`), an operator-owned mechanism outside the repository — consistent with `docs/90_deployment/deployment_01_deployment.md` section 2.3, which owns service-management facts (Plan Assumption).

## Alternatives considered
- Restating the `--blacklist=` argument form and the placeholder enforcement level on this page: rejected because the section intro forbids restating the contract; the mechanism sentence belongs to the sandbox document row and the contract module comments (row 3 and row 2), and this row carries a pointer.
- Marking the five ledger entries `resolved` in this row instead of removing them at row 8: rejected because the Plan's Required Action removes entries only after every Resolution Target has landed (row 8, `AC-04`), and a `resolved` entry whose document still held a marker mid-plan is exactly the state the inventory checker flags.
- Deleting the four checklist items entirely: rejected because they are readiness recovery items operators use; `REQ-007` asks for confirmed wording, not removal.
- Keeping the `(see NC-016)` and `(see NC-017)` pointers while rewording: rejected because a pointer to a ledger entry is what presents the fact as open; the entries leave the ledger at row 8, and a dangling pointer after that is a documentation defect.

## Implementation
### Target file
`docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`

### Procedure
- At `:43`, replace "the version condition cannot be decided until the policy value is confirmed (see NC-016)" with the confirmed outcome: the maintainer confirmed no version policy applies, so the version condition is reported as not applicable and the item's confirm-first condition is the option set and compile-time support set only (`REQ-007`).
- At `:47`, keep the identity-switch sentence and drop the `(see NC-017)` pointer, stating the identity capabilities as the confirmed operator-provided precondition with no repository artifact recording them (`REQ-007`).
- At `:51`, remove "(Needs confirmation; see NC-019)" and record the confirmed fact: no unit file manages the shell service; it runs as an agent-managed subprocess (`startup_mode = "subprocess"` in `config/agent.toml`), the managing mechanism is operator-owned outside the repository, and the external-process-monitoring liveness sentence stays (`REQ-002`).
- At `:52`, remove "(Needs confirmation; see NC-018)" and record: the host-path isolation mechanism is confirmed and recorded in `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`; Landlock runtime support is confirmed absent on the production kernel, so no mechanism depends on it; the recovery action names the deployment precondition — the deployed `mcp_shell` predates the contract, so the confirmed mechanism is enforced from the next deploy, after the configuration path wiring is filed separately (`REQ-001`).
- Run `uv run python tools/check_needs_confirmation_inventory.py` after these edits and record the exit code with the five entries still open (`REQ-008` interim gate).

### Method
- Four item rewrites: two marker removals with fact insertion, two wording updates that drop ledger pointers. No new items, no section restructure, every other item byte-for-byte unchanged.

### Details
- Marker classification for this page: the two `Needs confirmation` markers at `:51` and `:52` and the two ledger pointers at `:43` and `:47` are removed because the facts they present as open are confirmed; the section intro at `:41` and all other items stay, so the page keeps its "recovery actions only" shape.
- The confirmed mechanism name appears here only as a pointer sentence (the mechanism is recorded in the sandbox document and the contract module), which is what keeps this page from competing with `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` as the mechanism statement (`REQ-005` ownership).

## Compatibility considerations
- The four items are read by operators and by `tools/check_needs_confirmation_inventory.py`; the checker's untracked-marker check covers governance documents and its resolved-entry check only fires for `resolved` status, so removing these markers while NC-016 to NC-020 are still open keeps the checker at exit 0 (recorded in the Assumptions with the interim run as evidence).
- `config/agent.toml` is cited as the source of the subprocess fact and is unchanged by this Plan; `docs/90_deployment/deployment_01_deployment.md` section 2.3 (row 5) owns the service-management wording, and the new `:51` sentence agrees with its "auto-start as agent-managed subprocesses" statement rather than restating it.
- The Plan's row-1 gate reference names `tests/deploy/` coverage only through `uv run python tools/run_validation_gates.py`; no test asserts checklist item wording.

## Security considerations
- The checklist is the pre-production fail-open reference; recording the confirmed Landlock absence prevents an operator from choosing a Landlock-dependent mechanism on a kernel that cannot provide it, and recording the no-unit fact prevents a recovery action that assumes a nonexistent unit file.
- Stating that enforcement starts at the next deploy keeps the fail-closed posture honest about the current deployed binary predating the contract.

## Rollback considerations
- Text-only edit: restoring the four item sentences restores the page; the interim checker run is read-only. No other row depends on the new wording except row 8, whose removals assume the markers are gone here.

## Validation plan
- `uv run python tools/check_needs_confirmation_inventory.py` — exit 0 with the five entries still open and no marker on this page (`REQ-008` interim gate).
- `uv run python tools/run_validation_gates.py` — applicable documentation gates pass on this page.
- `uv run python tools/check_docs_structure.py` scoped to `docs/22_mcp` — passes; the page's headings and tail sections are unchanged.

## Completion criteria
- AC-01: NC-019 and NC-020 are recorded on this page with the confirmed facts, and the version and privilege items carry confirmed wording — no item on this page is half-recorded.
- AC-02: no marker removed from this page leaves a `resolved` ledger entry behind, and the interim checker exits 0.
- AC-04: this row's edits land before the ledger removal, which row 8 performs last.

## Out of Scope
- The ledger removal itself (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`, row 8).
- The mechanism contract and enforcement level statements, owned by `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` (row 3) and the contract module (row 2).
- The configuration keys and service wiring that pass deployed path values at runtime (Plan Out-of-Scope; follow-up filed separately).
- The `(see NC-016)` and `(see NC-017)` ledger entries' removal timing, which is row 8's.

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-007`, `REQ-008`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
