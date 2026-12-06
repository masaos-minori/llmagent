## Goal

Make Part 1 of the governance record describe only the memory sub-claims that are still
unimplemented at HEAD, and remove the reference to a test file that no longer exists.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 1 (Phase 1) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change
Responsibility (frozen row 1): Modify — correct `SHARED-003` and `SHARED-004` Titles, remove the
deleted-test-file reference, keep `SHARED-005`, `SHARED-006`, `SHARED-008`, `SHARED-009` open with
accurate wording.

## Assumptions

- Part 1 lists only open items, so the absence of `SHARED-007` is correct and no item is re-added
  (Plan A2).
- `SHARED-004` to `SHARED-006`, `SHARED-008`, `SHARED-009` stay open; this row changes wording only
  (Plan A5).
- `UNK-05` is open: whether `SHARED-009` covers the Audit Writer process only or also the audit
  query interface, so the `SHARED-009` Target field is read before rewording that item.
- Retention is implemented (`scripts/db/episodic_retention.py`, `config/agent.toml:138`), so the
  `SHARED-004` Title cannot claim it is not.

## Design decisions

- A governance item keeps its Title only when the Title still describes HEAD; otherwise the Title is
  rewritten to the surviving open sub-claim (Plan `Design`).
- A retired name may remain in the item only as historical record with a marker from
  `tools/_docs_consistency_lib.py`; the `Needs-Confirmation` marker itself is not removed, because the
  governance file is the inventory the checker reads.
- The marker list was read at HEAD during Step 3a: `_HISTORICAL_MARKERS` is `legacy`, `historical`,
  `archive only`, `resolved`, `was:`, `removed`, `deprecated`, `no separate`, `削除済み`, `旧`. `retired` is
  not in it, so a reworded line must use one of the listed markers, not `retired`.

## Alternatives considered

- Closing the items instead of rewording them: rejected, because the open sub-claims are still open at
  HEAD (Plan A5), and closing an item is a decision the item owner makes.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Rewrite `SHARED-003` Title, Summary, Observed Implementation and Recommended Action so each named path
is either present at HEAD or stated as historical; rewrite the `SHARED-004` Title to the surviving open
sub-claim; replace the reference to the deleted test file.

### Method
For each named path in the item, check presence at HEAD; a path that is absent is stated with a marker from
`_HISTORICAL_MARKERS` (`removed`, `legacy`, `historical`, `was:`, `deprecated`) rather than deleted, so the
statement stays verifiable. Keep the `Needs-Confirmation` marker and the item's ledger entry unchanged.

### Details
Lines to correct: `docs/00_governance/governance_03_issue-and-uncertainty-management.md:177` (Title
asserts the retired model is implemented), `:187` and `:189` (name `scripts/db/schema_sql.py` memory DDL,
`jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py` and configuration keys
absent at HEAD), `:191` (names `tests/tools/test_legacy_memory_surface_inventory.py`, which does not exist),
`:197` (states retention is not implemented). `SHARED-007` is closed by commit `510951768` and its closed
state is recorded in Part 5, not by re-adding an item to Part 1.

Step 3a verification at HEAD (re-verification was triggered only by the changed issue, per
`check_evidence_freshness.py`): the cited governance lines resolve as claimed (`:177` Title, `:187` Summary,
`:189` Observed Implementation, `:191` Recommended Action, `:197` `SHARED-004` Title). `config/agent.toml:138`
is `memory_episodic_retention_periods` and `scripts/db/episodic_retention.py` exists. `scripts/agent/memory/`
holds 19 `.py` modules, not 25, and none implements the historical surface; the historical module names
jsonl_store.py, import_ops.py, pin_ops.py, config_path.py, rebuild_ops.py, count_ops.py are absent;
`scripts/db/schema_sql.py` declares no memory table; `config/agent.toml` defines none of the three historical
keys; the /memory command is not in _COMMANDS; delete_memories_before and prune_old_memories are not defined
under scripts/. Names of the historical surface are written without backticks here, because
`detect_stale_references.py` reports a backticked name that is absent from `scripts/` as `symbol_missing`.
tests/tools/test_legacy_memory_surface_inventory.py is absent and
tests/tools/test_removed_memory_surface_scan.py is the surviving historical-name evidence. The surviving open
sub-claim of `SHARED-003` is the `session` `vec0` enablement condition (`scripts/db/helper.py:137` loads
`vec0` for `rag` and `session` unconditionally).

Row 2 findings: `SHARED-005` and `SHARED-006` statements match HEAD, including the five retention keys, the
registry and validator files, and that no configuration file carries a capacity value. `SHARED-008` cites
`scripts/agent/http_lifecycle.py:355` and `scripts/agent/services/mcp_health.py:259`; the call sites are at
`:361` and `:260` at HEAD (`:248` and `:169` are correct), so the two numbers are corrected. `SHARED-009`
Title and Observed Implementation claim the store does not exist, while `scripts/audit_store/` implements the
event contract, DDL, identity check and append-only connection; the surviving open sub-claim is the Audit
Writer process and its IPC surface. `UNK-05` read through the item's Target: `docs/41_db/db_10_audit_store.md`
splits the query interface to `NC-004`, so `SHARED-009` covers the Writer process only.

## Compatibility considerations

Read by `tools/check_needs_confirmation_inventory.py`; cited by 40 files in `docs/`. The `AUDITSQL-004`
plan's citation of the `SHARED-009` Observed Implementation line becomes citation-stale after this rewording,
which is a freshness consequence, not a contradiction (Plan A9).

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_needs_confirmation_inventory.py`: 0 findings, no marker removed without the item being resolved.
- `uv run python tools/check_canonical_source_registry.py`, `uv run python tools/check_canonical_source_conflicts.py`, `uv run python tools/check_glossary_term_classification.py`: 0 findings, no citation to a closed item.
- `uv run pytest tests/tools/test_check_needs_confirmation_inventory.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

Every Part 1 memory item describes only sub-claims unimplemented at HEAD, no documentation cites a closed
item as open, and the deleted test file is no longer named (AC-001, AC-002).

## Out of Scope

The Part 5 ledger rows and the ADR index invariant evidence rows owned by
`issues/20261127-085938_amem010_final-validation-gate.md`; closing any governance item.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `SHARED-003` and `SHARED-004` wording and the deleted-test-file reference per Procedure/Method/Details | Completed | 20261205-222759 | 20261205-223816 | Plan step 1, frozen row 1 Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md row 1 - SHARED-003 Title, Summary, Observed Implementation, Recommended Action, SHARED-004 Title, deleted-test-file reference rewritten. Retired names are written without backticks here because detect_stale_references reports an absent backticked name as symbol_missing |
| 2 | Confirm `SHARED-005`, `SHARED-006`, `SHARED-008`, `SHARED-009` statements against `scripts/` without closing them | Completed | 20261205-223816 | 20261205-223816 | Plan A5, `UNK-05` documentation-only case, no test change. SHARED-005, 006, 008, 009 verified against scripts/ and kept open. SHARED-008 call sites corrected to http_lifecycle.py 361 and mcp_health.py 260 |
| 3 | Run the documentation checkers (`check_needs_confirmation_inventory`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-223816 | 20261205-223816 | `rules/tool-gates.md` docs rows documentation-only replacement checkers pass - check_needs_confirmation_inventory, check_canonical_source_registry, check_canonical_source_conflicts, check_glossary_term_classification, run_validation_gates. Targeted test tests/tools/test_check_needs_confirmation_inventory.py 32 passed |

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
- **Requirement ID**: `REQ-001` (governance Part 1 items describe only unimplemented sub-claims); `AC-001`, `AC-002`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
