# Plan: shared006 — Reduce the Shared guide and overview to navigation and boundaries, and report what this Plan cannot edit

## Goal
- Make the two Shared pages this Plan owns hold only navigation, boundaries and pointers: collapse the duplicated file index in the guide, replace the overview's store inventory table and its counts with a boundary statement that delegates the inventory to its canonical owner, align the service name to `EventBus`, and report every marker hit and every defect that belongs to another owner instead of editing it here.

## Priority
Low

## Scope
- **In-Scope**: `REQ-001`–`REQ-011` — the marker classification and the removal of irrelevant history in the two owned pages; the inventory delegation and the terminology alignment in the overview; the navigation reduction in the guide; the written handoffs for hits in pages owned by the five earlier Shared plans; the documentation-gate re-run; and the reporting of unavailable tooling, of the sweep tool's identifier coverage gap, and of the deviations from the issue's claims.
- **Out-of-Scope**: every `docs/40_shared/` page other than the two owned pages, which the five earlier Shared plans own; `scripts/shared/` code comments and docstrings, where the requirement-style identifiers are reported to their owners rather than removed here; `docs/41_db/`, `docs/10_adr/`, `docs/00_governance/` and `docs/23_agent/`; the verification tooling, which is run-only evidence and is edited only if a verified tooling defect blocks the checks; an aggregate Shared document or its generator, which does not exist; the pre-existing `check_docs_structure.py` size finding in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, which is outside this Plan's rows; and any implementation, test or configuration change.
- **Dependencies**: this Plan cannot be executed before the five earlier Shared plans have landed, because the pages it only reads are the pages those plans change; an edit made earlier would be overwritten or would conflict with their owners. The issue states the same ordering, and this Plan records it as direction rather than as a change it makes.
  - **Depends on**: plans/20261210-143845_shared001_config-isolation-secret-safety.md | phase all | its documentation row owns `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, one of the pages this Plan reads
  - **Depends on**: plans/20261210-151040_shared002_runtime-routing-authority.md | phase all | its documentation row owns `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, one of the pages this Plan reads
  - **Depends on**: plans/20261210-154151_shared003_concurrency-health-error-contract.md | phase all | its documentation rows own the two runtime pages this Plan reads, and its handoff to this Plan is the report of a page this Plan does not own
  - **Depends on**: plans/20261210-165341_shared004_dedup-safety-api-removal.md | phase all | its documentation row owns `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`, which the third plan recorded as a handoff to this Plan
  - **Depends on**: plans/20261210-173606_shared005_llm-streaming-partial-contract.md | phase all | its findings are a handoff to the owner of a page this Plan reads

## Background
Evidence verified at HEAD `534b01c1b` (the fifth Shared plan's evidence revision; re-verified for this Plan at the revision recorded in Traceability). Path A analysis: two modification targets, no interface, schema, configuration or test change.

Marker search in `docs/40_shared/` (nine Markdown files, the issue's marker list, case-insensitive): seven lines in five files, which reproduces the issue's claim. Five are ordinary uses of the words (`resolved by `ToolRouteResolver``, `resolved per call`, `resolved once during preparation`) and two are active refusals that must be kept: `docs/40_shared/shared_01_overview.md:146` (the rejected removed per-tool maps) and `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:47` (the removed semantic-cache key migration check). Case-sensitive, only those two lines match, so no requirement, acceptance, uncertainty or plan identifier remains in any Shared document. The issue's line number for the overview hit is stale: the active refusal line is 146, not 144.

Requirement-style identifiers in `scripts/shared/*.py` (67 files scanned, patterns `REQ-<n>`, `AC-<n>`, `UNK-<n>`, `agentcfg<digits>`, `mcpdl<digits>`): 178 occurrences in 27 files, against the issue's recorded 124. Ten of those files are owned by the five earlier plans (62 occurrences); seventeen are owned by no plan in this set (116 occurrences), which includes the thirteen files the issue names plus `scripts/shared/error_codes.py`, `scripts/shared/mcp_health_contract.py`, `scripts/shared/tool_executor.py` and `scripts/shared/transport_dto.py`. `tools/sweep_history_comments.py --dry-run scripts/shared` proposes 143 line changes over 24 files, and its identifier list is the three named origin tokens plus `REQ-<n>` (`tools/sweep_history_comments.py:43-48`), so it does not cover `AC-` or `UNK-`: files whose only identifiers are acceptance or uncertainty labels, such as `scripts/shared/tool_executor.py` and `scripts/shared/mdq_schema.py`, get no proposed change.

Generated output: no `*_all.md` file is tracked (`git ls-files | grep -c "_all.md"` returns 0), no file under `docs/40_shared/` carries an `AUTO-GENERATED` marker, and `tools/generate_reference_table.py` defines no guard domain for `docs/40_shared/`. The issue's corrected claim holds: the aggregate-generation part has no object in the current repository.

Documentation gates at HEAD: `uv run python tools/check_docs_content_policy.py`, `tools/check_docs_quality.py` and `tools/check_docs_consistency.py --domain shared` report no issue, and `tools/check_docs_structure.py` scoped to `docs/40_shared` reports "All checks passed". The unscoped run reports one finding, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: size 68132 over the 66597 limit in `tools/_docs_size_exceptions.py:24`. The issue's "all checks passed" is therefore stale for the whole-docs run; the finding is outside this Plan's rows. All 25 links in the guide and all 5 links in the overview resolve.

Inventory and terminology: `docs/40_shared/shared_01_overview.md:127-133` is a five-row store table, `docs/40_shared/shared_01_overview.md:135` counts "four platform databases", and `docs/40_shared/shared_01_overview.md:132` uses "Event Bus". `docs/41_db/db_08_active_databases.md:33` defines `platform database` as the four `DbConfig` path-key stores inside a seven-store inventory, and `docs/41_db/db_08_active_databases.md:35` states that a future approved store needs no new inventory statement elsewhere in `docs/`. The canonical spelling rule is `docs/00_governance/governance_02_documentation-metadata.md:115`. ADR-008 remains the decision record for the seven stores; ADR-018 status is Accepted.

Ownership map across the five earlier plans (`Implementation Target Files` documentation rows): `shared_03_01_*` belongs to the first plan, `shared_02_02_*` to the second, `shared_03_02_*` and `shared_03_03_*` to the third, `shared_03_04_*` to the fourth, and the fifth has no documentation row. Among the open issues only this one names the guide or the overview, and the only open plan that mentions them is the fifth plan's `N/A` documentation note, which is not a target row.

Stale claim: the overview was changed after `1d90c0ded` by commit `3582052ce` (2026-12-09, the embedding vector contract paragraph at `docs/40_shared/shared_01_overview.md:89`), so the issue's "otherwise last changed by procedure `implementations/done/20261203-171742_46_docs_40_shared_shared_01_overview.md.md`" no longer holds.

## Problem
Three things remain. A few document lines still read as history although they state active refusals, and the guide restates navigation it already holds: `docs/40_shared/shared_00_document-guide.md:47-52` and `docs/40_shared/shared_00_document-guide.md:87-89` are the same reading order written twice. The overview holds a store inventory and a count that compete with the canonical inventory owner, and it already disagrees with that owner (`docs/40_shared/shared_01_overview.md:135` counts four while the canonical document counts seven stores). The intended drift check has no object because the aggregate document the memo assumed does not exist. The code-comment identifier cleanup, which the issue describes as the larger part, cannot be done here: those files belong to other owners, and the tool that owns that sweep does not cover two of the identifier categories it lists.

## Reason for Change
These are non-blocking consistency improvements, so the priority is Low. They must run last, because the pages this Plan only reads are being changed by the five earlier plans, and the single statement per rule that this Plan writes is only stable after those owners have landed.

## Implementation Intent
Search each marker in the two owned pages, classify every hit as an active constraint, an approved rationale to keep, or irrelevant history, and remove only irrelevant history. Replace the overview's inventory table and its counts with a boundary statement and a pointer to `docs/41_db/db_08_active_databases.md`, and use `EventBus`. Collapse the guide's duplicated index into one navigation statement, keep the Canonical Sources and Known Issues pointers, and delegate the restated rule to its canonical owner. Re-run the documentation gates and report exact results. Report every hit in a file this Plan does not own to that file's owner, and report unavailable tooling instead of creating it.

## Requirements
- `REQ-001`: Classify every marker hit in the two owned pages against the issue's marker list, and record each hit as kept (with the active constraint it supports), removed, or handed off to its owner.
- `REQ-002`: Remove only irrelevant history from the two owned pages; preserve active error codes, invariants, ADR decision and approval evidence, and safety refusals, including the rejected removed configuration keys at `docs/40_shared/shared_01_overview.md:146`.
- `REQ-003`: Replace the overview's store inventory table and its counts with a boundary statement and a pointer to `docs/41_db/db_08_active_databases.md`, so no inventory statement or count competes with that owner.
- `REQ-004`: Use the canonical spelling `EventBus` in the two owned pages (`docs/00_governance/governance_02_documentation-metadata.md:115`).
- `REQ-005`: Reduce the guide to navigation that points to canonical owners: one reading order, no duplicated file index, and the Canonical Sources and Known Issues pointers retained.
- `REQ-006`: Delegate the restated rules in the two owned pages to their canonical owners as pointers, including the FTS trigger rule owned by `docs/41_db/db_02_architecture_and_schema-schema-reference.md` and the DTO field lists owned by `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`.
- `REQ-007`: Report each hit in a file owned by one of the five earlier plans as a written handoff to that owner, and edit no such file here.
- `REQ-008`: Re-run the documentation gates after the earlier plans have landed, fix only the findings caused by the two owned pages, report generated-reference drift to the generator's owner, and report unavailable tooling instead of creating it.
- `REQ-009`: Report the coverage gap in `tools/sweep_history_comments.py`: its identifier list does not include `AC-` or `UNK-`, so hits in files that no plan in this set owns cannot be swept by the tool as it stands.
- `REQ-010`: Confirm that every link in the two owned pages resolves after the earlier plans have landed.
- `REQ-011`: Record the deviations from the issue's claims: the stale identifier counts, the stale overview line number, the stale last-change claim, the whole-docs structure finding outside this Plan's rows, and the ownership decision for the unowned `scripts/shared/` files.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8's Implementation Target Files Validation passed for both rows; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/40_shared/shared_00_document-guide.md` | modify | Collapse the duplicated navigation into one reading order, delegate the restated FTS trigger rule to its canonical owner, keep the Canonical Sources and Known Issues pointers, and align the service name | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-010`; AC-01, AC-02, AC-04, AC-05, AC-06, AC-11 | `docs/40_shared/shared_00_document-guide.md:47-52`, `docs/40_shared/shared_00_document-guide.md:77`, `docs/40_shared/shared_00_document-guide.md:87-89`, `docs/40_shared/shared_00_document-guide.md:106` | N/A: documentation row; documentation gates in `Validation plan` | Verified |
| `docs/40_shared/shared_01_overview.md` | modify | Replace the store inventory table and the "four platform databases" count with a boundary statement and a pointer to the canonical inventory owner, and align the service name; keep the active refusal line | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-006`, `REQ-010`; AC-01, AC-02, AC-03, AC-04, AC-06, AC-11 | `docs/40_shared/shared_01_overview.md:127-133`, `docs/40_shared/shared_01_overview.md:132`, `docs/40_shared/shared_01_overview.md:135`, `docs/40_shared/shared_01_overview.md:146` | N/A: documentation row; documentation gates in `Validation plan` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_08_active_databases.md` | The canonical store inventory and the "no new inventory statement elsewhere in `docs/`" rule the overview must delegate to | `docs/40_shared/shared_01_overview.md`; `REQ-003` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | The approved seven-store decision and the platform-domain wording the boundary statement must agree with | `docs/40_shared/shared_01_overview.md`; `REQ-003`, `REQ-008` |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | The canonical owner of the FTS trigger rule the guide restates | `docs/40_shared/shared_00_document-guide.md`; `REQ-006` |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | The canonical owner of the DTO field lists; read-only, its owner is the second Shared plan | `REQ-006`, `REQ-007` |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Holds an active refused-key line that must be read to classify it as a keep and to route its wording to its owner | `REQ-001`, `REQ-007` |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Read-only; the classification of its ordinary "resolved" hits is reported to its owner | `REQ-001`, `REQ-007` |
| `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md` | Read-only; the classification of its ordinary "resolved" hit is reported to its owner | `REQ-001`, `REQ-007` |
| `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` | Read-only; the handoff the third plan recorded for this issue is already a row of the fourth plan, so this Plan edits nothing there | `REQ-007` |
| `docs/00_governance/governance_02_documentation-metadata.md` | The proper-noun spelling rule that fixes the "Event Bus" form | `REQ-004` |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The Known Issues pointer target; read to confirm the guide's note about `ArtifactEvent` is no longer an active item there | `docs/40_shared/shared_00_document-guide.md`; `REQ-005`, `UNK-05` |
| `docs/00_governance/governance_01_documentation-policy.md` | The Canonical Source Registry the guide's pointer refers to; the content policy this Plan must follow | `REQ-005`, `REQ-006` |
| `docs/00_index.md` | The task-to-document mapping that names the two owned pages | `docs/40_shared/shared_00_document-guide.md`; `REQ-005`, `REQ-010` |
| `tools/check_docs_structure.py` | Run-only verification; the front matter, link, fence, heading and size checks | `REQ-008` |
| `tools/check_docs_content_policy.py` | Run-only verification; the duplication and implementation-reference checks | `REQ-006`, `REQ-008` |
| `tools/check_docs_quality.py` | Run-only verification | `REQ-008` |
| `tools/check_docs_consistency.py` | Run-only verification for the shared domain | `REQ-008` |
| `tools/generate_reference_table.py` | Run-only verification; read to confirm it has no guard domain for `docs/40_shared/` | `REQ-008`, `UNK-01` |
| `tools/sweep_history_comments.py` | Read to establish the identifier categories it covers and the gap it leaves | `REQ-009` |
| `tools/_docs_size_exceptions.py` | Read to attribute the whole-docs structure finding to the ADR row, not to this Plan | `REQ-008`, `UNK-06` |
| `tests/tools/test_check_docs_consistency_checks.py` | Read to confirm that no test pins the content, table shape or counts of the two owned pages | `REQ-008`, `REQ-010` |
| `deploy/deploy.sh` | Read to confirm the two owned pages are rsynced, so no `cp` line changes | `REQ-008` |

## Acceptance Criteria
- AC-01 (`REQ-001`): every marker hit in the two owned pages carries a recorded classification with its evidence line, and no hit is removed without it.
- AC-02 (`REQ-002`): no active error code, invariant, ADR decision or approval evidence, or safety refusal is removed from either page, and `docs/40_shared/shared_01_overview.md:146` stays in place.
- AC-03 (`REQ-003`): neither page states a store inventory or a store count, and the overview's boundary statement points to `docs/41_db/db_08_active_databases.md` for both.
- AC-04 (`REQ-004`): the two owned pages use `EventBus`.
- AC-05 (`REQ-005`): the guide holds one reading order, keeps the Canonical Sources pointer and the Known Issues pointer, and holds no file index that restates it.
- AC-06 (`REQ-006`): each rule the owned pages do not own is a pointer to its canonical owner, not a restatement.
- AC-07 (`REQ-007`): every hit in a file outside this Plan's ownership is recorded as a written handoff to its owner, and no such file is edited.
- AC-08 (`REQ-008`): the documentation gates are re-run and reported with exact results, and no tool is created or edited for a finding that this Plan can only report.
- AC-09 (`REQ-009`): the sweep tool's `AC-` and `UNK-` coverage gap is reported to its owner with the files it cannot sweep.
- AC-10 (`REQ-008`): no generated block is hand-edited, and no guarded block exists in the two owned pages to edit.
- AC-11 (`REQ-010`): all links in the two owned pages resolve.
- AC-12 (`REQ-011`): the issue's stale claims are reported, including the counts, the overview line number, the last-change claim, and the whole-docs structure finding outside this Plan's rows.

## Tests
N/A: no Python target; documentation gates in `Validation plan`.

## Documentation Impact
The two pages named by `docs/00_index.md` "Document References by Task" for the Shared infrastructure task are this Plan's targets: `docs/40_shared/shared_00_document-guide.md` (guide row) and `docs/40_shared/shared_01_overview.md` (overview row). Driven by `REQ-001`–`REQ-006` and `REQ-010`. The task row that names the overview for the embedding vector validation contract is not changed: `docs/40_shared/shared_01_overview.md:89` states a current contract, not history. No other documentation file is updated by this Plan; findings in pages owned by the five earlier plans are handoffs.

## Assumptions
- The five earlier plans are `Frozen` and their documentation rows are the ownership of record, so this Plan's classification is a report to those owners rather than an edit.
- The classification of a hit as history or as an active constraint is made from the current document text and the current source, not from the memo's narrative.
- `docs/` files are rsynced by `deploy/deploy.sh`, so a documentation change needs no deployment edit.
- The two active refused-key lines remain accurate as refusals after the earlier plans land.
- Front matter, heading and tail-section rules apply unchanged, so `## Keywords` stays in both pages.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The aggregate Shared document and its generator that the memo assumed have no object in the repository | None; the absence is verified by `git ls-files`, the marker search and `tools/generate_reference_table.py`'s domain list | Report as unavailable tooling and do not create it; the drift check runs over the guards that exist | False |
| UNK-02 | Who owns the requirement-style identifiers in the 17 `scripts/shared/` files that no plan in this set owns | No owner row exists for those files in any of the five plans | Recommended option: leave them untouched here and route them to a separate issue that uses `tools/sweep_history_comments.py`, noting that the tool covers `REQ-` only; this Plan reports the gap instead of editing code | False |
| UNK-03 | Whether the guide's note about `ArtifactEvent` should remain after the earlier plans land, since the Known Issues register no longer lists it as an active item | The register's current entries do not include it; its removal date is not recorded | Recommended option: keep the Known Issues pointer and drop the register-specific note, keeping the boundary sentence that the type is data-only | False |
| UNK-04 | Whether ADR-018 is implemented | Not verified in source; the issue records it as `不明` | Not needed for the inventory wording, which is the canonical owner's wording; keep the wording neutral and report the status question to the audit-store owner | False |
| UNK-05 | Whether the third plan's handoff of `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md` to this issue is still open | The page is a documentation row of the fourth plan | Report the misattribution to the third plan's owner; no edit here | False |
| UNK-06 | Whether the whole-docs structure finding in `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` must be cleared before this Plan's gates can be reported as passing | The finding is outside this Plan's rows and predates this cycle | Recommended option: report the finding to the ADR owner and run the gate scoped to `docs/40_shared`; do not change the size exception here | False |

## Affected areas
Path A qualitative assessment; `Churn (30d)` and `Bus Factor` are `N/A` because the targets are two Markdown pages with no import graph and no executable consumer. `rules/skill-runtime.md` Change-impact table.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/40_shared/shared_00_document-guide.md` | modify | Low: prose only; 14 documents link to it, none of them reads its content mechanically; the documentation gates read its front matter, links, headings and tail sections | N/A (Path A, non-Python target) | N/A (Path A, non-Python target) | not applicable (rsynced) |
| `docs/40_shared/shared_01_overview.md` | modify | Low: prose only; 5 documents link to it and no document anchors section 7; no test asserts its table shape or its counts | N/A (Path A, non-Python target) | N/A (Path A, non-Python target) | not applicable (rsynced) |

- **Step 3a citation verification (20261211).** `uv run python tools/check_plan_citations.py` resolves every cited `path:LINE` in this Plan (exit 0, 18 citations). Freshness: `git diff --name-only 534b01c1b..21ba64110` over `docs/40_shared/`, `docs/41_db/db_08_active_databases.md`, `docs/00_governance/governance_02_documentation-metadata.md`, `tools/sweep_history_comments.py`, `tools/_docs_size_exceptions.py` and `tools/check_docs_structure.py` is empty, so every cited position still resolves at the current HEAD and none of the five earlier Shared plans has changed a page this Plan reads. Re-verified at HEAD: the case-sensitive search for `removed` in `docs/40_shared/` reports exactly the two active refusals at `docs/40_shared/shared_01_overview.md:146` and `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:47`, and the ordinary `resolved` hits sit in `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:40`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:37` and `:41`, and `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md:35` — the guide and the overview carry no `resolved` hit. The overview's table is at `:127-133` with `Event Bus` at `:132` and the "four platform databases" count at `:135`; the guide's duplicated reading order is `:47-52` against the `## File Index` section at `:87-89`, whose `41_db` link duplicates the routing-table links at `:67-70`, and its single classification hit is the Known Issues line at `:77`, whose second sentence duplicates the data-only boundary bullet at `:105`. `Event Bus` occurs once across the two owned pages, inside the table row the removal deletes, so the `EventBus` alignment is satisfied by the removals and by writing no new occurrence (AC-04). The `scripts/shared/` identifier scan re-counts 178 occurrences in 27 files; `tools/sweep_history_comments.py --dry-run scripts/shared` re-proposes 143 changed lines in 24 files, and its identifier list at `tools/sweep_history_comments.py:43-48` is the three named tokens plus `REQ-<n>`, confirming the `AC-`/`UNK-` gap. The size exception is at `tools/_docs_size_exceptions.py:24`; the canonical inventory rule at `docs/41_db/db_08_active_databases.md:33` and `:35`; the spelling rule at `docs/00_governance/governance_02_documentation-metadata.md:115`; the FTS rule at `docs/41_db/db_02_architecture_and_schema-schema-reference.md:26`; the DTO owner note at `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:78`; the domain mapping at `tests/tools/test_check_docs_consistency_checks.py:145`. Link counts re-count 25 in the guide and 5 in the overview. No cited claim required correction.

## Design
Predictable fallout check (`workflow-edge.md` Step 3), recorded per target and reference row:

- Target rows: the guide's reading order and the overview's section 7 are read by the documentation gates only; the classification result is a written report, so no runtime behavior changes.
- Reference rows: each read-only page is listed with its owner; a needed change there is a handoff, not an edit.
- Not affected: `tests/` — the only test that names `40_shared` is the domain mapping at `tests/tools/test_check_docs_consistency_checks.py:145`, which reads the domain name, not the page content; the `Event Bus` string assertions in `tests/deploy/` read `deploy/setup_services.sh` output, not the documentation. No test asserts the store inventory, the table shape, the "four platform databases" count, or the guide's file index, so removing them breaks no pin.
- Covered-instruction-file size: not applicable, `docs/` is not a covered instruction file. Module-size and tool-inventory items: `N/A`, no `scripts/` or `tools/` target. Generated-block item: `N/A`, `docs/40_shared/` is not a generated-reference domain.
- Handoffs to owners recorded here: the first plan's owner receives the `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:47` wording classification; the second plan's owner receives the DTO field-list pointer confirmation; the third plan's owner receives the classification of its three ordinary "resolved" hits and the misattribution in UNK-05; the fourth plan's owner receives no change, only the note that its page is read-only here.

Design decisions:
- The overview keeps a boundary statement and a pointer; the inventory and every count live in `docs/41_db/db_08_active_databases.md`, which is the only place an inventory statement is allowed.
- The guide keeps navigation only: one reading order, the AI routing table, the Canonical Sources pointer, the Known Issues pointer, and the governance links. The duplicated file index is removed, not reworded.
- `## Keywords` stays in both pages because `tools/check_docs_structure.py` requires it.
- The spelling decision applies inside the two owned pages only; `Event Bus` occurrences in pages owned by other plans are reported, not changed.
- The two active refused-key lines are kept as active constraints; they are not history.

## Implementation steps

1. **Phase 1: Guide navigation**
   - [ ] Classify each marker hit in the guide, keep the active boundary statements, and remove only irrelevant history (REQ-001, REQ-002; `docs/40_shared/shared_00_document-guide.md` row)
   - [ ] Collapse the duplicated file index into the single reading order and delegate the FTS trigger rule to its canonical owner as a pointer (REQ-005, REQ-006; `docs/40_shared/shared_00_document-guide.md` row)
   - [ ] Use `EventBus` in the guide where the service is named (REQ-004; `docs/40_shared/shared_00_document-guide.md` row)

2. **Phase 2: Overview boundary**
   - [ ] Classify each marker hit in the overview, keep the active refusal line, and remove only irrelevant history (REQ-001, REQ-002; `docs/40_shared/shared_01_overview.md` row)
   - [ ] Replace the store inventory table and the "four platform databases" count with a boundary statement and a pointer to `docs/41_db/db_08_active_databases.md` (REQ-003, REQ-006; `docs/40_shared/shared_01_overview.md` row)
   - [ ] Use `EventBus` in the overview where the service is named (REQ-004; `docs/40_shared/shared_01_overview.md` row)

3. **Phase 3: Handoffs, verification and reporting**
   - [ ] Record the written handoffs to the owners of the five read-only pages and the code-comment ownership decision; edit no file outside this Plan's rows (REQ-007, REQ-009; `docs/40_shared/shared_00_document-guide.md` and `docs/40_shared/shared_01_overview.md` rows)
   - [ ] Deployment check: both targets are rsynced by `deploy/deploy.sh`, so no `cp` line is added or removed (`rules/skill-runtime.md` Change-impact table)
   - [ ] Run `uv run python tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_docs_consistency.py --domain shared` and `uv run python tools/generate_reference_table.py --check`, resolve the links in the two owned pages, and report the whole-docs structure finding outside this Plan's rows to its owner with exact results (REQ-008, REQ-010, REQ-011; both rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/40_shared/shared_00_document-guide.md` | documentation gate | `uv run python tools/check_docs_structure.py "docs/40_shared/*.md"`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_quality.py` | no finding for the two owned pages |
| `docs/40_shared/shared_01_overview.md` | documentation gate | `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/generate_reference_table.py --check` | no finding; no drift; the pre-existing `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` size finding is reported, not fixed here |
| `docs/40_shared/shared_00_document-guide.md` | link resolution | `uv run python tools/run_validation_gates.py` plus a link check over the two pages | all links resolve; the Known Issues and Canonical Sources pointers remain |
| Report scope | classification report | the marker search recorded in Background, re-run after the earlier plans land | each hit classified as kept, removed or handed off; no file outside the two rows edited |

## Risks
- **Risk**: the classification runs before the earlier plans land, so a handoff describes a page that its owner has not yet changed → **Mitigation**: the Dependencies section records the ordering; the classification is re-run at execution time and reported against the landed state.
- **Risk**: removing the overview's inventory loses the only short statement a reader uses → **Mitigation**: the replacement keeps a boundary statement and a pointer, and the canonical owner already states the inventory; the count itself is not restated anywhere.
- **Risk**: the sweep tool's identifier list is narrower than the issue's marker list, so part of the intended cleanup is unreachable → **Mitigation**: report the gap to the tool's owner rather than extending the tool inside this Plan.
- **Risk**: the guide's `## Keywords` section reads as a keyword list the content policy discourages → **Mitigation**: the structure checker requires the tail section, so it is kept; only the duplicated index is removed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guide navigation reduction | Completed | — | 20261211-040726 | Path A target row 1 |
| 2 | Overview inventory delegation and terminology | Completed | — | 20261211-040726 | Path A target row 2 |
| 3 | Handoffs, documentation gates, reporting | Completed | — | 20261211-040726 | whole-docs structure finding outside this Plan's rows is reported, not fixed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-014700_01_docs_40_shared_shared_00_document-guide.md.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261211-014700_02_docs_40_shared_shared_01_overview.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261204-102137_shared006_shared-docs-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-182530
- **Evidence revision**: 534b01c1b1e197f78cf3121a955a78ef5a4bb747
- **Related target files**: `docs/40_shared/shared_00_document-guide.md`, `docs/40_shared/shared_01_overview.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Background` marker search and `Required Changes` (classify each hit before removing anything); `docs/40_shared/shared_00_document-guide.md:77` | `docs/40_shared/shared_00_document-guide.md` | 1, 3 | AC-01 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-002 | Issue `Constraints` (no safety refusal or ADR evidence is removed); `docs/40_shared/shared_00_document-guide.md:77` | `docs/40_shared/shared_00_document-guide.md` | 1, 3 | AC-02 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-004 | Issue `Required Changes` (use the form "EventBus"); `docs/00_governance/governance_02_documentation-metadata.md:115` | `docs/40_shared/shared_00_document-guide.md` | 1, 3 | AC-04 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-005 | Issue `Background` (`Documentation only`) and `Required Changes` (simplify the guide, keep both pointers); `docs/40_shared/shared_00_document-guide.md:47-52`, `docs/40_shared/shared_00_document-guide.md:87-89` | `docs/40_shared/shared_00_document-guide.md` | 1, 3 | AC-05 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-006 | Issue `Required Changes` (delegate inventories and DTO field lists to their owners); `docs/40_shared/shared_00_document-guide.md:106`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md:26` | `docs/40_shared/shared_00_document-guide.md` | 1, 3 | AC-06 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-007 | Issue `Required Changes` (report each hit in a file owned by another issue as a written handoff) | N/A: reporting requirement; no target file row | 3 | AC-07 | N/A: report item; handoff scope in `Validation plan` | Confirmed by repository evidence |
| REQ-009 | Issue `Background` code-comment search; `tools/sweep_history_comments.py:43-48` (its identifier list covers `REQ-` only) | N/A: reporting requirement; no target file row | 3 | AC-09 | N/A: report item; no tool change in this Plan | Confirmed by repository evidence |
| REQ-010 | Issue `Acceptance Criteria` (all links in the two owned documents resolve); 25 links in the guide at the recorded revision | `docs/40_shared/shared_00_document-guide.md` | 3 | AC-11 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-011 | Issue `Background` claims re-verified: the identifier counts, the overview line number, the last-change claim; `tools/_docs_size_exceptions.py:24` | N/A: reporting requirement; no target file row | 3 | AC-12 | N/A: report item; no fix outside this Plan's rows | Confirmed by repository evidence |
| REQ-001 | Issue `Background` marker search; `docs/40_shared/shared_01_overview.md:146` is one of the two active refusals | `docs/40_shared/shared_01_overview.md` | 2, 3 | AC-01 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-002 | Issue `Constraints` (the rejected removed per-tool maps stay refused); `docs/40_shared/shared_01_overview.md:146` | `docs/40_shared/shared_01_overview.md` | 2, 3 | AC-02 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-003 | Issue `Background` (competing inventory) and `Required Changes` (delegate the inventory and its counts); `docs/40_shared/shared_01_overview.md:127-133`, `docs/40_shared/shared_01_overview.md:135`, `docs/41_db/db_08_active_databases.md:33`, `docs/41_db/db_08_active_databases.md:35` | `docs/40_shared/shared_01_overview.md` | 2, 3 | AC-03 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-004 | Issue `Required Changes`; `docs/40_shared/shared_01_overview.md:132`, `docs/00_governance/governance_02_documentation-metadata.md:115` | `docs/40_shared/shared_01_overview.md` | 2, 3 | AC-04 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-006 | Issue `Required Changes` (delegate the inventory and the DTO field lists); `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:78` | `docs/40_shared/shared_01_overview.md` | 2, 3 | AC-06 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |
| REQ-010 | Issue `Acceptance Criteria`; 5 links in the overview resolve at the recorded revision | `docs/40_shared/shared_01_overview.md` | 3 | AC-11 | N/A: documentation row; documentation gates in `Validation plan` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-014700 -->
