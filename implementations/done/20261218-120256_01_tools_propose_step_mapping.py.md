## Goal
- `REQ-001` to `REQ-005` (the proposal tool): create the read-only tool `tools/propose_step_mapping.py` that prints, per `Implementation steps` item of one Plan, the cited target paths, the verdict (`mapped`, `unmapped`, `uncertain`), the reason, and the `set-step-status` command, and lists target rows that no mapped step modifies as Plan Gap candidates.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module (`propose`, the classifier, the status chooser, the two renderings, `main`) and its companion test module.
- Not in scope: applying statuses, any edit of `tools/close_procedures_batch.py`, `tools/check_plan_target_rows.py`, `tools/manage_workitem_stage.py`, or the Step 4 rules.

## Assumptions
- Step 4 of `skills/plan-to-implementation-procedure/workflow.md` is the rule: only a step that modifies a cited `File Path` is mapped, a step citing a companion maps to the code row's document, a step that only runs checks, records, deploys, or waits is left alone, and an unclear step is treated as unmapped and reported. The tool never decides an unclear step: it prints `uncertain` and no command.
- A step that both runs a check and edits a file modifies a cited file by the rule, but the Issue forbids deciding when the text is ambiguous, so it is `uncertain` (Plan UNK-01). The verb lists are two module-level tuples so one place changes if the owner decides otherwise.
- `In Progress` versus `Completed` is read from where the cited rows' procedures are: `implementations/` (active) versus `implementations/done/`, matched by `Source plan` file name, because Step 4 distinguishes "newly generated this cycle" from "already implemented".
- Overlap judgment (Step 2 overlap report): the Plans for wfimp006, wfimp007, and wfimp008 edit `tools/TOOL_DESCRIPTIONS.md` (other rows), and the first two also `skills/plan-to-implementation-procedure/workflow.md` and the size baseline row; this module is a new file, so it is compatible with all three. The wfimp006 Plan imports `propose` from this module and is sequenced after this Plan.
- Step 3a verification at generation time: `uv run python tools/check_evidence_freshness.py check` reported nothing changed since the recorded revision; `tools/check_plan_citations.py` reported no missing file or out-of-range line; the Plan's cited anchors (`parse_plan_steps` at `tools/close_procedures_batch.py:221`, the candidate list in `_plan_step_report`, `target_rows` at `tools/_workitem_markdown.py:256`, `cmd_set_step_status` at `tools/manage_workitem_stage.py:593`) were read and match.

## Design decisions
- One module of small functions so `main` stays shallow and no function exceeds complexity B (9): `_read_plan(plan_text)` (rows and steps), `_item_lines(plan_text)` (the checklist lines per step number), `_item_kind(line)`, `classify(step, items, owners)` (returns `(verdict, reason)`), `_owners(rows)` (companion map), `_status_for(plan_path, owner_paths, root)`, `propose(plan_path, root) -> Proposal`, `render_text`, `render_json`, `main`.
- `Proposal` (new) and `StepProposal` (new) are frozen dataclasses (`step: int`, `verdict: str`, `cited: tuple[str, ...]`, `owners: tuple[str, ...]`, `reason: str`, `status: str | None`, `command: str | None`); `Proposal.gaps: tuple[str, ...]`. The JSON keys are the field names; they are the contract of the wfimp006 consumer.
- Reuse, do not copy: `parse_plan_steps` of `tools/close_procedures_batch.py` gives number, title, and cited target paths; `target_rows` of `tools/_workitem_markdown.py` gives the rows; `parse_rows` of `tools/check_plan_target_rows.py` gives the `tests` cells for the companion rule (a `tests/` path named by exactly one other row is that row's companion).

## Alternatives considered
- A `--propose` mode of `close_procedures_batch.py` was not chosen: that tool is the verified close after the code is written. A subcommand of `manage_workitem_stage.py` was not chosen: the Issue marks it read-only and that module owns git moves. Deciding mixed steps as `mapped` was not chosen: the Issue forbids deciding when the text is ambiguous.

## Implementation
### Target file
`tools/propose_step_mapping.py` (new)

### Procedure
1. Create the module with the docstring (purpose, usage, output format, exit codes), `from __future__ import annotations`, the `if __package__ in (None, "")` path shim used by the other tools, and the imports above.
2. Add the two verb tuples `CHECK_VERBS` (new) and `MODIFY_VERBS` (new) (lower case, matched as whole words).
3. Add `_item_lines` (new): the checklist lines (`- [ ]` or `- [x]`) of each numbered `Implementation steps` item, keyed by step number, read from the `## Implementation steps` section with `section_bounds`.
4. Add `_item_kind` (new) and `classify` (rules in Method), `_owners` (new), `_status_for` (new), `propose`, the renderers, and `main`.
5. `main(argv=None)`: arguments `plan` (path), `--format {text,json}` (default `text`), `--root DIR` (default repository root, used to find `implementations/`). Exit 0 when no step is `uncertain` and there is no gap, 1 otherwise, 2 for an unreadable Plan or a Plan with no `## Implementation steps` section (message on stderr).

### Method
- `_item_kind(line)`: strip the checkbox, bold marks, and backticks; take the first word lower-cased (two words for `hand off`). `modify` when the first word is in `MODIFY_VERBS` (new); `check` when it is in `CHECK_VERBS` (new) and no `MODIFY_VERBS` (new) word occurs in the rest of the item; `mixed` when it is in `CHECK_VERBS` (new) and a modify word occurs later (for example `Run the generator to drop the entry`); `unknown` otherwise.
- `classify(step, kinds, owners)`:
  - no cited path: `unmapped`, reason `cites no Implementation Target Files path`;
  - no checklist item: `uncertain`, reason `no checklist item to classify`;
  - a cited `tests/` row whose own Related Tests cell is not `itself` and that no other row names (no owner): `uncertain`, reason names the path;
  - any `unknown` or `mixed` item, or both `modify` and `check` items: `uncertain`, reason names the kinds and quotes the Step 4 rule ("mapped when it modifies a cited File Path");
  - all items `check`: `unmapped`, reason `only runs checks, records, deploys, or waits (Step 4)`;
  - all items `modify`: `mapped`, reason `modifies {cited paths}`.
- `owners` of a mapped step: each cited path mapped to its companion owner row path when it is a companion, else itself; deduplicated in row order.
- `_status_for(plan_path, owner_paths, root)`: scan `root/implementations/*.md` and `root/implementations/done/*.md`; a document counts for the Plan when its `Source plan` file name equals the Plan file name (use `source_plan` and `related_target_files` of `tools/_workitem_fields.py`, as `tools/close_procedures_batch.py` does in `archived_targets`) and its first related target is the owner. A cited owner without a document: status `None` and the reason gains `no procedure document for {path}`. Every owner archived: `Completed`. Otherwise (at least one active document): `In Progress`.
- `command` is `uv run python tools/manage_workitem_stage.py set-step-status plan {plan_path} --step {N} {status}` only for a mapped step with a status.
- `gaps`: the non-companion target rows that are in no mapped step's owners, printed as `Plan Gap candidate: no Implementation step modifies {path}`.
- Text rendering, one line each: `step {N} | {verdict} | {status or -} | cited: {paths or -} | {reason}` plus ` | command: {command}` when there is one; `gap {path}` lines; one `summary` line with counts per verdict and the gap count. JSON rendering: `json.dumps` of `{"plan": ..., "steps": [...], "gaps": [...]}` with sorted keys and `indent=2`, byte-identical across runs.

### Details
- No write of any kind: no `atomic_write_text`, no `subprocess`, no git call; the test asserts the Plan bytes and the tree listing are unchanged.
- The module is a leaf for wfimp006, which imports `propose`; keep its public names `propose`, `Proposal` (new), `StepProposal` (new), and `main`.
- Size target far under the 32768 B module gate; if a helper grows the file near 20 KB, stop and report.
- Run `uv run radon cc tools/propose_step_mapping.py -s`: no function above B (9).

### Companion test files
- `tests/tools/test_propose_step_mapping.py` (new)
  - Procedure: create the module with fixture Plans built in `tmp_path` (a target table with a code row, its companion test row, a docs row, a baseline row; `Implementation steps` with a code step, a companion step, a check-only step, a deploy step, a mixed step, and a step citing nothing) and a fake `implementations/` and `implementations/done/` holding minimal documents with `Source plan` and `Related target files`. Write the tests first and confirm each classification test fails against a classifier that returns `mapped` for everything.
  - Tests: code step `mapped` with owners and the exact command for `In Progress` (active document) and `Completed` (archived document); no document gives no command and the reason says so; a companion step maps to the code row's document; check-only and deploy steps are `unmapped`; a step with an editing item and a gate item, a step whose item starts with an unlisted verb, and a step citing an orphan test row are `uncertain` with a reason and no command; a row cited by no mapped step prints the gap line and the exit status is 1, a clean Plan exits 0; the JSON parses with the documented keys and two runs print identical bytes; the Plan bytes and the directory listing are unchanged after a run; a Plan without `## Implementation steps` exits 2; the step numbers and cited paths equal those of `parse_plan_steps` on the same Plan.
  - Validation: `uv run pytest tests/tools/test_propose_step_mapping.py -v`.

## Compatibility considerations
- New file only; no existing tool, option, or test changes. The importable `propose` and the JSON keys are the contract the wfimp006 Plan imports.

## Security considerations
- N/A: reads Plan and procedure documents of this repository and writes nothing.

## Rollback considerations
- N/A: revert the commit; nothing else depends on the file until wfimp006 lands.

## Validation plan
- `uv run pytest tests/tools/test_propose_step_mapping.py -v`; `uv run ruff format` and `uv run ruff check` on both files; `uv run mypy tools/propose_step_mapping.py`; `uv run bandit tools/propose_step_mapping.py`; `uv run radon cc tools/propose_step_mapping.py -s`; `uv run vulture tools/propose_step_mapping.py --min-confidence 80`.
- Smoke on live data: run the tool over `plans/done/20261216-2*flowrev{001,002,003,005,018}*.md` and compare each step's verdict with the recorded Execution Status (a step advanced past `Pending` is mapped, a `Pending` step is unmapped). A confident verdict that contradicts the record is a defect to fix in the verb lists; list every difference and the count of `uncertain` steps per Plan in the implementation report.

## Completion criteria
- `AC-1` to `AC-6` of the Plan; the smoke comparison has no unexplained confident disagreement; the tool is added to `tools/TOOL_DESCRIPTIONS.md` by the row 05 document of this Plan.

## Out of Scope
- Applying statuses; the Step 4 text and the size baseline (rows 03 and 04); the tool rows (row 05); the finish command.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests and confirm the classification tests fail first | Completed | 20261218-124426 | 20261218-124426 |  |
| 2 | Implement the module | Completed | 20261218-124426 | 20261218-124426 | Files: tools/propose_step_mapping.py, tests/tools/test_propose_step_mapping.py; mutation check (classifier always mapped) fails 7 tests; smoke on flowrev001/002/003/005/018: no confident contradiction (uncertain 2/4/1/2/6) |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the smoke comparison | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`
- **Source issue**: issues/20261217-195116_wfimp005_step-mapping-proposal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114701_wfimp005_step-mapping-proposal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120256
- **Related target files**: `tools/propose_step_mapping.py`, `tests/tools/test_propose_step_mapping.py`
