## Goal
- Record the maintainer decision that the protected-branch check applied to the current HEAD for `git_add` and `git_commit` is an ADR-012 requirement, and align ADR-012, the governance Known Issue inventory, the tests, and the coverage evidence with that decision so MCP-005 closes through the recorded decision rather than through the code or its tests being read as approval.

## Priority
Medium

## Scope
- **In-Scope**: the recorded maintainer decision and the artifacts it obliges — ADR-012 Invariant and Approval Record text, the ADR index matrix row and the coverage manifest regenerated from it, the governance_03 Part 1 entry, the live-path tests for `git_add`/`git_commit`, the pinning-test docstring, and the documentation size ceiling that the index edit crosses.
- **Out-of-Scope**: any change to `git_checkout`/`git_pull`/`git_push` protected-branch behavior; any change to `scripts/mcp_servers/git/repository_state.py` or `scripts/mcp_servers/git/write_protection_pipeline.py`; other Known Issues, other ADR Invariants, the postcondition lifecycle, and audit records.
- **Dependencies**: N/A: none. The decision gate this Issue described is resolved (see `Design`); nothing here must wait for another Plan or Issue. Precedents adrr013, adrr017, and gov002 are historical references, not ordering dependencies.

## Background
The check exists in production code and is regression-tested, but until 2026-11-30 no Invariant mandated it: ADR-012 INV-03 (`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:132`) names only `git_checkout`/`git_push`/`git_pull`, and Decision Detail #4 (`:57`) does the same. `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 recorded MCP-005 (Status open, Severity Medium, Type design-gap) as pending the owner's decision. The repository's approval model (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard) makes an explicit maintainer instruction the acceptance evidence; implementation and tests are not approval, so the gap could not close without a recorded decision.

## Problem
A safety-relevant enforcement ran with no Invariant mandate, so ADR, governance inventory, and code disagreed about the intended scope: the ADR described the destination-based protection in its Scope section (`:68`) without obligating it for `git_add`/`git_commit`, the pinning test's docstring stated that no Invariant mandated the check, and the Known Issue stayed open. Without a recorded decision the check could be weakened or removed later with no ADR-level failure.

## Reason for Change
The decision was given on 2026-11-30 and has to be recorded where it obliges the artifacts that read the ADR: the Invariant set, the Verification matrix, the coverage manifest, and the Known Issue inventory. Priority follows the documentation/code mismatch and maintainability criteria, not an observed incident.

## Implementation Intent
Write the decision into ADR-012 as an approved amendment, then propagate it to the canonical sources the checkers read, and close the test gap the decision exposes: the live tool-call path has no case for the two tools. Add tests before citing them, update canonical sources first, and regenerate outputs with the repository tools instead of hand-editing them. Keep every change limited to the `git_add`/`git_commit` scope.

## Requirements
- `REQ-001`: ADR-012 `### Approval Record` records the maintainer decision as a task-level approval decision by the repository owner, with this Plan as its reference and no individual reviewer name or approval date, per `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard item 2.
- `REQ-002`: ADR-012 INV-03 names `git_add` and `git_commit` as protected-branch destinations, Decision Detail #4 stays limited to the three named tools' own command guards while the Invariant covers the five write tools, and the `### Automated Tests` INV-03 row cites the HEAD-destination cases; `## Known Deviations` no longer carries MCP-005.
- `REQ-003`: `tests/mcp_servers/git/test_git_security_compliance.py` gains live-path cases, through `POST /v1/call_tool`, that show a protected HEAD is rejected for `git_add` and `git_commit` by the Stage 3 authorization rather than by a later stage.
- `REQ-004`: the `TestHeadDestinationProtection` docstring in `tests/mcp_servers/git/test_repository_state.py` stops asserting that no Invariant mandates the check and cites ADR-012 INV-03, and drops the MCP-005 citation at `:1227` because the ledger entry it names is removed by `REQ-006`.
- `REQ-005`: the ADR-012 row of the ADR Invariant Verification Matrix reflects the extended Invariant and cites the HEAD-destination cases; `registry/manifests/invariant_coverage.yaml` is regenerated from that row, and the recorded size ceiling for `docs/10_adr/adr_01_index.md` is re-accepted at the new size.
- `REQ-006`: the MCP-005 entry is removed from `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1, because that inventory keeps no closed-status entry; the durable record of the resolution is the ADR-012 Approval Record.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify: add live-path cases for `git_add` and `git_commit` against a protected HEAD in `TestLiveCallToolAuthorization` | The live tool-call path has no case for the two tools: `TestLiveCallToolAuthorization` (`:1033`) covers checkout/pull/push only, and the file's `git_add`/`git_commit` calls (`:1954`, `:1975`) are dirty-worktree reachability probes in `TestNewlyReachableToolsViaHTTP` (`:1883`), not protected-HEAD cases (corrected 2026-11-30 against HEAD `6836c63a2`: the two calls do not belong to the class named in this row) | `REQ-003`; AC-3 | `N/A: this row is the test file`; 104071 B, outside `check_test_taxonomy.py` scan scope (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify: the `TestHeadDestinationProtection` docstring, which states the check is mandated by no Invariant and cites MCP-005 | The statement becomes false once the decision is recorded in INV-03, and the MCP-005 citation becomes a dangling reference once row 4 removes the ledger entry it names | `REQ-004`; AC-4 | docstring at `:1224-1229` with the MCP-005 citation at `:1227`, parametrized over `_HEAD_DESTINATION_TOOLS` at `:1202` (re-read 2026-11-30 at HEAD `6836c63a2`); 52392 B (checked in Step 3) | `N/A: this row is the test file` | Verified |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify: INV-03 text, the `### Automated Tests` INV-03 row, `## Known Deviations`, and `### Approval Record` | The decision must be written in the ADR that owns the obligation, and its Known Deviations entry closes with it | `REQ-001`, `REQ-002`; AC-1, AC-2 | INV-03 at `:132`, Decision Detail #4 at `:57`, Verification row at `:169`, Known Deviations bullet at `:183`, Approval Record at `:196-205` (checked in Step 2); 26277 B, 6491 B headroom under the 32768 B docs limit (checked in Step 3) | `N/A: documentation row, checked by `check_adr_structure.py`, `check_adr_invariant_matrix.py`, `check_known_deviation_sync.py`` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: remove the MCP-005 entry from Part 1 | Part 1 holds no closed-status item, so a recorded resolution removes the entry | `REQ-006`; AC-5 | entry at `:174-193`; Part 1 rule at `:59-60` and the 17-field template sentence at `:51` (re-read 2026-11-30 at HEAD `6836c63a2`; previously recorded as `:52`); no Part 1 closing ID list exists (checked in Step 3); 38712 B, 2836 B headroom (checked in Step 3) | `N/A: documentation row, checked by `check_issue_inventory_conformance.py`` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: the ADR-012 `INV-01, INV-02, INV-03` matrix row — invariant wording and its citations | The row states the invariant text and the evidence that covers it; the HEAD-destination cases must be cited for the extended scope | `REQ-005`; AC-6 | row at `:231`, which cites `TestStage3DestinationProtection` and `TestDestinationBasedProtection` but no HEAD-destination case (re-read 2026-11-30 at HEAD `53f63a84c`; previously recorded as `:227` and as `:231` at `6836c63a2`); 50862 B, equal to its recorded ceiling `tools/_docs_size_exceptions.py:151` (50216 B at `6836c63a2`, 47753 B when this Plan was frozen; commit `01543a92a` grew the index and moved the entry from `:145` to `:151`) | `tests/mcp_servers/git/test_repository_state.py::TestHeadDestinationProtection`, `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Regenerate from the index row (never hand-edit): the ADR-012 row's `cited` list | The manifest is a committed artifact generated from the index matrix rows | `REQ-005`; AC-6 | ADR-012 rows at `:458-468` (`INV-01, INV-02, INV-03`) and `:470-480` (`INV-04`) (re-read 2026-11-30 at HEAD `53f63a84c`; `:453-464` and `:465-472` at `6836c63a2`, `:411-423` when frozen; commit `01543a92a` added the ADR-008 entry above them and shifted both rows by 5); the generator builds them from `docs/10_adr/adr_01_index.md` through `tools/check_adr_invariant_matrix.py` parsers (`tools/generate_reference_table.py:927-945`, `UNBOUND_MANIFESTS` at `:546-550`) (checked in Step 3) | `N/A: generated artifact, checked by `generate_reference_table.py --check`` | Verified |
| `tools/_docs_size_exceptions.py` | Modify: re-accept the recorded ceiling for `adr_01_index.md` at the post-edit size | The index is already at its recorded ceiling, so the citation additions exceed it and the docs size gate fails | `REQ-005`; AC-6 | entry at `:151` (50862 B, equal to the file; re-read 2026-11-30 at HEAD `53f63a84c`; `:145` at 50216 B at `6836c63a2`, `:141` at 47753 B when frozen), gate rule `rules/tool-gates.md:19` (checked in Step 3) | `N/A: data table, checked by `check_docs_structure.py`` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/repository_state.py` | `verify_authorization()` treats the current HEAD as the destination for `git_add`/`git_commit` (`:136-162`); the behavior is not modified, only mandated | `REQ-002` |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Stage 3 calls `verify_authorization()` before Stage 5, which is what a live-path test must show (`:164-186`) | `REQ-003` |
| `scripts/mcp_servers/git/git_server.py` | `call_tool()` is the live path the new cases exercise | `REQ-003` |
| `scripts/mcp_servers/git/git_service.py` | `_WRITE_TOOLS` and `_run_tool()` show that all five write tools share the pipeline path (`:68-71`) | `REQ-002`, `REQ-003` |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | `TestDestinationBasedProtection` (`:1139`) is the dispatch-level pattern the live-path cases complement | `REQ-003` |
| `tests/mcp_servers/git/test_git_security_compliance.py` is a target row, so its existing fixtures are read through that row | `REQ-003` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Acceptance Evidence Standard (`:290-307`) and the pending-amendment form (`:309-321`) define the approval-record shape the Plan uses | `REQ-001` |
| `docs/00_governance/governance_04_documentation-checks.md` | matrix citation existence and the body-citation containment rule (`:185`) | `REQ-002`, `REQ-005` |
| `docs/22_mcp/mcp_04_05_git.md` | `:100` already states the destination rule including current HEAD for `git_add`/`git_commit`, so the MCP domain docs need no change; read to confirm no second source contradicts the decision | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): ADR-012 `### Approval Record` carries one bullet that records the decision as a task-level approval decision by the repository owner, references this Plan, and names no individual reviewer or approval date.
- AC-2 (`REQ-002`): INV-03 names `git_add` and `git_commit` in addition to `git_checkout`/`git_pull`/`git_push`, the `### Automated Tests` INV-03 row cites the HEAD-destination cases, and `## Known Deviations` reads `Not applicable`.
- AC-3 (`REQ-003`): the new cases pass and show a `git_add` and a `git_commit` call rejected with the protected-branch message against a HEAD on a configured protected branch, on a worktree that would otherwise fail the Stage 5 dirty-worktree guard, so the rejection is attributed to Stage 3.
- AC-4 (`REQ-004`): the `TestHeadDestinationProtection` docstring cites ADR-012 INV-03, no longer states that the check is unmandated, and no longer cites MCP-005: the MCP-005 citation at `tests/mcp_servers/git/test_repository_state.py:1227` points at the Part 1 entry row 4 removes, so it must go with it. No checker covers a known-issue ID cited in a test docstring (`check_known_deviation_sync.py` scans `docs/` only), so this is a Plan obligation rather than an enforceable gate finding, and AC-5's "no ADR references a removed identifier" does not reach it.
- AC-5 (`REQ-006`): MCP-005 is absent from Part 1, the 17-field template check and the heading-order convention still pass, and no ADR references a removed identifier.
- AC-6 (`REQ-005`): the index row and the regenerated manifest agree, `check_adr_invariant_matrix.py` reports no containment finding, and `check_docs_structure.py` and `generate_reference_table.py --check` pass with the re-accepted ceiling.
- AC-7 (`REQ-003`, `REQ-005`): the full validation sequence passes. Corrected 2026-11-30 at HEAD `6836c63a2`: the `diff-cover` part of that sequence cannot measure this Plan's diff. `pyproject.toml:154-155` sets `[tool.coverage.run] source = ["scripts"]`, so test files are not measured, and because no target row changes a `scripts/` file the diff contains no lines with coverage info, where `diff-cover` reports 100 (`report_generator.total_percent_covered` returns 100 when there are no measurable lines). The gate is still run by `run_validation_gates.py --full` (`tools/_validation_gate_toolchain.py:125`, `MODE_FULL`), so it passes vacuously; the 90% threshold is not an acceptance condition for a tests-and-documentation diff, and the new cases are accepted by their own assertions and the focused run, not by diff coverage.

## Tests
- `REQ-003`: two new cases in `tests/mcp_servers/git/test_git_security_compliance.py` (parametrized over the two tools): protected HEAD rejected through `POST /v1/call_tool`, plus one allowed case on a non-protected HEAD, so the parametrized pair keeps the existing live-path class's shape. Run focused first: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py`.
- `REQ-004`: no new test; the existing `TestHeadDestinationProtection` cases still pass after the docstring change.
- `REQ-002`, `REQ-005`, `REQ-006`: the ADR and documentation checkers in the Validation plan; no runtime test asserts documentation content.

## Documentation Impact
Yes, for `REQ-001`, `REQ-002`, `REQ-005`, `REQ-006`. Per `docs/00_index.md` "Document References by Task", the MCP task-scope row points at the MCP domain docs (`22_mcp/mcp_00_document-guide.md` + `22_mcp/mcp_01_system_overview.md`); the governance inventory mapping there exists only for Area: Agent (`:120`), so the MCP known-issues mapping the Plan earlier read as pointing at `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 is the ledger rule, not that table — the entry still lives in Part 1 with Area: MCP because `check_known_deviation_sync.py` resolves every Known Issue ID cited in an ADR to a ledger heading. The coverage manifest (`registry/manifests/invariant_coverage.yaml`) is the generated output of the ADR index (`docs/10_adr/adr_01_index.md`), not the reverse: the index matrix is hand-maintained (the file's `AUTO-GENERATED` markers are only at `:91`, `:134`, `:153`, none around the matrix), and `tools/generate_reference_table.py:525` names `docs/10_adr/adr_01_index.md` as the source of `invariant_coverage`. The MCP domain spec (`docs/22_mcp/mcp_04_05_git.md`) needs no change: it already describes the destination rule for both tools (`:98-101`). Record intent, the destination boundary, and the decision's rationale; do not copy code detail or configuration values such as branch names.

## Assumptions
- The decision recorded on 2026-11-30 is the maintainer's: extend INV-03 rather than create a new Invariant, and record it as a task-level approval decision without an approver name or date. The Invariant number stays INV-03, so the index row is edited in place and no new matrix row is added.
- Extending INV-03 to name all five write tools does not change behavior for `git_checkout`/`git_pull`/`git_push`; the Invariant wording must not imply that `git_add`/`git_commit` gain a command-specific guard, which Decision Detail #4 says they do not have.
- `tests/mcp_servers/git/` modules are outside `check_test_taxonomy.py`'s scan scope (no `pytestmark`, no entry in `tools/test_taxonomy_baseline.txt`), so the docstring change carries no classification action; the new cases still cite the requirement source in the class docstring.
- Overlap (Step 8b, corrected 2026-11-30 at HEAD `6836c63a2`): `tools/_docs_size_exceptions.py` (row 7) is also targeted by the active Plan `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`, which `tools/check_plan_target_overlaps.py` reports as a two-Plan overlap. Not a conflict: this row re-accepts the `adr_01_index.md` key and adrr012 re-accepts the `adr_02_05_008` and `adr_02_04_006` keys, so the edits touch different entries of the same dict. It is a sequencing dependency only — whichever Plan lands later must re-read the current value of its own key rather than the figure recorded in its Assumptions. No other row of this table is targeted by another active Plan.
- Fixture caveat for row 1 (added 2026-11-30; the second half was corrected the same day at HEAD `6836c63a2`): `TestLiveCallToolAuthorization`'s existing protected-branch cases run against `mock_repo_state_snapshot`, whose `verify_authorization()` returns a canned value, so the new cases cannot reuse that fixture and must run against a real repository through the real `RepositoryState`; the `repo_dir`/`enabled` snapshot-and-restore pattern of `TestNewlyReachableToolsViaHTTP` (`:1900-1944`) is the pattern to follow. The earlier wording said the new cases must keep the `mock_validate_pre_snapshot` stub so that the authoritative Stage 3 check, rather than the pre-pipeline `git_ref_validation.validate_protected()` layer, is what denies. That attribution does not hold for these two tools: `validate_protected()` is reached only through `require_branch_refs()`, which the three branch-taking handlers call (`git_service.py:318`, `:342`, `:370`), while `git_add` (`:282`) and `git_commit` (`:296`) take no `branch` argument, so Stage 3 is the only protection layer on their path. With a real repository under `tmp_path` and `allowed_repo_paths` pointed at it, `git_server._validate_pre_snapshot()` (`git_server.py:121`) passes without a stub; keeping the stub would only mask path validation, so the assertion cannot be attributed to the wrong layer.
- `tools/check_adr_preservation.py` is not the applicable gate for this change: its stated scope is an ADR shortened or reworded without intending a decision change, and this is an intended approved decision change. Verified 2026-11-30 at HEAD `6836c63a2`: the tool is absent from `.pre-commit-config.yaml` and from `.github/workflows/`, whose three ADR hooks are the `check_adr_invariant_matrix`, `check_adr_reference`, and `check_adr_structure` entries at `:56`, `:62`, `:68`.
- Row 5 byte budget (clarified 2026-11-30 at HEAD `6836c63a2`): the only size constraint on the ADR-012 matrix row is the whole-file ceiling handled by row 7; there is no per-row byte or line-length rule. `docs/00_governance/governance_04_documentation-checks.md` section 12 (`:185`) states citation existence, containment, and field rules only, `rules/document-structure.md` does not exist, and no tool in `tools/` implements a row-length or row-byte cap — the ADR-012 row at `docs/10_adr/adr_01_index.md:231` is already 1119 B. So the Plan cannot state a byte budget for the row, and the citation additions in row 5 are bounded only by the file ceiling.
- Row 7 provenance comment (added 2026-11-30 at HEAD `6836c63a2`): `tools/_docs_size_exceptions.py:152-154` names MCP-005 inside a dated re-acceptance comment (`grew the ledger 31908 -> 33915`, 2026-11-20, `adrchk021 procedure 20261120-174933_01`; recorded at `:147` at `6836c63a2`, moved by the comment commit `01543a92a` inserted above it). It is historical content under `docs/00_governance/governance_01_documentation-policy.md` (`:37-44`: removal of historical content is a separate, later change), so it stays as written and only row 7's own new dated comment records this Plan's re-acceptance. No checker resolves a known-issue ID outside `docs/`, so AC-5 does not reach it and it is not a gate finding.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact pytest node ids the new live-path cases will have, which the ADR Verification row and the index matrix row must cite | The cases do not exist yet, so no node id can be resolved by AST today (checked in Step 2) | Write the cases in Phase 1, then cite the resulting class and method names in Phase 3; `check_adr_invariant_matrix.py` verifies them at implementation | False |
| UNK-02 | Whether a `dry_run` live-path case is needed in addition to the two denial cases, since Decision Detail #5 (`:58`) keeps Stage 3 running for a dry run | No current test covers a dry run against a protected HEAD, so whether the matrix row should cite one is not settled by evidence | Implementation decides from the acceptance criteria; the decision does not change any row's scope, so it stays non-blocking | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Low — the file's own suite; no production import | 2 | High | not applicable (rsynced) |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Low — docstring only, no assertion change | 5 | High | not applicable (rsynced) |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Medium — three pre-commit hooks read this file (`check_adr_structure.py`, `check_adr_invariant_matrix.py`, `check_known_deviation_sync.py`) | 7 | High | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium — highest-churn documentation file; the known-deviation sync and the inventory conformance check read it | 35 | High | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Medium — read by `check_adr_invariant_matrix.py` and by `generate_reference_table.py` as the source of the coverage manifest | 27 | High | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify (regenerated) | Low — committed artifact, verified by `generate_reference_table.py --check` | 16 | High | not applicable (rsynced) |
| `tools/_docs_size_exceptions.py` | Modify | Low — data table read by `check_docs_structure.py` | 1 | High | not applicable (rsynced) |

## Design
Path B classification: 7 target rows across documentation, generated artifacts, and tests, plus cross-file checker coupling, so Step 3's provisional Path A reading was reclassified to Path B before analysis.

Architecture analysis: `scripts/mcp_servers/git/repository_state.py` imports only the standard library, `git`, and `pydantic`, with no intra-package import, and is imported by `format_output.py`, `git_models.py`, `git_server.py`, `git_service.py`, `write_protection_pipeline.py`, and six test modules. No cycle: `uv run lint-imports` reports 9 contracts kept, 0 broken. No consumer scan applies — no persisted schema, public API, shared constant, or removed or renamed symbol; the production code is untouched.

Dependency graphing (the files that must change, and why): the ADR body row, the index matrix row, and the coverage manifest form one chain — `check_adr_invariant_matrix.py` requires body-cited tests to be covered by the matrix row naming the invariant (`docs/00_governance/governance_04_documentation-checks.md:185`), and the manifest is generated from that row (`tools/generate_reference_table.py:927-945`). The ADR Known Deviations bullet and the governance_03 Part 1 entry form a second chain enforced by `check_known_deviation_sync.py` (rule `GV-022`). The test file is the only source of the new citations, so it must land first.

Historical analysis (`git log --name-only --since=30.days`): governance_03 35, `adr_01_index.md` 27, `invariant_coverage.yaml` 16, ADR-012 7, `test_repository_state.py` 5, `test_git_security_compliance.py` 2. The three high-churn documentation files are the ones this Plan edits, so each edit is a single-line change rather than a restructure.

Operational dependency inspection: not applicable. No service, port, database, or dependency is touched, so no `ss`/`fuser` check and no `pip-audit` run was performed; the Git MCP process keeps running unchanged.

Validation quality baseline: `radon cc scripts/mcp_servers/git/repository_state.py -s` — `verify_authorization` is A (5), the class is A (5); `vulture scripts/ --min-confidence 80` — the only finding in this file is two unused exception arguments at `:130`, unrelated to the change; `bandit -r scripts/ -c pyproject.toml` — 5 findings, all `B101 assert_used` in `format_output.py` and `git_server.py`, none in the Plan's scope; `diff-cover coverage.xml --compare-branch=master` — no diff lines at cycle start (no code change), whole-suite coverage 96%. Corrected 2026-11-30: the 90% threshold cannot apply to this Plan's diff, because coverage measures `scripts/` only (`pyproject.toml:154-155`) and no target row changes a `scripts/` file, so the diff has no lines with coverage info (see AC-7).

Design decisions:
- Extend INV-03 rather than add a new Invariant. Alternative considered: a new INV-11, rejected because it splits one mechanism (the Stage 3 destination check) across two invariants and would require a new matrix row and a new manifest row; the mechanism is one obligation over the five write tools. Alternative considered: declare the check out of scope, rejected because the enforcement is already production behavior pinned by tests, and declaring it out of scope would force either removing a safety-relevant check or leaving the contradiction that this Issue is about.
- Record the approval as a task-level approval decision in ADR-012's Approval Record. Alternative considered: an Approval Ledger entry, rejected because `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 5 records pending approvals, and this decision is approved, not pending. No existing ledger entry covers ADR-012 INV-03 (only AAL-014 and AAL-015 cover Decision Detail 5 and 9).
- Close MCP-005 by removing the Part 1 entry. The Issue's acceptance criterion said "close MCP-005 in Part 1"; Part 1 keeps no closed-status entry, so closing means removal, and the durable record is the ADR Approval Record bullet. The `## Known Deviations` heading stays with `Not applicable`, which `check_adr_structure.py` requires.
- Put the new live-path cases in `tests/mcp_servers/git/test_git_security_compliance.py`, in the existing `TestLiveCallToolAuthorization` class. Alternative considered: `tests/mcp_servers/git/test_git_service_dispatch.py`, rejected because that suite exercises the dispatch level and the gap the decision exposes is the tool-call path itself.

Predictable fallout check (Step 3): no `scripts/` or `tools/` module gains code, so the 24576 B module gate is not affected; no covered instruction file gains text, so `check_skill_size.py` is not affected; no test pins a count of Part 1 entries or of ADR-012 Invariants, and Part 1 has no closing ID list (`check_issue_inventory_conformance.py` checks the 17 fields per entry, the heading order convention, and the closing ID list when one exists), so no pinned-count row is added; no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is unaffected; the generated blocks in `adr_01_index.md` (dependency graph, authority graph, intentional cycles) are generated from `config/adr_authority.toml` and are not affected by an invariant-text change, while the coverage manifest is affected and is row 6; the index file's size ceiling is affected and is row 7.

## Implementation steps
1. **Phase 1: Tests for the newly mandated scope**
   - [ ] Add the live-path cases to `tests/mcp_servers/git/test_git_security_compliance.py` (`REQ-003`; row 1), using a real repository whose HEAD is on a configured protected branch so the rejection is attributed to Stage 3 rather than to the dirty-worktree preconditions, and one allowed case on a non-protected HEAD.
   - [ ] Correct the `TestHeadDestinationProtection` docstring in `tests/mcp_servers/git/test_repository_state.py` to cite ADR-012 INV-03 (`REQ-004`; row 2).
2. **Phase 2: Canonical decision record**
   - [ ] Edit `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`: name `git_add` and `git_commit` in INV-03, cite the HEAD-destination cases in the `### Automated Tests` INV-03 row, set `## Known Deviations` to `Not applicable`, and add the task-level approval bullet to `### Approval Record` (`REQ-001`, `REQ-002`; rows 3).
   - [ ] Remove the MCP-005 entry from `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 (`REQ-006`; row 4).
3. **Phase 3: Generated outputs and validation**
   - [ ] Update the ADR-012 matrix row in `docs/10_adr/adr_01_index.md` — invariant wording and citations — and re-accept its size ceiling in `tools/_docs_size_exceptions.py` (`REQ-005`; rows 5, 7).
   - [ ] Regenerate `registry/manifests/invariant_coverage.yaml` from the index row with `uv run python tools/generate_reference_table.py --manifests` (`REQ-005`; row 6).
   - [ ] Run the Validation plan gates and the full sequence (`REQ-003`, `REQ-005`). No deploy step applies: no `scripts/` or `config/` file changes, so the hand-off to `skills/deploy/SKILL.md` is `N/A: no production file change`.

### Release units
**Unit**: decision record with its derived outputs | **Phases**: 2, 3 | **Reason**: Phase 2 alone fails `check_known_deviation_sync.py` (the ADR bullet and the Part 1 entry must disappear together) and the matrix containment rule (the ADR body cites the HEAD-destination cases that the index row must also cite), while Phase 3 alone cannot pass the containment check or the manifest drift check before Phase 2 lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/git/test_git_security_compliance.py` | Integration (live `POST /v1/call_tool` path against a real repository) | `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k "protected"` | new cases pass; the response reports the protected-branch denial for both tools |
| `tests/mcp_servers/git/test_repository_state.py` | Unit (existing pinning cases) | `uv run pytest tests/mcp_servers/git/test_repository_state.py` | all cases pass; the docstring cites ADR-012 INV-03 |
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Static documentation check | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_known_deviation_sync.py` | no finding; `## Known Deviations` reads `Not applicable`; the `### Automated Tests` row is covered by the index row |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Static inventory check | `uv run python tools/check_issue_inventory_conformance.py` | MCP-005 absent; field count and heading order pass |
| `docs/10_adr/adr_01_index.md` | Static check + drift check | `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` | citation existence and containment pass; manifest matches the row; size gate passes with the re-accepted ceiling |
| `registry/manifests/invariant_coverage.yaml` | Generated-artifact drift check | `uv run python tools/generate_reference_table.py --check` | no drift for the ADR-012 row |
| `tools/_docs_size_exceptions.py` | Data-table gate | `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` | recorded ceiling equals the post-edit size with a dated comment |
| whole change | full validation sequence | `uv run python tools/run_validation_gates.py --full`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | all gates pass; `diff-cover` reports no changed lines with coverage info (this Plan changes no `scripts/` file) and exits 0 at its no-lines value, so the 90% threshold is not evaluated against the test diff; `uv run python tools/check_docs_consistency.py --domain mcp` reports no mismatch |

## Risks
- **Risk**: the index matrix row and the ADR body citation list can drift apart if only one is edited, which `check_adr_invariant_matrix.py` reports as a containment error → **Mitigation**: edit both in the same release unit (Phases 2 and 3) and run the matrix checker plus the manifest drift check together; likelihood is high without the unit, low with it.
- **Risk**: `tools/check_adr_preservation.py` reports an ERROR for a reworded invariant and changed `Known Deviations`/`Approval` text when run against HEAD, even though this change is an approved decision change and not a lightweighting → **Mitigation**: run it only as an informational diff, state in the commit message that the wording change is the recorded decision, and rely on the gates `rules/tool-gates.md` selects for a decision change (`check_adr_structure.py`, `check_adr_invariant_matrix.py`, `check_known_deviation_sync.py`); likelihood of a CI failure is low, since CI does not run that tool.
- **Risk**: a live-path test that only mocks `RepositoryState.snapshot` cannot prove the HEAD-destination rule, because the mocked `verify_authorization()` returns a canned value → **Mitigation**: use a real repository so the real `verify_authorization()` runs, and assert that the rejection message names the HEAD branch as the destination; likelihood is medium if the existing mock fixtures are reused unchanged.
- **Risk**: the Stage 5 dirty-worktree guard can reject the call before the assertion is reached, making a failure ambiguous about which stage denied → **Mitigation**: keep the worktree dirty on purpose, since Stage 3 runs before Stage 5, and assert the denial reason rather than only the error flag; likelihood is low.
- **Risk**: the governance entry removal and the ADR bullet removal land in different commits, leaving a known-deviation sync failure between them → **Mitigation**: they are sub-tasks of the same phase in the same release unit; likelihood is low.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add live-path cases and correct the pinning-test docstring (rows 1, 2) | In Progress | — | — | Newly generated this cycle (pass 20261130-210826) |
| 2 | Record the decision in ADR-012 and remove MCP-005 from Part 1 (rows 3, 4) | In Progress | — | — | Newly generated this cycle (pass 20261130-210826) |
| 3 | Update the index row and its ceiling, regenerate the manifest, run the gates (rows 5, 6, 7) | In Progress | — | — | Newly generated this cycle (pass 20261130-210826); the "run the gates" half of this step modifies no file and is unmapped, so `code-implementation` carries it out |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261130-210826_01_tests_mcp_servers_git_test_git_security_compliance.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261130-210826_02_tests_mcp_servers_git_test_repository_state.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261130-210826_03_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 2 | Procedure | Pending | — | — |
| implementations/20261130-210826_04_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 2 | Procedure | Pending | — | — |
| implementations/20261130-210826_05_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261130-210826_06_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Pending | — | — |
| implementations/20261130-210826_07_tools__docs_size_exceptions.py.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261130-184047
- **Evidence revision**: 6836c63a283f2987041e1de4888f56ed77b09561
- **Evidence re-recorded**: 2026-11-30 at HEAD `6836c63a2` (`plan-to-implementation-procedure` Step 3a): the index row anchor (row 5), the index size and its ceiling anchor (rows 5 and 7), the manifest row anchors (row 6), and the test-class attribution in row 1 were re-read there and corrected in place; `docs/00_governance/governance_04_documentation-checks.md:185`, `rules/tool-gates.md:19`, `tools/generate_reference_table.py:927-945` and `:546-550`, and `tools/check_issue_inventory_conformance.py:322` still hold. The line form was normalized to a bare hash so `tools/check_evidence_freshness.py` can read it. Earlier revision: `979bc953f8793c477e22b6ee0a774e46e5ad15e3`.
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_repository_state.py`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, `tools/_docs_size_exceptions.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | `## Requirements` REQ-003; gap evidence `tests/mcp_servers/git/test_git_security_compliance.py:1033` | `tests/mcp_servers/git/test_git_security_compliance.py` | Phase 1 | AC-3, AC-7 | Validation plan row 1 (pytest, live `POST /v1/call_tool`) | Confirmed by repository evidence |
| REQ-004 | `## Requirements` REQ-004; evidence `tests/mcp_servers/git/test_repository_state.py:1224-1229` | `tests/mcp_servers/git/test_repository_state.py` | Phase 1 | AC-4 | Validation plan row 2 (pytest) | Confirmed by repository evidence |
| REQ-001 | Issue `## Acceptance criteria` item 4; the decision itself, given on 2026-11-30 | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Phase 2 | AC-1 | Validation plan row 3 (`check_adr_structure.py`) | Explicit in issue |
| REQ-002 | Issue `## Acceptance criteria` item 1; evidence `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md:132`, `:57`, `:169`, `:183` | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Phase 2 | AC-2, AC-6 | Validation plan row 3 (`check_adr_structure.py`, `check_adr_invariant_matrix.py`, `check_known_deviation_sync.py`) | Confirmed by repository evidence |
| REQ-006 | Issue `## Acceptance criteria` item 3; Part 1 rule `docs/00_governance/governance_03_issue-and-uncertainty-management.md:59-60` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 2 | AC-5 | Validation plan row 4 (`check_issue_inventory_conformance.py`) | Derived from confirmed evidence: Part 1 keeps no closed-status entry, so closing is removal |
| REQ-005 | `## Requirements` REQ-005; containment rule `docs/00_governance/governance_04_documentation-checks.md:185` | `docs/10_adr/adr_01_index.md` | Phase 3 | AC-6 | Validation plan row 5 (`check_adr_invariant_matrix.py`, `generate_reference_table.py --check`) | Derived from confirmed evidence |
| REQ-005 | `## Requirements` REQ-005; generator behavior `tools/generate_reference_table.py:927-945`, `UNBOUND_MANIFESTS` at `:546-550` | `registry/manifests/invariant_coverage.yaml` | Phase 3 | AC-6 | Validation plan row 6 (`generate_reference_table.py --check`) | Derived from confirmed evidence |
| REQ-005 | `## Requirements` REQ-005; ceiling entry `tools/_docs_size_exceptions.py:151` equal to the file size (re-read 2026-11-30 at HEAD `53f63a84c`; `:145` at `6836c63a2`) | `tools/_docs_size_exceptions.py` | Phase 3 | AC-6 | Validation plan row 7 (`check_docs_structure.py`) | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261130-210826 -->
