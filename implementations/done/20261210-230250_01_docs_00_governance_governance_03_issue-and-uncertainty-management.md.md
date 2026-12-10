## Goal

Reword the `MCP-003` `Related` value in the governance issue inventory into the annotated
document-path form the same file already uses, so `tools/check_issue_inventory_conformance.py`
resolves the field and exits 0 with unchanged checker code (`REQ-001`: reword the `MCP-003`
`Related` value; `REQ-003`: keep every checker and every other entry unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

Single-line edit of one inventory field in one document. No checker, test, workflow, or other
document changes.

## Assumptions
- The entry is re-read immediately before editing: `#### MCP-003` is at
  `docs/00_governance/governance_03_issue-and-uncertainty-management.md:114` and the `Related`
  line at `:126` (re-verified at `4e0f8c807`); the file has churn 65 lines/30d, so line numbers
  can drift and the edit is located by the `#### MCP-003` heading plus the `Related` label, not
  by the recorded line number alone.
- The precedent form is `SHARED-003` `Related` at `:166` (`Approval Record in \`docs/…md\`
  (approved …)`); the Plan's earlier `:179` citation was corrected to `:166` in this cycle and
  the 6 other path-bearing `Related` values are `:106`, `:146`, `:166`, `:186`, `:206`, `:226`.
- `ADR-004` in `:126` is the only `ADR-NNN`-shaped token in any `Related` or `Related NC` value
  in the file (verified by scan), so this single edit is sufficient to clear the checker finding.
- No owner approval is needed for this row: the decision recorded in `MCP-003` itself (the
  registry `failure_category`) stays open and untouched (`REQ-003`).
- `issues/20261210-095717_adrdev001_adr008-known-deviation-drift.md` is open and also edits this
  file, but only the SHARED-005 to SHARED-006 entries and the ADR-008 Known Deviations bullets: no
  overlap with the `MCP-003` entry, so the two edits are compatible and sequencing-only.
- `tools/TOOL_DESCRIPTIONS.md` needs no update: no documented checker behavior changes.

## Design decisions
- Fix the entry, not the checker: the `Related` field spec (`:80`) allows only Known Issue IDs
  and repository-relative document paths, so the entry is what deviates (Plan Design Decision D1).
- Copy the in-file precedent form (`SHARED-003`, `:166`) so the value is annotated, backticked,
  and path-shaped rather than inventing a new notation.

## Alternatives considered
- Narrowing the checker (skip or whitelist `ADR-NNN` tokens): rejected in Plan Design Decision D1
  — it weakens the documented referential-integrity rule and still leaves the entry non-conformant.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Replace the single `Related` field line of the `#### MCP-003` entry (currently `:126`) with the
annotated document-path form; change no other line of the entry and no other entry.

### Method
Before (`:126`):

```markdown
- **Related:** ADR-004 Approval Record (RAG derived-index classification, approved 2026-12-04), `registry/component_mandatoriness.yaml`
```

After:

```markdown
- **Related:** Approval Record in `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` (RAG derived-index classification, approved 2026-12-04), `registry/component_mandatoriness.yaml`
```

### Details
- Keep the entry's other 16 fields byte-identical, including `Source` (`:122`), `Target` (`:125`),
  and the `Recommended Action` line (`:131`), which already cites
  `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:73` and needs no edit.
- Why this clears the finding: the checker splits each `Related`, `Related NC`, and `Target` value
  on `[,\s]+` (`tools/check_issue_inventory_conformance.py:552`) and only looks up tokens matching
  `^[A-Z]+-\d+$` (`:558`). The current value yields the bare token `ADR-004`, which is not an
  inventory heading or placeholder, producing the ERROR at `:576-581`. After the edit every token
  is a word or a backticked path and none matches the ID shape.
- Do not write any approval text, do not change the `failure_category` registry value, and do not
  add or remove a `Needs confirmation` marker (adding one would require
  `tools/check_needs_confirmation_inventory.py` registration).
- No companion test files: `tests/tools/test_check_issue_inventory_conformance.py` is a reference
  (run unchanged), not a modification target.

## Compatibility considerations
- Checker code and its tests are untouched; the checker keeps failing on a genuinely unresolved
  inventory ID, so the negative-fixture behavior is preserved (`REQ-003`).
- Human readers keep both references: the ADR-004 approval record (as an explicit document path)
  and `registry/component_mandatoriness.yaml`.
- `tools/check_known_deviation_sync.py:348` mentions `MCP-003` only as a comment example, not a
  pinned string.

## Security considerations
N/A: documentation field rewording; no credential, path-traversal, or execution surface involved.

## Rollback considerations
N/A: revert the commit — a single-line revert restores the checker's identical error (T-01 mutation check).

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run python tools/check_issue_inventory_conformance.py` | Before: exit 1 with the `MCP-003` error at `:114`; after: exit 0 (`AC-1`, T-01) |
| `uv run python tools/check_known_deviation_sync.py` | exit 0 |
| `uv run python tools/check_needs_confirmation_inventory.py` | exit 0 |
| `uv run pytest tests/tools/test_check_issue_inventory_conformance.py -q` | Green, no test edits |
| `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py "docs/**/*.md"`, `uv run python tools/check_docs_content_policy.py --strict` | exit 0 (this file is a `docs/*.md` target per `rules/tool-gates.md`) |
| the ten blocking checker commands listed in Plan Phase 3 (`.github/workflows/governance-docs-consistency.yml`, excluding the `continue-on-error` duplicate-link step) | each exits 0 (`AC-3`) |
| `uv run python tools/run_validation_gates.py` | all applicable gates Pass |
| Mutation check | reverting this one line restores the identical `MCP-003` error and exit 1 |

## Completion criteria
- `tools/check_issue_inventory_conformance.py` reports no `MCP-003` finding and exits 0.
- The diff is exactly one line: the `MCP-003` `Related` field; both the ADR-004 approval-record
  reference and the registry path are still present and the ADR path exists in the repository.
- The named test file passes without edits, and each validation command above has a recorded exit code.

## Out of Scope
- The ADR-008 size ceiling (procedure `20261210-230250_02`, `REQ-002`).
- `tools/check_issue_inventory_conformance.py` and its tests, `tools/check_docs_structure.py`, and
  any other checker (`REQ-003`).
- The `MCP-003` decision itself (`failure_category`), the informational duplicate-link step of the
  governance workflow, and the already-landed ci003 install steps.
- Push, CI confirmation, and the full workflow command-list reproduction (Plan Phase 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the `MCP-003` `Related` line per Procedure/Method/Details | Completed | 20261211-025319 | 20261211-025319 | Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md. Located by the '#### MCP-003' heading plus the Related label rather than the recorded line number. The Related value is replaced by the annotated document-path form the file already uses for SHARED-003: 'Approval Record in docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md (RAG derived-index classification, approved 2026-12-04), registry/component_mandatoriness.yaml'. Single-line edit; every other field of the entry and every other entry are byte-identical. |
| 2 | Run the documentation checkers (`check_issue_inventory_conformance.py`, `check_known_deviation_sync.py`, `check_needs_confirmation_inventory.py`, `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`) and the named pytest file | Completed | 20261211-025319 | 20261211-025319 | Exit codes: check_issue_inventory_conformance 0 ('All conformance checks passed'), check_known_deviation_sync 0, check_needs_confirmation_inventory 0, check_docs_quality 0, check_docs_structure 0, check_docs_content_policy 0 with --strict. pytest tests/tools/test_check_issue_inventory_conformance.py: 43 passed, no test edits. Before state was exit 1 with 'MCP-003: Related -> ADR-004 unresolved', which the checker reports as a finding against this file; recorded as the pre-change baseline. |
| 3 | Run the validation gates (`tools/run_validation_gates.py`) and the T-01 mutation check | Completed | 20261211-025319 | 20261211-025319 | Mutation check: writing the original single-line form back restores the identical finding and exit 1, then the edited form is restored and the checker exits 0. Plan Phase 3 battery, the ten blocking commands of .github/workflows/governance-docs-consistency.yml in order, each exit 0: check_needs_confirmation_inventory, check_issue_inventory_conformance, -m tools.check_known_deviation_sync, check_dependency_graph_cycles, check_canonical_source_conflicts, check_canonical_document_prose, check_docs_structure, the --schema variant, check_auto_check_inventory, check_docs_content_policy --strict. run_validation_gates fast: every applicable gate Pass. Deviation: check_docs_consistency.py has no governance domain, so the cross-domain check ran as --domain overview (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: this document is the only docs target and its Validation plan covers the docs checkers. |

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
- **Requirement ID**: `REQ-001` (reword the `MCP-003` `Related` value), `REQ-003` (checkers and protected content unchanged), `REQ-004` (verify with the workflow's blocking commands)
- **Source issue**: `issues/20261210-094739_ci004_governance-docs-content-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-222918_ci004_governance-docs-content-failures.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-230250
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
