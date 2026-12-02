# Plan: Editorial pass over the routing, dedup, and health documents

## Goal
- Run one editorial pass over the four documents touched by the three preceding plans to fix confirmed
  Markdown defects, replace fixed line-number references with file and symbol references, and remove residual
  implementation-history wording, without changing technical meaning. Documentation and docstring text only.

## Priority
Low

## Scope
- **In-Scope**:
  - The confirmed Markdown defects in the four target files: one typo, two fixed line-number references, long
    paragraphs, one heading-depth inconsistency, and residual implementation-history wording.
  - Report the Issue's claims that Step 2 could not confirm, and make no change for them.
  - Run the internal-link check and the documentation content-policy gate on the changed files.
- **Out-of-Scope**:
  - Any technical meaning change: this pass may not restate a contract, rename a state or error code, or alter a
    classification.
  - Words that are contract vocabulary rather than migration wording (`replaced`, `lost`,
    `legacy_or_unverified`, `schema_mismatch` are dedup store-identity classifications in
    `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`).
  - Governance-required history: the ADR Decision Records section, and the retired-table section that
    `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` keeps for the retired `execution_snapshots` table.
  - The documents the three preceding plans own: no other file may be edited.
  - `docs/00_governance/governance_03_issue-and-uncertainty-management.md`,
    `docs/00_governance/governance_04_documentation-templates.md`, `routing.md`, and `docs/00_index.md` — the
    Issue's Constraints require reading them, not modifying them.
- **Dependencies**: this pass must run after the routing-authority, dedup-replay, and health-document plans are
  implemented, because it edits text those plans create; running it earlier would be undone. Those three plans are
  `Frozen` and their issues are archived, so the ordering is the only dependency. This Plan takes precedence over
  the wording those plans establish; the editorial pass may not reverse a wording decision they recorded.
  - **Depends on**: N/A: none

## Background
Step 2 verification against current content (2026-12-02). The Issue states the target files as
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`,
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`,
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, and the `scripts/shared/tool_registry.py` docstrings.

Confirmed:

- Typo: `bearing tokens` at `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:113` in the result-redaction
  sentence. The intended term is `Bearer tokens`, which is how the same concept is written in
  `scripts/mcp_servers/shell/shell_service_static_helpers.py:45`.
- Fixed line-number references: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:253`
  (`scripts/shared/mcp_dedup_ledger.py`, line 551) and `:262` (`reconcile_execution` (line 395)); the ADR and the
  health document have none. The Issue's "only" claim was incomplete: the `scripts/shared/tool_registry.py`
  docstring also carries a fixed self line-number reference at `:52` (`see scripts/shared/tool_registry.py:233`),
  and line 233 is now a blank line, so that reference points to no construct. It is added to the row's evidence and
  to `REQ-002` (re-verified 2026-12-02). `tooldef001` removes the paragraph that contains it, so this reference is
  executed only if that paragraph remains (compatible, sequencing). The two references in the dedup document point
  outside the file: `scripts/shared/mcp_dedup_ledger.py` is 399 lines, and the symbols are at `:355`
  (`purge_expired`) and `:198` (`reconcile_execution`), so both references are stale beyond repair and the symbol
  reference is the only correct form (re-verified 2026-12-02).
- Long paragraphs (over 200 characters on a single line) exist in all three documents. The Issue's lists are a
  subset, not the full set (re-verified 2026-12-02): the ADR has 38 such lines including `:34`, `:36`, `:48`,
  `:55`, `:65`, of which three are table rows (`:255`, `:257`, `:260`) excluded by `REQ-003`'s no-table rule;
  `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` has 6 including `:35`, `:158`, `:224`, `:227`, `:232`;
  `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` has 13 including `:20`, `:43`, `:57`, `:62`, `:72`.
  `AC-003` applies to prose paragraphs only, at implementation-time content (UNK-01).
- Heading-depth inconsistency is confirmed only in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`:
  `## Health Reasons Priority` is followed by `#### Degraded Reasons Are Not Stored` (`:38`), and `##` sections
  jump to `####` at `:111` and `:115` with `###` siblings elsewhere in the same level. The ADR and the dedup
  document use one consistent `##`/`###` depth, so the Issue's claim does not apply to them.
- Residual implementation-history wording: `(new)` annotations at
  `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:275` and `:281`; `the former execution_snapshots table is
  retired` at `:30`; dated history sentences in the `scripts/shared/tool_registry.py` module docstring (`:13-14`,
  `2026-09-02`, and `:15`, `2026-08-25`; the Issue stated `:5` and `:18` — line drift, re-verified 2026-12-02).
  The `(new)` annotations and the `former` wording are already removed by `plans/20261202-115438_dedupdocs002_dedup-replay-safety-docs.md`'s
  rewrite of the same file, so this row's requirement is executed only on content that remains after that Plan
  (compatible, sequencing; see Assumptions and UNK-01).
  The ADR's `Retired Decision` section is governance-required history and is not a target.

Disconfirmed, reported as no-change:

- Joined links: `in[mcp_02_01]` and `in[agent_10_05]` have no hit in the target files. The only `[agent_10_05]`
  hit is a correctly formed link in `docs/23_agent/agent_02_runtime-architecture.md:177` and one in the dedup
  document at `:300`, both valid Markdown.
- The `statistics.\--- Tool Scheduling ---` pattern is not a formatting defect: the text is inside the fenced
  block at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:129-133`, which is already a code block.
- Console output in the target files is already inside a fenced block (the same `:129-133` block); no unfenced
  console output was found.
- Identifiers in the target files are already in code formatting; no unformatted identifier line was found.
- Migration wording in the health document (`replaced` at `:65`, `:232`, `:316`) is the store-identity
  classification vocabulary, not history wording, and must not be removed.

## Problem
- Confirmed Markdown defects and fixed line-number references make the documents read as point-in-time records
  that drift as code moves.
- Mixed heading depth and long paragraphs make the contract sections hard to separate.
- Residual `(new)` and `former` wording presents implementation history as current contract.

## Reason for Change
The three substantive plans change most of this content, so the editorial pass has to run after them. Doing it
now on content that those plans will rewrite produces duplicated work and can reverse their wording decisions. The
pass is cheap, low-risk, and completes the documentation set.

## Implementation Intent
Run the pass only on the four files named in the Implementation Target Files table, after the three preceding plans
are implemented. For each file, apply the confirmed defects only: correct the typo, replace fixed line numbers with
file and symbol references, split long paragraphs at sentence boundaries without changing meaning, normalize heading
depth to one level per contract grouping, and remove `(new)` annotations and `former`-style history wording where
governance does not require it. Keep every technical term, state code, error code, and classification unchanged.
Keep governance-required history. Report the disconfirmed claims as no-change rather than editing them. Run the
internal-link check and the documentation content-policy gate before and after, and re-check that no heading rename
breaks an inbound anchor.

## Requirements
- `REQ-001`: Correct the typo `bearing tokens` to `Bearer tokens` at
  `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:113` without changing the redaction rule it describes.
- `REQ-002`: Replace the fixed line-number references in
  `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (`:253`, `:262`) with file and symbol references
  (`scripts/shared/mcp_dedup_ledger.py` (`purge_expired`), `scripts/shared/mcp_dedup_ledger.py`
  (`reconcile_execution)`), and the fixed self line-number reference in the `scripts/shared/tool_registry.py`
  docstring at `:52` (`see scripts/shared/tool_registry.py:233`, stale: line 233 is a blank line), replacing it with
  a symbol reference. Record that the ADR and the health document have no fixed line-number reference, so the
  requirement is a no-change for them.
- `REQ-003`: Split the confirmed long paragraphs in the four target files at sentence boundaries; do not change
  meaning, and do not reformat code blocks, tables, or front matter. Table rows over 200 characters are excluded by
  this no-table rule, so `AC-003` applies to prose paragraphs only.
- `REQ-004`: Normalize heading depth in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` to the level the
  document's contract grouping uses; state in the report that the ADR and the dedup document already use one
  consistent depth. Do not rename a heading that an inbound anchor references.
- `REQ-005`: Remove residual implementation-history wording where governance does not require it: `(new)`
  annotations at `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:275` and `:281`, `the former
  execution_snapshots table` at `:30`, and the dated history sentences in the `scripts/shared/tool_registry.py`
  module docstring (`:13-14`, `:15` — see Background for the corrected line numbers). Keep the ADR Decision Records
  section, the retired-table section, and every word that is contract vocabulary.
- `REQ-006`: Report to the user the claims Step 2 could not confirm (joined links, the `statistics.\--- Tool
  Scheduling ---` separator, unfenced console output, unformatted identifiers, heading depth in the ADR and the
  dedup document, fixed line numbers in the ADR and the health document) and make no change for them.
- `REQ-007`: Preserve front matter, generated guard blocks, and cross-document anchors; run
  `uv run python tools/check_docs_structure.py` (internal-link reachability), `uv run python
  tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py` on the changed files;
  read the governance files named in the Issue's Constraints and do not modify them.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`, `tools/check_plan_target_overlaps.py --plan`; every row is `Verified`). Step 8b: the overlap with the three preceding Plans is a compatible, sequencing-only overlap on the same files — this Plan adds no design decision and runs after they are implemented — so there is no design conflict to record.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify (editorial: long paragraphs; history wording only where not governance-required) | Long single-line paragraphs at `:34`, `:36`, `:48`, `:55`, `:65`; no fixed line-number reference and no heading-depth defect found | REQ-003, REQ-005, REQ-006, REQ-007; AC-002, AC-003, AC-004, AC-005 | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md:34`, `:36`, `:48`, `:55`, `:65` (checked in Step 2) | N/A: Path A, documentation only | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify (editorial: typo, fixed line-number references, long paragraphs, `(new)` and `former` wording) | Confirmed typo, two fixed line-number references, long paragraphs, `(new)` annotations, `former` history wording | REQ-001, REQ-002, REQ-003, REQ-005, REQ-007; AC-001, AC-002, AC-003, AC-004, AC-005 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:113`, `:253`, `:262`, `:275`, `:281`, `:30`, `:35`, `:158`, `:224`, `:227`, `:232` (checked in Step 2) | N/A: Path A, documentation only | Verified |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify (editorial: long paragraphs, heading-depth normalization) | Long paragraphs at `:20`, `:43`, `:57`, `:62`, `:72`; heading-depth jumps from `##` to `####` at `:38`, `:111`, `:115` | REQ-003, REQ-004, REQ-007; AC-002, AC-003, AC-004, AC-005 | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:20`, `:43`, `:57`, `:62`, `:72`, `:38`, `:111`, `:115`, `:129-133` (checked in Step 2) | N/A: Path A, documentation only | Verified |
| `scripts/shared/tool_registry.py` | Modify (docstring text only) | Module docstring carries dated implementation history at `:13-14` and `:15`, and a stale fixed self line-number reference at `:52`; must keep the `check_docstrings.py` format | REQ-002, REQ-005, REQ-007; AC-002, AC-004, AC-005 | `scripts/shared/tool_registry.py:13-14`, `:15`, `:52` (checked 2026-12-02) | `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_registry_counts.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Defines what history wording governance requires and the Needs Confirmation convention; bounds what the pass may remove | REQ-005 |
| `docs/00_governance/governance_04_documentation-templates.md` | Defines the document structure the pass must not break (front matter, tail sections, heading usage) | REQ-004, REQ-007 |
| `routing.md` | Task-to-document mapping used to confirm the target files are the correct owners | REQ-006, REQ-007 |
| `docs/00_index.md` | Task-scope mapping for Documentation Impact; confirms no other task's documentation needs updating | REQ-007 |
| `scripts/mcp_servers/shell/shell_service_static_helpers.py` | Confirms the canonical spelling of `Bearer tokens` used in the typo correction | REQ-001 |
| `scripts/shared/mcp_dedup_ledger.py` | Symbol names (`purge_expired`, `reconcile_execution`) that replace the fixed line-number references | REQ-002 |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Already read in Step 2; retained here as the reference for the wording the preceding plans established | REQ-006 |

## Acceptance criteria
- `AC-001` (REQ-001): the typo is corrected to `Bearer tokens` and the redaction sentence's meaning is unchanged.
- `AC-002` (REQ-002): no fixed line-number reference remains in the four target files; references name file and
  symbol.
- `AC-003` (REQ-003, REQ-004): no single-line prose paragraph over 200 characters remains in the target files
  (table rows are excluded by REQ-003's no-table rule); heading depth in
  `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` is consistent, and no inbound anchor is
  broken.
- `AC-004` (REQ-005): `(new)` annotations and `former`-style history wording are removed where governance does not
  require them, and no contract term, state code, error code, or classification was altered.
- `AC-005` (REQ-006, REQ-007): the disconfirmed claims are reported as no-change, and the internal-link check, the
  documentation content-policy gate, and `tools/run_validation_gates.py` pass for the changed files.

## Tests
- No behavior tests (documentation and docstring text only). Path A: no Python behavior target, so the Step 6
  complexity, dead-code, and security-tool thresholds are `N/A: no Python target`.
- Cite as evidence only: `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_registry_counts.py`
  (run unchanged to confirm the docstring-only edit does not affect the registry contract tests).
- Run `uv run python tools/check_docs_structure.py` for internal-link reachability on the changed documents, and
  `uv run python tools/check_docs_content_policy.py`. The project has no separate Markdown lint tool; the docs
  checkers are the internal-link and formatting gate.

## Documentation Impact
This Plan is itself the documentation change. `docs/00_index.md`'s task-scope mapping does not require updating any
other task's documentation; the governance files named in the Issue's Constraints are read-only references.

## Assumptions
- The pass runs after the routing-authority, dedup-replay, and health-document plans are implemented; the confirmed
  defect lines are the current content and may move after those rewrites, so each requirement is executed against
  the content present at implementation time.
- Much of the confirmed defect content is produced by the preceding plans themselves: the dedup-replay plan already
  removes the `(new)` annotations, the `former` wording, and fixed line numbers in
  `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, and the health-document plan restructures the health
  document's sections. Where that rewrite already satisfies a requirement here, the row is a verification-only
  no-change; record the evidence, do not re-edit.
- The `scripts/shared/tool_registry.py` docstring sentence carrying the stale `:52` self reference is removed by
  `plans/20261202-144241_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`; if
  that plan lands first, REQ-002 for this file is satisfied by its removal (compatible, sequencing).
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` heading depth is normalized to the level used by the
  health-document plan's contract sections.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the confirmed defect lines survive the three preceding rewrites | The three plans will rewrite most of the target content; Step 2 evidence is pre-rewrite | Re-run the searches at implementation time and apply each requirement only to the content that remains | False |
| UNK-02 | Whether the project has a Markdown lint tool | No Markdown lint tool is registered in `tools/TOOL_DESCRIPTIONS.md`; the docs checkers cover links and content policy | Use `tools/check_docs_structure.py` and `tools/check_docs_content_policy.py`; if a lint tool is added later, run it in the same phase | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify (editorial) | Low (documentation only; no inbound heading-anchor links found in Step 2) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify (editorial) | Medium (inbound file links; no inbound heading anchors found in Step 2) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Modify (editorial, heading depth) | Medium (inbound file links; no inbound heading anchors found in Step 2) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `scripts/shared/tool_registry.py` | Modify (docstring text only) | Low (no behavior change; the registry contract tests are unaffected) | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
N/A: Path A; no architecture change. The only constraint carried forward is that the pass may not alter contract
vocabulary, state codes, error codes, or governance-required history.

## Implementation steps

Per-step constraints from the Issue: edit only the four target files; do not change technical meaning; do not
modify the governance files named in the Constraints; preserve front matter and generated guard blocks; report
every claim that cannot be confirmed.

1. **Phase 1: Re-verify content after the preceding plans land**
   - [ ] Re-run the Step 2 searches on the four target files and record which confirmed defects remain
     (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006; all target rows).
2. **Phase 2: Apply the editorial pass**
   - [ ] Apply the typo correction and the fixed-line-number replacement in
     `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` and
     `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` per REQ-001 and REQ-002.
   - [ ] Split long paragraphs in the three documents per REQ-003, and normalize heading depth in
     `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` per REQ-004.
   - [ ] Remove residual implementation-history wording in the three documents and in
     `scripts/shared/tool_registry.py` per REQ-005.
3. **Phase 3: Verification**
   - [ ] Run `uv run python tools/check_docs_structure.py` on the changed documents, `uv run python
     tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py` per REQ-007; re-check
     inbound heading anchors after the heading restructure; report the disconfirmed claims per REQ-006.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Internal-link and structure check | `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Pass (REQ-007) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Internal-link and structure check | `uv run python tools/check_docs_structure.py docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Pass (REQ-007) |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Internal-link and structure check | `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Pass (REQ-007) |
| All changed files | Docs content policy and path-keyed gates | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` | Pass (REQ-007) |
| `scripts/shared/tool_registry.py` | Docstring format check, no behavior change | `uv run python tools/check_docstrings.py`, `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_registry_counts.py` | Pass; docstring format preserved (REQ-005) |
| Confirmed defect lines | Before/after search | `rg -n 'bearing tokens|:[0-9]{2,3}\b|\(new\)' docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md scripts/shared/tool_registry.py` | No confirmed defect remains in the target files (REQ-001, REQ-002, REQ-005) |
| Disconfirmed claims | No-change report | Re-run the joined-link, separator, fenced-block, heading-depth, and identifier searches | Reported as no-change; no edit made (REQ-006) |

## Risks
- **Risk**: the pass changes technical meaning while reformatting → **Mitigation**: edit only formatting and
  wording, keep every contract term, state code, error code, and classification unchanged, and review each diff
  hunk against the preceding plans' wording decisions (AC-004).
- **Risk**: the pass runs against content that the preceding plans will rewrite, producing duplicated or reverted
  work → **Mitigation**: run the pass only after those plans are implemented and re-verify the defects at
  implementation time (Assumptions, UNK-01).
- **Risk**: heading renames break inbound anchors → **Mitigation**: Step 2 found no inbound heading-anchor links to
  the target files; re-check before renaming any heading (REQ-004, AC-003).
- **Risk**: governance-required history is removed → **Mitigation**: keep the ADR Decision Records section and the
  retired-table section; remove only `(new)` annotations and `former` wording that governance does not require
  (REQ-005, AC-004).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: re-verify content after the preceding plans land | In Progress | — | — | REQ-001 to REQ-006 |
| 2 | Phase 2: apply the editorial pass | In Progress | — | — | REQ-001 to REQ-005 |
| 3 | Phase 3: structure, content-policy, and gate verification | In Progress | — | — | REQ-006, REQ-007 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-155044_01_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-155044_02_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-155044_03_docs_22_mcp_mcp_06_10_health-reasons-and-error-kinds.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-155044_04_scripts_shared_tool_registry.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-143154
- **Evidence revision**: {sha} — print with `uv run python tools/check_evidence_freshness.py record plans/20261202-143154_editdocs004_docs-editorial-cleanup.md`
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `scripts/shared/tool_registry.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background (confirmed typo), `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:113` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1, 2 | AC-001 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-002 | Constraints (line-number references are not acceptable evidence), `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:253`, `:262` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1, 2 | AC-002 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-002 | Background (stale self line-number reference found 2026-12-02), `scripts/shared/tool_registry.py:52` | `scripts/shared/tool_registry.py` | 1, 2 | AC-002 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-003 | Constraints (split long paragraphs), Step 2 line-length search | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1, 2 | AC-003 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-003 | Constraints (split long paragraphs), Step 2 line-length search | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1, 2 | AC-003 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-003 | Constraints (split long paragraphs), Step 2 line-length search | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 1, 2 | AC-003 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-004 | Constraints (consistent heading depth), Step 2 heading search (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:38`, `:111`, `:115`) | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 1, 2 | AC-003 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-005 | Background (residual implementation-history wording), `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:30`, `:275`, `:281`; `scripts/shared/tool_registry.py:5`, `:18` | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1, 2 | AC-004 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-005 | Background (residual implementation-history wording), `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:30`, `:275`, `:281` | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1, 2 | AC-004 | Validation plan row 6 | Confirmed by repository evidence |
| REQ-005 | Background (residual implementation-history wording), `scripts/shared/tool_registry.py:13-14`, `:15`, `:52` | `scripts/shared/tool_registry.py` | 1, 2 | AC-004 | Validation plan row 5 | Confirmed by repository evidence |
| REQ-006 | Constraints (report every claim that cannot be confirmed); Step 2 disconfirmed searches | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1, 3 | AC-005 | Validation plan row 7 | Explicit in issue |
| REQ-006 | Constraints (report every claim that cannot be confirmed); Step 2 disconfirmed searches | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 1, 3 | AC-005 | Validation plan row 7 | Explicit in issue |
| REQ-006 | Constraints (report every claim that cannot be confirmed); Step 2 disconfirmed searches | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 1, 3 | AC-005 | Validation plan row 7 | Explicit in issue |
| REQ-007 | Constraints (preserve front matter and guard blocks; run the checks); Testing Expectations | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 3 | AC-005 | Validation plan row 1 | Explicit in issue |
| REQ-007 | Constraints; Testing Expectations | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 3 | AC-005 | Validation plan row 2 | Explicit in issue |
| REQ-007 | Constraints; Testing Expectations | `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | 3 | AC-005 | Validation plan row 3 | Explicit in issue |
| REQ-007 | Constraints; Testing Expectations | `scripts/shared/tool_registry.py` | 3 | AC-005 | Validation plan row 5 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-155044 -->
