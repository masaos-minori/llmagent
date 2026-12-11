## Goal
Add the generation-side slug fixtures that pin the canonical Issue slug shape, so they fail now and pass only after the shared rule module and its generator wiring land (REQ-001 caps the slug at four words, REQ-002 refuses an empty slug, REQ-006 requires a failing fixture per new behavior).

## Scope
**Release unit**: generation-slug

Fixtures in `tests/tools/test_generate_workitem.py` only.

## Assumptions
- The module drives generation through `gw.main(argv)` and asserts on the filename created in the monkeypatched `workitem_dirs` tree, with `fixed_timestamp` freezing `datetime.now()`; the new fixtures follow that pattern (see the `_case` helper at lines 139-146).
- The module's 9 timestamped fixture names already satisfy the canonical shape, so no existing assertion changes (measured in Plan Step 3).
- The existing refusal fixtures (lines 349-353) cover plan-slug derivation from an Issue filename, not title normalization; they stay as they are.
- The new shared rule module does not exist while this Phase runs, so no fixture imports it.

## Design decisions
- Assert behavior through `gw.main()` and the resulting filename only: a Phase 1 fixture that imported the not-yet-created shared module would raise at collection time and take the whole module down instead of failing one test.
- Assert the exact expected filename, not only a regex match: the expected slug encodes both the separator mapping and the four-word cap, so a partial implementation cannot pass.
- Cover the shared-rule drift (REQ-003) by comparing the generated slug with the slug shapes `tools/generate_issue_batch.py` already accepts, through filenames rather than by importing the batch tool's regex.

## Alternatives considered
N/A: the Plan fixed the fixture set (Plan `## Tests`, REQ-001 and REQ-002 row).

## Implementation
### Target file
`tests/tools/test_generate_workitem.py`

### Procedure
1. Add a parametrized class (or a set of tests) exercising `gw.main(["--kind", "issue", ...])` with three titles, using the `workitem_dirs` and `fixed_timestamp` fixtures.
2. Punctuation title `Fix the 0.05 gap, now!`: assert exit code 0 and the filename `{timestamp}_ts002_fix-the-0-05.md` (words `fix`, `the`, `0`, `05` — the rest truncated).
3. Six-word title `Gate the audit export behind reviews`: assert the filename `{timestamp}_ts002_gate-the-audit-export.md` (first four words only).
4. Title with no ASCII word (for example `タイトルのみ日本語`): assert `gw.main` returns 1, the error names the slug rule, and no file appears in the issues directory.
5. Drift fixture (REQ-003): for a title whose normalized slug equals a slug shape the batch path accepts, assert the generated slug has at most four words and only `[a-z0-9]` runs joined by `-`, the shape `tools/generate_issue_batch.py`'s `_SLUG_RE` (line 57) enforces.
6. Keep every existing fixture and assertion unchanged (REQ-006).

### Method
- Titles are passed as `--title` values; assertions are on `gw.main`'s return code, `capsys` stderr content, and the single `*.md` file globbed from the monkeypatched issues directory.
- Expected slugs: `fix-the-0-05`, `gate-the-audit-export`.

### Details
- Fixture 1 and fixture 2 currently produce `fix-the-0.05-gap,-now!.md` and a six-word slug through `slugify_title` (`tools/generate_workitem.py` lines 171-173), so both fail before Phase 2 and Phase 3 land.
- Fixture 3 currently writes a file, so it fails until the Phase 3 refusal lands.
- Use an Issue id with a letter (`ts002`) so the fixture filenames parse as `{timestamp}_{id}_{slug}` and stay consistent with the checker-side fixtures in procedure 04.

## Compatibility considerations
- Fixtures assert the contract the Plan fixes; they do not change the CLI flags or the `issue_output_path` signature (procedure 03 keeps them).
- No fixture asserts the behavior of `tools/generate_issue_batch.py` or `tools/generate_repeated_procedures.py`; both stay untouched (Plan Reference Files).

## Security considerations
N/A: test fixtures over titles and filenames only.

## Rollback considerations
N/A: revert the commit; the fixtures are additive and no existing fixture is edited.

## Validation plan
`uv run pytest tests/tools/test_generate_workitem.py -q` (expected red until the generation-slug unit completes); `uv run python tools/check_workitem_structure.py --file implementations/20261211-173605_01_tests_tools_test_generate_workitem.py.md`.

## Completion criteria
- The three title fixtures and the drift fixture exist and assert the exact filenames or the refusal (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`).
- Each new fixture fails against the pre-change generator and passes after procedures 02 and 03 land (`AC-1`, `AC-2`, `AC-6`).
- `uv run pytest tests/tools/ -q` reports no failure in the untouched fixtures of this module.

## Out of Scope
- `tools/generate_workitem.py`, `tools/_workitem_slug_rules.py` (procedures 03 and 02).
- `tests/tools/test_generate_issue_batch.py` and `tests/tools/test_generate_repeated_procedures.py` (reference only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the three title fixtures (punctuation, six-word, no ASCII word) | Completed | 20261211-180125 | 20261211-180233 | Files: tests/tools/test_generate_workitem.py |
| 2 | Add the shared-rule drift fixture for the accepted slug shape | Completed | 20261211-180125 | 20261211-180233 | Files: tests/tools/test_generate_workitem.py |
| 3 | Run `uv run pytest tests/tools/test_generate_workitem.py -q` and record the expected failure until the unit completes | Completed | 20261211-180829 | 20261211-182100 | ruff+gates Pass; targeted run (testmon): 4 failed / 6718 passed; the 4 failures are the new fixtures, an allowed red state attributable to normalize_issue_slug (procedure 02) and the slugify_title wiring (procedure 03) after unit wiring: uv run pytest tests/tools/test_generate_workitem.py -q = 50 passed (4 T7 fixtures green) |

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
- **Requirement ID**: `REQ-001` (canonical slug shape), `REQ-002` (refuse an empty slug), `REQ-006` (failing fixture per behavior)
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-171702_toolslug001_validate-issue-filename-slugs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-173605
- **Related target files**: `tests/tools/test_generate_workitem.py`
