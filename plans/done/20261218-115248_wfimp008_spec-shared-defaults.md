## Goal
- Extend the spec grammar of `tools/generate_procedures_from_spec.py` with a shared block, inserted once into a named section of every procedure block, and defaults for the four optional sections, used when a block omits the section, so a Plan's spec states the repeated text once while a spec without the new syntax generates exactly as before.

## Priority
Medium

## Scope
- **In-Scope**: two new delimiters, `<!-- shared: {Section} -->` and `<!-- default: {Section} -->`, accepted before the first procedure block; the sections each may name; the expansion of every block before the existing whole-spec validation; the errors for a misplaced, repeated, empty, or unknown delimiter, and for a block that lacks the section a shared text must enter; unit tests; the module docstring (the spec grammar description) and the generator's two rows in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: changing the required sections of `templates/implementation-procedure.md`; making the tool reject a missing required section earlier than the structure checker does today; changing the release unit, companion, or Traceability rules of the tool; the Step 3c text of the skill workflow (it has no size headroom and the hand rule stays true).
- **Dependencies**: The two siblings that the Issue wanted landed first (companion related targets, wfimp001, and the release unit autofill, wfimp004) are implemented and archived, so nothing is open. The Plans for the step-mapping proposal (wfimp005), the finish command (wfimp006), and the citation drift mode (wfimp007) also edit `tools/TOOL_DESCRIPTIONS.md`, in other rows; none edits this generator.

## Background
- `parse_spec` (line 71) splits the spec at `<!-- procedure: {seq} {path} -->` lines and rejects any text before the first one (line 79-80, "text before the first procedure delimiter"). Each block is a full document; `render_document` (line 112) rewrites four Traceability bullets and the `**Release unit**` line and leaves the rest of the body verbatim. There is no way to state a shared text or a default once.
- Measured on the archived procedures of the 2026-12-17 batch (`implementations/done/20261217-*.md`, 172 documents, 27 Plans with at least two documents; per Plan, the number of documents that hold the Plan's most common identical section text, summed): Rollback considerations 130 of 168, Security considerations 97 of 168, Alternatives considered 93 of 168, Compatibility considerations 80 of 168, Out of Scope 77 of 168, Assumptions 61 of 168, Design decisions 58 of 168, Validation plan 54, Completion criteria 44, Scope 38, Goal 27. The four optional sections that the Issue names are repeated verbatim in about half or more of the documents (`templates/implementation-procedure.md` lets each be one line, for example `N/A: revert the commit`).

## Problem
- Spec size grows with the number of documents and carries identical text that must be kept consistent by hand.

## Reason for Change
- Fewer tokens written per Plan and fewer inconsistencies between the documents of one Plan.

## Implementation Intent
- Keep `parse_spec` and the whole-spec validation, and add an expansion step that runs after parsing and before `validate_blocks`. The spec may open with any number of `shared` and `default` blocks (each is the text up to the next delimiter), each naming a template section. A `shared` text is appended once to the end of the named section of every procedure block (allowed sections: `Assumptions`, `Design decisions`, `Out of Scope`, the sections whose text was shared but not identical in the measured batch). A `default` text becomes the body of the named section in every procedure block that has no such heading (allowed sections: `Alternatives considered`, `Compatibility considerations`, `Security considerations`, `Rollback considerations`), inserted at the section's position in the template order; a block that has the heading keeps its own text. The expanded block is an ordinary block, so the release unit, companion, and Traceability rules, and the checkers that run after the write, see the same document as if it had been written by hand.

## Requirements
- `REQ-001`: A spec that opens with `<!-- shared: {Section} -->` blocks yields documents that hold each shared text exactly once, at the end of the named section of every procedure block, and a block that already contains the identical text keeps a single copy.
- `REQ-002`: A spec that opens with `<!-- default: {Section} -->` blocks yields documents in which every block lacking that section's heading gets the default as the section body at the template position, and a block that has the heading is unchanged (an override is accepted).
- `REQ-003`: A spec without a `shared` or `default` delimiter generates byte-identical documents to the tool before the change, and the text before the first procedure delimiter that is neither a delimiter nor blank still fails as today.
- `REQ-004`: Before any write the tool refuses, with a `GenerationError` that names the delimiter: a `shared` or `default` delimiter after the first procedure block, a section name outside the allowed set of its kind, the same section named twice by one kind, an empty text, and a `shared` text for a section that a procedure block lacks (the block is named).
- `REQ-005`: A block that lacks a required section and has no default for it is still not accepted: the generated document fails `tools/check_workitem_structure.py`, which the tool runs after the write and reports with exit 1 as it does today.
- `REQ-006`: Documents generated with shared text and defaults pass the structure, stale-reference, and traceability checks.
- `REQ-007`: The module docstring and the generator's two rows in `tools/TOOL_DESCRIPTIONS.md` describe the two delimiters, the allowed sections, the insertion rule, and the override rule; unit tests cover REQ-001 to REQ-006.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Modify: add the delimiter grammar, the expansion of shared text and defaults, and their validation; update the module docstring | `parse_spec` (line 71) rejects text before the first procedure delimiter and knows only the `procedure` delimiter (`_DELIMITER_RE`, line 60); `_generate` (line 226) parses and validates with no step for shared content | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`; AC-1 to AC-8 | `parse_spec` at lines 71-90, `validate_blocks` at 93-109, `render_document` at 112-144, `_generate` at 226-256 (`radon cc`: `_generate` B (9), `parse_spec` B (8), `_block_release_unit` B (9)); the tests call `render_document` and the CLI, not `parse_spec` directly (checked in Step 3) | `tests/tools/test_generate_procedures_from_spec.py` | Verified |
| `tests/tools/test_generate_procedures_from_spec.py` | Modify: add tests for the shared block, the defaults, the refusals, the unchanged output, and the checker acceptance | The module has no test of a spec with leading delimiters; `_spec` (line 66) builds a spec from `(seq, body)` pairs and `_run` (line 82) runs the CLI | `REQ-007`; AC-4, AC-5, AC-8 | `_spec` at line 66, `_run` at line 82, `_written` at line 89, the fixture `root` that stubs `run_checker`, and the release unit section from line 238 (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the grammar to the generator's index row and detail row | The rows at lines 205 and 404 describe the spec format and the rewritten fields only | `REQ-007`; AC-7 | Lines 205 and 404 (checked in Step 3); `tools/check_tool_descriptions_sync.py` guards the file against drift | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `templates/implementation-procedure.md` | The section order (lines 22-71) that defaults are inserted into, the lightweight fill rule (lines 84-99) that makes the four optional sections one line, and the required sections; not modified | `REQ-002`, `REQ-005` |
| `tools/check_workitem_structure.py` | Rejects a document that lacks a required section; run by the generator after the write; not modified | `REQ-005`, `REQ-006` |
| `tools/detect_stale_references.py` | Run by the generator after the write; shared text is read like any other body text; not modified | `REQ-006` |
| `tools/check_workitem_traceability.py` | The traceability check over the generated documents; not modified | `REQ-006` |
| `implementations/done/20261217-001605_03_tools__contract_manifests.py.md` | A real archived document of the measured batch whose optional sections are one-line texts, used as the example for the fixtures | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): For a spec with a shared `Assumptions` text and three procedure blocks, each generated document holds that text exactly once at the end of its `## Assumptions` section.
- AC-2 (`REQ-002`): For a spec with a default `Rollback considerations` text, a block without that heading gets it between `Security considerations` and `Validation plan` (the template order), and a block with its own heading keeps its own text.
- AC-3 (`REQ-004`): Each refusal listed in the requirement exits 2 naming the delimiter or block, and nothing is written (the pass-timestamp marker is not recorded).
- AC-4 (`REQ-003`): A spec without the new delimiters generates the same bytes as before the change (the existing tests pass without edits to their assertions, plus a regression test that compares against `render_document` on the same body).
- AC-5 (`REQ-005`): A block without a required section and with no default for it produces a document that `check_workitem_structure.py` rejects, and the tool exits 1.
- AC-6 (`REQ-006`): Documents generated with shared text and defaults have no finding from the structure, stale-reference, and traceability checks (the integration test runs the structure checker for real on the output).
- AC-7 (`REQ-007`): The docstring and both rows describe the grammar and `uv run python tools/check_tool_descriptions_sync.py` passes.
- AC-8 (`REQ-007`): The new tests fail when the expansion is removed, and `_generate` stays at complexity B (9) or lower.

## Tests
- `REQ-001`: shared `Assumptions` over three blocks: each document holds the text once; a block that already contains the text verbatim keeps one copy; two shared blocks for two sections both land.
- `REQ-002`: default `Rollback considerations` and `Security considerations`: a block lacking them gets both in the template order; a block with its own heading is unchanged; a default for a section absent from every block position still inserts before the first later template heading.
- `REQ-003`: the spec of the existing tests with no new delimiter gives the same output; text before the first delimiter still fails with the existing message; a delimiter-looking line inside a block body (`<!-- other -->`) stays body text.
- `REQ-004`: a `shared` delimiter after a procedure block, `shared: Goal` and `default: Assumptions` (outside the allowed sets), the same section twice, an empty text, and a shared text for a block with no such section each raise `GenerationError`, `_run` returns 2, and no document is written.
- `REQ-005`, `REQ-006`: a block without `## Completion criteria` and no default produces a document that the real `check_workitem_structure.py` rejects; a generated document with shared and default text passes it.
- `REQ-007`: the sync checker passes on the edited rows.

## Documentation Impact
- `N/A: no docs/*.md describes this tool`; `rg` over `docs/` finds no mention of `generate_procedures_from_spec`. The documentation changes are the module docstring (the spec grammar description) and the two `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-007`), as the Issue's Documentation Impact states.

## Assumptions
- The Issue's open question (which sections may default) is answered from the batch measurement in Background: the four optional sections the Issue names are the defaultable ones (`Alternatives considered`, `Compatibility considerations`, `Security considerations`, `Rollback considerations`: 48 to 77 percent verbatim repeats); the three sections that carry shared but not identical text in the batch (`Assumptions`, `Design decisions`, `Out of Scope`) are the ones that accept a shared block. `Validation plan`, `Completion criteria`, `Scope`, and `Goal` repeat in under 33 percent of documents and stay hand-written.
- "A block lacking a required section is still rejected" is kept as today's behavior: the generator validates the block structure only through `check_workitem_structure.py` after the write (the tool prints the findings and exits 1); this Plan adds no new early rejection, because the Issue's constraint is that existing specs keep working unchanged and an earlier rejection could change the order of effects for them.
- Step 3a finding at procedure generation: `tools/check_workitem_structure.py` checks that each required heading is present (a case-insensitive set test over the headings of the template's fenced block) and does not check their order, so the template-order insertion of a default is a convention that keeps documents readable, not a gate; the test that pins the order tuple compares it with the headings the checker reads from the same template, so the two cannot drift.
- A shared text is appended at the end of the section body, after the block's own text, so the block's own statements come first; a block that already contains the identical text (after trimming) is left with one copy, which makes a spec that already repeats the text by hand valid during migration.
- A default is applied only when the heading is absent; a block that writes the heading with an empty body is not touched, because the structure checker is the one that rules on an empty section.
- Overlap judgment (Step 8b): the Plans for wfimp005, wfimp006, and wfimp007 also target `tools/TOOL_DESCRIPTIONS.md`; they edit the rows of other tools, and this Plan edits only the generator's two rows, so the designs are compatible and no ordering is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants `Validation plan` or `Completion criteria` to accept defaults too | Measured at 32 and 26 percent identical per Plan, below the other sections | Keep the allowed sets in two module-level tuples so a later change edits one place | False |
| UNK-02 | Whether the batch's real specs (not preserved) used the delimiter text `<!-- shared:` or `<!-- default:` in a body | The specs of the batch are not in the repository | The expansion treats these delimiters only before the first procedure block, so a body line cannot be misread; a test pins that | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_procedures_from_spec.py` | Modify | Low: callers are its own `_generate` and its test module; the CLI, its arguments, and its exit codes are unchanged | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_procedures_from_spec.py` | Modify | Low: one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | 140 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A: 3 target rows, no public or runtime interface change, no schema change. The spec grammar is extended additively; every existing spec is valid and generates the same bytes.
- Chosen approach: a small parsing function that reads the leading `shared` and `default` blocks and returns them with the procedure blocks, and a pure function `expand_block(block, shared, defaults)` that returns the block with the shared text appended and the missing optional sections inserted by a template-order list. `parse_spec` keeps its name, signature, and return value (the procedure blocks) and becomes a wrapper over a new `parse_spec_parts` that also returns the leading shared and default texts; `_generate` is its only caller. `_generate` replaces its parse call with one call to a helper that parses and expands, so it gains no branch and stays at B (9); `validate_blocks` and the release unit step see the expanded blocks.
- Alternatives not chosen: (a) a flag to generate the optional sections by default for every spec: it changes existing output and breaks the unchanged-spec constraint; (b) Jinja-like placeholders inside each block: more syntax per block, which is what the Issue wants to remove; (c) expanding in `render_document`: it runs after validation and would let the validation see a different text than the one written.
- Section positions come from the template headings in order (`Goal`, `Scope`, `Assumptions`, `Design decisions`, `Alternatives considered`, `Implementation`, `Compatibility considerations`, `Security considerations`, `Rollback considerations`, `Validation plan`, `Completion criteria`, `Out of Scope`, `Execution Status`, `Traceability`), a literal tuple in the module with a test that compares it with the `## ` headings of `templates/implementation-procedure.md`, so a template change fails a test instead of drifting.
- Predictable fallout check (checked in Step 3): module size 11446 B for the generator against the 32768 B gate, so no split row; no covered instruction file gains text, so no skill-size row; no tool is added or removed, so the two existing rows are target row 3; no test pins a count affected by this change. Consumer scan: not applicable, no symbol is renamed or removed; `parse_spec` keeps its signature and `render_document` is unchanged.
- Validation baseline (checked in Step 5): `radon cc` reports `_generate` B (9), `_block_release_unit` B (9), `parse_spec` B (8), `validate_blocks` B (7), `_run_checks` A (5), `render_document` A (4); `vulture --min-confidence 80` reports nothing (exit 0); `bandit` reports no issue. diff-cover reads `scripts/` only and no `scripts/` file changes, so its baseline is `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Grammar and expansion**
   - [ ] In `tools/generate_procedures_from_spec.py`, add the leading-block parsing, the allowed-section sets, the expansion and its validation, route `_generate` through one parse-and-expand call, and update the module docstring (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`; `tools/generate_procedures_from_spec.py`)
2. **Phase 2: Tests**
   - [ ] In `tests/tools/test_generate_procedures_from_spec.py`, add the tests of Tests and confirm they fail against the current generator (`REQ-006`, `REQ-007`; `tests/tools/test_generate_procedures_from_spec.py`)
3. **Phase 3: Documentation**
   - [ ] Update the generator's index row and detail row (`REQ-007`; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan commands. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-003`, `REQ-006`; `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_generate_procedures_from_spec.py` | Unit and integration | `uv run pytest tests/tools/test_generate_procedures_from_spec.py -v` | New and existing tests pass without edits to the existing assertions; the new tests fail when the expansion is removed |
| `tools/generate_procedures_from_spec.py` | Static | `uv run ruff format` and `uv run ruff check` on both files, `uv run mypy tools/generate_procedures_from_spec.py`, `uv run bandit tools/generate_procedures_from_spec.py`, `uv run radon cc tools/generate_procedures_from_spec.py -s`, `uv run vulture tools/generate_procedures_from_spec.py --min-confidence 80` | No findings; `_generate` at B (9) or lower |
| `tools/generate_procedures_from_spec.py` | Smoke on live data | Build a spec from the bodies of the archived procedures of one Plan of the batch with the repeated Rollback and Security texts moved into `default` blocks, generate with `--dry-run` and then into a scratch `--root`, and compare the documents with the archived ones | The generated documents equal the archived ones except the Traceability bullets the tool rewrites |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file), `git diff --stat -- skills/` | Exit 0; no diff under `skills/` |

## Risks
- **Risk**: A default inserted at the wrong position makes the document fail the structure checker → **Mitigation**: the position comes from one template-order tuple pinned by a test against the template's headings, and the integration test runs the real structure checker on the output.
- **Risk**: A shared text duplicated by a hand-written copy in one block → **Mitigation**: the identical text is detected and not added twice (REQ-001); a near-identical copy is the author's text and stays.
- **Risk**: The grammar change breaks an existing spec that has an HTML comment resembling the new delimiters before the first block → **Mitigation**: before the first block such text already fails today (`text before the first procedure delimiter`), so no valid spec contains it; inside a block it stays body text.
- **Risk**: Sibling Plans edit `tools/TOOL_DESCRIPTIONS.md` at the same time → **Mitigation**: they edit other tools' rows; the later Plan rebases on the earlier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Grammar and expansion in `tools/generate_procedures_from_spec.py` | Completed | — | 20261218-124518 |  |
| 2 | Tests in `tests/tools/test_generate_procedures_from_spec.py` | Completed | — | 20261218-124518 |  |
| 3 | Documentation in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-124518 |  |
| 4 | Verification of all three files | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-121052_01_tools_generate_procedures_from_spec.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261218-121052_03_tools_TOOL_DESCRIPTIONS.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195119_wfimp008_spec-shared-defaults.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-115248
- **Evidence revision**: 08344ee7dd787da150656b417d763ba094c49f5a
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Implementation Intent, Required Changes, Acceptance Criteria (shared block exactly once); `tools/generate_procedures_from_spec.py:71-144` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes (defaults for optional sections, override accepted); `templates/implementation-procedure.md:84-99` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-003 | Issue: Constraints, Acceptance Criteria (existing specs unchanged); `tools/generate_procedures_from_spec.py:79-80` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Implementation Intent (keep the whole-spec validation); `tools/generate_procedures_from_spec.py:93-109` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Derived from confirmed evidence |
| REQ-005 | Issue: Required Changes (a block lacking a required section is still rejected); structure check run after the write at `tools/generate_procedures_from_spec.py:214-224` | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Derived from confirmed evidence |
| REQ-006 | Issue: Acceptance Criteria (structure, stale-reference, traceability checks) | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Explicit in issue |
| REQ-007 | Issue: Documentation Impact, Testing Expectations; `tools/TOOL_DESCRIPTIONS.md:205,404`; batch measurement of 172 archived documents | `tools/generate_procedures_from_spec.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-007 | Issue: Documentation Impact, Testing Expectations; `tools/TOOL_DESCRIPTIONS.md:205,404`; batch measurement of 172 archived documents | `tests/tools/test_generate_procedures_from_spec.py` | 2, 4 | AC-4, AC-5, AC-8 | `tests/tools/test_generate_procedures_from_spec.py` | Confirmed by repository evidence |
| REQ-007 | Issue: Documentation Impact, Testing Expectations; `tools/TOOL_DESCRIPTIONS.md:205,404`; batch measurement of 172 archived documents | `tools/TOOL_DESCRIPTIONS.md` | 3, 4 | AC-7 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-121052 -->
