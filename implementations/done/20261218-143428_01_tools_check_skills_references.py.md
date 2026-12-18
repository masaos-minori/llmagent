## Goal
- `REQ-001`: report, for each `skills/{skill}/quickref.md`, `card-unknown-tool`, `card-tool-not-in-workflow`, and `card-too-large` as ERROR findings from `collect_issues`; a clean card yields none.

## Scope
**Release unit**: card-rules-and-cards

- In scope: the module docstring, the constants, one public function `find_card_issues` (new) with one private helper, the card collection in `collect_issues`, and the companion test file below.
- Not in scope: `find_wrong_file_citations` rules, `_REF_PATH_RE`, the CLI options, the gate definition, the pre-commit hook.

## Assumptions
- `collect_issues` (line 220) is the one entry the gate, the pre-commit hook (`python -m tools.check_skills_references`), and the real-tree test call; adding the rule there needs no wiring elsewhere.
- `skills/**/*.md` is already in `_SOURCE_GLOBS`, so a card is scanned by the two existing rules (`dangling-reference`, `wrong-file-citation`) without a change.
- The three cards of documents 03-05 must exist before the real-tree test passes: the unit tests use synthetic inputs and pass first (release unit).

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` reports nothing cited changed after the Plan was re-recorded at revision 91aa94037; the Plan's line citations were corrected (the three `SKILL.md` pointer lines, the gate definition) and `tools/TOOL_DESCRIPTIONS.md` has no detail row for the checker, so only the index row (line 225) changes.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plans for wfimp012 and wfimp014 also target `tools/TOOL_DESCRIPTIONS.md` and edit other rows; the Plans for wfimp009 (landed) and wfimp013 edit the three `workflow.md` files and `tools/check_skill_size_baseline.txt`, not the files of this Plan. Compatible; a later cycle re-reads the row before editing it.
- Finding (UNK-03, `rg` over `.claude/` and `prompts/`): `.claude/commands/{issue-to-plan,plan-to-implementation-procedure,code-implementation}.md` and `prompts/01..03` say to follow `SKILL.md` and `workflow.md`, Steps in order; none says to read `workflow.md` whole at session start, so they stay valid with on-demand loading. Step 0 of each `workflow.md` lists "this file" among the files to read; the `SKILL.md` text of documents 06-08 states that loading the card and each Step as reached meets that line. Neither the loaders nor the Step 0 wording is a target of this Plan; the report proposes a separate Issue.
- Card sizes were measured while drafting: plan-to-implementation-procedure card 3488 B, issue-to-plan card 3193 B, code-implementation card 3019 B, against the 4608 B limit (UNK-02 resolved: commands and stop conditions fit; prose was cut, not commands).

## Design decisions
- Split by input: `find_card_issues(cards, workflows, known_tools)` is pure (no file access), so a test passes strings; `collect_issues` gathers the inputs. This mirrors `find_wrong_file_citations(texts, scan)`.
- The size is `len(text.encode("utf-8"))` (bytes, as the limit is stated in B).
- A finding is per occurrence (line and tool), not deduplicated, so each is fixable from its line number.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a card generated from the workflow, a single shared card, a larger size limit) and why they were not chosen.

## Implementation
### Target file
`tools/check_skills_references.py`

### Procedure
1. Complete the companion tests first (see `### Companion test files`) and run them: they fail against the unchanged module (`ImportError` on `find_card_issues` (new)).
2. Add the constants and the two functions of Method after `find_wrong_file_citations`.
3. Add the card collection to `collect_issues` as Method says and extend the module docstring.
4. Re-run the tests: the synthetic tests pass; the real-tree test passes only after documents 03-05.
5. Run `uv run ruff format`, `uv run ruff check --fix`, `uv run mypy tools/check_skills_references.py`, `uv run bandit`, `uv run radon cc -s`, `uv run vulture --min-confidence 80` on the file.

### Method
Constants (after `_TEMPLATE_GLOB`, with a comment naming the rule):
```python
_CARD_GLOB = "skills/*/quickref.md"
_CARD_TOOL_RE = re.compile(r"\btools/([A-Za-z0-9_]+\.py)\b")
_CARD_MAX_BYTES = 4608
```
Functions (imports: add `from pathlib import PurePosixPath`; `Collection` and `Mapping` are already imported):
```python
def _card_tool_issues(
    card: str, text: str, workflow_text: str, known_tools: Collection[str]
) -> list[Issue]:
    issues: list[Issue] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in _CARD_TOOL_RE.finditer(line):
            name = match.group(1)
            if name not in known_tools:
                message = f"card-unknown-tool: 'tools/{name}' does not exist"
            elif f"tools/{name}" not in workflow_text:
                message = (
                    f"card-tool-not-in-workflow: 'tools/{name}' is named by no "
                    f"workflow*.md of {PurePosixPath(card).parent}"
                )
            else:
                continue
            issues.append(Issue(file=card, line_no=line_no, severity="ERROR", message=message))
    return issues


def find_card_issues(
    cards: Mapping[str, str],
    workflows: Mapping[str, str],
    known_tools: Collection[str],
) -> list[Issue]:
    """Return the quick-reference card findings.

    *cards* maps a card path to its text; *workflows* maps a skill directory to
    the joined text of its ``workflow*.md`` files; *known_tools* holds the file
    names under ``tools/``.
    """
    issues: list[Issue] = []
    for card, text in sorted(cards.items()):
        size = len(text.encode("utf-8"))
        if size > _CARD_MAX_BYTES:
            issues.append(Issue(file=card, line_no=1, severity="ERROR",
                message=f"card-too-large: {size} B exceeds {_CARD_MAX_BYTES} B"))
        workflow_text = workflows.get(str(PurePosixPath(card).parent), "")
        issues.extend(_card_tool_issues(card, text, workflow_text, known_tools))
    return issues
```
In `collect_issues`, after `scan` is built:
```python
    cards = {_rel(p): p.read_text(encoding="utf-8") for p in _repo_glob([_CARD_GLOB])}
    workflows = {
        str(PurePosixPath(card).parent): "".join(
            p.read_text(encoding="utf-8") for p in sorted((REPO_ROOT / PurePosixPath(card).parent).glob("workflow*.md"))
        )
        for card in cards
    }
    known_tools = {p.name for p in (REPO_ROOT / "tools").glob("*.py")}
```
and return `check_references(...) + find_wrong_file_citations(...) + find_card_issues(cards, workflows, known_tools)`. Format the long lines as `ruff format` does.

### Details
- Docstring: add to the `Check:` list one bullet per rule (`card-unknown-tool`, `card-tool-not-in-workflow`, `card-too-large`, all ERROR, scope `skills/*/quickref.md`) and one sentence that a card is a navigation aid whose tools must exist and be named by the skill's workflow files.
- `radon cc`: each new function must stay at B or lower (`find_wrong_file_citations` is already C and is not touched).
- If `ruff format` rewraps the example lines, keep its output.

### Companion test files
- `tests/tools/test_check_skills_references.py`
  - Procedure: Add tests of `find_card_issues` (new) with synthetic inputs: a clean card; an unknown tool (`tools/no_such_tool.py`, finding with its line number); a known tool absent from the workflow text; a known tool named by the workflow text (clean); a card whose skill has no workflow entry (every tool is reported); a card of exactly 4608 B (clean) and of 4609 B (one `card-too-large`), using ASCII filler so bytes equal characters; a multi-byte card whose character count is under the limit and byte count over it; two findings on separate lines. Add `test_repository_cards_have_no_card_finding` (new) asserting `[i for i in collect_issues() if i.message.startswith("card-")] == []` (the existing `test_repository_tree_has_no_reference_issue` already requires `[]` overall).
  - Validation: `uv run pytest tests/tools/test_check_skills_references.py -v`: the new synthetic tests fail before the code change (`ImportError`) and pass after it; each rule's test fails when that rule is removed.

## Compatibility considerations
N/A: the change adds files and instruction text; no existing command, option, or file format changes.

## Security considerations
N/A: the checker reads repository text only and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_skills_references.py -v`: new and existing tests pass after documents 03-05 exist.
- `uv run ruff format tools/check_skills_references.py tests/tools/test_check_skills_references.py`, `uv run ruff check` on both, `uv run mypy tools/check_skills_references.py`, `uv run bandit tools/check_skills_references.py`, `uv run radon cc tools/check_skills_references.py -s`, `uv run vulture tools/check_skills_references.py --min-confidence 80`: no finding.
- Mutation check: temporarily remove each rule from `find_card_issues` (new) and confirm its test fails, then restore.
- `uv run python tools/check_skills_references.py` exits 0 once documents 03-05 are done.

## Completion criteria
- The three rules exist, report ERROR findings with the messages of Method, and a clean card yields none.
- Tests fail on the unchanged module and on a module with any one rule removed, and pass on the final module.
- Ruff, mypy, bandit, vulture report nothing; no new function is above B.

## Out of Scope
- Every file other than the target and its companion test; the other Plans that edit the same files (see Assumptions).
- Changing `_REF_PATH_RE`, `find_wrong_file_citations`, `tools/_validation_gate_defs.py`, or `.pre-commit-config.yaml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the companion tests and confirm they fail on the unchanged module | Completed | 20261218-145545 | 20261218-145545 | Files: tools_check_skills_references.py.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Add the constants, `_card_tool_issues` (new), `find_card_issues` (new), and the `collect_issues` wiring; update the docstring | Completed | 20261218-145545 | 20261218-145545 | Done with the change; checks recorded in the last row |
| 3 | Run the static checks and the mutation check (after documents 03-05 for the real-tree run) | Completed | 20261218-145545 | 20261218-145545 | Validation: run_validation_gates.py no failing gate; check_skills_references, check_skills_heading_cycles, check_skill_size, check_tool_descriptions_sync ok; Step 4: full suite 20069 passed 1 skipped 2 failed (tests/eventbus test_health_ok and test_health_reports_slow_consumer_count, 503 under parallel load, pass alone, unrelated); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; mutation check: each of the three rules removed makes a test fail; radon: collect_issues B, new functions A |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261217-195122_wfimp011_skill-quickref-cards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131115_wfimp011_skill-quickref-cards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143428
- **Related target files**: `tools/check_skills_references.py`, `tests/tools/test_check_skills_references.py`
