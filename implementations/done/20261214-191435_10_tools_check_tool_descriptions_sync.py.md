## Goal

- Add the verb to the naming allow-list in `tools/check_tool_descriptions_sync.py` so the Plan's new public tool
  `tools/select_cycle_tests.py` passes the rule the checker enforces (Plan
  `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md` row 10, Phase 3, amendment 2026-12-14, class
  fallout; `REQ-006`, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- Plan row 10, added by the plan amendment on 2026-12-14 after the live check showed the tool name fails the rule:
  the verb set at `tools/check_tool_descriptions_sync.py:46-53` has no such verb.
- One verb token added; the weak-verb dictionary and its prose count are not touched.

## Assumptions
- Owner confirmation on 2026-12-14 selected the allow-list addition over a `WEAK_VERB_TOOLS` exception entry or a
  tool rename, because the verb is semantically strong for a scope-selection tool and the allow-list is the smaller
  change.
- The Plan's Tests cell for this row is `N/A: no test change needed, the verb set is not pinned by a node`; the
  verb nodes pass on a sample name, not on the set's contents, so no node changes.
- Churn and blast radius for this file were recorded as Low in the amendment's affected-area row.

## Design decisions
- Add the verb to the allow-list rather than an exception entry with a reason, because the exception path is for
  weak verbs, and `select` describes the tool's actual job (owner-confirmed, 2026-12-14).
- Keep the verb tokens in the existing sorted-word form so the set stays one string per line as written.

## Alternatives considered
- `WEAK_VERB_TOOLS` entry with a reason — rejected by the owner: it records the verb as weak, which it is not.
- Renaming the tool to an allowed verb — rejected: the frozen row names the file, and the rename would move the
  plan, the issue call site, and the inventory row for no behavioral gain.
- Adding a test pinning the new verb — rejected: the existing nodes pin the mechanism, not the membership, and the
  Plan's Tests cell says no test change is needed.

## Implementation
### Target file
`tools/check_tool_descriptions_sync.py`

### Procedure
- Phase 3 of the Plan, the amendment bullet.

### Method
- Add the verb to the allow-list at `tools/check_tool_descriptions_sync.py:46-53`, keeping the word-list form.

### Details
- The change must not move any existing tool out of the weak-verb path: the weak-verb gate reports an entry whose
  verb is allowed, so adding a verb that no `WEAK_VERB_TOOLS` key uses cannot create that finding.

## Compatibility considerations
- `tests/tools/test_check_tool_descriptions_sync.py` needs no edit: the node at `tests/tools/test_check_tool_descriptions_sync.py:52`
  passes an unknown verb through the rule, and `test_the_weak_verb_prose_count_matches_the_dict` at `:95` reads the
  dictionary, not the allow-list.
- The tool's inventory row is row 3's scope; the inventory gate passes only after both this row and that row land,
  which is the condition recorded in the blocker log of row 1's and row 3's documents.
- Documentation impact: N/A, no `docs/*.md` change; the tool's own row already exists.

## Security considerations
- N/A: a static word set in a checker.

## Rollback considerations
- Remove the verb; the naming rule returns to HEAD and the tool name fails it again, which is the state the
  amendment recorded as the reason for the change.

## Validation plan
- `uv run pytest tests/tools/test_check_tool_descriptions_sync.py -q -p no:randomly` exits 0 with no node changed
  (Plan, Tests cell).
- `uv run python tools/check_tool_descriptions_sync.py` exits 0 once the tool file and row 3's inventory row exist
  (T-004, AC-6).
- Gates for the changed file: `uv run ruff format --check`, `uv run ruff check`,
  `uv run mypy --no-namespace-packages` (T-004).

## Completion criteria
- The verb is in the allow-list, the checker's own suite is green unchanged, and the inventory gate passes with
  the new tool present (AC-6).

## Out of Scope
- The tool itself (row 1), its tests (row 2), the inventory row (row 3), the instruction files (rows 4 to 7),
  `rules/toolchain.md` (row 8), and the baseline file (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 3 amendment: the verb added to the allow-list | Completed | — | — | REQ-006 verb inserted in the sorted word-list form at line 49, between scan and set; no existing tool moved out of the weak-verb path, because no WEAK_VERB_TOOLS key uses this verb |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A per the Plan's Tests cell |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | T-004 ruff format --check, ruff check, mypy clean on the changed file; tests/tools/test_check_tool_descriptions_sync.py 9 nodes green unchanged; the inventory gate is green only with row 3's row and row 1's tool file present, so it passed on the combined state |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The tool name fails the naming rule until this verb is added | Yes (owner confirmed, 2026-12-14) | 2026-12-14 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (the inventory gate green with the new tool's name)
- **Source issue**: `issues/20261213-200827_testsel001_impact-selected-cycle-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261214-072327_testsel001_impact-selected-cycle-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191435
- **Related target files**: `tools/check_tool_descriptions_sync.py`
