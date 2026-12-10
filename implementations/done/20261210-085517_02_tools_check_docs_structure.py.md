## Goal

Make `tools/check_docs_structure.py` describe itself correctly: the module docstring's usage example must point at a glob that matches files that exist, and the `--schema` help text must state that Front Matter schema validation is on by default (`REQ-003`; `AC-001`, `AC-003`).

## Scope
**Release unit**: N/A: not part of a release unit

One file: `tools/check_docs_structure.py`. Two documentation surfaces inside it: the module docstring usage block and the `--schema` argument help text. No checker behavior changes.

## Assumptions

- Verified 20261210: `tools/check_docs_structure.py` line 10 shows `uv run python tools/check_docs_structure.py docs/05_agent_*.md --area agent`, and no path matches `docs/05_agent_*.md`; the Agent chapters live in `docs/23_agent/` (for example `agent_09_01_data-layer-session-db.md`), which the `--area agent` pairing in the same example is meant to demonstrate.
- Verified 20261210: `tools/check_docs_structure.py` lines 424-432 promise "Omit entirely to skip schema validation (default - existing behavior unchanged)" while lines 461-463 take the `else` branch (`# Default-on: use the canonical schema when no --schema argument is passed`) and call `load_front_matter_schema(None)`.
- Verified 20261210: `tools/_front_matter_schema.py` line 60 `load_front_matter_schema` returns a schema object for a `None` path (the canonical `schemas/doc_front_matter.json`), never `None`, so a run with no `--schema` argument validates Front Matter exactly like an explicit `--schema schemas/doc_front_matter.json` run; the default-on branch was introduced in commit `b88b11626` (2026-09-26), which is why the 2026-12-08 issue triage recorded the gap as not reproduced.
- Verified 20261210: `uv run python tools/check_docs_structure.py docs/23_agent/*.md --area agent` exits 0, so the replacement example is runnable and does not inherit the size-ceiling failure described in the Plan's Blocker Log.
- Verified 20261210: `.github/workflows/governance-docs-consistency.yml` runs the checker both with no `--schema` argument and with `--schema schemas/doc_front_matter.json` (lines 95 and 100), so CI already validates the schema twice; only the text changes here.

## Design decisions

- Fix the text, not the behavior. The frozen row authorizes correcting the help text; making the flag opt-out again would change what CI enforces, and a behavior-changing row needs owner approval before it can be edited.
- Describe the three accepted forms positively (path, bare flag, omitted) instead of describing an "off" mode that no longer exists: omitted and bare-flag both mean the canonical schema, a path means that file.
- Keep `nargs="?"`, `const="__default__"` and `default=None` unchanged. The argument plumbing is correct; only its documentation is stale, and removing the sentinel would change the parsing contract that `tests/tools/test_check_docs_structure.py` exercises.
- Use a glob in the docstring example that matches real files and keeps the `--area agent` demonstration, rather than deleting the example line.

## Alternatives considered

- Add a `--no-schema` escape hatch so the help text's promise becomes achievable: rejected, it changes the CLI contract and CI usage in a file whose row authorizes a documentation fix only; recorded as a follow-up option for the owner.
- Point the docstring at the `docs/**/*.md` default and drop the `--area` line: rejected, the `--area` pairing is the part of the example a reader cannot guess from `--help`, and a default-only example teaches nothing.

## Implementation
### Target file
`tools/check_docs_structure.py`

### Procedure
- Rewrite the usage block at lines 8-12: keep the default-glob line, replace `docs/05_agent_*.md` with `docs/23_agent/agent_09_*.md`, and keep the third example line unchanged.
- Rewrite the `--schema` help string at lines 424-432 to: validate Front Matter against a JSON Schema file (required fields, `area`/`status` enums); a path uses that file; the flag with no value uses the canonical `schemas/doc_front_matter.json`; omitting the flag also validates against the canonical schema, because schema validation is on by default.
- State the default explicitly in the same sentence rather than in a trailing aside, so `--help` output and the docstring agree.
- Leave the `else` branch at lines 461-463, the `--check-duplicates` argument and every check function untouched.

### Method
- Two string edits in one file. After editing, confirm the file still parses and `--help` renders the new text.
- Run the checker on the Memory-area pages with and without `--schema` and confirm identical output, which is the observable proof that the new text describes the actual behavior.

### Details
- The stale wording at `docs/00_governance/governance_04_documentation-checks.md` line 153 repeats the same "Opt-in" promise; that file is a Reference File of this Plan, so the fix is reported as a follow-up finding rather than edited here.
- `tests/tools/test_check_docs_structure.py` line 7 carries a default-behavior claim about the same flag; it is not a target row, and the Plan step 4 report names it as a follow-up finding.
- The docstring's second example line keeps `--schema schemas/doc_front_matter.json` even though the flag is now redundant for that file: it documents the explicit form, which is what CI uses.

## Compatibility considerations

- No behavior change: exit codes, check set and CI steps are unaffected, so no other tool or documentation file must change. `tools/TOOL_DESCRIPTIONS.md` line 122 describes the checker as "Validate structural conventions of `docs/*.md`", which stays accurate; only the `check_docs_consistency.py` row (Plan row 4) changes.
- CI runs the checker bare and with an explicit `--schema` (workflow lines 95 and 100). After this change the redundancy is visible in the help text; removing one step is a workflow edit outside this Plan and is reported, not done.

## Security considerations

- N/A: documentation-only change inside a checker that reads `docs/` and a JSON Schema file and writes nothing.

## Rollback considerations

- Revert this file alone (`git checkout -- tools/check_docs_structure.py`); no generated artifact, test or CI step depends on the corrected strings.

## Validation plan

- `uv run python tools/check_docs_structure.py --help` prints the corrected text and exits 0.
- `uv run python tools/check_docs_structure.py docs/23_agent/agent_09_*.md --area agent` exits 0, proving the docstring example matches files.
- `uv run python tools/check_docs_structure.py docs/23_agent/*.md --area agent` and the same command with `--schema schemas/doc_front_matter.json` produce identical output.
- `uv run pytest tests/tools/test_check_docs_structure.py` exits 0; `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit -c pyproject.toml -q` on the file report no findings; `uv run python tools/check_tool_descriptions_sync.py` exits 0.

## Completion criteria

- No string in the file claims that omitting `--schema` skips schema validation, and the help text states that the omitted form uses the canonical schema.
- Every glob in the module docstring matches at least one file in the repository.
- The with-`--schema` and without-`--schema` runs are byte-identical for the Memory-area pages, and all cited commands exit 0 with their exit codes recorded.

## Out of Scope

- Any change to argument behavior, including a `--no-schema` flag, and any change to the check set.
- `docs/00_governance/governance_04_documentation-checks.md` line 153 and `tests/tools/test_check_docs_structure.py` line 7, both reported as follow-up findings.
- The size-ceiling breach of `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` and its entry in `tools/_docs_size_exceptions.py` (Plan Blocker Log, step 4).
- `tools/TOOL_DESCRIPTIONS.md` (Plan row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the usage block and the `--schema` help text | Completed | 20261210-125121 | 20261210-125121 | usage glob now docs/23_agent/agent_09_*.md, help text states default-on validation |
| 2 | Confirm no test asserts the old promise; record any that does as a follow-up finding | Completed | 20261210-125121 | 20261210-125121 | no test asserts the old promise; the `tests/tools/test_check_docs_structure.py` docstring wording is the follow-up finding (its existing test already pins default-on) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-125121 | 20261210-125121 | --help exit 0, agent_09 glob run exit 0, with and without --schema byte-identical, 82 tests passed, ruff/mypy/bandit clean, check_tool_descriptions_sync exit 0 |
| 4 | Report the follow-up findings this file surfaces | Completed | 20261210-132847 | 20261210-132847 | 82 tests pass in the structure test files; --help exit 0; docs/23_agent/agent_09_*.md --area agent exit 0; output identical with and without --schema; check_tool_descriptions_sync exit 0; batch end: full suite and diff-cover gates pass |

### Verification Findings
- (confirmed) dependency gate 20261210-122718: the Plan is `Ready` and not `Gated`; structure and stale-reference checks pass for this document.
- (confirmed) the docstring example at `tools/check_docs_structure.py` line 11 cites `docs/05_agent_*.md` and no `docs/05_*` path exists in the tree (the Agent chapter lives in `docs/23_agent/`), so the glob matches no file; reproduces the stale-usage half of `AC-003`. The line 12 globs `docs/*.md` and `docs/10_adr/*.md` both match, so line 11 is the only stale glob.
- (confirmed) the `--schema` help string at lines 424-432 ends "Omit entirely to skip schema validation (default — existing behavior unchanged)" while lines 461-463 run `load_front_matter_schema(None)` when the flag is absent; reproduces the contradicting-help-text half of `AC-003`.
- (confirmed) `tools/TOOL_DESCRIPTIONS.md` line 304 carries the matching false claim, "it is disabled by default and does not affect existing behavior"; that row is Plan row 4's edit target and is not touched here.
- (confirmed) `docs/00_governance/governance_04_documentation-checks.md` line 153 ("Opt-in `--schema <file>`") and `tests/tools/test_check_docs_structure.py` line 7 ("that new, opt-in behavior") repeat the same stale promise; both are Reference Files of the Plan, so they stay follow-up findings.
- (confirmed) `.github/workflows/governance-docs-consistency.yml` lines 95 and 100 run the checker bare and with an explicit `--schema schemas/doc_front_matter.json`: after this change the second step is visibly redundant, and removing it is a workflow edit outside the frozen target table, so it is reported, not done.
- (confirmed) the size-ceiling breach the Plan records is live: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` is 68132 bytes against the 66597 ceiling at `tools/_docs_size_exceptions.py` line 24, so this row validates with the `--area agent` runs as the Plan Blocker Log step 4 prescribes.
- (confirmed) evidence-freshness pass 20261210-122718 reports five changed Reference Files (`docs/00_governance/governance_04_documentation-checks.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `tests/tools/test_check_docs_structure.py`, `tools/TOOL_DESCRIPTIONS.md`, `tools/_docs_size_exceptions.py`) against revision `affcbd475c83`; re-reading them confirms the cited behavior and line references.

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261207-160244_memc006_memory-docs-gate-regen.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110540_memc006_memory-docs-gate-regen.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-085517
- **Related target files**: `tools/check_docs_structure.py`
