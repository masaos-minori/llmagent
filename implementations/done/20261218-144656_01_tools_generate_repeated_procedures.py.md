## Goal
- `REQ-001`, `REQ-002`, `REQ-003`: refuse a body template that contains a `### Companion test files` line, with a message that points to `tools/generate_procedures_from_spec.py`, through a `_template_problems` (new) helper that also takes the two existing template checks, so `check_request` does not grow.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new constant `_COMPANION_HEADING_RE`, the helper `_template_problems` (new), the call in `check_request`, the module docstring refusal list, and the companion test file below.
- Not in scope: `render_document` (the alternative fix), the other generators, the checker.

## Assumptions
- Refusal happens in `check_request`, before the Plan's pass-timestamp marker is written (`run` calls it first), so nothing is written and no marker is recorded (`REQ-001`).
- The order of problems stays: unknown or duplicate rows, then the template problems, then the Change Responsibility and output-path problems.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_request` is C (17) and `run` C (11) as the Plan says; the rows at lines 163 and 386 of `tools/TOOL_DESCRIPTIONS.md` are still the two rows of the tool; the Plan's citation `tools/check_workitem_traceability.py:545-560` is the checker rule, whose symbol is not `check_request` (that symbol belongs to the generator).
- Overlap judgment: the Plan for wfimp012 also edits rows of `tools/TOOL_DESCRIPTIONS.md` (other rows); compatible, edit the two rows by content.
- UNK-01: the refusal message names `tools/generate_procedures_from_spec.py`, which supports companions, so a user of such a template is told what to do.

## Design decisions
- The helper takes only the template, so it is a pure function (`str` to `list[str]`) and B or lower; `check_request` loses the two template branches and the placeholder loop and ends at C or lower.
- The heading regex matches only a line that is exactly the heading, as `_TRACEABILITY_HEADING_RE` does, so prose that mentions the words does not refuse.

## Alternatives considered
N/A: the Plan's Design records the alternative (write companions into `Related target files`) and why it is out of scope.

## Implementation
### Target file
`tools/generate_repeated_procedures.py`

### Procedure
1. Complete the companion tests first and run them: the refusal test fails against the unchanged tool (exit 0).
2. Add `_COMPANION_HEADING_RE` after `_TRACEABILITY_HEADING_RE` and `_template_problems` (new) before `check_request`, and replace the two template checks in `check_request` with `problems.extend(_template_problems(template))` at the same position.
3. Add the refusal to the module docstring list.
4. Re-run the tests; run `uv run ruff format`, `uv run ruff check --fix`, `uv run mypy tools/generate_repeated_procedures.py`, `uv run bandit`, `uv run radon cc -s` (check_request C or lower, helper B or lower), `uv run vulture --min-confidence 80`.

### Method
```python
_COMPANION_HEADING_RE = re.compile(r"^### Companion test files\s*$", re.MULTILINE)


def _template_problems(template: str) -> list[str]:
    """Every reason the body template itself is refused."""
    problems: list[str] = []
    if _TRACEABILITY_HEADING_RE.search(template):
        problems.append("the template must not contain a '## Traceability' heading")
    if _COMPANION_HEADING_RE.search(template):
        problems.append(
            "the template must not contain a '### Companion test files' section: "
            "its Related target files would omit the companions; use "
            "tools/generate_procedures_from_spec.py for a document with companions"
        )
    for name in sorted(set(_PLACEHOLDER_RE.findall(template)) - ALLOWED_PLACEHOLDERS):
        problems.append(f"unknown placeholder {{{name}}} in the template")
    return problems
```
In `check_request`, delete the `if _TRACEABILITY_HEADING_RE.search(template): ...` statement and the `for name in sorted(...)` loop, and put `problems.extend(_template_problems(template))` where they were. Docstring bullet to add: `the template contains a '### Companion test files' heading (use tools/generate_procedures_from_spec.py);`.

### Details
- A template without the heading produces byte-identical documents (`REQ-002`); `test_documents_carry_the_traceability_block` and the ten-row test already pin the output.
- Do not change `render_document`.

### Companion test files
- `tests/tools/test_generate_repeated_procedures.py`
  - Procedure: Add a test that writes `TEMPLATE + "\n### Companion test files\n- `tests/x.py`\n"` and asserts `_run(...) == 1`, the captured stderr names `### Companion test files` and `generate_procedures_from_spec.py`, and `_assert_refused(env, plan, before)` holds (no output, Plan bytes unchanged); add a test that a template mentioning the words inside a sentence (not as a heading line) still generates (exit 0), and extend the byte-identity check by comparing the documents of an unchanged template with the existing expectations.
  - Validation: `uv run pytest tests/tools/test_generate_repeated_procedures.py -v`: the refusal test fails before the code change and passes after it; the ten existing tests are unchanged.

## Compatibility considerations
N/A: a template without the heading generates the same documents; only a template with it is newly refused (exit 1, nothing written).

## Security considerations
N/A: the check reads the template text the operator supplies and executes nothing.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_repeated_procedures.py -v`.
- Static checks as in Procedure step 4.
- Mutation check: remove the companion branch temporarily and confirm the refusal test fails.

## Completion criteria
- A template with the heading exits 1, writes nothing, leaves the Plan unchanged, and names the heading and the alternative tool; other templates behave as before.
- `check_request` is C (17) or lower; `_template_problems` (new) is B or lower.

## Out of Scope
- Every file other than the target and its companion test; the other Plans that edit the same files (see Assumptions).
- `render_document`, `tools/generate_procedures_from_spec.py`, the checker, `templates/implementation-procedure.md`, documents already generated.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the companion tests and confirm the refusal test fails | Completed | 20261218-151311 | 20261218-151311 | Files: tools_generate_repeated_procedures.py.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Add the regex, the helper, the call, and the docstring line | Completed | 20261218-151311 | 20261218-151311 | Done with the change; checks recorded in the last row |
| 3 | Run the static checks, the complexity check, and the mutation check | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; check_request C (15), _template_problems A (4); mutation check fails as expected |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261218-094123_wfimp014_repeated-procedures-related-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-132052_wfimp014_repeated-procedures-related-targets.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-144656
- **Related target files**: `tools/generate_repeated_procedures.py`, `tests/tools/test_generate_repeated_procedures.py`
