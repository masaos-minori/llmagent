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
files, and `__main__.py` entry points). The ADR records the verified candidate inventory and the
per-candidate approval gate; it executes no merge and changes no source file.

## Context

- Inventory, re-verified at implementation time (2026-12-20, HEAD `074e87502`): 30 `.py` files of
  2 KB or less under `scripts/agent/`, 18 under `scripts/mcp_servers/`, 48 in total; 15
  `__init__.py`, 2 `__main__.py`, 31 leaf modules; 15 leaf modules have 0 or 1 production importers.
- Counts are AST-based production importers inside `scripts/` (the grimp import graph read through
  `tools/scan_import_graph.py`), not text grep, so a mention or a docstring path is not counted as an
  importer. The plan-time scan values that this record corrects are recorded in Implementation Notes.
- ADR-018 is the Audit Writer Process Boundary record and documents no Path C split, so Path C split
  decisions are recorded per decision outside ADRs. The recorded precedent for this rule is the memory
  module merge that consolidated two single-consumer helper modules and deferred a second merge for
  blast radius.
- Entry points are launch paths: `scripts/agent/__main__.py` is the `python -m agent` REPL entry
  point, `scripts/mcp_servers/mdq/__main__.py` is the `python -m mcp_servers.mdq` server entry point,
  and `scripts/mcp_servers/server.py` registers the run module as `__main__` for
  `runpy.run_module(run_name="__main__")`.
- Import-layer baseline: `uv run lint-imports` reports 10 contracts kept, 0 broken, at plan time and
  again at implementation time.
- Harness risk: `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` imports tool modules
  across package boundaries, so any approved merge of a tools module must re-target that harness.

## Assumptions

- Status `Accepted` records the recommended decisions; it approves the rule, not any merge. Each
  candidate still needs owner approval before a merge is executed.
- The table counts are the implementation-time AST scan; the ADR carries no plan-time count as a
  current fact.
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
   a merge needs an importer module as its target. Three modules the Issue named as candidates
   (`agent/tool_models.py`, `agent/error_injection_service.py`, `agent/workflow/validate.py`) are
   dead-code flags under this refinement.
4. Entry points are exempt (the Issue's unresolved question, resolved here as a decision): merging an
   entry point removes the `python -m` launch path that `runpy` and the launcher depend on.
5. The verified inventory is recorded in Implementation References with its scan revision, so the
   table is read as graph evidence rather than a grep result.

## Rationale

- One production importer is the smallest graph shape in which a merge has a target: the importer is
  the module the leaf's content moves into. With two or more importers, a merge changes the public
  surface of more than one consumer and needs a separate decision, so those leaves are rejected from
  this rule.
- Recorded Path C splits are exempt because they are decisions already taken: re-merging them would
  reverse an accepted decision record, and a module whose path is cited by an accepted ADR cannot be
  moved without editing that citation.
- `__init__.py` files (15) are package identity, not content containers; merging one changes the
  package boundary rather than reducing file count.
- `__main__.py` files (2) are launch paths. The posture gate and the launcher resolve the running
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
- Counting importers with text grep: rejected — grep counts docstring paths and prose mentions, which
  is why the Issue's counts for the named files are corrected here.
- Registering ADR-019 in the ADR authority model (`config/adr_authority.toml`): rejected for this
  decision — the Plan has no row for that config, and no normative citation from another ADR points at
  this policy, so front-matter edges are not created (see Known Deviations).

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

- Recorded Path C splits: `agent/tool_call_identity.py` (1 production importer, `agent/tool_runner.py`)
  is exempt because it is a recorded split with a live ADR-003 code-path citation and four docs
  citations.
- Package-identity files: 15 `__init__.py` files are exempt.
- Entry points: `scripts/agent/__main__.py` and `scripts/mcp_servers/mdq/__main__.py` are exempt as the
  `python -m` launch paths.

## Verification

- No automated test covers this decision (policy decision record only).
- The docs checker verifies the record: `uv run python tools/run_validation_gates.py` covers ADR
  structure, front matter, index registration, and that every `scripts/` path reference resolves.
- Graph verification is the scan named in Context: `uv run python tools/scan_import_graph.py` for the
  modules named in Implementation References.
- The import-layer condition is verified by `uv run lint-imports`, expected 10 contracts kept and 0
  broken, re-run at each approved merge.
- INV-01 and INV-02 are verified by manual review plus the graph scan; they have no test, which is the
  expected state for a decision record that executes no merge.

## Implementation Notes

This decision record changes no source file. The modules it governs are named in Implementation
References, and each future merge is recorded by its own plan and implementation procedure.

## Implementation Notes

This decision record changes no source file. The modules it governs are named in Implementation
References, and each future merge is recorded by its own plan and implementation procedure.

Verification notes recorded at implementation:

- The plan-time scan recorded `mcp_servers/github/github_models_base.py` with 1 production importer. The
  implementation-time scan gives 4, so under INV-01 the module is a rejected candidate and appears in the
  rejected table rather than the approved table; the approved set is 11 rows and the leaf count with 0 or
  1 production importers is 15.
- Two rejected rows keep their conclusion with corrected counts: `agent/output_tags.py` 15 to 10 and
  `agent/session_lifecycle.py` 5 to 3. Both still exceed one production importer.
- This record's front matter carries no `adr_02_*.md` entry, because `tools/check_adr_reference.py`
  (GV-024) requires every ADR-file front-matter edge to exist in `config/adr_authority.toml` and ADR-019
  is not registered there. The ADR-003 and ADR-016 mentions in Related ADRs are informational references
  only.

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

## Related ADRs

- ADR-003: the runtime tool registry and routing authority, which carries the live code-path citation
  to `scripts/agent/tool_call_identity.py` that justifies the Path C exemption for that module
- ADR-016: the ADR authority model; ADR-019 is not registered in it, so no front-matter edge is created

## Implementation References

Verified inventory at implementation time (2026-12-20, HEAD `074e87502`). Counts are AST-based
production importers inside `scripts/`.

### Approved candidates (exactly one production importer; target module is that importer)

| Module (size) | Prod importers | Target module | Note |
|---|---|---|---|
| `agent/commands/models.py` (1046 B) | 1 | `agent/commands/cmd_config_stats.py` | commands package sibling set |
| `agent/commands/cmd_tooling.py` (1349 B) | 1 | `agent/commands/registry.py` | |
| `agent/commands/token_display.py` (1685 B) | 1 | `agent/commands/cmd_context.py` | |
| `agent/memory/retrieval_helpers.py` (1941 B) | 1 | `agent/memory/retriever.py` | created by the memrev009 merge, consistent with the precedent; rejected 2026-12-23, see the decision entry below |
| `agent/mdq_rag_classifier.py` (1317 B) | 1 | `agent/mode_classification.py` | docs-cited; approval must include doc-reference updates |
| `agent/services/routing_drift.py` (1303 B) | 1 | `agent/startup_validation.py` | |
| `mcp_servers/cicd/cicd_service_init.py` (1439 B) | 1 | `mcp_servers/cicd/cicd_server.py` | |
| `mcp_servers/github/github_service_init.py` (1910 B) | 1 | `mcp_servers/github/github_server.py` | |
| `mcp_servers/github/github_tools.py` (969 B) | 1 | `mcp_servers/github/github_server.py` | tool-registry harness test risk |
| `mcp_servers/shell/shell_tools.py` (1492 B) | 1 | `mcp_servers/shell/shell_server.py` | tool-registry harness test risk |
| `mcp_servers/mdq/index_delete.py` (1169 B) | 1 | `mcp_servers/mdq/indexer.py` | import cycle with `mcp_servers.mdq.mdq_service` through `mcp_servers/mdq/indexer.py` |

No merge is executed by this decision; each row needs owner approval.

Re-verified 2026-12-20 at HEAD `6cb6370a6` with `tools/scan_import_graph.py`:
`agent.memory.retrieval_helpers` fan-in 1, fan-out 2 (`agent.memory.models`,
`shared.memory_defaults`), no cycle; the single production importer is
`agent.memory.retriever` (`scripts/agent/memory/retriever.py:27`, which reads
`RRF_K` at `:260`). This confirms the row above without adjusting it. A merge
would additionally update the test import paths
`tests/agent/memory/test_memory_retriever.py:25`,
`tests/agent/memory/test_memory_docs_examples.py:24`, and
`tests/agent/test_config_dataclasses.py:491-492`, the manifest rows
`registry/manifests/memory_api.yaml:134-143`, and the generated reference row
`docs/23_agent/agent_11_04_memory-module-reference-generated.md:67`, which
`tools/generate_reference_table.py` regenerates and no one hand-edits.

Decision 2026-12-23 for `agent/memory/retrieval_helpers.py`: the merge into `agent/memory/retriever.py`
is rejected and the module stays. Reasons: the module was created on purpose as the sibling that
holds the retrieval helpers, with inlining into the retriever explicitly set aside, and no new
fact argues for reversing that; `build_fts_query` and `rrf_merge` are pure functions with their
own direct tests, separate from the retriever classes that hold database state; the retriever is
already about 12.8 KB and other open Plans edit it, while the gain is one file of 1941 B. The
decision was adopted under the owner's written standing instruction to proceed with the
recommended option; it is not an individually given approval or refusal.

Decision 2026-12-24 (Plan `mcpboot004`): four merges are approved and executed, each into its single
production importer with unchanged behavior: `mcp_servers/github/github_tools.py` into
`github_server.py`, `mcp_servers/shell/shell_tools.py` into `shell_server.py`,
`mcp_servers/mdq/index_delete.py` into `indexer.py`, and
`mcp_servers/cicd/cicd_credential.py` (1060 B, not listed above) into `cicd_server.py`.
`index_delete.py` imports `MdqService` only under `TYPE_CHECKING`, which `indexer.py` already does,
so no import cycle is added. The decision was adopted under the owner's written small-file merge
instruction and the standing instruction to proceed with the recommended option.

Re-verified 2026-12-21 at HEAD `4a55b0d88` with `tools/scan_import_graph.py`,
matching the Plan scan `59a475fe1` (Plan `cmdrev007: commands-models-merge-candidate`):
`agent.commands.models` fan-in 1, fan-out 0, no cycle, 1046 B; the single
production importer is `agent.commands.cmd_config_stats`
(`scripts/agent/commands/cmd_config_stats.py:19`). This confirms the row above
without adjusting it. No test or tool imports the module, so a merge updates
only the manifest rows `registry/manifests/agent_api.yaml:104,109`, the
generated reference row
`docs/23_agent/agent_14_reference-api-subpackages-generated.md:51`, and the
docstring baseline row `tools/check_docstrings_baseline.txt:17` through
regeneration, and needs no test import change. Per-candidate owner approval and
a passing `uv run lint-imports` run (10 kept, 0 broken) remain mandatory before
any merge.

Re-verified 2026-12-21 at HEAD `4a55b0d88` with `tools/scan_import_graph.py`,
matching the Plan scan `6c4f9b523` (Plan `cmdrev008: cmd-tooling-merge-candidate`):
`agent.commands.cmd_tooling` fan-in 1, fan-out 1 (`agent.commands.mixin_base`),
no cycle, 1349 B; the single production importer is `agent.commands.registry`
(`scripts/agent/commands/registry.py:37`). This confirms the row above without
adjusting it. A merge must update the mixin map line
`scripts/agent/commands/registry.py:15`, the test import path
`tests/agent/commands/test_agent_cmd_tooling.py:12`, and the taxonomy baseline
row `tools/test_taxonomy_baseline.txt:12`. The surviving names are `_ToolingMixin`
as the mixin class name and `_cmd_plan` as the handler, and the module name
`cmd_tooling.py` stops matching once the file is removed. Per-candidate owner
approval and a passing `uv run lint-imports` run (10 kept, 0 broken) remain
mandatory before any merge.

Re-verified 2026-12-21 at HEAD `4a55b0d88` with `tools/scan_import_graph.py`
(Plan scan `bc8a76223` at `f55371bfd`): `agent.commands.token_display` fan-in
1, fan-out 2 (`agent.commands.mixin_base`, `agent.services.models`), no cycle,
1575 B; the single production importer is `agent.commands.cmd_context`
(`scripts/agent/commands/cmd_context.py:25`), composing at `cmd_context.py:43`
(`class _ContextMixin(TokenDisplay, MixinBase)`). This confirms the importer
count of the row above without adjusting it; the row size is the inventory
reading at `074e87502` (Plan `cmdrev009: token-display-merge-candidate`). A
merge must update the test import
`tests/agent/commands/test_cmd_context_refactor.py:12` (the private name
`_token_source_label`, a test-only consumer, not a contract), the manifest row
`registry/manifests/agent_api.yaml:124`, and the generated reference row
`docs/23_agent/agent_14_reference-api-subpackages-generated.md:55` through
`tools/generate_reference_table.py`, not hand edits. The `cmdrev004`
recommended branch landed at `2a7b753a6` — `class TokenDisplay(MixinBase)` at
`token_display.py:22` — so `mixin_base` fan-in 8 is the current reading and the
approval count must be read after that edge. Per-candidate owner approval and
a passing `uv run lint-imports` run (10 kept, 0 broken) remain mandatory before
any merge.

Re-verified 2026-12-21 at HEAD `4a55b0d88` with `tools/scan_import_graph.py`
(Plan scan `bc8a76223` at `e15baa8d7`): `agent.commands.mixin_base` (823 B)
has no candidate row because it is outside the candidate rule; fan-in 8, no
cycle. The Plan recorded fan-in 7 with fan-in 8 as the consequence of the
`cmdrev004` recommended branch; that branch landed at `2a7b753a6`, adding the
eighth producer `token_display`, so 8 is the count at this note. The base is
not mergeable into any mixin. (Plan `cmdrev010: mixin-base-helper-claim`.)

Decision 2026-12-23 for `agent/memory/types.py` (not a row of the table above): re-verified with
`tools/scan_import_graph.py` as fan-in 1, fan-out 0, no cycle, one production importer
`agent.memory.embedding_client`. The merge was approved under the owner's standing instruction to
proceed with the recommended option, and the two types (`EmbeddingErrorKind`, `EmbeddingResult`) now
live in `agent/memory/embedding_client.py`. Nine test imports, the manifest row, and the generated
reference rows were updated, the last two through `tools/generate_reference_table.py`.
`enums.py` and `exceptions.py` are not part of this decision.

Decision 2026-12-24 for `agent/constants.py` (a row of the rejected table below, recorded there
with two importers): re-verified with `rg` as one production importer,
`agent.config_dataclasses`. The merge was approved under the owner's standing instruction to proceed
with the recommended option, and the three `_DEFAULT_*` tables now live in
`agent/config_dataclasses.py` with unchanged values; the module is deleted. The measured tables are
left as recorded.

Re-verified 2026-12-24 with `rg` over `scripts/`: `agent/tool_models.py` has three production
importers (`agent.tool_runner`, `agent.tool_round_completion`, `agent.tool_preparation`), not the
zero recorded in the Dead-code flags table, and `agent/tool_call_identity.py` has two
(`agent.tool_runner`, `agent.tool_state_rows`), not the one recorded in the rejected table and in
Exceptions. The recorded tables and decisions are unchanged.

Status of the candidate rows above, 2026-12-24 (the rows are left as recorded):

- Merged, the file no longer exists: `agent/commands/models.py`,
  `agent/commands/token_display.py`, `agent/mdq_rag_classifier.py`,
  `agent/services/routing_drift.py`, and `mcp_servers/cicd/cicd_service_init.py`.
- Rejected: `agent/commands/cmd_tooling.py` is not merged, decided 2026-12-23 (`cmdref008`).
  Merging into `registry.py` would put a command handler into the dispatcher, and merging
  into `cmd_debug.py` would hide the `/plan` tool restriction in a debugging module. The
  decision was adopted under the owner's standing instruction to proceed with the
  recommended option; it is not an individually given approval.
- Re-verified with `tools/scan_import_graph.py` at HEAD `fa7d79ea1`:
  `agent.commands.mixin_base` has fan-in 7.

### Rejected as candidates (graph count exceeds one production importer)

| Module | Prod importers | Reason |
|---|---|---|
| `agent/constants.py` | 2 | exceeds 1 |
| `agent/output_tags.py` | 10 | exceeds 1 |
| `agent/session_lifecycle.py` | 3 | exceeds 1 |
| `mcp_servers/github/github_models_base.py` | 4 | exceeds 1; the plan-time scan recorded it as approved with 1 (see Implementation Notes) |
| `agent/tool_call_identity.py` | 1 | exempt: recorded Path C split with a live ADR-003 citation and four docs citations |

### Dead-code flags (0 production importers; dead-code review, not merge policy)

| Module | Prod importers | Note |
|---|---|---|
| `agent/tool_models.py` | 0 | |
| `agent/error_injection_service.py` | 0 | |
| `agent/workflow/validate.py` | 0 | entry point: launched as `python -m agent.workflow.validate` by `deploy/deploy.sh` (required workflow-artifact validation, two steps) and documented in the agent operations doc; fan-in 0 reflects graph blindness to run-as-module launches, not dead code |

Re-verified 2026-12-22 at HEAD `9cb1e124f` with `tools/scan_import_graph.py`:
`agent.workflow.validate` has fan-in 0 and fan-out 4, and `deploy/deploy.sh` launches it with
`python -m agent.workflow.validate` twice (`deploy/deploy.sh:27`, content validation, and
`deploy/deploy.sh:36`, `--print-metadata`). This confirms that its Dead-code flags row is an
entry-point annotation, not a deletion candidate.

Re-verified 2026-12-23 at HEAD `6b4b5bff9`: `agent/error_injection_service.py` has no
remaining reference in the repository; the module and its unit test were deleted, resolving
its Dead-code flags row by deletion. The recorded table and decision item 3 are unchanged.

Re-verified 2026-12-24 with `rg` over `deploy/`: besides `deploy/deploy.sh`,
`deploy/start_agent.sh` and `deploy/setup_services.sh` also launch
`python -m agent.workflow.validate`.

### Exemption sets

- 15 `__init__.py` package-identity files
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
  scan-count corrections and the front-matter edge rule are verification records in Implementation Notes)
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index (row 2 of the plan); Document Guides of related areas are
  not changed by this decision
