## Goal

- State in `governance_04_documentation-checks.md` that each docs checker workflow installs its third-party dependencies before its first checker step (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one added sentence in `docs/00_governance/governance_04_documentation-checks.md`, next to the sentence "CI runs the check once per domain." (`:60`).
- Out of scope: every other section of that document; `rules/tool-gates.md` and `tools/TOOL_DESCRIPTIONS.md` (not changed per the Plan's Documentation Impact); the workflow files themselves, each covered by its own procedure document.

## Assumptions

- Re-verified in this cycle (Step 3a): the sentence "CI runs the check once per domain." is at `docs/00_governance/governance_04_documentation-checks.md:60`, in the paragraph that lists the domains and their checks, so the statement belongs in that paragraph rather than in the per-domain list.
- Re-verified in this cycle: `uv run python tools/check_auto_check_inventory.py` exits 0 before the edit, so the added sentence must not break it — it describes where a check is enforced, which is what that tool reads.
- Re-verified in this cycle: the freshness check reports `tools/check_docs_structure.py` and `tools/TOOL_DESCRIPTIONS.md` changed since the Plan's `Evidence revision`. The size-limit check `check_docs_structure.py` performs still applies: `governance_04_documentation-checks.md` is 34838 bytes against the 66597 byte limit, so the added sentence stays under the headroom. `TOOL_DESCRIPTIONS.md` is out of scope here and no tool is added, so its drift is not this procedure's.
- The statement names the rule, not the ten file names: the document is the place that records where each check is enforced, and each workflow stays self-contained, so a future chain dependency is fixed in the failing workflow (Plan Risk).

## Design decisions

- One sentence in the existing paragraph, no new section or heading: the document's existing structure already covers per-domain enforcement, and a new `## ` heading would change the document's required-section shape checked by `tools/check_docs_structure.py`.

## Alternatives considered

- `N/A: documentation-only change, one sentence.`

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure

1. Insert the statement after the sentence "CI runs the check once per domain." at `:60`.

### Method

- The added sentence: `Each docs checker workflow installs its third-party dependencies before its first checker step, because the checker chain imports them through `tools/_docs_markdown.py` (`PyYAML>=6.0`; `orjson>=3.10` is additionally required by the governance chain, whose checks run in `governance-docs-consistency.yml`).`

### Details

- No count, inventory row, or generated block is touched; the document's size limit is checked by `tools/check_docs_structure.py`, and the added sentence is under the document's remaining headroom.
- The statement is true only after the workflow changes land, so the doc edit and the workflow edits belong in the same commit.

## Compatibility considerations

- `tools/check_auto_check_inventory.py` must still pass after the edit; it reads this document for documented auto-checks.

## Security considerations

- `N/A: documentation-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Auto-check inventory | `uv run python tools/check_auto_check_inventory.py` | pass |
| Docs gates | `uv run python tools/run_validation_gates.py --full` | pass for the changed doc |

## Completion criteria

- The document carries the statement next to the per-domain CI sentence, and the docs gates for the changed document pass (AC-3).

## Out of Scope

- No workflow file is modified here; the install steps are the ten workflow rows' own documents.
- The two content findings reported by `check_issue_inventory_conformance.py` and `check_docs_structure.py` are not fixed here (Plan Risks, tracked separately).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the install statement after the per-domain CI sentence at `:60` | Completed | 20261210-223415 | 20261210-223415 | Files: docs/00_governance/governance_04_documentation-checks.md |
| 2 | Run `uv run python tools/check_auto_check_inventory.py` and `uv run python tools/run_validation_gates.py --full` | Completed | 20261210-223426 | 20261210-223426 | documentation-only case: run_validation_gates.py passes; check_auto_check_inventory.py exits 0 after the edit; end-of-batch full suite: 19019 passed / 5 failed / 2 skipped in 355.97s; 4 failures are the out-of-scope untracked leftover tests/tools/test_legacy_memory_surface_inventory.py (its module was deleted by 2870790e4, user decision: report only), 1 is flaky (tests/audit_store/test_writer_server.py::TestCapacityState, passes serially); diff-cover N/A (no source file changed); targeted tests: testmon selected 59, 55 passed, 4 out-of-scope failures |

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
- **Requirement ID**: `REQ-004` (state the CI install rule)
- **Source issue**: issues/20261210-071734_ci003_docs-workflows-missing-pyyaml.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-092354_ci003_docs-workflows-missing-pyyaml.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-192823
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
