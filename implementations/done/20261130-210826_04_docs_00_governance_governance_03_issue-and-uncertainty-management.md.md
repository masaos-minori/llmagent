## Goal

Close MCP-005 by removing its Part 1 entry (REQ-006, closing the known-issue record): Part 1 keeps no closed-status item, so a recorded resolution removes the entry, and the durable record of the decision stays in ADR-012's Approval Record.

## Scope
**Release unit**: decision record with its derived outputs

Plan row 4, Phase 2. Land in the same commit as procedure 03, which removes the ADR bullet that cites the same ID.

## Assumptions
- The removal is the whole entry: the `#### MCP-005` heading and its 17 fields, at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:174-193`; nothing is moved to another Part. The entry holds 17 `- **Field:**` bullets (measured 2026-12-01), so removing it leaves no entry with a short field count.
- Part 1 has no closing ID list, so `check_issue_inventory_conformance.py` has no closing-summary field to update (`check_closing_summary` returns nothing when no closing line exists).
- The file is 42172 B and its recorded value in `tools/_docs_size_exceptions.py` is 42172 at `:178` (corrected 2026-12-01 at HEAD `3f637170d`; the 38712 B / 41548 B figures and the `:168` anchor are the state at HEAD `6836c63a2`, before the `SHARED-003` entry grew the ledger). The table value is read as a ceiling (`limit = SIZE_EXCEPTIONS.get(path.name, MAX_SIZE)`, `tools/check_docs_structure.py:81`), so removing this entry leaves the file below its recorded value and no size action is needed here.
- Pre-existing finding, not caused by this procedure: `check_issue_inventory_conformance.py` reports one error at `:664`
  (`AAL-042: expected 6 fields, found 7`), owned by `plans/20261130-212536_govdocs004_aal-042-field-count.md`. The
  validation step below must be read as "no new finding", not as a clean run.
- `tools/_docs_size_exceptions.py:152-154` (recorded as `:147` at HEAD `6836c63a2`, moved by commit `01543a92a`) still names MCP-005 inside a dated historical re-acceptance comment and stays as written; no checker resolves a known-issue ID outside `docs/`.

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: the MCP-005 entry spans `:174-193` (`#### MCP-005` at `:174`, 17 `- **Field:**` bullets, `Status:
  open` at `:178`, blank separator `:193`, next entry `#### SHARED-003` at `:194`); the 17-field sentence at `:51` and the
  Part 1 removal rule at `:59-60` apply to the remaining entries.
- Part 1 carries no closing summary line (`grep -n "Closing" docs/00_governance/governance_03_issue-and-uncertainty-management.md`
  is empty), so `check_closing_summary()` (`:369`) returns nothing here, as this procedure assumes.
- Two corrections, recorded above: the size figures and the entry point that `check_issue_inventory_conformance.py`
  actually implements, plus the pre-existing `AAL-042` finding at `:664`.
- Gate direction that matters: `check_known_deviation_sync.py` check 4 is an ERROR for any `docs/` citation of an ID with
  no ledger entry, so the ADR bullet removal (procedure 03) must land in the same commit as this removal. The test
  docstring citation is not gate-visible, which is why procedure 02 removes it for consistency.
- Executed 2026-12-01: the entry (`:174-193`) is deleted; the file is now 40089 B / 704 lines, below its recorded ceiling,
  and `grep -rn "MCP-005" docs/` is empty. `check_issue_inventory_conformance.py` still reports only the pre-existing
  `AAL-042` error, now at `:644` because the deletion shifted the ledger up by 20 lines; `check_known_deviation_sync.py`,
  `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py` (unchanged pre-existing `22_mcp`
  warning), `check_needs_confirmation_inventory.py`, and `check_docs_japanese.py` report no finding.

## Design decisions
- No replacement pointer is left in Part 1: the governance policy treats historical content removal as a separate later change, and a removed entry is not re-added as a stub.

## Alternatives considered
N/A: the Plan's AC-5 decides this; Part 1 has no status that could hold a resolved entry.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Delete the MCP-005 entry (`:174-193`) from Part 1, including its heading.

### Method
N/A: deletion only; neighbouring entries keep their order. Corrected 2026-12-01 at HEAD `3f637170d`: entry order is not
a rule `check_issue_inventory_conformance.py` reads — it implements vocabulary (`:182`), status values (`:264`),
template field count (`:317`), orphaned bullets (`:346`), closing summary (`:369`), and referential integrity (`:449`).
Keeping the order is the file's formatting convention, not a checker requirement.

### Details
- Do not renumber or reformat the surrounding entries; the 17-field sentence (`:51`) and the Part 1 rule (`:59-60`) apply to the remaining entries unchanged.

## Compatibility considerations
This is the highest-churn documentation file; the known-deviation sync and the inventory conformance check read it, so the matching ADR edit must be in the same change.

## Security considerations
N/A: inventory entry removal.

## Rollback considerations
N/A: revert the commit — revert together with procedure 03 to avoid a sync failure between them.

## Validation plan
- `uv run python tools/check_issue_inventory_conformance.py` — MCP-005 absent, field count and heading order pass.
- `uv run python tools/check_known_deviation_sync.py` — no ADR cites a removed ID.
- `rules/tool-gates.md` docs rows (`check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_japanese.py`).

## Completion criteria
MCP-005 no longer appears in Part 1, no remaining `docs/` file cites it, and the inventory and sync checks pass.

## Out of Scope
No other Part 1, Part 5, or Needs Confirmation entry changes; no edit of the ADR bullet (procedure 03) or of the historical comment in `tools/_docs_size_exceptions.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the MCP-005 entry from Part 1 | Completed | — | — |  |
| 2 | Run the inventory and sync checkers | Completed | — | — | no new finding; only the pre-existing AAL-042 error remains, shifted to :644 by the deletion |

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
- **Requirement ID**: `REQ-006` (close the MCP-005 record by removing the Part 1 entry)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
