## Goal
- Make `tools/generate_repeated_procedures.py` refuse a body template that carries a `### Companion test files` section, with a message that points to `tools/generate_procedures_from_spec.py`, so the tool can no longer write a procedure that `tools/check_workitem_traceability.py` rejects; output for a template without that section stays byte-identical.

## Priority
Low

## Scope
- **In-Scope**: one refusal in the request check for a template with a `### Companion test files` heading; moving the template-only checks into a helper so `check_request` does not grow in complexity; unit tests for a template with and without the section; the tool's index and detail rows in `tools/TOOL_DESCRIPTIONS.md`; the module docstring refusal list.
- **Out-of-Scope**: writing companions into `Related target files` (the alternative fix); `tools/generate_procedures_from_spec.py` and the other generators; the checker and `templates/implementation-procedure.md`; fixing documents already generated.
- **Dependencies**: N/A: none

## Background
- Reproduced (Step 3 of this cycle, throwaway Plan with two rows and a template holding `### Companion test files` with `tests/test_a.py`, structure check stubbed): the tool exits 0 and writes both documents; each has companions `['tests/test_a.py']` and `Related target files` `['config/a00.toml']` only. The checker's rule (`tools/check_workitem_traceability.py` lines 545-560) needs the target first and every companion listed, so it reports `target-file-mismatch` for both documents. The defect is reachable.
- `render_document` (line 123) writes `` - **Related target files**: `{row.path}` `` only (line 151). `check_request` (line 85) refuses a `## Traceability` heading, unknown placeholders, unknown or repeated paths, differing `Change Responsibility`, and existing outputs; it has no companion rule. `radon cc`: `check_request` C (17), `run` C (11), others A.
- Whether any real template carries a companion section is unknown; the tool selects rows with an identical `Change Responsibility`, which are code rows with no companion of their own.

## Problem
- A template with a companion section yields documents the repository's own checker rejects at commit time.

## Reason for Change
- The sibling tool's fix (`plans/done/20261218-093203_wfimp001_companion-related-targets.md`) left this tool uncovered; settling it prevents a repeat of the 16 manual fixes recorded there.

## Implementation Intent
- Choose the cheaper of the Issue's two fixes: refuse. Writing companions would need a per-row companion list, which one shared body template cannot express (each row's companions differ), so the refusal is also the correct behavior, not only the cheaper one. The refusal runs in `check_request`, before any write, so nothing is written and the exit code is 1.

## Requirements
- `REQ-001`: A template containing a line `### Companion test files` is refused: exit 1, nothing written, no pass-timestamp marker recorded, and the message names the heading and points to `tools/generate_procedures_from_spec.py`.
- `REQ-002`: A template without that heading generates exactly the current documents (byte-identical).
- `REQ-003`: The template checks live in a helper so `check_request` stays at its current complexity C (17) or lower and the helper is B or lower.
- `REQ-004`: Tests cover REQ-001 and REQ-002 and fail on the previous behavior; the module docstring and both rows in `tools/TOOL_DESCRIPTIONS.md` list the new refusal.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_repeated_procedures.py` | Modify: refuse a template with a companion section via a template-check helper; update the docstring | `check_request` (line 85) has no companion rule and `render_document` writes only the row path (line 151) | `REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3 | Reproduced in Step 3: exit 0 and a `target-file-mismatch` per the checker at `tools/check_workitem_traceability.py:545-560`; `radon cc`: `check_request` C (17), `run` C (11); vulture and bandit report nothing (checked in Step 5) | `tests/tools/test_generate_repeated_procedures.py` | Verified |
| `tests/tools/test_generate_repeated_procedures.py` | Modify: add tests for the refusal and the unchanged output | The module has 10 tests and none uses a companion section; `_write`, `_run`, and the `env` fixture build a throwaway Plan | `REQ-004`; AC-1, AC-2, AC-4 | `test_unknown_duplicate_and_template_problems_are_refused` at line 205 and `test_documents_carry_the_traceability_block` at line 174 (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the refusal to the index row (line 163) and the detail row (line 386) | Both rows list the refusals without it | `REQ-004`; AC-5 | Rows at lines 163 and 386; `tools/check_tool_descriptions_sync.py` guards the file (checked in Step 3) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_workitem_traceability.py` | `extract_companion_files` and `find_target_file_mismatches` define the rejected shape; not modified | `REQ-001` |
| `tools/generate_procedures_from_spec.py` | The tool the message points to; it writes companions after the target; not modified | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): A template with `### Companion test files` exits 1, prints `refused:` naming the heading and `generate_procedures_from_spec.py`, and writes no document and no timestamp marker.
- AC-2 (`REQ-002`): A template without it produces the same documents as before; the existing tests pass without edits to their assertions, plus a test comparing against `render_document` on the same input.
- AC-3 (`REQ-003`): `radon cc` shows `check_request` at C (17) or lower and the new helper at B or lower.
- AC-4 (`REQ-004`): The new tests fail against the unchanged tool.
- AC-5 (`REQ-004`): The rows and docstring name the refusal and `uv run python tools/check_tool_descriptions_sync.py` passes; `uv run python tools/check_workitem_traceability.py --active-only` reports no finding.

## Tests
- `REQ-001`: a template with the section is refused with exit 1 and nothing is written; a heading inside text such as `#### Companion test files` is not matched.
- `REQ-002`: the standard template still writes the documents, equal to `render_document` output.
- `REQ-004`: sync checker and the traceability check.

## Documentation Impact
- `N/A: no docs/*.md describes this tool`; the changes are the docstring and the two `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-004`).

## Assumptions
- Owner preference (Issue's open question) is taken as the recommended option: refuse. It is the cheaper fix and the only correct one for a shared body template; the owner can later ask for companion support as a separate Issue.
- The issue's open question whether a real template uses a companion section is not decidable from the repository (templates are scratch files); the refusal is harmless if none does.
- Overlap judgment (Step 8b): other Frozen Plans that edit `tools/TOOL_DESCRIPTIONS.md` edit other tools' rows; compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any real template carries a companion section | Templates are not kept in the repository | The refusal message points to the alternative tool, so a user of such a template is told what to do | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_repeated_procedures.py` | Modify | Low: used by the agent in one workflow step; its test is the only importer | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_repeated_procedures.py` | Modify | Low: one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | 140 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A: 3 target rows, no public interface change (the CLI and exit codes are unchanged; one more refusal), no schema change.
- Chosen approach: `_template_problems(template)` returns the three template-only problems (Traceability heading, unknown placeholders, and the new companion heading via `^### Companion test files\s*$` multiline); `check_request` extends its list with it, which removes two branches from `check_request`.
- Alternatives not chosen: writing companions (needs per-row companion data the shared template cannot carry); changing the checker (forbidden).
- Predictable fallout check (checked in Step 3): module 8840 B against the 32768 B gate; no instruction file changes; no tool added, two existing rows change; no test pins a count affected; consumer scan: not applicable, `check_request` keeps its signature and message order for existing problems (the template problems keep their relative order).
- Validation baseline (checked in Step 5): `radon cc`: `check_request` C (17), `run` C (11); `vulture --min-confidence 80`: nothing; `bandit`: no issue; diff-cover `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Refusal**
   - [ ] In `tools/generate_repeated_procedures.py`, add `_template_problems` with the companion refusal and use it in `check_request`; update the docstring (`REQ-001`, `REQ-002`, `REQ-003`; `tools/generate_repeated_procedures.py`)
2. **Phase 2: Tests**
   - [ ] In `tests/tools/test_generate_repeated_procedures.py`, add the tests and confirm they fail against the unchanged tool (`REQ-004`; `tests/tools/test_generate_repeated_procedures.py`)
3. **Phase 3: Documentation and verification**
   - [ ] Update the two rows (`REQ-004`; `tools/TOOL_DESCRIPTIONS.md`), then run the validation plan commands; no deploy step: no `scripts/` or `config/` file changes (`REQ-002`, `REQ-004`; `tools/generate_repeated_procedures.py`, `tests/tools/test_generate_repeated_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_generate_repeated_procedures.py` | Unit | `uv run pytest tests/tools/test_generate_repeated_procedures.py -v` | Existing tests pass unedited; new tests pass and fail on the old tool |
| `tools/generate_repeated_procedures.py` | Static | `uv run ruff format` and `uv run ruff check` on both files, `uv run mypy tools/generate_repeated_procedures.py`, `uv run bandit`, `uv run radon cc -s`, `uv run vulture --min-confidence 80` | No findings; helper B or lower; `check_request` C (17) or lower |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_workitem_traceability.py --active-only`, `uv run python tools/run_validation_gates.py` | Exit 0 |

## Risks
- **Risk**: A heading regex that is too loose refuses a valid template → **Mitigation**: the line must equal the heading, as the checker's own `_COMPANION_HEADING_RE` does; a test covers a deeper heading.
- **Risk**: Message order of existing refusals changes → **Mitigation**: the helper keeps the order (heading, placeholders); a test pins the existing messages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refusal in `tools/generate_repeated_procedures.py` | Completed | — | 20261218-151325 |  |
| 2 | Tests in `tests/tools/test_generate_repeated_procedures.py` | Completed | — | 20261218-151325 |  |
| 3 | Tool rows and verification | Completed | — | 20261218-151325 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-144656_01_tools_generate_repeated_procedures.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261218-144656_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261218-094123_wfimp014_repeated-procedures-related-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-132052
- **Evidence revision**: fb55c52dcdd0a59cedbdea95f2a1b3c451ba1328
- **Related target files**: `tools/generate_repeated_procedures.py`, `tests/tools/test_generate_repeated_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Implementation Intent (refuse), Acceptance Criteria (refused with non-zero exit, nothing written); reproduced; `tools/generate_repeated_procedures.py:85` | `tools/generate_repeated_procedures.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Constraints, Acceptance Criteria (template without a companion section byte-identical) | `tools/generate_repeated_procedures.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Explicit in issue |
| REQ-003 | Derived from `radon cc`: `check_request` C (17) | `tools/generate_repeated_procedures.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Derived from confirmed evidence |
| REQ-004 | Issue: Testing Expectations, Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:163,386` | `tests/tools/test_generate_repeated_procedures.py` | 2, 3 | AC-1, AC-2, AC-4 | `tests/tools/test_generate_repeated_procedures.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Testing Expectations, Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:163,386` | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-144656 -->
