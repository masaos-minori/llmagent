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
Reproduced 2026-12-08 against current source: `_BARE_MD_FILENAME_RE` in `tools/_docs_consistency_lib.py` matches only basenames that start with two digits, so a removed doc named in the current style (for example `agent_11_99_gone.md`) is not detected (`findall` returns `[]`; `05_gone.md` is detected); `is_historical_line` exempts any line that contains `legacy`, `resolved`, `removed`, `historical` or similar words anywhere, so a stale claim in a line that merely mentions them passes; the usage example in `tools/check_docs_structure.py` uses the stale glob `docs/05_agent_*.md`. Reproduced 20261210: the `--schema` default discrepancy - `tools/check_docs_structure.py` line 432 promises `skip schema validation (default - existing behavior unchanged)` when the flag is omitted, while lines 461-463 load the canonical schema in that case (`else: # Default-on ...` and `tools/_front_matter_schema.py` line 60 `load_front_matter_schema`, which returns a schema object, never `None`); the branch comes from commit `b88b11626` (2026-09-26), so the 2026-12-08 verdict that help text and behavior agree was wrong. Not reproduced: generated-reference false positives (`check_docs_content_policy.py` reports no issue; `generate_reference_table.py --check` reports no drift). Observed effect: stale `memories_vec` and absent module names in `agent_11_03_memory-module-reference.md` pass `check_docs_consistency.py --domain agent`.

Re-verified 20261210 at HEAD `911065c79`, with the embedding/dedup Plan (memc002) and the design-reconcile Plan (memc005) procedures generated but not executed:
- Reproduced, with the commands: `tools/_docs_consistency_lib.py` line 44 matches only two-digit-prefixed basenames (`findall` returns `[]` for `` `agent_11_99_gone.md` `` and `['05_gone.md']` for `` `05_gone.md` ``); `is_historical_line` returns `True` for the line `This claim is resolved elsewhere:`; `uv run python tools/check_docs_structure.py` with no arguments prints no complaint about the `docs/05_agent_*.md` example because the example is documentation, and `docs/05_agent_*.md` matches no file in the repository.
- UNK-01 result: a pattern scoped to the documentation basename set (a two-digit prefix or an area prefix such as `agent_`) reports 0 findings across `docs/`; a pattern matching any backticked `*.md` basename reports 10 findings in 8 files - seven approval-provenance sentences citing the task file `memo-issue.md`, which does not exist anywhere in the repository, and three sentences citing `routing.md`, which exists at the repository root but not under `docs/`. Provenance citations are not document links, `routing.md` is not a documentation page, and none of those files is a target row, so the pattern is scoped to the documentation basename set and the `memo-issue.md` and `routing.md` citations become follow-up findings.
- UNK-02 result: four `docs/` lines name a retired Memory scan name and every one of them is exempted today - `docs/00_governance/governance_03_issue-and-uncertainty-management.md` line 149 (`historical`), `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 64 (`historical`), `docs/23_agent/agent_08_03_configuration-tools-memory.md` line 70 (`resolved`), `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 52 (`legacy` and `resolved`). `tests/tools/test_removed_memory_surface_scan.py` line 139 `find_retired_name_hits_in_docs` uses `is_historical_line` as the `docs/`-side half of ADR-008 INV-22, so the narrowing has to keep those four lines exempt. The adopted rule (add `retired`, drop `resolved`, require the marker in the same sentence as the named identifier) does.
- Row 4 citation moved: `tools/TOOL_DESCRIPTIONS.md` describes `check_docs_consistency.py` at line 117, not 116.
- Row 5 additions on the same page: line 76 names `agent_07_cli-and-commands-*.md` and `agent_09_data-layer-*.md`, globs that match no file in `docs/23_agent/`, and line 80 lists chapters 01-13 while `docs/23_agent/agent_14_reference-api-subpackages-generated.md` exists.
- Row 6 cells already carry the vector-schema-mode Plan's evidence, but three statements inside them are now stale. INV-20 says no test asserts that loading Repository Context creates no rows or files, while `tests/agent/repository_context/test_loader.py::TestInv20NoPersistence::test_load_creates_no_file_under_the_root` and `::test_load_never_opens_a_database_connection` exist, and the secret half is `::TestStage5SecretDetection::test_secret_hit_rejects_the_whole_candidate`. INV-21 says no test asserts Episodic Memory tables exist only in `session.sqlite`, while `tests/db/test_session_vector_mode.py::TestEpisodicTableOwnership::test_no_other_store_declares_an_episodic_table` and `::test_session_ddl_declares_the_episodic_tables` exist, and the recovery half is covered by `tests/integration/test_session_recovery.py::test_e08_canonical_data_survives_backup_and_restore`, `::test_e09_backup_missing_canonical_event_table_is_refused` and `::test_e06_vector_disabled_session_is_restored_from_a_verified_backup`. INV-22 expects a scan covering `docs/`, which `find_retired_name_hits_in_docs` and `tests/tools/test_removed_memory_surface_scan.py::test_retired_names_are_absent_from_live_docs_lines` now are. Recorded evidence run 20261210: `uv run pytest tests/agent/repository_context/test_loader.py::TestInv20NoPersistence tests/agent/repository_context/test_loader.py::TestStage5SecretDetection::test_secret_hit_rejects_the_whole_candidate tests/db/test_session_vector_mode.py tests/integration/test_session_recovery.py tests/tools/test_removed_memory_surface_scan.py` - 29 passed, exit 0.
- Observed pre-existing failure, outside this Plan's rows: `uv run python tools/check_docs_structure.py` over the whole `docs/` tree exits 1 because `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` is 68132 bytes against the owner-approved ceiling of 66597 recorded in `tools/_docs_size_exceptions.py`. Phase 4 reports it as a blocked finding for an owner-approved ceiling update; this Plan does not edit either file.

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
| `tools/check_docs_structure.py` | Fix the stale usage example `docs/05_agent_*.md` in the module docstring and the `--schema` help text that contradicts the default-on behavior | Docstring points at a glob that no longer matches any file; the help text promises that omitting the flag skips schema validation while the code loads the canonical schema | REQ-003 / AC-003 | `tools/check_docs_structure.py` lines 8-12 and 424-432, with the `else` branch at lines 461-463; `tools/_front_matter_schema.py` line 60 returns a schema object for a `None` path; reproduced 20261210, branch from commit `b88b11626` | N/A: documentation or test row | Verified |
| `tests/tools/test_check_docs_consistency_checks.py` | Add positive and negative fixtures: current-style removed basename flagged, existing basename accepted, a historical marker in a protected position exempt, a stale claim with an incidental marker word flagged | Fixture tests for each changed rule | REQ-002 / AC-002 | `tests/tools/test_check_docs_consistency_checks.py` has 12 tests for the consistency checks (checked in Step 3) | N/A: documentation or test row | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the `check_docs_consistency.py` row if its documented behavior changes | `check_tool_descriptions_sync.py` requires the row to match | REQ-003 / AC-003 | `tools/TOOL_DESCRIPTIONS.md` line 117 describes `check_docs_consistency.py` (re-checked 20261210) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_00_document-guide.md` | Update the Memory navigation entries (lines 65 and 71) to the settled page scope, plus the chapter list (line 80) and the consistency-checklist globs (line 76) that name files which do not exist | Navigation must match the reconciled pages and the real chapter set | REQ-004 / AC-004 | `docs/23_agent/agent_00_document-guide.md` lines 48-80 (reading order, query routing table); line 76 names globs that match no file in `docs/23_agent/`, and line 80 omits the chapter-14 generated page (re-checked 20261210) | N/A: documentation or test row | Verified |
| `docs/10_adr/adr_01_index.md` | Update the INV-20/21/22 `Verification Status` cells from the executed tests; leave AUTO-GENERATED blocks to `tools/generate_adr_authority.py` | ADR Index must state verified evidence only | REQ-004 / AC-004 | `docs/10_adr/adr_01_index.md` lines 229-231 (INV-20 Not verified; INV-21 and INV-22 Partial), AUTO-GENERATED blocks at lines 76-96, 106-141 and 147-161; each cell already carries the vector-schema-mode Plan's evidence, and three claims inside them are stale against tests that now exist (re-checked 20261210, see Background) | N/A: documentation or test row | Verified |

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
- Overlap judgment (Step 8b, compatible; re-checked 20261210): the vector-schema-mode Plan (memc001) did not add a case to `tests/tools/test_check_docs_consistency_checks.py`, so no sequencing dependency exists on that file - that Plan's Memory scan evidence is in `tests/tools/test_removed_memory_surface_scan.py`; the RAG contract-drift Plan (ragrem010) edits other rows of `tools/TOOL_DESCRIPTIONS.md`, so the edits are additive and independent.
- If the reproduction finds a further gap in a checker not listed as a target row, adding its file is a Fallout amendment reported afterward; a removed or behavior-changing row needs approval first.
- Coupling found 20261210: `tests/tools/test_removed_memory_surface_scan.py` imports `is_historical_line` and its `find_retired_name_hits_in_docs` is the `docs/`-side half of ADR-008 INV-22, so the exemption narrowing is validated by that file's tests (`test_retired_names_are_absent_from_live_docs_lines`, `test_docs_scan_reports_a_live_line_and_exempts_a_historical_one`) as well as by the new fixtures in `tests/tools/test_check_docs_consistency_checks.py`. The design-reconcile Plan's rewrites keep a marker word in the same sentence as every retired name they name, which is what keeps both checks green after the narrowing.
- Cross-plan overlap (`tools/check_plan_target_overlaps.py`): `plans/20261209-194613_test001_conftest-manifest-coverage.md` targets `tools/TOOL_DESCRIPTIONS.md` as well. Record: compatible, not a conflict. That Plan adds rows for its own coverage tool; this Plan edits the `check_docs_consistency.py` and `check_docs_structure.py` rows, and `tools/check_tool_descriptions_sync.py` is re-run after both.
- Follow-up findings recorded 20261210, each outside this Plan's frozen table and each reported rather than fixed here: the `NC-005` citation at `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` line 214 and the `UNK-001` comment at `config/agent.toml` line 148 (ledger ids are `NC-013` and `NC-014`); the seven `memo-issue.md` provenance citations in `docs/10_adr/` and the three `routing.md` citations in `docs/00_governance/` and `docs/22_mcp/`, which name a root-level file that is not a `docs/` page; the size-ceiling breach of `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; the `Opt-in --schema` wording at `docs/00_governance/governance_04_documentation-checks.md` line 153, which matches the checker's stale help text rather than its behavior; and the `AppServices.memory` claims at `scripts/agent/memory/services.py` line 24, `docs/23_agent/agent_11_04_memory-module-reference-generated.md` line 78 and `docs/23_agent/agent_12_reference-api.md` line 78, which describe a service slot `scripts/agent/context.py` does not define (the generated page inherits the claim from the class docstring).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Resolved 20261210: whether widening the filename pattern produces new findings in the existing corpus | Run over `docs/`: a pattern scoped to the documentation basename set (two-digit prefix or area prefix) reports 0 findings; a pattern matching any backticked `*.md` basename reports 10 findings in 8 files (`memo-issue.md` x7, `routing.md` x3) | Adopted: scope the pattern to the documentation basename set; the `memo-issue.md` and `routing.md` citations are reported as follow-up findings, not fixed | False |
| UNK-02 | Resolved 20261210: which exemption words are formally protected evidence markers | Four `docs/` lines name a retired Memory scan name and all four are exempted today (`governance_03` line 149 `historical`, `agent_04_03` line 64 `historical`, `agent_08_03` line 70 `resolved`, `agent_11_02` line 52 `legacy` and `resolved`); `docs/00_governance/governance_01_documentation-policy.md` protects the ADR approval records and the generated blocks | Adopted: add `retired`, drop `resolved` (it states an issue state, not an artifact status), require the marker in the same sentence as the named identifier; the fixtures assert those four live-corpus lines stay exempt | False |
| UNK-03 | Ledger-id citations (`NC-005`) in `agent_08_01_configuration-loading-agent-config.md` and the `UNK-001` comment in `config/agent.toml` are outside every Memory Plan row | Re-checked 20261210: the guide page cites `NC-005` at line 214 and `config/agent.toml` cites `UNK-001` at line 148; the live ledger ids for those decisions are `NC-013` and `NC-014`, and the embedding/dedup Plan's procedure for that page does not touch the citation | Adopted recommended option: record as follow-up Issue items at Phase 4 execution and report them; no change is made in this Plan | False |
| UNK-04 | Resolved 20261210: whether the Memory services are wired into the Agent runtime | `scripts/agent/context.py` lines 336-366 `AppServices.__init__` has no `memory` parameter, and no `scripts/` module outside `scripts/agent/memory/` constructs `MemoryServices`; the only cross-package import of the layer is `scripts/agent/llm_turn_runner.py` line 31, which imports `MEMORY_BLOCK_HEADER` from `agent.memory.snippet_filter` | Adopted recommended option: the wiring question is an owner-intent decision and is not a gate input for this Plan; the docs-side consequence (three pages state an `AppServices.memory` slot that does not exist) is reported as a follow-up finding | False |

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
| 1 | Reproduce | Completed | 20261210-092442 | 20261210-133321 | 20261210 pass: every reported scenario re-run against HEAD 911065c79 and recorded in Background (pattern gap reproduced, --schema gap reproduced, UNK-01 and UNK-02 surveyed, ADR cells checked against existing tests); procedures generated 20261210-085517; execution of steps 2-4 by code-implementation |
| 2 | Fix the reproduced gaps | Completed | — | 20261210-133321 | execution by code-implementation from implementations/20261210-085517_01 to _04; the new fixtures are written to fail before the library change lands (5 failed, 22 passed recorded as the AC-002 evidence), then green after the library change; landed: the page-aware basename pattern and the sentence-scoped historical exemption in `tools/_docs_consistency_lib.py`, the docstring usage glob and `--schema` help text in `tools/check_docs_structure.py`, three re-written rows in `tools/TOOL_DESCRIPTIONS.md` |
| 3 | Guide and ADR Index | Completed | — | 20261210-133321 | execution gated by Plan Blocker Log Step 3 (memc002 steps 1-6 and memc005 steps 1-3 must be Completed); executed 20261210: the guide's Memory rows route to `agent_11_01`, `agent_11_02`, `agent_11_03`, `agent_11_04` and `agent_10_06`, the checklist globs and the chapter list were corrected, and the `ADR-008` INV-20 row moved from Not verified to Partial while INV-21 and INV-22 name the executed citations and the genuinely missing evidence, with `SHARED-003` still open |
| 4 | Final gate | Completed | — | 20261210-133321 | execution gated by Plan Blocker Log steps 3 and 4; validate with the Memory-area structure runs plus the ADR checks, and report the ADR-008 size-ceiling breach as a blocked finding; executed 20261210-133321: eight `check_docs_consistency.py --domain` runs, `check_docs_content_policy.py`, `check_docs_structure.py` with `--area agent` and on the ADR index, `check_adr_invariant_matrix.py`, `generate_adr_authority.py --check` and `generate_reference_table.py --check` all exit 0; full suite 19083 passed and 14 skipped; `diff-cover` passes; `run_validation_gates.py --full` exits 0 except the pre-existing `bandit` gate failure on `scripts/db/episodic_retention.py`, tracked by plans/20261210-091835_ci001_bandit-sql-gate-failure.md, with no `scripts/` file in this diff |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | The guide navigation and the INV-20/21/22 cells describe the settled Memory pages and the executed Memory test evidence, and the embedding/dedup Plan (memc002) and the design-reconcile Plan (memc005) have generated procedures that `code-implementation` has not executed yet. Countermeasure: this Plan's steps 3 and 4 carry an explicit execution precondition (do not execute before memc002 steps 1-6 and memc005 steps 1-3 are `Completed`), and each docs procedure re-verifies its statements against the tree at execution time | Yes: memc002 steps 1-6 completed 20261210-105834 and memc005 steps 1-3 completed 20261210-120535; both docs procedures re-read the settled Memory pages and the executed ADR record at execution | 20261210-120535 |
| 4 | `uv run python tools/check_docs_structure.py` over the whole `docs/` tree exits 1 today for a cause outside this Plan's rows: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` is 68132 bytes against the owner-approved 66597 byte ceiling in `tools/_docs_size_exceptions.py`. Countermeasure: validate step 4 with the Memory-area runs (`--area agent`) plus the ADR checks, and report the ceiling breach as a blocked finding for an owner-approved ceiling update; this Plan edits neither file | No: re-measured 20261210-133321, the whole-tree run reports exactly this one issue and the exception ceiling is unchanged, so the `.github/workflows/governance-docs-consistency.yml` docs-structure step stays red until the owner raises the ceiling or compresses the body; reported as a blocked finding, not resolved by this Plan | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-085517_01_tools__docs_consistency_lib.py.md | 1,2,4 | Procedure | Completed | — | — |
| implementations/20261210-085517_02_tools_check_docs_structure.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-085517_03_tests_tools_test_check_docs_consistency_checks.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261210-085517_04_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-085517_05_docs_23_agent_agent_00_document-guide.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-085517_06_docs_10_adr_adr_01_index.md.md | 3,4 | Procedure | Completed | — | — |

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

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-085517 -->
