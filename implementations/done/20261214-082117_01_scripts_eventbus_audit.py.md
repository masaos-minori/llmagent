## Goal
- Reword the docstrings of `scripts/eventbus/audit.py` so the module describes what its code does — one structured JSON line written to the application log through the module logger — and not an audit-store record, without touching any emitted value, field, level, option, signature, or import (`REQ-001`: the three emission first lines name the application-log destination; `REQ-002`: each body states the line is not an audit-store record; `REQ-003`: the two payload class docstrings use the payload wording with the symbols unchanged; `REQ-004`: no behavior change; `REQ-006`: the generated row stays a single sentence; `REQ-007`: the retired phrase disappears from `docs/` through the regeneration procedures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-read the file immediately before editing and re-check the three call sites, measured 2026-12-14 at `scripts/eventbus/audit.py` lines 135 (`logger.warning`), 169 and 216 (`logger.info`); the Plan's earlier line numbers (143, 176, and the `logger` definition at 36) were corrected this cycle to 135, 169, and 38.
- Plan `UNK-01` (recommended, proceeded per memo2's owner-confirmation policy): the EventBus audit output stays outside the audit store; this procedure changes wording only and adds no import. The EventBus chapter owner confirms.
- Plan `UNK-02` (recommended): the payload field names `event`, `ts`, `error_type`, and `detail` stay; a rename would change emitted JSON and is a separate Issue.
- Plan `UNK-03` (recommended, in scope): the two payload class docstrings are reworded to the payload wording, keeping both symbol names. The owner confirms during procedure review.
- Plan `UNK-04` (recommended): no docstring first line names a log level, because the three call sites use two levels.
- The generator copies only the docstring's first line into the manifest and the table (`tools/generate_reference_table.py` `_first_docstring_line`), so every recommended first line below stays one physical line; the sibling procedures `20261214-082117_02` and `20261214-082117_03` regenerate the two generated files in the same commit chain.

## Design decisions
- Name the destination with the chapter's own vocabulary — `docs/24_eventbus/eventbus_00_document-guide.md` line 77 and `eventbus_09_publish_durability.md` line 21 already call this output an operational log outside the EventBus database — and cite nothing in the docstrings; `docs/24_eventbus/eventbus_07_configuration-and-operations.md` line 196 keeps ownership of where the log goes in a deployment (Plan Design Ownership boundary).
- Keep each generated row a single sentence with no `|` character and no destination narrative (`REQ-006`), because the manifest summary is the docstring's first line verbatim.
- Put the not-audit-store clarification in the blank-line-separated body paragraph above each `Args:` block, which the generator never copies (Plan Implementation Intent).

## Alternatives considered
- Route the EventBus output through the audit client instead of rewording: rejected as out of scope (`UNK-01`) — it is a layer and ADR decision (`ADR-006` line 52 with INV-18 at line 215, `.importlinter`), not a wording change.
- Rename the payload keys to the normalization-map names: rejected (`UNK-02`) — the map governs store records and this output is not one; renaming would change emitted JSON.
- Name the emitted log level in each first line: rejected (`UNK-04`) — the two levels at the call sites would make the single-sentence row inaccurate for at least one function.

## Implementation
### Target file
`scripts/eventbus/audit.py`

### Procedure
- Edit five docstrings: replace the three emission summary lines (measured at lines 115, 146, 183), insert one body sentence above each `Args:` block, and replace the two payload class docstring lines (measured at lines 47 and 63). No other line changes.

### Method
- Six Edits (three summary replacements, three body-sentence insertions, two summary replacements for the classes; the `log_authorization_change` insertion merges into its existing body paragraph). Keep Google-style layout: summary line, blank line, body paragraph, blank line, `Args:` block.

### Details
- Emission summary lines (one physical line each, no log level named):
  - `log_auth_failure`: `"""Write one structured EventBus audit log line to the application log for an authorization failure.`
  - `log_privileged_action`: `"""Write one structured EventBus audit log line to the application log for a privileged action.`
  - `log_authorization_change`: `"""Write one structured EventBus audit log line to the application log for an authorization change.`
- Body sentence, inserted as its own paragraph above each `Args:` block:

  The audit line is an operational log entry written to the application log, not a record appended to the audit store.

  For `log_authorization_change`, place it as the first sentence of the existing body paragraph, keeping the paragraph's remaining sentences ("The payload keeps the \"privileged_action\" event type and every audit key, plus the two required generation fields.") intact.
- Payload class docstrings:
  - `AuditRecord` (line 47): `"""Structured payload for one EventBus audit log line."""`
  - `AuthzChangeRecord` (line 63): `"""Audit log-line payload for an authorization change; both generations are required."""`
- Do not touch: the module docstring and its "Error Type Vocabulary" and "Detail Field Semantics" sections, the `Args:` blocks, `logger = logging.getLogger(__name__)` (line 38), the call lines at 135, 169 and 216, `orjson.dumps(record, option=orjson.OPT_SORT_KEYS)`, the record keys, the signatures, or the imports (`REQ-004`, AC-4).
- Verification results for this cycle, measured before the edit at head 17ffba811. `scripts/eventbus/audit.py`:47, 63, 115, 146, and 183 read as recorded, the three call sites read at lines 135, 169, and 216, and the logger definition reads at line 38. Every anchor read clean.
- Correction found during verification. The Details quotation of the existing body paragraph uses the payload wording, while the source paragraph at line 185 read with the record wording. The clarification was inserted as the first sentence of that paragraph and the paragraph was re-wrapped, so the docstring keeps the blank line between the summary line and the body, which the first draft of this edit had lost.
- Verification results after the edit. Both phrase searches report no hit in the file. The three call statements are unchanged and now read at lines 137, 173, and 221 after the insertions. ruff format, ruff check, bandit, and check_docstrings exit 0; radon reports all A with maximum 3; vulture reports nothing; mypy reports no issue in 732 source files; and the five test modules pass with 161 tests.
- Coverage note for the plan row 8. The coverage run reports no covered line in the diff, because every changed line is a docstring. The full run reported one failure in tests/shared/test_mcp_dedup_concurrency.py, which passes when run alone, so it is a flaky concurrency test under parallel execution and not a consequence of this procedure. It is reported for the owner, and no baseline file was edited.

## Compatibility considerations
- The three retired phrases exist in the generated manifest (`registry/manifests/eventbus_api.yaml` summary cells) and the guarded table block (`docs/24_eventbus/eventbus_08_reference_api.md` lines 56-60); `tools/generate_reference_table.py --check` reports drift in either direction, so this procedure and the two regeneration procedures must land in the same commit (Plan `REQ-005`).
- Five EventBus test modules exercise these functions through the routes and no test asserts on the docstring text (Plan `Tests` coverage note), so no test change applies.

## Security considerations
- No behavior, import, or emitted value changes; `uv run bandit scripts/eventbus/audit.py -c pyproject.toml -ll` must stay at 0 issues with the file scanned (`AC-7`), and the layer contract (`scripts/eventbus/` may depend on `shared/` only) is untouched because no import is added.

## Rollback considerations
- Revert the commit. If only the wording is reverted, re-running `uv run python tools/generate_reference_table.py --manifests` returns the manifest and the reference table to the prior rows (Plan Risk 6 mitigation); never hand-edit either generated file.

## Validation plan
- `rg -n "JSON-lines audit record" scripts/eventbus/audit.py` — no hit; each emission docstring names the application log and states the line is not an audit-store record (AC-1).
- `rg -n "audit record" scripts/eventbus/audit.py` — no hit for a payload or an emitted line; `AuditRecord` and `AuthzChangeRecord` still exist with the same names and fields (AC-2).
- `rg -n "logger\.(warning|info)" scripts/eventbus/audit.py` — the same three lines at 135, 169 and 216 as before the edit (Validation plan row 1).
- `git diff scripts/eventbus/audit.py` — every changed line lies inside a docstring; the `logger.warning`, `logger.info`, `orjson.dumps(record, option=orjson.OPT_SORT_KEYS)`, record-key, signature, and import lines are unchanged (AC-4).
- `uv run pytest tests/eventbus/test_eventbus_auth.py tests/eventbus/test_eventbus_dlq.py tests/eventbus/test_authz_generation_ttl.py tests/eventbus/test_admin_topics_authorization.py tests/eventbus/test_eventbus_replay_pagination.py -q -p no:randomly` — all pass, no test change (AC-5).
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` — no new error (AC-5).
- `uv run ruff format --check scripts/eventbus/audit.py`, `uv run ruff check scripts/eventbus/audit.py`, `uv run bandit scripts/eventbus/audit.py -c pyproject.toml -ll`, `uv run python tools/check_docstrings.py` — all exit 0 (AC-7).
- `uv run radon cc scripts/eventbus/audit.py -s` and `uv run vulture scripts/eventbus/audit.py --min-confidence 80` — same grades as the recorded baseline (all A, maximum 3; no vulture finding) (Validation plan row 5).
- After the two regeneration procedures run: `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — the changed lines meet 90% (AC-7, Validation plan row 8).

## Completion criteria
- The three emission docstrings name the application-log destination in one physical line each and state in their body that the line is not an audit-store record; the two class docstrings use the payload wording with both symbol names unchanged; the file contains no "JSON-lines audit record" phrase and no "audit record" phrase describing a payload or an emitted line; every diff hunk lies inside a docstring; the five test modules, mypy, ruff, bandit, and `check_docstrings.py` all pass.

## Out of Scope
- The module docstring and its "Error Type Vocabulary" and "Detail Field Semantics" sections; the payload field names (`UNK-02`); routing this output into the audit store or importing the audit client or `audit_store` (`UNK-01`); the emitted levels, record fields, `orjson.OPT_SORT_KEYS`, and the signatures; the EventBus chapter's operational-log statements; the MCP chapter's audit wording (doc001, doc002); `registry/manifests/eventbus_api.yaml` and `docs/24_eventbus/eventbus_08_reference_api.md`, which the sibling procedures regenerate through the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the five docstrings and add the three body sentences per Procedure/Method/Details | Completed | 20261214-151000 | 20261214-151000 | re-read the file and the call sites at 135, 169, 216 first Five docstrings reworded and three body sentences added. The paragraph insertion for the authorization-change docstring was re-wrapped to keep the blank line between the summary line and the body, and the quotation in Details did not match the source wording, which is recorded as a correction. |
| 2 | Run the searches, the five test modules, and the lint/type/security gates in the Validation plan | Completed | 20261214-151000 | 20261214-151000 | regeneration itself belongs to procedures 02 and 03 Phrase searches read clean, the three call statements are unchanged, and ruff, bandit, mypy, check_docstrings, radon, and vulture all pass. The five test modules pass with 161 tests, and the coverage row shows no covered line in the diff because every changed line is a docstring. The one full-suite failure is a flaky concurrency test that passes alone. |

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
- **Requirement ID**: `REQ-001` (emission first lines), `REQ-002` (not-audit-store paragraph), `REQ-003` (payload class docstrings), `REQ-004` (no behavior change), `REQ-006` (single-sentence generated row), `REQ-007` (retired phrase removed)
- **Source issue**: `issues/done/20261213-134937_doc003_eventbus-audit-record-wording.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-215340_doc003_eventbus-audit-record-wording.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-082117
- **Related target files**: `scripts/eventbus/audit.py`
