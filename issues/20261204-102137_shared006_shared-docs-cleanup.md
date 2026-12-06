# Clean up Shared current-spec documentation, generated references and the guide

## Priority
Low

## Summary
Consolidated issue SHARED-C06 (original requirements SHARED-L01, SHARED-L02, SHARED-L03). After the contract issues SHARED-C01 to SHARED-C05 land, remove obsolete history from the Shared current-spec documentation, verify that source and any generated material render, link and stay in sync, and reduce the guide and overview to navigation and boundaries by delegating inventories to their canonical owners. This issue owns only the guide, the overview and the verification tooling; it never re-edits Markdown owned by the earlier issues.

## Background
- `Explicit in code` (search 2026-12-04): `docs/40_shared/` holds nine Markdown files. A search for `REQ-`, `AC-`, `UNK-`, `agentcfg`, `mcpdl`, `Deprecated`, `Resolved`, `retired`, `removed`, `historical`, `no longer`, `Explicit in code` and `Verified by test` matches seven lines in five files. Five of them are ordinary uses of "resolved" ("resolved per call", "resolved by `ToolRouteResolver`"); two describe active rejection of removed configuration keys (`docs/40_shared/shared_01_overview.md` line 144 and `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` line 47). The documentation side of SHARED-L01 is therefore small.
- `Explicit in code`: the historical identifiers are mostly in code comments and docstrings, not in the documents. A search of `scripts/shared/*.py` for requirement-style identifiers (`REQ-`, `AC-`, `UNK-`, `agentcfg`, `mcpdl` followed by digits) finds 124 occurrences, 56 in files that SHARED-C01 to SHARED-C05 own and 68 in files that no issue of this set owns (`schema_fingerprint.py`, `http_transport.py`, `mcp_dedup_rows.py`, `mcp_config.py`, `mcp_dedup_claim.py`, `mcp_dedup_metrics.py`, `capacity_metrics.py`, `mcp_call_state_contract.py`, `resource_scope.py`, `llm_hot_config.py`, and three more with one occurrence each).
- `Explicit in code` (a memo claim is corrected here): the memo assumes a Shared aggregate document and a generator for it. A repository search finds no `40_shared_all.md` or any `*_all.md` file, and no aggregate generator under `tools/`. `docs/40_shared/` contains no guarded generated block (no `AUTO-GENERATED` marker), and `tools/generate_reference_table.py` defines guards for its own references (port, database path, agent, EventBus, memory, component mandatoriness) but none for `docs/40_shared/`. The aggregate-generation part of SHARED-L02 has no target in the current repository.
- `Verified by test` (tool run 2026-12-04): `uv run python tools/check_docs_structure.py` reports all checks passed, `tools/check_docs_content_policy.py` reports no issues, and `tools/check_docs_consistency.py --domain shared` reports no issues, so the front matter, link, fence and heading baseline of the Shared documents is clean today. The current lint and drift tooling is `tools/check_docs_consistency.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/generate_reference_table.py` and their `_docs_*.py` helpers.
- `Explicit in code`: `docs/40_shared/shared_01_overview.md` section 7 holds a database inventory table and says "four platform databases", while `docs/41_db/db_08_active_databases.md` states that it maintains the store inventory and that a future approved store needs "no new inventory statement elsewhere in `docs/`". The overview table is therefore a competing inventory: it lists five of the seven stores ADR-008 now covers (it omits `mcp_dedup.sqlite` and `audit.sqlite`), counts "four platform databases" while ADR-008 calls `audit.sqlite` the fifth platform domain and places `mcp_dedup.sqlite` and `mdq.sqlite` outside the platform domains, and uses the spelling "Event Bus" while the repository form is "EventBus". The overview's reference list already names the ADR-008 file. ADR-018 (Audit Writer process boundary) has status Accepted; whether it is implemented is `不明` and does not change the inventory wording (the first draft's "not implemented" was unverified and is withdrawn).
- `Documentation only`: `docs/40_shared/shared_00_document-guide.md` repeats a reading order, an AI routing table, a file index and a Canonical Sources pointer; its routing table already points to the canonical owners.
- Related completed work: commit 1d90c0ded (2026-12-04, ADR-008 alignment) touched four lines of the overview after the procedure below; the overview was otherwise last changed by the implementation procedure `implementations/done/20261203-171742_46_docs_40_shared_shared_01_overview.md.md` (capacity vocabulary), and `plans/done/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md` removed stale key wording from the docs; this issue must be re-verified against them.
- ADR-008's file name is now `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`; the memo's older name is stale.
- Re-verification (2026-12-06, memo unchanged): the marker search (seven lines in five files), the code-comment count (124 occurrences, 56 in files owned by SHARED-C01 to SHARED-C05, 68 in 13 unowned files), the absence of any `*_all.md` file and of generated markers under `docs/40_shared/` all reproduce. One of the two removed-key lines (`shared_03_01_*` line 47) uses the wording "migration check"; that document is owned by SHARED-C01, so it is a handoff, not an edit here.

## Problem
Three things remain after the contract issues: some historical identifiers and migration narratives obscure active constraints in code comments and a few document lines; the verification of source, links and generated output covers only generated blocks that exist elsewhere, while the memo's aggregate document does not exist, so the intended drift check has no object; and the overview repeats a database inventory and the guide repeats navigation that the canonical owners already hold, which invites drift (the overview already disagrees with the seven-store wording).

## Reason for Change
These are non-blocking consistency improvements, so the priority is Low. They must run last because the documents that this issue only reads are being changed by SHARED-C01 to SHARED-C05, and a cleanup done earlier would be overwritten or would conflict with those owners.

## Implementation Intent
Run after SHARED-C01 to SHARED-C05. Search each historical marker and classify every hit as an active constraint, an approved rationale to keep, or irrelevant history; remove only the irrelevant history from the files this issue owns and report hits in files owned by other issues to their owners instead of editing them. Keep the guide concise and point to the canonical owners; replace the overview's database inventory with a boundary statement and a pointer to the canonical inventory document, and align terminology (EventBus). Re-run the documentation lint and drift tools after the other issues finish, and regenerate only generated blocks that actually exist, from their generators. Preserve active error codes, invariants, ADR decision and approval evidence, and safety refusals.

## Target Files or Areas
- `docs/40_shared/shared_00_document-guide.md`
- `docs/40_shared/shared_01_overview.md`
- Verification tooling: `tools/check_docs_consistency.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/generate_reference_table.py` (run for verification; edit only if a verified defect in the tooling blocks the checks, and report it)
- Read-only evidence (owned by other issues): `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`, `docs/40_shared/shared_03_03_runtime_and_execution-llm-and-mcp-clients.md`, `docs/40_shared/shared_03_04_runtime_and_execution-caching-and-reference.md`, `docs/41_db/db_08_active_databases.md`
- Not a target: an aggregate Shared document or its generator (none exists; see Unresolved Questions)

## Required Changes
- After the other five issues are completed, search `docs/40_shared/` and the owned files for the historical markers listed in Background, classify each hit, and remove irrelevant history from the guide and the overview.
- Report each hit in a file owned by SHARED-C01 to SHARED-C05 to that issue's owner as a written handoff; do not edit those files here.
- Replace the overview's database inventory table with a boundary statement that delegates the inventory and its counts to `docs/41_db/db_08_active_databases.md`, and use the form "EventBus".
- Simplify the guide so it navigates to canonical owners and keeps no competing inventory; keep the Canonical Sources pointer and the Known Issues pointer.
- Delegate database inventory and DTO field lists in the guide and overview to their owners and standardize terminology.
- Re-run the documentation checks after the other issues are done and fix only the findings caused by the owned files; report generated-reference drift to the owner of the generator.
- Report unavailable tooling (for example the missing aggregate generator) instead of creating one.

## Constraints
- Do not edit any file owned by SHARED-C01 to SHARED-C05, and do not hand-edit any guarded generated block.
- Do not delete active error codes, invariants, ADR decision and approval evidence, or safety refusals such as the rejection of removed configuration keys.
- Documentation changes follow `skills/DESIGN.md` Docs content policy and Avoid implementation-reference duplication: no file trees, signature tables, implementation-location mappings, or literal port numbers.
- Documents are written in English.
- This issue must not start before SHARED-C01 to SHARED-C05 are completed.

## Acceptance Criteria
- [ ] No irrelevant history remains in the guide and the overview; every classified hit is recorded as kept (with the active constraint it supports), removed, or handed off to its owner.
- [ ] Active constraints, error codes, invariants and safety refusals are preserved.
- [ ] The overview no longer states a database inventory or a count that competes with `docs/41_db/db_08_active_databases.md`, and the guide holds no competing inventory.
- [ ] `uv run python tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py` and `tools/check_docs_consistency.py --domain shared` pass after the other issues, and `uv run python tools/generate_reference_table.py --check` reports no drift.
- [ ] All links in the two owned documents resolve after SHARED-C01 to SHARED-C05 land.
- [ ] Documented behavior is checked against the approved ADRs and tests; any implementation/design conflict is reported separately and not silently resolved.
- [ ] No unrelated file or generated block is hand-edited.
- [ ] All original requirement evidence is reported, approved architecture and implementation are compared, and the exact results and blocked checks are reported.

## Testing Expectations
- Documentation-only: no code behavior changes. Run `uv run python tools/check_docs_structure.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_docs_consistency.py --domain shared`, `tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py`.
- Verify that every relative link in the two owned documents resolves, and that UTF-8, front matter, fences, tables and headings are intact.
- Report exact results and any check that could not run.

## Documentation Impact
- The guide and the overview change: remove historical wording, delegate the database inventory and DTO field lists, align terminology, and keep intent, boundaries, constraints and operational cautions.
- Needs Confirmation items found during the cleanup (for example the unowned code-comment files) are recorded in the governance register rather than left in the documents.
- No content forbidden by `skills/DESIGN.md` Docs content policy is to be added.

## Out of Scope
- Editing `docs/40_shared/shared_02_02_*`, `shared_03_01_*`, `shared_03_02_*`, `shared_03_03_*` and `shared_03_04_*`, which are owned by earlier issues of this set (report findings to them).
- Editing source code comments and docstrings in files owned by SHARED-C01 to SHARED-C05, and in the files that no issue owns, unless the owner decision in Unresolved Questions assigns them.
- Creating an aggregate Shared document or a generator for it.
- Changing ADR decision text, approval records, or the documentation policy.

## Dependencies
- Depends on `issues/20261204-102136_shared001_config-isolation-secret-safety.md`, `issues/20261204-102137_shared002_runtime-routing-authority.md`, `issues/20261204-102137_shared003_concurrency-health-error-contract.md`, `issues/20261204-102137_shared004_dedup-safety-api-removal.md` and `issues/20261204-102137_shared005_llm-streaming-partial-contract.md` (SHARED-C01 to SHARED-C05): this issue runs after all five, because it re-verifies links and cleans up after their document changes.
- Related, completed: `implementations/done/20261203-171742_46_docs_40_shared_shared_01_overview.md.md` and `plans/done/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`; re-verify against their results.
- Sibling check: no other open issue or plan under `issues/` or `plans/` targets `docs/40_shared/shared_00_document-guide.md` or `docs/40_shared/shared_01_overview.md`.

## Unresolved Questions
- `不明` (`Needs confirmation`): whether a combined Shared document (`40_shared_all.md`) exists outside the repository or is expected to be produced by a generator that is not committed. None is found in the repository; if one is required, a separate issue must define the generator, because this issue does not create it.
- `不明` (decision needed): who owns the removal of historical identifiers in code comments of the 13 files under `scripts/shared/` that no issue of this set owns (68 occurrences, 10 or more in `schema_fingerprint.py`, `http_transport.py` and `mcp_dedup_rows.py`). The memo's ownership policy gives every editable source file exactly one owner; either these files join this issue's targets or they stay untouched.
- `不明` (`Needs confirmation`): whether the two lines that name removed configuration keys (`shared_01_overview.md` line 144 and `shared_03_01_*` line 47) remain accurate after SHARED-C01 decides the unknown-key rejection; this issue must re-check them then.
- `不明` (`Needs confirmation`): which count wording is right: ADR-008 uses "four platform-domain databases" for the stores covered by `DbConfig` and calls `audit.sqlite` the fifth platform domain, so the overview's "four platform databases" is accurate only under the `DbConfig` reading; confirm against `docs/41_db/db_08_active_databases.md` after the other issues land, or delegate the count entirely.
- Assumption: the memo's description of the documentation baseline (front matter, links, fences) problems is not confirmed; the tool run on 2026-12-04 found none, so the verification step is a re-run rather than a repair.

## AI Implementation Instruction
Start only after SHARED-C01 to SHARED-C05 are completed. Classify every historical-marker hit before removing anything, and keep active error codes, invariants and safety refusals. Edit only `docs/40_shared/shared_00_document-guide.md` and `docs/40_shared/shared_01_overview.md`; report hits in other files to their owning issue. Do not create an aggregate document or generator, and do not hand-edit generated blocks. Delegate the database inventory to `docs/41_db/db_08_active_databases.md`. Re-run the listed checks after the other issues, report exact results and blocked checks, and stop and report the owner question about unowned code-comment files rather than editing those files.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-102137
- **Related target files**: `docs/40_shared/shared_00_document-guide.md`, `docs/40_shared/shared_01_overview.md`, `tools/check_docs_consistency.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/generate_reference_table.py`
