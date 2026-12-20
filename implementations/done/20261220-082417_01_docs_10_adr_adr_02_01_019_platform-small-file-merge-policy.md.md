## Goal

Create ADR-019, the decision record for the small-file merge policy in `scripts/agent/` and
`scripts/mcp_servers/`: the candidate rule, the three exemptions, the UNK-01 entry-point resolution,
the per-candidate approval gate, and the verified candidate table (REQ-001, REQ-002; AC-1, AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` is created by this document.
- Index registration is the Plan row 2 document
  (`implementations/20261220-082417_02_docs_10_adr_adr_01_index.md.md`).

## Assumptions

- Status `Accepted` at creation, per the memo instruction to proceed with the recommended option;
  the ADR approves the rule, not any merge, so per-candidate owner approval remains a gate
  (Plan Assumptions).
- UNK-01 (non-blocking caveat): entry points are exempted as the recorded recommendation; author
  intent is not inspectable, and the ADR states the recommendation as a decision with its launch-path
  evidence.
- Next ADR number is 019 (existing maximum 018), category `02_01 platform` because the policy covers
  both `scripts/agent/` and `scripts/mcp_servers/` (Plan Assumptions).
- The candidate counts are the plan-time AST scan at revision `67112f4fe188`; re-verify them at
  implementation before writing the table (the ADR must not carry stale counts).
- No invariant-matrix row is written for ADR-019 by this document (the index carries no row yet, per
  the plan row 2 responsibility).

## Design decisions

- Section structure follows `docs/00_governance/governance_01_documentation-policy.md` §ADR Section
  Header Standardization (the enforced `_REQUIRED_HEADINGS` order): `Keywords`, `Status`, `Summary`,
  `Context`, `Assumptions`, `Decision`, `Rationale`, `Consequences`, `Invariants`, `Verification`,
  `Implementation Notes`, `Known Deviations`, `Review Triggers`, `Approval`, `Related ADRs`,
  `Implementation References`, `Completion Checklist`. `Alternatives Considered` is used (allowed
  between `Rationale` and `Consequences`) because the Issue's rejected alternatives are part of the
  decision; `Exceptions` is used (allowed between `Invariants` and `Verification`) for the three
  exemptions.
- Front matter: `title: "ADR-019: Small-File Merge Policy for scripts/agent and scripts/mcp_servers"`,
  `area: governance`, tags for the policy family, and a `related` list citing
  `governance_01_documentation-policy.md`, `governance_03_issue-and-uncertainty-management.md`,
  `adr_02_07_016_adr-authority-model.md`, `adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
  (the ADR-003 citation that justifies the `tool_call_identity` exemption), and
  `adr_02_01_018_platform-audit-writer-process-boundary.md` only if the ADR actually cites it — it is
  not cited by the decision, so it is excluded.
- `Decision` states three numbered decisions (rule, exemptions, dead-code treatment) exactly as
  recorded in the Plan's Implementation Intent, plus the approval gate and the `lint-imports`
  condition.
- `Invariants` states the two durable claims the ADR owns: the candidate rule (a ≤2 KB leaf module is
  a merge case only with exactly one production importer) and the exemption set; no execution claim is
  stated as an invariant because no merge is executed by this Plan.
- `Verification` records that no automated test covers the decision (per the Issue's Testing
  Expectations) and names the docs checker as the verifying tool, matching the Plan's Tests section.

## Alternatives considered

- Reuse or amend ADR-018 for the policy: rejected — ADR-018 owns the Audit Writer process boundary and
  does not document Path C splits (Plan Background correction); a new ADR is the decision-record class.
- Recording the policy only in a docs section without an ADR: rejected — `governance_01` claim
  classification makes the ADR the decision-record class, and the Issue's Documentation Impact requires
  it.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (new)

### Procedure
1. Create the file with the front matter and the required headings in the standard order (see Design
   decisions).
2. `Keywords`: the policy terms used by the ADR (small file, leaf module, production importer, Path C
   split, entry point, dead-code review, merge candidate).
3. `Status`: Accepted, with the creation date.
4. `Summary`: the decision in two sentences plus the fact that no merge is executed by this decision.
5. `Context`: the plan-time inventory counts (30 files ≤2 KB under `scripts/agent/`, 18 under
   `scripts/mcp_servers/`, 48 total; 15 `__init__.py`, 2 `__main__.py`, 31 leaf modules; 16 leaves with
   0-1 production importers), the ADR-018 correction, the memrev009 precedent
   (`plans/done/20261215-105604_memrev009_merge-small-memory-modules.md`), and the launch-path evidence
   for the entry-point exemption.
6. `Assumptions`: the Status-at-creation assumption, the per-candidate approval gate, the graph-scan
   revision, and UNK-01 as a non-blocking caveat.
7. `Decision`: the three decisions plus the approval gate and the `lint-imports` condition.
8. `Rationale`: why the candidate rule is one production importer (a merge needs an importer as the
   target module), why Path C splits are exempt (recorded decisions plus live citations), why
   `__init__.py` and `__main__.py` are exempt.
9. `Alternatives Considered`: the rejected options above.
10. `Consequences`: future merges require per-candidate approval, graph re-verification, doc-reference
    updates, and harness re-targeting for tool modules.
11. `Invariants`: the two claims above, as `INV-01` and `INV-02`.
12. `Exceptions`: the three exemptions with the counts that justify them.
13. `Verification`: no test; the docs checker and `lint-imports` re-run at implementation.
14. `Implementation Notes`, `Known Deviations` (none open), `Review Triggers`, `Approval` (the recorded
    recommendation, pending owner approval per the Plan's per-candidate gate), `Related ADRs`
    (ADR-003, ADR-016), `Implementation References`, `Completion Checklist`.
15. Candidate table sections: the approved-candidates table from the Plan verbatim (12 rows with size,
    production-importer count, target module, note), the rejected table (4 rows with graph counts), the
    three dead-code flags, and the exemption definitions.

### Method

- New-file creation only; no `scripts/` file is touched (REQ-004).

### Details

- The candidate table must state that counts are AST-based production importers in `scripts/` and the
  revision at which they were verified, so the ADR is not read as a grep-based claim.
- Target module names for approved candidates are the single production importer modules (Plan
  Assumptions); sibling consolidation per the memrev009 precedent remains allowed at per-candidate
  approval.
- `agent/tool_call_identity.py` is recorded as exempt with the ADR-003 live citation, not as a
  candidate.

## Compatibility considerations

- No existing ADR is edited (REQ-004); the new file only adds to the docs tree.
- `scripts/` path references in the ADR must resolve against the repository so the docs checker passes.

## Security considerations

N/A.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Docs checker: `git add -N docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (the file is
  new and untracked), then `uv run python tools/run_validation_gates.py` (documentation quality, ADR
  structure, front matter, `scripts/` path references).
- Import contract baseline unchanged: `uv run lint-imports` — 10 kept, 0 broken (AC-4).

## Completion criteria

- The ADR contains the policy, the exemptions, the UNK-01 resolution, and the verified candidate table
  with target module names; the docs checker passes with the ADR registered by row 2; no `scripts/`
  file is changed.

## Out of Scope

- Executing merges (per-candidate owner approval gate).
- `docs/10_adr/adr_01_index.md` (row 2 document).
- The `.importlinter` contract definitions (verified, no change).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the ADR as described in Implementation > Procedure/Method/Details | Completed | — | — | Re-verify the candidate counts before writing the table Plan Gap UNK-02: the implementation-time AST scan (tools/scan_import_graph.py, grimp fan-in, HEAD 074e87502) gives 4 production importers for mcp_servers/github/github_models_base.py, so it is written as a rejected candidate; the approved table has 11 rows and the 0-1-importer leaf count is 15. output_tags 15->10 and session_lifecycle 5->3 keep the rejected conclusion. Plan Gap UNK-03: no ADR-file front-matter entries (GV-024 requires a model edge); ADR-003/ADR-016 stay informational body references. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | — | — | Run after row 2 lands Docs gates pass (check_adr_structure, check_adr_reference, check_known_deviation_sync Pass after Known Deviations was set to Not applicable and the corrections recorded in Implementation Notes). lint-imports: 10 kept, 0 broken. |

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
- **Requirement ID**: `REQ-001` (policy decision record), `REQ-002` (verified candidate inventory); AC-1, AC-2
- **Source issue**: issues/20261219-215127_filemerge001_small-file-merge-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-004357_filemerge001_small-file-merge-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-082417
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
