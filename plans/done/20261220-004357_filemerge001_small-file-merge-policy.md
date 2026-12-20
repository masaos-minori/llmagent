# Define the small-file merge policy for `scripts/agent` and `scripts/mcp_servers` and decide the true candidates

## Goal
- Apply the recorded decision: record the minimum-module-size policy exception for intentional Path C splits as a new ADR, define the true merge candidate rule (leaf modules with exactly one production importer), resolve the entry-point exemption as recommended, and list the verified candidates with target module names. No merge is executed by this Plan.

## Priority
Medium

## Scope
- **In-Scope**: the policy decision record (ADR-019) for `scripts/agent/` and `scripts/mcp_servers/` small files, the candidate inventory verified against the actual import graph, the per-candidate recommendations, and the ADR index registration.
- **Out-of-Scope**: executing merges before per-candidate owner approval (per the Issue); renaming public symbols; changing any `scripts/` file; the `.importlinter` contract definitions themselves (verified, no change needed; see Reference Files).
- **Dependencies**: `N/A: none` (per the Issue).

## Background
- Inventory confirmed by file-size scan at plan time: 30 `.py` files ≤ 2 KB under `scripts/agent/`, 18 under `scripts/mcp_servers/`, total 48 (`Confirmed by repository evidence`; the Issue's counts match).
- Import graph confirmed by AST scan of `scripts/` and `tests/` (not text grep, per the Issue's Required Changes): 15 `__init__.py`, 2 `__main__.py`, 31 leaf modules; 16 leaf modules have 0–1 production importers (`Confirmed by repository evidence`; see Candidate inventory below).
- ADR-018 claim corrected: `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` is the Audit Writer Process Boundary ADR and does not document Path C splits (`Confirmed by repository evidence`). Path C split decisions are recorded as archived decision records under `plans/done/` and `implementations/done/`; the precedent is `plans/done/20261215-105604_memrev009_merge-small-memory-modules.md`, which merged two single-consumer helper modules (the policy's candidate rule) and deferred a second merge for blast radius (`Confirmed by repository evidence`).
- Entry points confirmed as launch paths: `scripts/agent/__main__.py` is the `python -m agent` REPL entry point; `scripts/mcp_servers/mdq/__main__.py` is the `python -m mcp_servers.mdq` server entry point; `scripts/mcp_servers/server.py` registers the run module as `__main__` for `runpy.run_module(run_name="__main__")` (`Confirmed by repository evidence`). Recommended resolution of the Issue's Unresolved Question (UNK-01): entry points are exempt.
- Import-layer contract baseline: `uv run lint-imports` at plan time: 10 contracts kept, 0 broken (`Confirmed by repository evidence`).
- Test-pin risk recorded: `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` imports `github_tools` and `shell_tools` across package boundaries; any future merge of a tools module must re-target such harnesses (`Confirmed by repository evidence`).

## Problem
Merging small files indiscriminately would reverse recorded refactor decisions and can violate the import-layer contract; leaving them without a policy keeps the ambiguity (Confidence High).

## Reason for Change
The memo's explicit evaluation request; a decision record prevents both unnecessary merges and accidental re-splits later.

## Implementation Intent
Recorded decisions (see Design):
1. Policy rule (recommended): a ≤2 KB leaf module is a merge candidate only when it has exactly one production importer; per-candidate owner approval and `lint-imports` pass remain mandatory before any merge.
2. Exceptions (recommended): intentional recorded Path C splits are exempt; `__init__.py` package-identity files are exempt; `__main__.py` entry points are exempt (UNK-01 resolution — merging an entry point loses the `python -m` launch path that `runpy` and the launcher depend on).
3. Candidate definition refinement (recommended): a leaf with 0 production importers is a dead-code review case, not a merge case, because a merge requires an importer module as target. This changes three of the Issue's named examples (`tool_models`, `error_injection_service`, `workflow/validate`) from candidates to dead-code flags.
4. `agent/tool_call_identity.py` (named by the Issue as a candidate) is exempt: the Issue's own Background lists it as a Path C split example, and its path is cited by four docs and by ADR-003 (`Confirmed by repository evidence`) — a merge would require editing an Accepted ADR citation. Recommended: reject as merge candidate, keep as recorded split.

## Requirements
- `REQ-001`: ADR-019 records the policy: the candidate rule, the three exemptions, the per-candidate approval gate, and the `lint-imports` condition, including why Path C splits are exempt.
- `REQ-002`: the verified candidate inventory with per-candidate recommendations is recorded in ADR-019, correcting the Issue's grep-based counts against the actual import graph.
- `REQ-003`: `docs/10_adr/adr_01_index.md` registers ADR-019.
- `REQ-004` (Constraint): no merge is executed; no `scripts/` file is changed; no existing ADR is edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Create: ADR-019 with the policy, exemptions, UNK-01 resolution, and the verified candidate table | Documentation Impact of the Issue (decision must be recorded as an ADR); the ADR is the repository's decision-record class per `governance_01` claim classification | REQ-001, REQ-002; AC-1, AC-2 | ADR conventions in `docs/00_governance/governance_01_documentation-policy.md`; ADR section format and front-matter per existing ADRs (e.g. ADR-018) (checked in Step 3) | `tools/run_validation_gates.py` docs checker (row 2 coverage) | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: add the ADR-019 row to the ADR list and the new file to the front-matter `related` list | The index is the canonical list of all ADRs (Purpose section) | REQ-003; AC-3 | index table and `related` front matter list all ADRs (checked in Step 3) | docs checker | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Confirm the import-layer contract is unchanged and that any future candidate merge must pass it (Constraint); no edit needed under the recorded decisions | REQ-004 |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Confirms the live code-path citation to `agent/tool_call_identity.py` that justifies the tool_call_identity exemption decision | REQ-002 |
| `plans/done/20261215-105604_memrev009_merge-small-memory-modules.md` | Precedent for the candidate rule and for deferring a merge by blast radius; the ADR wording must be consistent with it | REQ-001, REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): the policy decision, the Path C exemption rationale, and the entry-point exemption are recorded in ADR-019.
- AC-2 (REQ-002): the candidate table in ADR-019 lists approved candidates with target module names; the three dead-code flags and the tool_call_identity exemption are recorded with their graph counts.
- AC-3 (REQ-003): ADR-019 appears in `adr_01_index.md`; `uv run python tools/run_validation_gates.py` passes with the new ADR registered.
- AC-4 (REQ-004): `uv run lint-imports` still reports 10 kept, 0 broken; no `scripts/` file changed.

## Tests
- No new test (per the Issue's Testing Expectations): policy/decision issue only.
- Validation: `uv run python tools/run_validation_gates.py` (docs checker covers ADR index registration, front matter, and `scripts/` path references); `uv run lint-imports` re-run at implementation time.
- Any future approved merge runs `uv run lint-imports` and the affected harness tests at that time (out of this Plan's scope).

## Documentation Impact
- New `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` per the `docs/00_index.md` task-scope mapping for ADR decisions; must state the candidate rule, the exemptions, why Path C splits are exempt, the UNK-01 resolution, and the verified candidate table.
- `docs/10_adr/adr_01_index.md`: registration row.
- No generated reference-table or docs file changes: no `scripts/` path reference changes, so `test_memory_docs_examples`-style doc-reference tests are unaffected.

## Assumptions
- ADR-019 is created with Status Accepted recording the recommended decisions, per the memo's instruction to proceed with the recommended option; the candidate approvals remain gated per-candidate for owner approval before any merge, so the ADR approves the rule, not the merges.
- The next ADR number is 019 (existing maximum is 018) and the category is `02_01 platform` because the policy covers both `scripts/agent/` and `scripts/mcp_servers/`.
- Target module names for approved candidates are the single production importer modules (the policy case); sibling consolidation per the memrev009 precedent remains allowed at per-candidate approval.
- The Issue's "most leaf data modules have 1–14 importers" is consistent with the graph scan only for non-candidate leaves; the grep-based numbers for the Issue's seven named files are corrected in the candidate table below.

## Candidate inventory (verified against the import graph, recorded for the ADR)
Counts are AST-based production importers in `scripts/`, total importers including `tests/`, at plan time on HEAD `67112f4fe`.

Approved true candidates (exactly one production importer; target module = that importer; per-candidate owner approval required before any merge):

| Module (size) | Prod importers | Target module | Note |
|---|---|---|---|
| `agent/commands/models.py` (1046 B) | 1 | `agent/commands/cmd_config_stats.py` | commands package sibling set |
| `agent/commands/cmd_tooling.py` (1349 B) | 1 | `agent/commands/registry.py` | |
| `agent/commands/token_display.py` (1685 B) | 1 | `agent/commands/cmd_context.py` | |
| `agent/memory/retrieval_helpers.py` (1941 B) | 1 | `agent/memory/retriever.py` | created by memrev009; consistent with precedent |
| `agent/mdq_rag_classifier.py` (1317 B) | 1 | `agent/mode_classification.py` | docs-cited (`agent_13`, `overview_01_02`, `mcp_05_04`) — approval must include doc-reference updates |
| `agent/services/routing_drift.py` (1303 B) | 1 | `agent/startup_validation.py` | |
| `mcp_servers/cicd/cicd_service_init.py` (1439 B) | 1 | `mcp_servers/cicd/cicd_server.py` | |
| `mcp_servers/github/github_service_init.py` (1910 B) | 1 | `mcp_servers/github/github_server.py` | |
| `mcp_servers/github/github_models_base.py` (801 B) | 1 | `mcp_servers/github/github_service_business.py` | |
| `mcp_servers/github/github_tools.py` (969 B) | 1 | `mcp_servers/github/github_server.py` | tool-registry harness test risk (Background) |
| `mcp_servers/shell/shell_tools.py` (1492 B) | 1 | `mcp_servers/shell/shell_server.py` | tool-registry harness test risk (Background) |
| `mcp_servers/mdq/index_delete.py` (1169 B) | 1 | `mcp_servers/mdq/indexer.py` | |

Rejected as candidates from the Issue's list (graph counts exceed the rule):

| Module | Prod importers | Reason |
|---|---|---|
| `agent/constants.py` | 2 | exceeds 1 |
| `agent/output_tags.py` | 15 | exceeds 1 |
| `agent/session_lifecycle.py` | 5 | exceeds 1 |
| `agent/tool_call_identity.py` | 1 | exempt: recorded Path C split example in the Issue's own Background; live code-path citation in ADR-003 and four docs |

Dead-code flags (0 production importers; handle as dead-code review, not merge policy): `agent/tool_models.py`, `agent/error_injection_service.py`, `agent/workflow/validate.py`.

Exempt by definition: 15 `__init__.py` package-identity files; `agent/__main__.py` and `mcp_servers/mdq/__main__.py` entry points (UNK-01, recommended exemption).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `agent/__main__.py` and `mcp_servers/mdq/__main__.py` are exempt as entry points (the Issue's `Needs confirmation`) | Author intent is not inspectable | Resolved for planning by the recorded decision: recommended exemption, supported by the `python -m`/runpy launch evidence in Background; recorded in ADR-019 | False |
| UNK-02 | Plan Gap found at implementation (2026-12-20, HEAD `074e87502`): the plan-time AST scan undercounts `mcp_servers/github/github_models_base.py` (recorded 1, scan gives 4), so under the candidate rule it is a rejected candidate, not an approved one; `agent/output_tags.py` (15 -> 10) and `agent/session_lifecycle.py` (5 -> 3) keep their rejected conclusion | No commit between `67112f4fe` and HEAD touches `scripts/mcp_servers/github/`, so the difference is a plan-time scan error rather than drift | Resolved by writing the implementation-time counts in ADR-019: 11 approved rows, 5 rejected rows, 15 leaves with 0-1 production importers; recorded in ADR-019 Implementation Notes | False |
| UNK-03 | Plan Gap found at implementation: the row-1 front-matter design cannot name ADR files (`adr_02_07_016`, `adr_02_02_003`) because `tools/check_adr_reference.py` (GV-024) requires every ADR-file front-matter edge to exist in `config/adr_authority.toml`, and ADR-019 is not registered there | Whether ADR-019 should be registered in the authority model is a decision outside the Plan's frozen target table | Resolved without editing the model: front matter carries only governance-doc entries, and the ADR-003/ADR-016 mentions stay informational body references; `check_adr_reference.py` and `check_adr_structure.py` pass | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Create | Low | N/A (new) | N/A (new) | — |
| `docs/10_adr/adr_01_index.md` | Modify | Low | 1 | High (100% single author) | — |

## Design
- Path A classification: 2 target files, documentation only, no interface or schema change.
- Architecture analysis: none required for Path A; the import-layer baseline is recorded in Background (`lint-imports` 10 kept, 0 broken) and re-checked at implementation.
- Decision content: see Implementation Intent and the Candidate inventory.
- Dependency graphing: replaced by the AST import-graph scan recorded in Background and the Candidate inventory; grep was explicitly rejected per the Issue's Required Changes.
- Operational dependency inspection: not applicable.
- Persisted schema check: not applicable.

## Implementation steps
1. **Phase 1: Core Logic Implementation (decision record)**
   - [ ] Create `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` in the repository ADR format recording the policy, the three exemptions, the UNK-01 resolution, the per-candidate approval gate, and the candidate table above (`REQ-001`, `REQ-002`; row 1).
2. **Phase 2: Tests**
   - [ ] No new test (per the Issue's Testing Expectations). Validation gates only (`REQ-004`; AC-4).
3. **Phase 3: Documentation**
   - [ ] Add ADR-019 to `docs/10_adr/adr_01_index.md` (front-matter `related` list and the ADR list table) (`REQ-003`; row 2).
4. **Phase 4: Deployment & Verification**
   - [ ] Run `git add -N` for the new ADR file, then `uv run python tools/run_validation_gates.py` (docs checker for the new ADR, front matter, and index registration) and `uv run lint-imports` (`REQ-004`; AC-4).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `docs/10_adr/adr_01_index.md` | Docs checker | `git add -N docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` then `uv run python tools/run_validation_gates.py` | Pass; ADR registered in the index; no stale `scripts/` path references |
| import contract | Architecture baseline | `uv run lint-imports` | 10 kept, 0 broken; recorded at plan time in Background |
| coverage | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under`, run at plan time | Baseline recorded at plan time: no measurable diff-coverage lines at HEAD `67112f4fe` (documentation-only Plan, no `scripts/` change); the threshold applies only if a future approved merge lands |

## Risks
- **Risk**: the ADR records the policy as adopted on the basis of the memo's recommended-option instruction rather than an explicit owner approval → **Mitigation**: the ADR approves only the rule; every candidate merge remains gated by per-candidate owner approval (per the Issue's Out-of-Scope and AI Implementation Instruction), so no irreversible action is taken.
- **Risk**: the recorded candidate table is a point-in-time graph scan; importer counts drift as code changes → **Mitigation**: the ADR states that counts are re-verified per candidate at approval time, which matches the existing `rules/toolchain.md` graph practice.
- **Risk**: tool-registry harness tests (e.g. `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`) resolve module names for `*_tools.py` modules and would break on a future merge of `github_tools.py` or `shell_tools.py` → **Mitigation**: the two tools-module candidates carry an explicit harness-test note in the candidate table; any merge is gated by per-candidate approval and the full suite at that time.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: ADR-019 decision record | Completed | — | 20261220-104843 |  |
| 2 | Tests: none; gates only | Pending | — | — | |
| 3 | Documentation: ADR index registration | Completed | — | 20261220-104843 |  |
| 4 | Deployment & verification: gates and lint-imports | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-082417_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-082417_02_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-215127_filemerge001_small-file-merge-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-004357
- **Evidence revision**: 67112f4fe188c71e814035747b4bc1e48ffff194
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Documentation Impact; Implementation Intent (recorded decisions) | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1, AC-2 | `uv run python tools/run_validation_gates.py` | Explicit in issue |
| REQ-002 | Required Changes; import-graph scan confirmed in Step 3 | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1, AC-2 | `uv run python tools/run_validation_gates.py` | Derived from confirmed evidence |
| REQ-003 | Documentation Impact; index registration convention confirmed in Step 3 | `docs/10_adr/adr_01_index.md` | 3 | AC-3 | `uv run python tools/run_validation_gates.py` | Explicit in issue |
| REQ-004 | Constraints; lint-imports baseline confirmed in Step 3 | N/A: verification only, no file row | 2, 4 | AC-4 | `uv run lint-imports` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-082417 -->
