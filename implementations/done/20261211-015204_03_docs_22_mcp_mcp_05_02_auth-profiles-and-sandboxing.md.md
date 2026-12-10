## Goal
- State the confirmed version policy, the confirmed isolation mechanism with its enforcement level, and the confirmed operator privilege precondition in the "Sandbox Argument Contract (shell-mcp)" section of the sandbox document, and remove the three inline Needs-confirmation markers, in the same approved change as the contract module.

## Scope
**Release unit**: contract-doc-pair

- The three confirmed statements in the sandbox section (`REQ-005`), the confirmed version-policy and privilege wording (`REQ-004`, `REQ-007`), and the same-change pairing with the contract module (AC-03).

## Assumptions
- The Step 3a note re-verified at HEAD `21ba64110`: the section heading at `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md:68`, the isolated-host-paths paragraph at `:76`, the version-policy paragraph at `:80`, and the privilege paragraph at `:82`, each of the latter three carrying a `(Needs confirmation; see NC-...)` marker; no other `Needs confirmation` marker exists on this page.
- Row 2 (the contract module) lands in the same commit; this page's mechanism and policy statements must match its comments exactly — no partial update (Plan Constraint, `AC-03`).
- This document is the Source File named by the NC-016, NC-017 and NC-018 ledger entries; the removal of its markers is what row 8's entry removals must not contradict (`REQ-008`).

## Design decisions
- The isolated-host-paths paragraph states the confirmed mechanism and its enforcement level in contract prose: the builder emits one `--blacklist=` entry per configuration-passed path in the contract's declared order, the real file is replaced inside the sandbox by a `nobody`-owned zero-byte placeholder whose content cannot be read or written through, and Landlock runtime support is confirmed absent on the production kernel so the mechanism does not depend on it (`REQ-005`). The paragraph keeps the configuration-owned-values sentence so the page still states no deployed path (AC-10).
- The version-policy paragraph records the confirmed outcome "no version policy applies": the declared value stays `None` by confirmation rather than by openness, and the startup path keeps reporting the version check as not applicable — the paragraph drops the open-question framing but keeps the AC-10 sentence that no host version is copied (`REQ-004`, `REQ-007`).
- The privilege paragraph records the confirmed fact that capabilities are an operator-provided precondition with no repository-defined setting, and keeps the integration-skip sentence, which the flipped integration module still satisfies for the privilege it cannot observe (`REQ-005`, consistency with row 7's unchanged identity skip).
- The wording of each paragraph stays in the page's existing voice (bold lead, one paragraph per fact) so the change is a replacement of open-question clauses with confirmed-fact clauses, not a section restructure.

## Alternatives considered
- Moving the three confirmed facts into a new "Confirmed preconditions" section: rejected because the Resolution Target names these paragraphs (the ledger entries cite this section), and a new section would strand the surrounding contract prose and add a second place each fact lives.
- Removing the version-policy paragraph because no policy applies: rejected because the page must still state what the startup path does with no policy (not-applicable reporting) and the AC-10 rule against copying host versions; `REQ-005` asks for the policy paragraph to state the outcome, not disappear.
- Naming the enforcement level only in the contract module and pointing from here: rejected — the ledger's Resolution Target for NC-018 names both the document and the contract module, and AC-03 requires the document to agree on the mechanism and enforcement level, not defer them.
- Keeping the markers until row 8 runs and then removing them: rejected because `REQ-007` requires the confirmed wording in the same approved change as the contract edit, and a marker left on a confirmed fact is exactly the state the Plan's Problem calls out.

## Implementation
### Target file
`docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`

### Procedure
- Rewrite the isolated-host-paths paragraph at `:76`: remove "(Needs confirmation; see NC-018)"; state that the contract declares the confirmed mechanism as a code-owned `--blacklist=` argument form and the builder emits one entry per configuration-passed path in the contract's declared order (binary, CWD group, contract arguments, isolation group, separator, command); state the confirmed enforcement level (the real file is replaced inside the sandbox by a `nobody`-owned zero-byte placeholder whose content cannot be read or written through); state that Landlock runtime support is confirmed absent on the production kernel and the mechanism does not depend on it; keep the configuration-owned, no-deployed-path sentence (`REQ-005`, AC-10).
- Rewrite the version-policy paragraph at `:80`: remove "(Needs confirmation; see NC-016)"; state that the maintainer confirmed no version policy applies, so the declared value stays `None` and the startup path reports the version check as not applicable; keep the no-host-version-copied sentence (`REQ-004`, `REQ-007`).
- Rewrite the privilege paragraph at `:82`: remove "(Needs confirmation; see NC-017)"; state the confirmed operator-provided precondition and that no capability setting is repository-defined; keep the integration-skip sentence (`REQ-005`).
- Land this edit in the same approved change as `scripts/mcp_servers/shell/shell_sandbox_contract.py` (row 2) and `scripts/mcp_servers/shell/shell_service_static_helpers.py` (row 4) (`AC-03`).

### Method
- Three paragraph rewrites: each removes its marker clause and swaps open-question sentences for confirmed-fact sentences, preserving the paragraph structure and every other section of the page byte-for-byte.

### Details
- The mechanism sentence matches the contract module's comment wording for the enforcement level, so AC-03 agreement is checkable against the paired commit diff rather than paraphrased differently in two documents.
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:104` (reference-only) states that this page's contract declares the argument contract and the integration module is its executing evidence; after this edit that wording stays accurate because the contract now declares the group and row 7 turns the integration case into real enforcement evidence (Plan Risk 4).
- The "Required isolation elements" and "Read-only root with the CWD-scoped write rule" paragraphs at `:72` and `:74` stay unchanged: the confirmed mechanism is an isolation group, and nothing on this page may suggest it can remove the authorized working directory's visibility or writability.

## Compatibility considerations
- The three markers removed here are the inline markers named by the NC-016, NC-017 and NC-018 ledger entries; `tools/check_needs_confirmation_inventory.py` flags a `resolved` entry whose Source File still carries a marker, not an open entry whose marker was removed, so the interim state (markers gone here, entries open until row 8) keeps the checker at exit 0.
- No test asserts this page's wording; the gates that read it are the documentation checkers (`check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_quality.py`, `check_docs_consistency.py`) and the inventory checker (Plan affected-areas: churn 2, bus factor 2).
- The page keeps its section order, headings and `## Keywords` tail section; links are unchanged because no link is added or removed.

## Security considerations
- Stating the enforcement level in the contract document gives the operator and the reviewer the exact guarantee the sandbox provides against the isolated store — placeholder, unreadable content — which is the fact `UNK-06`'s production follow-up checks after the next deploy.
- Recording "no version policy applies" removes an unverifiable requirement the page previously presented as pending, keeping the page's claims all decidable.

## Rollback considerations
- Text-only edit paired with the contract row: a rollback reverts both together (release unit); no other page anchors these paragraphs, and the ledger entries' removal (row 8) is gated on these edits landing, so rollback order is row 8 first if it already landed.

## Validation plan
- `uv run python tools/run_validation_gates.py` — applicable documentation gates pass on this page.
- `uv run python tools/check_docs_structure.py` scoped to `docs/22_mcp` — passes; headings, links and tail sections unchanged.
- `uv run python tools/check_docs_consistency.py --domain mcp` — no finding; the mechanism and policy statements agree with the paired contract module in the same commit.
- `uv run python tools/check_needs_confirmation_inventory.py` — exit 0 with the entries still open (`REQ-008` interim state evidence).

## Completion criteria
- AC-01: NC-016, NC-017 and NC-018 are recorded in this section with the confirmed facts; no paragraph on this page presents a confirmed fact as open.
- AC-03: this page and the contract module agree on the version policy (no policy applies) and the mechanism (`--blacklist=`, enforcement level, configuration-passed paths), and the two files changed in the same approved change.
- AC-02: no deployed path value or version value is written on this page (AC-10).

## Out of Scope
- The contract module's constant, parameter and comments (`scripts/mcp_servers/shell/shell_sandbox_contract.py`, row 2), which this page must match but does not restate in code.
- The checklist records (`docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, row 1).
- The deployment document record (`docs/90_deployment/deployment_01_deployment.md`, row 5).
- The ledger entry removals (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`, row 8).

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
- **Requirement ID**: `REQ-004`, `REQ-005`, `REQ-007`
- **Source issue**: `issues/done/20261210-143611_shellnc001_shell-prod-preconditions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-235105_shellnc001_shell-prod-preconditions.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-015204
- **Related target files**: `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md`
