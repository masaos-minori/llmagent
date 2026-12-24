---
title: "ADR-019: Small-File Merge Policy for scripts/agent and scripts/mcp_servers"
area: governance
tags:
  - small-file-merge
  - leaf-module
  - production-importer
  - merge-candidate
  - path-c-split
  - entry-point
  - dead-code-review
related:
  - governance_01_documentation-policy.md
  - governance_03_issue-and-uncertainty-management.md
---

# ADR-019: Small-File Merge Policy for scripts/agent and scripts/mcp_servers

## Keywords

- small file merge policy
- leaf module
- production importer
- Path C split
- entry point
- dead-code review
- merge candidate

## Status

Accepted

## Summary

ADR-019 is the canonical record of the small-file merge policy for `scripts/agent/` and
`scripts/mcp_servers/`: a leaf module of 2 KB or less is a merge case only when it has exactly one
production importer, with three exemptions (recorded Path C splits, `__init__.py` package-identity
files, and `__main__.py` entry points). The ADR records the rule and the
per-candidate approval gate; it executes no merge and changes no source file.

## Context

- Counts are AST-based production importers inside `scripts/` (the grimp import graph read through
  `tools/scan_import_graph.py`), not text grep, so a mention or a docstring path is not counted as an
  importer.
- ADR-018 is the Audit Writer Process Boundary record and documents no Path C split, so Path C split
  decisions are recorded per decision outside ADRs. The recorded precedent for this rule is the memory
  module merge that consolidated two single-consumer helper modules and deferred a second merge for
  blast radius.
- Entry points are launch paths: `scripts/agent/__main__.py` is the `python -m agent` REPL entry
  point, `scripts/mcp_servers/mdq/__main__.py` is the `python -m mcp_servers.mdq` server entry point,
  and `scripts/mcp_servers/server.py` registers the run module as `__main__` for
  `runpy.run_module(run_name="__main__")`.
- Harness risk: `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` imports tool modules
  across package boundaries, so any approved merge of a tools module must re-target that harness.

## Assumptions

- Status `Accepted` records the recommended decisions; it approves the rule, not any merge. Each
  candidate still needs owner approval before a merge is executed.
- The target module of an approved candidate is its single production importer. Sibling
  consolidation in the shape of the memrev009 precedent remains allowed at per-candidate approval.

## Decision

1. Candidate rule: a leaf module of 2 KB or less in `scripts/agent/` or `scripts/mcp_servers/` is a
   merge candidate only when it has exactly one production importer. Per-candidate owner approval and
   a passing `uv run lint-imports` run remain mandatory before any merge is executed.
2. Exemptions: recorded Path C splits, `__init__.py` package-identity files, and `__main__.py` entry
   points are outside the candidate rule. `agent/tool_call_identity.py` is exempt as a recorded Path C
   split with a live code-path citation in ADR-003 (`scripts/agent/tool_call_identity.py`
   `_classify_retry_class`) and four docs citations, so it is rejected as a merge candidate and kept
   as the recorded split.
3. A leaf module with zero production importers is a dead-code review case, not a merge case, because
   a merge needs an importer module as its target.
4. Entry points are exempt (the Issue's unresolved question, resolved here as a decision): merging an
   entry point removes the `python -m` launch path that `runpy` and the launcher depend on.
5. Importer counts are graph evidence read with `tools/scan_import_graph.py` when a candidate is reviewed;
   the ADR records no inventory.

## Rationale

- One production importer is the smallest graph shape in which a merge has a target: the importer is
  the module the leaf's content moves into. With two or more importers, a merge changes the public
  surface of more than one consumer and needs a separate decision, so those leaves are rejected from
  this rule.
- Recorded Path C splits are exempt because they are decisions already taken: re-merging them would
  reverse an accepted decision record, and a module whose path is cited by an accepted ADR cannot be
  moved without editing that citation.
- `__init__.py` files are package identity, not content containers; merging one changes the
  package boundary rather than reducing file count.
- `__main__.py` files are launch paths. The posture gate and the launcher resolve the running
  instance through `__main__`, so folding an entry point into another module breaks the launch path
  while producing no maintenance benefit.
- Zero-importer leaves are reported for dead-code review because the candidate rule cannot name a
  target module for them. Graph evidence cannot see `python -m <module>` launch paths, so a module
  that deploy scripts launch that way or that operations docs document is an entry-point use
  regardless of `__main__.py` naming; the fan-in reading stays the primary rule.

## Alternatives Considered

- Amending ADR-018 for this policy: rejected — ADR-018 owns the Audit Writer process boundary and
  documents no Path C split, so the decision record class for this policy is a new ADR.
- Recording the policy as a documentation section without an ADR: rejected — `governance_01` claim
  classification makes an ADR the decision-record class, and the Issue's Documentation Impact requires
  one.
- Counting importers with text grep: rejected — grep counts docstring paths and prose mentions.
- Registering ADR-019 in the ADR authority model (`config/adr_authority.toml`): rejected for this
  decision — the Plan has no row for that config, and no normative citation from another ADR points at
  this policy, so front-matter edges are not created (see Implementation Notes).

## Consequences

- Every future merge needs per-candidate owner approval, a re-run of the import-graph scan, and a
  passing `uv run lint-imports` run before code changes.
- Approved merges must update the docs that cite the moved path (for example, at the time of this decision `agent/mdq_rag_classifier.py`, since merged,
  was cited by `docs/23_agent/agent_13_reference-api-generated.md`,
  `docs/01_overview/overview_01_02-arch-pipelines.md`, and `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`).
- Merging a tool-catalog module must re-target the harness that imports it across package boundaries
  (`tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`).
- Dead-code flags enter a dead-code review, which can end in deletion rather than a merge, and deletion
  of a module cited by a test needs that test updated first.
- The policy is negative for leaves with several importers: their file count stays, which keeps the
  maintenance noise the Issue reported for those modules.

## Invariants

- INV-01: In `scripts/agent/` and `scripts/mcp_servers/`, a leaf module of 2 KB or less is a merge
  case only when it has exactly one production importer; a leaf with zero production importers is a
  dead-code review case, not a merge case.
- INV-02: Recorded Path C splits, `__init__.py` package-identity files, and `__main__.py` entry points
  are outside the candidate rule, and no merge of one is approved by this decision.

## Exceptions

- Recorded Path C splits: `agent/tool_call_identity.py` is exempt because it is a recorded split with a live ADR-003 code-path citation and four docs
  citations.
- Package-identity files: every `__init__.py` is exempt.
- Entry points: `scripts/agent/__main__.py` and `scripts/mcp_servers/mdq/__main__.py` are exempt as the
  `python -m` launch paths.

## Verification

- No automated test covers this decision (policy decision record only).
- The docs checker verifies the record: `uv run python tools/run_validation_gates.py` covers ADR
  structure, front matter, index registration, and that every `scripts/` path reference resolves.
- Graph verification is the scan named in Context: `uv run python tools/scan_import_graph.py` for the
  modules named in Implementation References.
- The import-layer condition is verified by `uv run lint-imports`, expected all contracts kept, re-run at each approved merge.
- INV-01 and INV-02 are verified by manual review plus the graph scan; they have no test, which is the
  expected state for a decision record that executes no merge.

## Implementation Notes

This decision record changes no source file. The modules it governs are read from the import graph,
and each future merge is recorded by its own plan and implementation procedure.

This record's front matter carries no `adr_02_*.md` entry, because `tools/check_adr_reference.py` (GV-024)
requires every ADR-file front-matter edge to exist in `config/adr_authority.toml`, and ADR-019 is not
registered there. The ADR-003 and ADR-016 mentions in Related ADRs are informational references only.

## Known Deviations

Not applicable

## Review Triggers

- A candidate is approved for merge: re-run the graph scan and `uv run lint-imports` before the change,
  and update the docs that cite the moved path.
- A Path C split decision is revisited, or an ADR or docs citation to a candidate path changes.
- An entry point is folded into another module, or a launch path is added for it.
- A dead-code flag is deleted or gains a production importer.

## Approval

### Required Reviewers

- Documentation Governance Owner

### Approval Record

- **Approved By**: Task-level approval decision (maintainer instruction to proceed with the recorded
  recommendation; individual reviewer names are not recorded)
- **Approval Date**: 2026-12-20
- **Approval Reference**: Maintainer statement, session of 2026-12-20 (`memo3.md` batch instruction;
  `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard)
- **Current Decision Approval (2026-12-20)**: The decision set recorded above (candidate rule, the
  three exemptions, the zero-importer dead-code treatment, and the per-candidate approval gate).
  Approval of the rule does not approve any individual merge; each candidate remains gated until its
  own owner approval.
- **Current Decision Approval (amendment, 2026-12-24)**: ADR-019 Decisions 3 and 5 are reworded so that they no longer name specific modules or a recorded inventory. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-049.

## Related ADRs

- ADR-003: the runtime tool registry and routing authority, which carries the live code-path citation
  to `scripts/agent/tool_call_identity.py` that justifies the Path C exemption for that module
- ADR-016: the ADR authority model; ADR-019 is not registered in it, so no front-matter edge is created

## Implementation References

Candidate modules are read from the import graph (Decision 5); this ADR keeps no list of them.

### Exemption sets

- every `__init__.py` package-identity file
- `scripts/agent/__main__.py` and `scripts/mcp_servers/mdq/__main__.py` entry points

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Automatable verification does not rely only on Manual Review — a decision record that executes no
  merge has no test; the graph scan and `lint-imports` are the automatable checks named in Verification
- [x] Discrepancies with the current implementation are registered as Known Issues (none open; the
  front-matter edge rule is recorded in Implementation Notes)
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the ADR Document Guide
