## Goal

Name the new contract home in `docs/40_shared/shared_01_overview.md` (Plan REQ-006, row 8), so
the episodic value leaf is discoverable the same way the precedent leaves are.

## Scope

**Release unit**: Pins and contract-home documentation

Modify `docs/40_shared/shared_01_overview.md` only.

## Assumptions

- The page is in the `shared` domain and is already covered by the `docs/00_index.md` task-scope
  row for shared infrastructure (`:126`), so no index row change is needed.
- The precedent paragraphs are the embedding contract at `:89` and the capacity vocabulary at
  `:91`; the new paragraph goes beside them in the same one-claim-per-paragraph shape.
- Documentation prose is written in English (repo convention).

## Design decisions

- State the home and what it owns (the three value sets, the expiring subset, the default state)
  and where the pins live (`tests/db`), matching the wording style of `:89`; no line numbers in
  the prose.
- Keep the import-layer reason in the sentence, as the precedent does: `shared` is the leaf both
  `db` and `agent` may import, which is why the vocabularies could not live in `agent`.

## Alternatives considered

- Adding a `skills/DESIGN.md` Shared Vocabulary row (Plan Out-of-Scope: that section holds skill
  terminology, not module names — the precedent leaf is not listed there either).
- Regenerating `docs/23_agent/agent_11_04_memory-module-reference-generated.md:46` (not needed:
  the enum class docstrings are unchanged by Plan row 5).

## Implementation

### Target file
`docs/40_shared/shared_01_overview.md`

### Procedure

1. Add one paragraph naming `shared/episodic_values.py` as the episodic vocabulary contract home
   after the `capacity_metrics` paragraph (`:91`).

### Method

Prose addition only; Front Matter, Keywords, and `Related Documents` sections are unchanged.

### Details

- The claim must match the implementation exactly: the leaf owns
  `EVENT_TYPE_VALUES`, `RESOLUTION_STATE_VALUES`, `RELATION_TYPE_VALUES`,
  `EXPIRING_RESOLUTION_STATES`, and `RESOLUTION_STATE_DEFAULT`, and the pins live in
  `tests/db/test_session_consistency.py` and `tests/db/test_episodic_retention.py`.
- The prose asserts the pins exist, so this document is only complete after Plan rows 6-7 land;
  do not write the sentence before the tests exist.

## Compatibility considerations

- No other page references this page's claims, so the cross-check has no downstream wording to
  reconcile.

## Security considerations

N/A: documentation prose.

## Rollback considerations

Remove the added paragraph.

## Validation plan

- Gates per `rules/tool-gates.md` (`:19`, `:24`):
  `uv run python tools/check_docs_structure.py docs/40_shared/shared_01_overview.md` and
  `uv run python tools/check_docs_consistency.py --domain shared`.
- `uv run python tools/run_validation_gates.py` after the edit (the tool reports the applicable
  rows); run `git add -N` for the file if it is untracked.
- Full suite: `uv run pytest` (the pins the prose claims must be green).

## Completion criteria

- The page names the contract home and the pin location, and both gates report no issue.

## Out of Scope

- `skills/DESIGN.md` Shared Vocabulary rows (Plan Out-of-Scope).
- The generated enum table in `docs/23_agent/` (no regeneration required).
- `docs/41_db/db_01*` and `db_04*` prose (not a Plan target row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | One paragraph added after the capacity_metrics paragraph; names the home, what it owns, the import-layer reason, and both pin files; Front Matter/Keywords/Related Documents unchanged |
| 2 | Add or update tests per Validation plan | N/A | — | — | docs-only row, no test target row |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | check_docs_structure Pass, check_docs_consistency --domain shared Pass, run_validation_gates Pass (file tracked, no `git add -N` needed); the pins the prose claims are green in the end-of-batch full suite with diff-cover Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: REQ-006
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `docs/40_shared/shared_01_overview.md`
