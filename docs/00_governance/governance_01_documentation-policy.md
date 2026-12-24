---
title: "Documentation Policy"
area: governance
tags:
  - governance
related:
  - 00_index.md
  - overview_00_document-guide.md
  - governance_05_change-impact-and-dependency-graphs.md
  - governance_02_documentation-metadata.md
  - governance_03_issue-and-uncertainty-management.md
  - adr_01_index.md
  - governance_04_documentation-checks.md
---

# Documentation Policy

## Purpose

This document consolidates policy-level rules for the LLM agent design documentation set. It covers document classification, canonical source precedence, conflict resolution, and ADR conventions; change-impact rules and dependency graphs are defined in [Change Impact and Dependency Graphs](governance_05_change-impact-and-dependency-graphs.md).

## Current-Specification-Only Policy

The active design documentation set describes the current system only: what is
required to understand, implement, configure, operate, and validate the system as it
exists today.

The active documentation set does not retain:

- Deprecated specifications
- Superseded specifications
- Rejected architectural decisions
- Migration history
- Change history
- Archived issues
- Resolved Needs Confirmation entries
- Historical document structures
- Replacement mappings for removed items
- Historical compatibility records

Before historical content of this kind is removed from a document, any requirement,
constraint, invariant, rationale, or verification rule it contains that still applies
to the current system must be transferred into the appropriate current canonical
document. Removal of the historical content itself is a separate, later change and is
not performed by adding or updating this policy.

This policy applies to an ADR only through [Classifying ADR Content Under the Current-Specification-Only Policy](#classifying-adr-content-under-the-current-specification-only-policy). An ADR keeps what states its current decision and its current approval state; `Alternatives Considered` and approval history beyond the minimal approval record are optional, and a cleanup never removes `## Approval`.

## Document Classification

Documents in the design documentation set are classified into six classes:

- **Governance** — Cross-cutting rules, policies, and standards that apply across areas
- **Guide** — Navigation documents that provide an overview of an area's documentation structure
- **Reference** — API references, command references, and configuration reference materials
- **Operations** — Operational guidance including monitoring, troubleshooting, and diagnostics
- **Note** — Working notes, investigation results, and temporary documentation
- **Known Issues** — Documents tracking known inconsistencies between documentation and implementation

Every active document has one conceptual document class. The class may be implicit unless a policy, checker, or generator requires an explicit `class` front-matter field. An omitted field does not create a seventh document class.

## Canonical Source Precedence

Canonical authority is resolved by the Claim Type Taxonomy and its Resolution Matrix below, at the level of individual claims rather than whole-document-level rankings.

## Claim Type Taxonomy

The Claim Type Taxonomy resolves canonical authority at the level of individual claims rather than whole-document-level rankings.

### architecture-decision

An adopted architectural decision documented in an accepted ADR (`docs/10_adr/adr_02_??_{NNN}_*.md`). Boundary against `functional-requirement`: an architecture-decision may constrain how a requirement is implemented but does not itself define what the requirement specifies.

### functional-requirement

A normative statement of what the system must do, expressed in an Accepted ADR (`docs/10_adr/adr_02_??_{NNN}_*.md`) or in a source registered for it in the Canonical Source Registry. No per-area `*_specification.md` document is maintained. Boundary against `architecture-decision`: a functional-requirement defines the desired outcome; it does not prescribe how that outcome is achieved architecturally.

### external-behavior

Observable behavior of the system as experienced by external consumers — inputs, outputs, side effects, and timing characteristics.

### api-contract

The formal interface contract between the system and its callers — request/response shapes, headers, status codes, error semantics.

### runtime-behavior

Current execution-time behavior of the running system as exercised by source code under `scripts/`. Boundary against `verification-contract`: runtime-behavior describes what the system actually does; verification-contract describes what the system ought to do according to test expectations.

### verification-contract

Executable assertions about expected behavior — unit tests, acceptance tests, integration tests. Boundary against `runtime-behavior`: verification-contract encodes the intended behavior; runtime-behavior encodes the actual behavior. Boundary against `functional-requirement`: verification-contract validates specific scenarios; functional-requirement states the broader obligation.

### production-effective-value

The effective value of a parameter in a deployed environment, which may differ from the declared default or the value in any single configuration file.

### configuration-schema

Valid structure, allowed values, and constraints for configuration files.

### database-schema

The authoritative definition of tables, columns, indexes, and constraints.

### operational-procedure

How operators interact with the system — runbooks, escalation paths, recovery steps.

### security-policy

Security-relevant constraints — access control rules, encryption requirements, data classification mandates.

### documentation-metadata

Metadata fields attached to documentation assets (title, area, tags, related, etc.).

### unconfirmed-claim

A claim whose truth has not yet been verified through evidence.

### Resolution Matrix

| Claim type | Decision target | Definition | Canonical source kind | Auxiliary evidence | Conflict destination | Notes or constraints |
|---|---|---|---|---|---|---|
| architecture-decision | Adopted Architecture Decision | Adopted architectural decision in accepted ADR | `docs/10_adr/adr_02_??_{NNN}_*.md` | Code, Test, Operational Observation | Known Issues | Does not grant code authority over adopted design |
| functional-requirement | Requirements | Normative requirement in an Accepted ADR or Registry-registered source | `docs/10_adr/adr_02_??_{NNN}_*.md` or the Canonical Source Registry entry | Acceptance Test | Known Issues | No per-area `*_specification.md` is maintained |
| external-behavior | External Behavior | Observable system behavior for external consumers | Canonical Source Registry entry | Acceptance Test, Integration Test, Runtime Log | Known Issues |  |
| api-contract | API Contract | Formal interface contract | Canonical Source Registry entry, or the route and tool-definition source under `scripts/` | Integration Test | Known Issues |  |
| runtime-behavior | Current Runtime Behavior | Current execution-time behavior | Source under `scripts/` | Runtime Log, Test | Known Issues | Code authority does not extend to adopted design |
| verification-contract | Expected Behavior | Executable assertions about expected behavior | `tests/` + the requirement source | ADR | Known Issues | Tests cannot silently redefine requirements |
| production-effective-value | Effective Value in Production | Effective parameter value in deployment | Deployed Configuration (`config/*.toml`) | Startup Diagnostics | Configuration Drift |  |
| configuration-schema | Configuration Structure | Valid configuration structure and constraints | Configuration loader and dataclass definitions under `scripts/` | Configuration Validation | Configuration Drift |  |
| database-schema | DB Schema | Tables, columns, indexes, constraints | `scripts/db/schema_sql.py` (DDL builders); also `scripts/eventbus/schema.sql`, the only DDL definition of `eventbus.sqlite`, `scripts/mcp_servers/mdq/db_schema.py` for `mdq.sqlite`, `scripts/audit_store/ddl.py` for `audit.sqlite`, and `scripts/shared/mcp_dedup_schema.py` for `mcp_dedup.sqlite` | Schema Test | Known Issues |  |
| operational-procedure | Operational Procedures | Operator interaction guidance | Operations / Runbook | Operational Validation | Known Issues |  |
| security-policy | Security Constraints | Security constraints and mandates | Accepted security ADRs (`docs/10_adr/adr_02_??_007_*.md`, `adr_02_??_012_*.md`, `adr_02_??_013_*.md`) | Audit Evidence | Known Issues |  |
| documentation-metadata | Documentation Metadata | Metadata on documentation assets | `docs/00_governance/governance_02_documentation-metadata.md` | Metadata Validator | Known Issues |  |
| unconfirmed-claim | Unconfirmed Items | Unverified claim | Needs Confirmation inventory (`governance_03_issue-and-uncertainty-management.md`) | Investigation Evidence | Needs Confirmation |  |

Any rule for deciding whether documentation content is mechanically removable (verifiable from code, config, or schema alone) belongs in `governance_02_documentation-metadata.md`'s "Guidelines for Recording Information Verifiable via Implementation Reference" section — do not add a second, independently-worded rule here.

### Test Taxonomy (contract versus characterization)

The `verification-contract` row's canonical source kind, `tests/` plus the requirement source, carries a
classification obligation on the test module. A test module is `contract` when its assertions are traceable to
a requirement source — an Accepted ADR, a Canonical Source Registry entry, or the recorded requirement of a
backlog issue in the Issue inventory — and the module carries that citation; otherwise it is
`characterization`, asserting observed behavior with no requirement source. A characterization module MUST NOT
present its assertions as normative: that is the operational form of "Tests cannot silently redefine
requirements". The classification unit is the test module, and only a module that mixes both kinds marks
individual tests. `tools/check_test_taxonomy.py` enforces the rule. The same tool also reports
unconditional `skip` and `skipif(<literal true>)` markers at module, class, and function level as a
separate printed list: that list is informational only, never a blocking finding and never an
exit-code change, and it exists so a permanently-dead pin is visible to a gate instead of only at a
quarterly review.

### Authority vs. Evidence

The "Canonical source kind" column identifies **authority** — the artifact whose word settles the question. The "Auxiliary evidence" column identifies **evidence** — supporting material that can confirm or challenge the authority's position. These are never interchangeable: evidence alone does not establish authority, and authority without evidence is incomplete.

### Multi-Type Documents

A single document may carry claims of more than one type. Classification is by claim, not by the document as a whole. For example, an ADR may contain both `architecture-decision` claims and `documentation-metadata` claims; each claim type is resolved independently using the row for that type.

### Code vs. Adopted Design

The Resolution Matrix above names, for each claim type, the decision target it settles, so Code is not treated as the top canonical source for every kind of decision.

**Code is canonical for current behavior, NOT for adopted design.** When code
contradicts an ADR, the ADR represents the intended architecture and the discrepancy
must be registered as a Known Issue. Each area's document-guide identifies the
canonical source within that area — this matrix provides cross-cutting guidance only.

Intended state (e.g., an ADR's adopted design) and observed state (e.g., current
runtime behavior) may both be documented simultaneously without one silently
overwriting the other. An automatic documentation change MUST NOT convert an
implementation deviation into an approved specification without explicit review.

### Recency Is Not Authority

Review date, modification date, commit date, and document recency do not determine canonical authority. Recency may be used only for the following purposes:

- Detecting staleness of non-canonical content during maintenance sweeps
- Prioritizing investigation of potential discrepancies
- Scheduling periodic review cycles
- Identifying which revision of a single file is newer

Recency must never be used for any of the following:

- Overriding an accepted ADR
- Overriding a source registered in the Canonical Source Registry
- Overriding an official API contract or schema
- Overriding deployed configuration
- Overriding an Operations runbook
- Promoting a Note or Reference to canonical status

## Area Canonical Maps (derived from Registry)

This section holds no hand-maintained per-area mapping table. The only
authoritative per-area mapping is the Canonical Source Registry below; do not
restate it here by hand.

### Canonical Source Registry

`config/documentation_canonical_sources.toml` is the system of record for
canonical-source ownership and the sole authoritative per-area mapping. Area guides (each area's own
"Canonical Sources" section) must not maintain an independent,
hand-edited canonical-source mapping going forward — new or changed canonical
mappings are recorded in the registry, not restated by hand per area.

## Conflict Resolution Rule

When two documents contradict each other:

1. Identify the area(s) each document belongs to
2. Determine if both documents are in the same area — if so, consult the area's document-guide for the canonical source
3. If documents span different areas, identify the decision target the conflict concerns and apply the Resolution Matrix (see `## Claim Type Taxonomy` > `### Resolution Matrix`) to determine the authoritative source for that decision target
4. If neither rule resolves the conflict, register a Known Issue and defer resolution until the next review cycle

## Code vs Document Conflict Rule

When code contradicts a document, classify the conflict into one of five categories:

- **Outdated code** — Code has not been updated to reflect a recent design decision documented elsewhere
- **Design deviation** — Code intentionally deviates from the documented design (documented as such)
- **Provisional implementation** — Code implements a feature before formal documentation approval
- **Bug** — Code contains an error that produces behavior inconsistent with the documented intent
- **Missing documentation** — Code works correctly but no corresponding documentation exists

## Known Issues Registration Rule

Register a Known Issue when:

- A document-to-document conflict cannot be resolved using the Conflict Resolution Rule
- A code-vs-document conflict is classified as "design deviation" without documented justification
- A suspected bug requires investigation to confirm whether code or documentation is incorrect
- An unresolved conflict affects more than one area simultaneously

## Resolution Workflow

From detection to record-keeping:

1. Detect the conflict during normal review or through automated checks
2. Classify the conflict type using the rules above
3. Route the discrepancy to exactly one ledger (see Routing Rules below). A design-vs-implementation discrepancy goes to a Known Issue; a documentation-only edit does not resolve it
4. Resolve it, and remove it from the active inventory, according to the Resolution Rules in [governance_03_issue-and-uncertainty-management.md](governance_03_issue-and-uncertainty-management.md#resolution-rules)

### Routing Rules

When a canonical source conflict is detected, route it to exactly one destination:

1. **design-vs-code** → Known Issue — Design intent conflicts with current implementation behavior
2. **functional-requirement-vs-implementation** → Known Issue — Functional requirements contradict actual implementation
3. **functional-requirement-vs-acceptance-test** → blocking Canonical Source Conflict — A requirement source (Accepted ADR or Registry-registered source) conflicts with acceptance test outcomes
4. **deployed-vs-approved config** → Configuration Drift — Deployed operational value differs from approved value
5. **undetermined intent** → Needs Confirmation — Cannot determine whether discrepancy reflects intentional design or omission
6. **missing canonical source** → design/governance gap — No authoritative source exists for the claim
7. **multiple normative sources** → blocking Canonical Source Conflict — Two or more normative sources disagree on the same decision target
8. **stale non-canonical wording only** → documentation-correction task — Only non-canonical documentation is stale; no code/config change needed

### Merge Conditions Extension

Canonical Source Conflict severity and blocking behavior:

- **Blocking**: Canonical Source Conflict severity is `High` when the conflicting source is a normative source; `Medium` when the conflicting source is a non-normative reference.
- **Non-Blocking**: Configuration Drift has no behavioral impact (already listed under Non-Blocking Conditions).

## Change Impact and Dependency Graphs

The Update Rule, Change Impact Rule, Change-Impact Matrix, RACI Model (the accountable-party model behind "RACI approval" in `## Merge Conditions` and `### ADR Acceptance Evidence Standard`), and the dependency-graph taxonomy (Software Runtime Dependency Graph, Deployment Management Graph, Documentation Reference Graph, Governance Applicability Matrix) are defined in [Change Impact and Dependency Graphs](governance_05_change-impact-and-dependency-graphs.md).

## Review Rule

The following conditions require review before merging:

- Any change to Governance-class documents
- Any change affecting more than three area documents simultaneously
- Any change that removes or renames a documented feature
- Any change that alters cross-area relationships or dependencies

Whether a change also requires RACI approval, by change type, is defined in `governance_05`'s "Reading the Approval Required Column".

## ADR Status Definitions

- `Proposed`: Under review, not yet adopted. A Proposed ADR is not a current
  architectural specification and must not be treated as one until it becomes
  Accepted.
- `Accepted`: Adopted and currently valid. An Accepted ADR is the current
  architectural specification for its decision.
- `Withdrawn`: The decision no longer applies and the ADR is kept only as a record. The first line of
  its `## Status` MUST be exactly `Withdrawn`, it MUST carry a `### Withdrawal Approval Record`, and
  present-tense decision wording that survives in it is tracked as a Canonical Source Conflict. A
  Withdrawn ADR keeps its file and its minimal reference in the ADR Index and holds no authority.

No other Status value is allowed; `tools/check_adr_structure.py` rejects one.

### ADR Acceptance Evidence Standard

An ADR's `## Approval` > `### Approval Record` section satisfies the "RACI approval required
for the change but not obtained from the accountable party" Blocking Condition (see Merge Conditions) when it holds a
minimal record of the approval in one of the following two forms:

1. **Named Approval Record**: the section records a specific reviewer role, approval date, and
   reference (the instruction or review record) for that ADR.
2. **Task-level approval decision**: the accountable party (repository owner, `@lead` in the RACI Model of `governance_05`) issued an
   explicit instruction, given as part of a specific documented task, to set the ADR's
   Status to `Accepted`. That instruction is itself sufficient acceptance evidence; no
   separate named Approval Record is required.

A minimal record states the decision approved, the approver role, the approval date, and the
result, in the `Approved By`, `Approval Date`, and `Approval Reference` bullets that
`tools/check_adr_structure.py` checks. The record is cross-referenced with the approval ledger in
[Issue and Uncertainty Management](governance_03_issue-and-uncertainty-management.md) Part 5: a
pending change cites its `AAL-NNN` entry (ADR Pending Amendment Form), and the entry is removed
once the approval is recorded here.

Approval evidence is a record inside the ADR and nothing else. A commit, a merge, Git history, and
a pull request are never approval evidence, and approval is never inferred from them or from the
state of the repository.

Where an ADR relies on a task-level approval decision, its Approval Record section must
say so explicitly. It must not use `pending` for `Approved By` / `Approval Date` /
`Approval Reference` (`pending` asserts that acceptance evidence is still outstanding,
which is false once a task-level decision has been made), and must not fabricate a
reviewer name, date, or reference that was never given. Approval records identify people by role (for example `repository owner`), never by personal name.

Approvals recorded before this rule stay valid (grandfathering). One whose instruction cannot be
traced to a recorded task is registered as a Needs confirmation entry in `governance_03` and is never
replaced by invented evidence. The minimal record above applies to approvals recorded after this rule.

### ADR Pending Amendment Form

Decision text that is already in an ADR and awaits the maintainer's approval MUST be shown only in this
form: a bullet under `### Approval Record` that starts with `- **Current Decision Approval (pending)**:`,
states the changed text, and cites its entry of the ADR approval ledger (`AAL-NNN`, defined in
[Issue and Uncertainty Management](governance_03_issue-and-uncertainty-management.md) Part 5).

- The ADR `## Status` line MUST stay `Accepted`.
- The bullet and its ledger entry are removed when the approval is recorded in the Approval Record or the
  pending text is reverted.
- An implementer MUST NOT write approval text or a ledger entry for a past approval.
- The form does not replace the approval record that a new decision change needs in the same change
  (ADR Change Protocol).
- Required Reviewer names map to RACI roles in
  [Change Impact and Dependency Graphs](governance_05_change-impact-and-dependency-graphs.md).
- `tools/check_adr_structure.py` rejects a pending bullet that cites no ledger entry that exists.

### Reading an Accepted ADR with Pending Amendments

`## Status` `Accepted` states that the ADR is the current specification for its decision. It does not state that every sentence of the ADR is approved.

- **Approval state of a sentence**: text named by a `Current Decision Approval (pending)` bullet is not approved. All other Decision, Invariant, Failure Policy, and Verification text of an Accepted ADR is approved.
- **Roles of the three records**: `## Status` states whether the ADR as a whole is adopted. `### Approval Record` is the permanent evidence of each approval and carries each pending bullet until it is resolved. A ledger entry is a work register for one outstanding approval; it is not approval evidence.
- **Pending text is not an implementation instruction**: an implementer MUST NOT start behavior-changing or destructive implementation, add a blocking verification gate, or rewrite approved text on the basis of pending text alone. The implementer reports it as awaiting approval and MUST NOT approve it.
- **Approval**: the maintainer states the approver, date, and reference (ADR Acceptance Evidence Standard). The approval is recorded as an `### Approval Record` bullet, the pending bullet and its ledger entry are removed in the same change, and the documents the decision affects are updated (ADR Change Protocol).
- **Withdrawal of pending text**: the ADR text is reverted to its approved wording through version control, and the pending bullet and its ledger entry are removed in the same change. No `### Approval Record` bullet is written. This differs from the `Withdrawn` ADR Status, which applies to a whole ADR.
- **Unapproved text MUST NOT be deleted to hide it**: it stays until it is approved or reverted.

## ADR Change Protocol

When the current architectural decision changes, update the current Accepted ADR
directly rather than creating a new ADR. An edit that does not change the decision (wording, evidence, references) does not reopen approval; an edit that changes the decision needs a new approval record in the same change. In the same change, update every
Guide, Reference, Operations document, and verification requirement that the
changed decision affects.

### ADR Responsibilities and Historical Content

An ADR records decisions, their rationale, the alternatives that justify the current decision (in Rationale or in the optional `Alternatives Considered`), and the core invariants with their verification. It does not replace a document class: no specification class exists, and the authority rules stay in ADR-015 and ADR-016, which an ADR references without restating.

Every current-contract section of an ADR (Decision, Invariants, Failure Policy, Verification) must be complete on its own; an ADR holds no Amendment section, and history stays in version control.

Content moves out of an ADR only when a maintenance benefit is demonstrated and the destination has exactly one authoritative owner; an essential safety or recovery guarantee stays in the ADR even when detailed.

### Classifying ADR Content Under the Current-Specification-Only Policy

The Current-Specification-Only Policy applies to an ADR through this classification. A cleanup never removes `## Approval`, and `Alternatives Considered` is optional rather than required. Classify each statement into one class:

| Class | Statements | Action |
|---|---|---|
| Retain | the current decision and its rationale; alternatives that justify the current decision (in Rationale or in the optional `Alternatives Considered`); the minimal Approval Record; Invariants; Failure Policy; Verification; constraints the current design needs; the file and Index reference of a Withdrawn ADR | keep |
| Rewrite | a past-tense account of an implemented change; an update note that carries a date; a rejected alternative worded as present-tense Decision text | state the current contract in present tense; keep the reason in `Rationale` or `Alternatives Considered` |
| Remove | a description of an earlier implementation; names of past Issues; the order of implementation work; migration steps; a resolved-defect narrative; migration tables of removed configuration keys; a comparison with an earlier design that the current decision does not need; an `Alternatives Considered` section that no longer justifies the current decision | delete from Decision, Invariants, Failure Policy, and Verification; remove the optional section only under the history-cleanup marker |
| Move to canonical source | detail verifiable from code, configuration, or schema; content with one authoritative owner elsewhere | move only under the demonstrated-benefit rule above, leaving a reference |
| Needs confirmation | a statement whose current applicability cannot be determined; an approval whose instruction cannot be traced | keep it, mark it, and register it in `governance_03` Part 2 |

Before a Remove or Move, confirm that no requirement, constraint, Invariant, rationale, or verification rule is lost (Current-Specification-Only Policy). `tools/check_adr_preservation.py` reports changes to invariants, references, test citations, Known Deviations, and Approval text; it accepts removing `## Alternatives Considered` only when the new ADR text carries the history-cleanup marker `<!-- adr-history-cleanup: Alternatives Considered -->`, and it never exempts `## Approval`. A conflict between this classification and another rule is not resolved by editing either rule; it is reported for maintainer approval.

### ADR Decision and Invariant Identifiers

Decision items are addressed by stable identifiers, not by list position; `### ADR Responsibilities and Historical Content` states what an ADR holds, not how an item in its decision list is addressed.

- A decision-item identifier is written `DD-NN` and belongs to one ADR's decision list. In the list, an item writes its identifier immediately after its number: `17. DD-17: the decision text`. An identifier written anywhere else in an item is not that item's identifier.
- An identifier equals the item's number in its ADR's `### Decision Details` list at the moment the identifier is written, and it never changes afterwards: `ADR-008 DD-04` names item 4 for as long as the ADR records that decision.
- Identifiers are append-only. A new item takes the next number, and no item is renumbered to close a gap. A retired item declares its identifier unused inside the list (`DD-12 is not used.`); a declared gap is reserved and never reused. Declaring a gap makes an identifier unused; it does not approve removing a decision, which stays a decision change under this section.
- A decision list is identified as a whole: when a list is amended, every item in it carries its identifier in the same change. A list that identifies some items and not others is a defect.
- A citation names the ADR whose item it refers to: `ADR-008 DD-04`, also when the citation sits inside ADR-008 itself. A positional citation (`Decision Detail 4`, `Decision Details #23`) names a list position and resolves only against the document it sits in.
- An edit that only adds identifiers, or rewrites a positional citation into identifier form, labels existing approved text: it is the edit class this section already defines as not reopening approval, and it needs no new approval record. Changing what a decision says still needs one in the same change.
- `check_adr_structure.py` reports a violation of these rules as an error (see governance_04 §10 "ADR Structure Check"). The rules read the `DD-NN` form only: a decision list that carries no identifier produces no finding.
- `INV-NN` identifiers follow the same append-only rule. The statements an ADR already makes for its own invariants stay as they are: the do-not-renumber rule at `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md:226` and the gap form at `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:176` (`INV-09 is not used.`) are not restated here.

## ADR Section Header Standardization

The authoritative list of required top-level (`##`) headings, their order, and conditional markers is
defined and enforced once by the `_REQUIRED_HEADINGS`/`_CONDITIONAL_HEADINGS` constants of
`check_adr_structure.py` (see governance_04 §20 "ADR Section Header Compliance"); the readable list
below is a generated mirror of that constant, not a second normative source — it is rewritten only by
`python tools/generate_adr_authority.py`. Template-instruction
residue and global `INV-NNN` id rules are enforced by the same checker. No other top-level heading is
allowed: additional material goes under a subsection of the section it belongs to.

<!-- AUTO-GENERATED: generate_adr_authority.py adr-section-header-list -->
Generated from `config/adr_authority.toml` by `tools/generate_adr_authority.py`. Do not hand-edit between the guard comments; run `python tools/generate_adr_authority.py` to refresh.

Required top-level (`## `) headings, in order:

1. `Keywords`
2. `Status`
3. `Summary`
4. `Context`
5. `Assumptions`
6. `Decision`
7. `Rationale`

Optional heading, allowed only between `Rationale` and `Consequences`:
`Alternatives Considered`

8. `Consequences`
9. `Invariants`

Conditional headings, allowed only between `Invariants` and `Verification`:
`Exceptions`, `Failure Policy`, `Data Ownership and Persistence`

10. `Verification`
11. `Implementation Notes`
12. `Known Deviations`
13. `Review Triggers`
14. `Approval`
15. `Related ADRs`
16. `Implementation References`
17. `Completion Checklist`
<!-- END AUTO-GENERATED -->

Duplicate notes shared across all ADRs:
- This chapter is not a basis for design decisions.
- Do not unconditionally align the ADR text with the current implementation; manage discrepancies as Known Issues.

The ADR list, dependency graph, and invariant verification matrix are maintained in
`adr_01_index.md`, not here.

## Merge Conditions

### Blocking Conditions (Prevent Merge)
- High-severity open Known Issue exists in affected area (Known Issue severity values are `High`, `Medium`, and `Low`; see `governance_03_issue-and-uncertainty-management.md` Severity Values)
- RACI approval required for the change but not obtained from the accountable party
  (which changes require it: see "Reading the Approval Required Column" in `governance_05`;
  for ADRs, see ADR Acceptance Evidence Standard for what counts as approval)
- An Accepted ADR whose `### Approval Record` is missing or malformed (as `check_adr_structure.py` defines), or whose approval is inferred from Git or pull-request history
- Canonical source conflict unresolved
- Test suite failing
- Removed-name reintroduction detected by `check_compat_shims.py --check-removed-names` (`GV-017`; `backward-compat-check.yml` fails on any finding), without an approved temporary exception (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`)

### Non-Blocking Conditions (Allow Merge with Warning)
- Medium-severity or Low-severity open Known Issue exists in affected area
- Documentation outdated but code is correct
- Config drift detected but no behavioral impact

### Merge Workflow
1. Check blocking conditions — if any fail, reject merge.
2. If non-blocking conditions exist, add warning to PR description.
3. Obtain RACI approval from the accountable party when the change requires it (see "Reading the Approval Required Column" in `governance_05`).
4. Resolve canonical source conflicts before merging.
5. Verify test suite passes before merging.

## Maintenance Rules

- New ADRs must be created within one week of the decision being made
- "Proposed" ADRs must be reviewed quarterly
- "Needs confirmation" items must be reviewed quarterly
- Consumed by: [Documentation Checks](governance_04_documentation-checks.md)

## Non-Goals

This document does not cover:

- Source code review processes
- Testing strategy per area
- Individual area architectural decisions
- Document formatting conventions within area documents
- Defining how AI agents parse or use metadata fields
- Specifying enforcement mechanisms for metadata compliance
- Defining metadata for non-document assets (code, configuration files)

## Keywords

- documentation
- policy
- governance
- canonical source
- ADR
- conflict resolution
- RACI
