## Goal
- Prevent obsolete Memory content from returning by fixing the documentation-checker gaps that reproduce, then bring the Agent guide navigation, the ADR Index verification status and the generated Memory API reference to a drift-free state through their owner tools, as the final documentation quality gate.

## Priority
Medium

## Scope
- **In-Scope**: Reproduce each reported validator issue; fix only the reproduced gaps (stale bare-filename pattern and over-broad historical-line exemption in the shared consistency library, the stale usage example in the structure checker); positive and negative fixture tests; guide navigation; ADR Index INV-20/21/22 verification status from executed evidence; drift check of the generated reference; final read-through.
- **Out-of-Scope**: Curated design page content (design-reconcile Plan); hand-editing generated blocks; code changes in `scripts/`; the content policy, quality and Japanese checkers unless a gap reproduces (their checks report no issue today); the NC id citation in `agent_08_01_configuration-loading-agent-config.md` is corrected by the ledger-id sweep recorded under Unknowns.
- **Dependencies**: waits on the design-reconcile Plan (memc005), the vector-schema-mode Plan (memc001) and the embedding/dedup contract Plan (memc002); the retention ledger Plan (memc003) and the injection-safety Plan (memc004) results apply as available (sequencing only, by id). Receives the ADR Index regeneration handoff from memc001 and the generated reference handoff from memc002.
  - **Depends on**: plans/20261208-110410_memc005_memory-design-reconcile.md | phase all | regenerating against settled curated pages avoids a moving target
  - **Depends on**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md | phase all | ADR Index INV-20/21/22 status comes from the tests that Plan executes
  - **Depends on**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md | phase all | the manifest and generated reference follow the API changes that Plan makes

## Background
Reproduced 2026-12-08 against current source: `_BARE_MD_FILENAME_RE` in `tools/_docs_consistency_lib.py` matches only basenames that start with two digits, so a removed doc named in the current style (for example `agent_11_99_gone.md`) is not detected (`findall` returns `[]`; `05_gone.md` is detected); `is_historical_line` exempts any line that contains `legacy`, `resolved`, `removed`, `historical` or similar words anywhere, so a stale claim in a line that merely mentions them passes; the usage example in `tools/check_docs_structure.py` uses the stale glob `docs/05_agent_*.md`. Not reproduced: the `--schema` default discrepancy (help text and behavior agree: omitted means no schema validation) and generated-reference false positives (`check_docs_content_policy.py` reports no issue; `generate_reference_table.py --check` reports no drift). Observed effect: stale `memories_vec` and absent module names in `agent_11_03_memory-module-reference.md` pass `check_docs_consistency.py --domain agent`.

## Problem
The checkers allow obsolete references back in, and the guide, the ADR Index and the generated reference can stay stale after the curated pages are corrected.

## Reason for Change
This is the last step of the Memory documentation work; running it before the curated pages and contracts settle would regenerate against moving content.

## Implementation Intent
Fix only what reproduces: make the filename pattern match current basenames, narrow the historical exemption so it cannot hide a stale claim while keeping the convention for intentionally named removed files, fix the stale usage example, and prove each change with positive and negative fixtures. Regenerate or update guarded content only through its owner tool and update INV status only from executed results.

## Requirements
- `REQ-001`: Reproduce each reported validator issue before editing; record each as reproduced (with the command and output) or not reproducible.
- `REQ-002`: Make the bare-filename removed-doc check match current-style basenames and narrow the historical-line exemption, in the shared library, with positive and negative fixture tests for each changed rule; protected ADR evidence and guarded generated sections stay exempt.
- `REQ-003`: Fix the stale `docs/05_agent_*.md` usage example in the structure checker and keep `tools/TOOL_DESCRIPTIONS.md` in sync with the changed tools.
- `REQ-004`: Update the Agent guide navigation and the ADR Index INV-20/21/22 verification status from actually executed evidence, using the owner checks for the guarded parts; never hand-edit a generated block.
- `REQ-005`: Run structure, front matter, link, content-policy, reference-drift, ADR authority and invariant checks and the tool validation sequence; record commands and exit codes; do a final read-through for spelling, duplicate links, missing references and invalid fences; report blocked changes.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261208: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_docs_consistency_lib.py` | Widen `_BARE_MD_FILENAME_RE` to current basenames and narrow `is_historical_line` | Reproduced false negatives (stale pattern; over-broad exemption) | REQ-001, REQ-002, REQ-005 / AC-001, AC-002, AC-005 | `tools/_docs_consistency_lib.py` lines 44-72 and 183-200; reproduction on 2026-12-08: `findall` on `agent_11_99_gone.md` returns `[]`, and `is_historical_line` is `True` for a line that only mentions `resolved` (checked in Step 3) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `tools/check_docs_structure.py` | Fix the stale usage example `docs/05_agent_*.md` in the module docstring | Docstring points at a glob that no longer matches any file | REQ-003 / AC-003 | `tools/check_docs_structure.py` lines 8-12; `docs/` is organized as `docs/23_agent/agent_*.md` (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Add positive and negative fixtures: current-style removed basename flagged, existing basename accepted, a historical marker in a protected position exempt, a stale claim with an incidental marker word flagged | Fixture tests for each changed rule | REQ-002 / AC-002 | `tests/tools/test_check_docs_consistency_checks.py` has 12 tests for the consistency checks (checked in Step 3) | N/A: documentation or test row | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the `check_docs_consistency.py` row if its documented behavior changes | `check_tool_descriptions_sync.py` requires the row to match | REQ-003 / AC-003 | `tools/TOOL_DESCRIPTIONS.md` line 116 describes `check_docs_consistency.py` (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_00_document-guide.md` | Update the Memory navigation entries (lines 65 and 71) to the settled page scope | Navigation must match the reconciled pages | REQ-004 / AC-004 | `docs/23_agent/agent_00_document-guide.md` lines 48-71 (reading order, query routing table) (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/10_adr/adr_01_index.md` | Update the INV-20/21/22 `Verification Status` cells from the executed tests; leave AUTO-GENERATED blocks to `tools/generate_adr_authority.py` | ADR Index must state verified evidence only | REQ-004 / AC-004 | `docs/10_adr/adr_01_index.md` lines 229-231 (INV-20 Not verified; INV-21 and INV-22 Partial), AUTO-GENERATED blocks at lines 76-161 (checked in Step 3) | N/A: documentation or test row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_docs_consistency.py` | Domain table at lines 87-98 uses the shared library checks; read to confirm no change is needed there | REQ-002 |
| `tools/check_docs_quality.py` | Reported `stale_patterns` gap did not reproduce; read to confirm | REQ-001 |
| `tools/check_docs_content_policy.py` | Reports no issue today; read-only | REQ-001 |
| `tools/check_docs_japanese.py` | Not implicated; read-only | REQ-001 |
| `tools/generate_reference_table.py` | Owner tool and `--check` drift check for the generated Memory reference | REQ-004 |
| `tools/generate_adr_authority.py` | Owner tool for the guarded ADR Index blocks | REQ-004 |
| `tools/check_adr_invariant_matrix.py` | Verifies the tests cited in the INV rows | REQ-004 |
| `registry/manifests/memory_api.yaml` | Manifest regenerated by the embedding/dedup Plan; verified drift-free here | REQ-004 |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Generated body, never hand-edited; verified drift-free here | REQ-004 |
| `docs/00_governance/governance_01_documentation-policy.md` | Defines which ADR evidence and generated sections are protected | REQ-002 |
| `docs/00_governance/governance_04_documentation-checks.md` | Documents the checks and the `--schema` behavior | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001): Each reported issue (stale filename detection, migration-wording exemptions, front-matter CLI default, generated-reference false positives) is recorded as reproduced with command and output, or as not reproducible.
- `AC-002` (REQ-002): A removed current-style doc basename in a non-historical line is flagged; an existing basename and a protected historical line are not; a stale claim with only an incidental marker word is flagged; the fixtures pass and fail on the old code accordingly.
- `AC-003` (REQ-003): The structure checker docstring names an existing glob; `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- `AC-004` (REQ-004): The ADR Index INV-20/21/22 cells cite only executed tests and the remaining scope; `uv run python tools/generate_reference_table.py --check` and the ADR authority and invariant checks exit 0; no generated block was hand-edited.
- `AC-005` (REQ-005): All commands and exit codes are recorded, the final read-through finds no spelling, duplicate-link, missing-reference or fence problem, and blocked changes are reported.

## Tests
- REQ-002: `tests/tools/test_check_docs_consistency_checks.py` positive and negative fixtures for each changed rule.
- REQ-001: reproduction commands recorded before any edit (not a test file).
- REQ-005: `uv run pytest tests/tools`, then the tool validation sequence for the changed tool files.

## Documentation Impact
Yes. REQ-004 drives the Agent guide navigation and the ADR Index verification status (kind of information: navigation, verification status, drift state), located through `docs/00_index.md` Document References by Task. The generated Memory reference is verified, not hand-edited.

## Assumptions
- The reproduced gaps are the stale bare-filename pattern and the over-broad historical exemption; `uv run python tools/check_docs_consistency.py --domain agent` exits 0 today, which is itself the evidence that these gaps hide stale statements.
- A reported issue that does not reproduce on the current layout is recorded as not reproducible and not fixed (`AGENTS.md` Global Rule 5).
- Which exceptions are formally protected ADR evidence is read from `docs/00_governance/governance_01_documentation-policy.md` and the ADR approval records before any exemption is narrowed; ADR files are not edited.
- A change to a tool file follows `routing.md` Adding a new tool (ruff, mypy, bandit, smoke test on live `docs/`, `TOOL_DESCRIPTIONS.md` sync) and `rules/tool-gates.md`.
- Overlap judgment (Step 8b, compatible): the memc001 Plan adds one case to `tests/tools/test_check_docs_consistency_checks.py` for the existing `removedfiles` check and this Plan adds fixtures for the changed rules, a sequencing dependency already recorded through `Depends on`; the RAG contract-drift Plan (ragrem010) edits other rows of `tools/TOOL_DESCRIPTIONS.md`, so the edits are additive and independent.
- If the reproduction finds a further gap in a checker not listed as a target row, adding its file is a Fallout amendment reported afterward; a removed or behavior-changing row needs approval first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether widening the filename pattern produces new findings in the existing corpus | Not run; the corpus has many backticked `.md` names | Run the widened check over `docs/` in the reproduction phase; fix real findings or scope the pattern to the `docs/` basename set | False |
| UNK-02 | Which exemption words are formally protected evidence markers | Protected-evidence list not read in full | Read the documentation policy and ADR approval records first (REQ-002) | False |
| UNK-03 | Ledger-id citations (`NC-005`) in `agent_08_01_configuration-loading-agent-config.md` and the `UNK-001` comment in `config/agent.toml` are outside every Memory Plan row | Handled neither by the ledger Plan (single edit target) nor by the design-reconcile Plan (five pages) | Record as a follow-up Issue at execution time, or amend this Plan with owner approval; no change is made here | False |
| UNK-04 | Whether the Memory services are wired into the Agent runtime | No construction site found in `scripts/` | Owner confirms intent; not a gate input | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_docs_consistency_lib.py` | Modify | Medium: shared by every docs domain check | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_docs_structure.py` | Modify | Low: docstring only | 40 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_docs_consistency_checks.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 122 | High (100% single author) | not applicable (not rsynced) |
| `docs/23_agent/agent_00_document-guide.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
Decisions: fix the shared library once (`tools/_docs_consistency_lib.py`) rather than each domain table; narrow the exemption by position (a marker must start the line's statement or sit in a recognized historical section) instead of deleting markers, so intentionally named removed files keep working; alternative rejected: delete the exemption entirely (breaks the documented convention for protected ADR evidence). Consumer scan: `tools/check_docs_consistency.py` imports the library (`rg`), and `tests/tools/test_removed_memory_surface_scan.py` cites `is_historical_line` in its docstring - reference only. Predictable fallout: tool inventory - `tools/TOOL_DESCRIPTIONS.md` row (row 4); generated blocks - `uv run python tools/generate_reference_table.py --check` and the ADR authority blocks via `tools/generate_adr_authority.py` (owner tools); pinned counts - none; module size - `tools/_docs_consistency_lib.py` stays under the 32768 B gate (checked at execution with `check_module_size.py`). Baseline (`workflow.md` Step 5): `radon cc` and `bandit` run on the two changed tool files at execution.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order; each step is a Phase.

1. **Phase 1: Reproduce**
   - [ ] Run each reported scenario against the current tree and record command, output and verdict; run the widened pattern over `docs/` for UNK-01 (REQ-001; `tools/_docs_consistency_lib.py`, `tests/tools/test_check_docs_consistency_checks.py`).
2. **Phase 2: Fix the reproduced gaps**
   - [ ] Change the pattern and the exemption, add the fixtures, fix the docstring example and the tool description row (REQ-002, REQ-003; `tools/_docs_consistency_lib.py`, `tools/check_docs_structure.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Guide and ADR Index**
   - [ ] Update the guide navigation and the INV-20/21/22 status from executed evidence, regenerate guarded blocks only through `tools/generate_adr_authority.py` (REQ-004; `docs/23_agent/agent_00_document-guide.md`, `docs/10_adr/adr_01_index.md`).
4. **Phase 4: Final gate**
   - [ ] Run the checks of REQ-005 and the tool validation sequence, the final read-through, and record commands and exit codes (REQ-005; `tools/_docs_consistency_lib.py`, `docs/10_adr/adr_01_index.md`). No deploy step: no `scripts/` or `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_docs_consistency_lib.py`, `tools/check_docs_structure.py` | Unit and smoke | `uv run pytest tests/tools/test_check_docs_consistency_checks.py tests/tools/test_check_docs_structure.py` | Pass; new fixtures fail on the old code |
| Changed tool files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit` on each file, then `uv run python tools/check_tool_descriptions_sync.py` | No findings, sync exit 0 |
| Live docs | Smoke | `uv run python tools/check_docs_consistency.py` for each domain and `uv run python tools/check_docs_structure.py` | Exit 0 or only reviewed findings |
| Generated reference and ADR | Drift | `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/generate_adr_authority.py --check` | Exit 0 |
| All | Gates | `uv run python tools/run_validation_gates.py` after `git add -N` of new files | Exit 0 |

## Risks
- **Risk**: A widened pattern flags many existing docs → **Mitigation**: UNK-01 runs it over `docs/` first; real findings are fixed, otherwise the pattern is scoped to the `docs/` basename set
- **Risk**: A narrowed exemption breaks protected ADR evidence lines → **Mitigation**: UNK-02 reads the protected list first; fixtures include an ADR-style historical line
- **Risk**: The ADR Index status is set before the dependency Plans' tests have run → **Mitigation**: Execution starts after the dependencies are `Completed`; INV cells cite only executed test node ids checked by `tools/check_adr_invariant_matrix.py`
- **Risk**: High churn of the structure checker and the ADR Index (40 and 39 commits in 30 days) causes merge conflicts → **Mitigation**: Run the post-freeze overlap report and rebase before execution

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reproduce | Pending | — | — | |
| 2 | Fix the reproduced gaps | Pending | — | — | |
| 3 | Guide and ADR Index | Pending | — | — | |
| 4 | Final gate | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-160244_memc006_memory-docs-gate-regen.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-110540
- **Evidence revision**: affcbd475c833f25995fa50fdbf67d56e5cd2584
- **Related target files**: `tools/_docs_consistency_lib.py`, `tools/check_docs_structure.py`, `tests/tools/test_check_docs_consistency_checks.py`, `tools/TOOL_DESCRIPTIONS.md`, `docs/23_agent/agent_00_document-guide.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (reproduce first); reproduction run 2026-12-08 | `tools/_docs_consistency_lib.py` | 1, 2, 4 | AC-001, AC-002, AC-005 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (fixture tests); _docs_consistency_lib.py:44-72 | `tools/_docs_consistency_lib.py` | 1, 2, 4 | AC-001, AC-002, AC-005 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-005 | Issue Acceptance Criteria; Testing Expectations | `tools/_docs_consistency_lib.py` | 1, 2, 4 | AC-001, AC-002, AC-005 | `tests/tools/test_check_docs_consistency_checks.py` | Explicit in issue |
| REQ-003 | Issue Constraints (TOOL_DESCRIPTIONS sync); check_docs_structure.py:8-12 | `tools/check_docs_structure.py` | 2 | AC-003 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (fixture tests); _docs_consistency_lib.py:44-72 | `tests/tools/test_check_docs_consistency_checks.py` | 1, 2 | AC-002 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (TOOL_DESCRIPTIONS sync); check_docs_structure.py:8-12 | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-003 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (guide, ADR Index, generated reference) | `docs/23_agent/agent_00_document-guide.md` | 3 | AC-004 | N/A | Explicit in issue |
| REQ-004 | Issue Required Changes (guide, ADR Index, generated reference) | `docs/10_adr/adr_01_index.md` | 3, 4 | AC-004 | N/A | Explicit in issue |
