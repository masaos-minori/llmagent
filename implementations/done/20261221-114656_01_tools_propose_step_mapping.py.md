## Goal

- Make `tools/propose_step_mapping.py` decide coverage from the structured `Delete` responsibility of cited target rows, extend its verb lists and tokenizer for the plain-text shapes that remain, and keep `uncertain` only for genuinely ambiguous steps (Plan REQ-001, REQ-002, REQ-003, REQ-005).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: `CHECK_VERBS` starts at `tools/propose_step_mapping.py:49` and `MODIFY_VERBS` at `:65` (neither contains `retire`, `present`, `ask`, or `re-run`); the tokenizer pattern `_WORD` is at line 103 (`[a-z]+`, which splits `re-run`); `_item_kind` is defined at line 176; `classify` at line 216; the gap-building block in `propose` spans lines 322-327; the printed gap line is at `:343`. The tool is 12947 B, under the 32768 B gate, and absent from `tools/check_module_size_tools_baseline.txt`.
- The reproduction run on `plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` re-confirmed at HEAD `d4342e9ef`: `uncertain=3 gaps=10` (Plan Background).
- The archived `Delete`-row population is 207 at the Plan's Step 3 measurement and 208 at this cycle's HEAD (a Plan archived earlier in this batch joined the population; Plan Assumptions 2 says new archived Plans only join it).
- The overlap report for this Plan finds no shared target file (`tools/check_plan_target_overlaps.py` run at Step 2 of this cycle).
- Re-verification 2026-12-21 (memo3 batch): `tools/check_tool_descriptions_sync.py` reports every `tools/*.py` file not backticked anywhere in `tools/TOOL_DESCRIPTIONS.md` (`_EXEMPT` covers only `__init__.py`), so the new `tools/_stepmap_delete_measurement.py` must be backticked in that file. Decision: satisfy this with one sentence at the end of the `## Tool lifecycle` section naming the helper and its Plan; no Index row, keeping the Plan's no-inventory decision (the underscore already keeps it out of the stage-1 inventory loop).

## Design decisions

- Key coverage on the parsed `responsibility` cell (Plan Design): a cited row whose `responsibility.strip()` starts with `Delete` is covered by the citation itself — the verb in the checklist item is not the evidence for a deletion (REQ-001).
- Coverage is computed per cited row with a new per-item naming helper (below, marked (new)): an item names a row when its text contains that row's full path. Row coverage is: `Delete` citation; or a modify-kind item names it; or (rows whose responsibility is `Modify`) a mixed-kind item names it; or no item names it and some item in the step is modify-kind (preserves today's whole-step `{modify}` behavior).
- Keep the existing early returns and the check-only `unmapped` outcome, and keep the `uncertain` catch-all for coverage conflicts and unknown kinds, so the verdict vocabulary and exit codes are untouched (REQ-003, REQ-005). The gap block itself needs no change: a `Delete` row covered through a mapped step leaves the covered set through the existing owners path, and a `Delete` row cited by no step stays a gap (REQ-001 second sentence).
- Tokenizer: extend `_WORD` to keep internal hyphens (`[a-z]+` extended with an optional `-word` repetition) rather than pre-splitting items, because backticked names are already stripped before tokenizing and prose words keep working (Plan Design tokenizer risk).

## Alternatives considered

- Classify `Delete` rows from verbs only (adding `retire` everywhere and nothing structured): rejected — the Plan's central finding is that the parsed responsibility already carries the answer, and verb guessing produced the false gaps in the reproduction.
- Change `tools/finish_plan_procedures.py`'s refusal gate: rejected — the consumer's gate keeps its meaning once verdicts are correct (Plan Design Consumer check); only its tests run in validation.

## Implementation
### Target file
`tools/propose_step_mapping.py`

### Procedure
1. Verb lists (REQ-002): add `retire` to `MODIFY_VERBS` (tuple starting at `tools/propose_step_mapping.py:65`); add `present`, `ask`, and `re-run` to `CHECK_VERBS` (tuple starting at `:49`).
2. Tokenizer (REQ-002): extend `_WORD` at `tools/propose_step_mapping.py:103` so a token may contain internal hyphens (pattern `[a-z]+` extended to allow repeated `-`-then-letters segments), keeping lowercase-only matching.
3. Structured `Delete` coverage (REQ-001): build a helper `_delete_row_paths` (new) that returns the row paths whose `responsibility.strip()` starts with `Delete`, add its result to the `_Context` built in `propose`, and add a helper `_item_named_paths` (new) that returns which row paths a checklist item line names by containing the full row path.
4. Coverage-based verdict (REQ-001, REQ-003): in `classify` (defined at `tools/propose_step_mapping.py:216`, called by `_propose_step`), keep the no-cited, no-kinds, and orphan-test-row returns; then mark each cited row covered when it is a `Delete` row, when a modify-kind item names it, when its own responsibility is `Modify` and a mixed-kind item names it, or when no item names it and the step has a modify-kind item. Map the step when every cited row is covered (reason keeps the current `modifies {paths}` shape); keep `unmapped` for the check-only case where uncovered ordinary rows remain; return `uncertain` for the coverage-conflict case (an uncovered `Modify`-responsibility row named only by check items) and the existing mixture catch-all.
5. Fail-first evidence (REQ-004): before landing step 4, run the companion tests from the tests row document against this unmodified code and record which of them fail; then land the changes.
6. Measurement helper (REQ-007): add a private helper `tools/_stepmap_delete_measurement.py` (new) that runs `propose` over every `plans/done/` file carrying a `Delete` responsibility row and prints per-Plan verdict summaries; store its output outside the repository tree under `/tmp/opencode`. The leading underscore keeps it out of the tool inventory gates (Plan Design: no tool added to the inventory). Run it before the code changes (Phase 1 baseline, also re-confirming the recorded `uncertain=3 gaps=10` toolretire001 line) and after (Phase 3 diff for the cycle report).

### Method
- `responsibility.strip().startswith("Delete")` is the only responsibility test (Plan Assumptions 1 covers bare `Delete`, `Delete:`, and longer phrases); no other row responsibility gains new meaning.
- Item naming uses exact full-path substring containment in the item line, so backticked citations and plain paths both count and partial names do not.
- Exit codes and the `mapped` / `unmapped` / `uncertain` vocabulary are unchanged (REQ-005); `render_text` and its `gap Plan Gap candidate: no Implementation step modifies {path}` line at `:343` stay as-is.

### Details
- `classify` signature grows by one parameter (the delete-row path set or the extended `_Context`); only `_propose_step` calls it inside the module, and the module's cross-file API (`Proposal`, `propose`, `ProposalError`) is unchanged — `tools/finish_plan_procedures.py` imports exactly those (its lines 45 and 200, checked this cycle).
- The mixed-kind item kind already exists in `_item_kind` (a check verb with a modify verb later in the item); today it falls into the `uncertain` catch-all — the coverage rule is what maps such steps when their cited rows are covered (Plan Design mixed-step decision, needed for the toolretire001 phase-3 items).
- Expected reproduction outcome after the change: `summary mapped=3 unmapped=0 uncertain=0 gaps=0`, exit 0 (Plan Validation plan).

## Compatibility considerations

- `tools/finish_plan_procedures.py` (importer of `Proposal`/`propose`) keeps its API; its suite runs in validation (AC-004).
- Tokenizer change risk (Plan Risks): the 16 existing companion tests plus the 207/208-Plan measurement diff surface any classification shift on archived Plans.
- Measurement executed at implementation: the pre-change run over the archived `plans/done/` population (75 Delete-row Plans, pre-change tool from a `git archive` scratch clone at `/tmp/opencode/stepmap_pre_114656`, output `/tmp/opencode/stepmap_measure_pre.txt`) re-confirmed the toolretire001 line `uncertain=3 gaps=10`; the post-change run (`/tmp/opencode/stepmap_measure_post.txt`) moved 28 Plans, every shift resolving `uncertain` verdicts and shrinking `gaps` (none reversed). The lifecycle sentence in `tools/TOOL_DESCRIPTIONS.md` backticks the bare file name because `check_tool_descriptions_sync.py` matches `` `name.py` `` without a path separator.
- The skill-file sentence this Plan adds is the skill row document's job, not this document's.

## Security considerations

- N/A: read-only proposal logic change; the measurement helper reads Plans and writes only under `/tmp/opencode`.

## Rollback considerations

- `git revert` of the implementing commit restores the lists, tokenizer, and classify logic; the measurement helper is removed by the same revert.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/propose_step_mapping.py` | Unit (fixture Plan text) | `uv run pytest tests/tools/test_propose_step_mapping.py -m "not integration and not production_paths_allowed"` | 16 existing plus the new tests pass (AC-002, AC-003) |
| `tools/propose_step_mapping.py` | Real-Plan regression | `uv run python tools/propose_step_mapping.py plans/done/20261220-112906_toolretire001_retire-unreferenced-tools.md` | `summary mapped=3 unmapped=0 uncertain=0 gaps=0`, exit 0 (AC-001) |
| `tools/finish_plan_procedures.py` | Consumer unit | `uv run pytest tests/tools/test_finish_plan_procedures.py -m "not integration and not production_paths_allowed"` | All pass unchanged (AC-004) |
| Archived `Delete`-row Plans | Measurement diff | `tools/_stepmap_delete_measurement.py` before and after | Every changed verdict listed for the cycle report (AC-005) |
| Static analysis | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/propose_step_mapping.py` | Clean |

## Completion criteria

- The toolretire001 run maps all three steps with no gap lines; the new verb and tokenizer tests pass; coverage-conflict and check-only fixtures keep `uncertain` / `unmapped`; the consumer suite is unchanged; before/after measurement diffs are recorded (Plan AC-001..AC-005 for this file).

## Out of Scope

- The skill-file sentence (the skill row document). The new companion tests (the tests row document). Editing any archived Plan (Plan Out-of-Scope). The `run_validation_gates.py` deletion gap (separate already-archived Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — |  |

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
- **Requirement ID**: REQ-001 (Delete-row coverage), REQ-002 (verbs and tokenizer), REQ-003 (preserved uncertain/unmapped), REQ-005 (vocabulary and exit codes)
- **Source issue**: issues/20261220-122354_stepmap001_step-map-deletions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-075451_stepmap001_step-map-deletions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-114656
- **Related target files**: `tools/propose_step_mapping.py`
