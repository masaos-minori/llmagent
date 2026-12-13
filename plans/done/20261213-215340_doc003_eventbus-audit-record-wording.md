## Goal
- Name the destination of the EventBus audit helper in its own docstrings, so the generated reference table says what the code does — one JSON line written to the application log through the module logger — instead of calling the output an audit record.

## Priority
Medium

## Scope
- **In-Scope**: the first lines of the three emission docstrings of `scripts/eventbus/audit.py` (`log_auth_failure` at line 107, `log_privileged_action` at line 138, `log_authorization_change` at line 172); the two payload class docstrings (`AuditRecord` at line 46, `AuthzChangeRecord` at line 62) under the recommended answer to `UNK-03`; the one-sentence "not an audit-store record" clause added to each emission docstring body; the manifest summaries and the generated table rows that `tools/generate_reference_table.py --manifests` rewrites from those docstrings.
- **Out-of-Scope**: the module docstring of `scripts/eventbus/audit.py` and its "Error Type Vocabulary" and "Detail Field Semantics" sections; the payload field names `event`, `ts`, `error_type`, `detail` (`UNK-02`); routing EventBus audit output into the audit store, or importing the audit client or `audit_store` into `scripts/eventbus/` (`UNK-01`); the emitted log levels, the record fields, the `orjson.OPT_SORT_KEYS` option, and the function signatures; the EventBus chapter's operational-log statements, which stay the place the destination is described; the MCP chapter's audit wording, which the two sibling Issues own.
- **Dependencies**: `N/A: none`. Sequencing-only note: the sibling Issues doc001 and doc002 edit other chapters' audit wording and are already planned, so this Plan touches only the EventBus surface. No Plan in `plans/` currently targets a file this Plan targets (Step 8b report).

## Background
`plans/done/20261207-093229_auditsql003followup_recorded-follow-up-findings.md` looked at these functions and deliberately excluded them, recording that the EventBus audit functions log JSON records through the standard logger and are a separate surface the migrated model does not cover. No issue named them until this one.

Evidence read at the current revision (Step 2):

- (Explicit in code — `scripts/eventbus/audit.py` lines 38, 135, 169, 216; re-verified 2026-12-14) `logger = logging.getLogger(__name__)`; `log_auth_failure` ends with `logger.warning(orjson.dumps(record, option=orjson.OPT_SORT_KEYS).decode())`, while `log_privileged_action` and `log_authorization_change` use `logger.info(...)` with the same dump. No module under `scripts/eventbus/` imports the audit client or `audit_store` (`rg -rn "audit_store|AuditClient" scripts/eventbus/` reports no hit).
- (Documentation only — `docs/24_eventbus/eventbus_08_reference_api.md` lines 56-60) five generated rows carry the term: the `AuditRecord` row reads "Structured payload for one EventBus audit record.", the `AuthzChangeRecord` row reads "Audit record for an authorization change; both generations are required.", and the three emission rows read "Emit one JSON-lines audit record for …".
- (Explicit in code — `scripts/eventbus/audit.py` lines 115, 146, 183) the three emission docstrings' first lines are the source of those three table cells: `"""Emit one JSON-lines audit record for an authorization failure.`, `… for a privileged action.`, `… for an authorization change.`
- (Explicit in code — `tools/generate_reference_table.py` lines 296-300, 323-343 and the `--manifests` mode) the summary of each generated row is `_first_docstring_line(node)` — the first line of the live docstring — written into `registry/manifests/<domain>_api.yaml` and then rendered into the guarded block of the document; `--check` is the two-way drift check (manifest-vs-source and block-vs-manifest). `registry/manifests/eventbus_api.yaml` lines 40-47 and 50-65 hold a generated copy of these summaries, so the manifest is a generated file that changes in the same commit and MUST NOT be hand-edited.
- (Documentation only — `docs/24_eventbus/eventbus_00_document-guide.md` line 77, `eventbus_01_system-overview.md` line 38, `eventbus_06_persistence_schema_and_replay.md` line 56, `eventbus_09_publish_durability.md` line 21, `eventbus_07_configuration-and-operations.md` line 196) the chapter already calls this output an operational log outside the EventBus database, and `eventbus_07` line 196 states that the destination is defined by the deployment.
- (Documentation only — `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289 and `docs/41_db/db_10_audit_store.md` lines 60-100) in this repository "audit record" means a record appended through the audit client to the audit store, and an application log line is never one.

## Problem
The generated table tells a reader that the helper emits an audit record, and in this repository that term means a row in the audit store. `rg -rn "JSON-lines audit record" docs/` reports exactly three hits, all in `docs/24_eventbus/eventbus_08_reference_api.md` lines 58-60, and the same three phrases sit in the source docstrings at `scripts/eventbus/audit.py` lines 115, 146, 183, so a document-only edit would be overwritten by the next regeneration and reported as drift.

Step 2 verification corrected two claims the Issue states imprecisely:

- The Issue's Background says each function writes with `logger.warning(...)`. Only `log_auth_failure` does (`scripts/eventbus/audit.py` line 135); `log_privileged_action` (line 169) and `log_authorization_change` (line 216) write with `logger.info(...)`. The correction does not change the required fix — all three write a JSON line through the module logger — but the Plan must not restate the levels as uniform, and `REQ-003` keeps all three as they are.
- The Issue's target list makes `registry/manifests/eventbus_api.yaml` conditional on the manifest "carrying summary text rather than reading it from the docstrings". Both are true: the generator reads the docstring's first line and stores that text in the manifest (`tools/generate_reference_table.py` lines 296-300, 323-343), which is why `--check` compares manifest against source. Regenerating with `--manifests` therefore rewrites the manifest and the document from the corrected docstrings, so the manifest is a third target row rather than an untouched file.
- Two more generated rows carry the same term without the "JSON-lines" prefix: the `AuditRecord` and `AuthzChangeRecord` class rows at `docs/24_eventbus/eventbus_08_reference_api.md` lines 56-57. They change only if the class docstrings are reworded, which `UNK-03` records with the recommended answer yes.

The consequence for a reader is a search of the audit store for EventBus authorization failures or privileged actions, which returns nothing.

## Reason for Change
The chapter already states the correct model in five places, and the store contract fixes the meaning of "audit record". The stale wording is in a generated surface that a check enforces, so the only durable fix is the docstring plus a regeneration in the same commit.

## Implementation Intent
Reword the docstring first lines so each names the destination the code implements, and keep the generated row a single sentence: "Write one structured EventBus audit log line to the application log for …", matching the chapter's own vocabulary ("structured … audit logs are operational logs"). Put the clarification that the line is not an audit-store record in the docstring body, in the blank-line-separated paragraph before the existing `Args:` block, because the generator copies only the first line into the manifest and the table. Reword the two class docstrings to describe the payload for one audit log line (`UNK-03`, recommended), keeping both symbol names. Do not name a log level in a docstring first line: the three call sites use two different levels (`UNK-04`). Keep the module docstring, its two vocabulary sections, the `Args:` blocks, the record fields, the sort option, and every signature unchanged; do not add an import of the audit client, which `skills/DESIGN.md` and `.importlinter` would also constrain for this layer. Regenerate the manifest and the document with `uv run python tools/generate_reference_table.py --manifests` and never edit the guarded block or the manifest by hand.

## Requirements
- `REQ-001`: Each of the three emission docstrings' first line names the destination as one structured audit log line written to the application log, and none of the three calls the output an audit record.
- `REQ-002`: Each emission docstring body states, in its own paragraph, that the line is not an audit-store record.
- `REQ-003`: The two payload class docstrings describe the payload for one EventBus audit log line, and the symbol names `AuditRecord` and `AuthzChangeRecord` are unchanged.
- `REQ-004`: No emitted value, record field, log level, `orjson` option, signature, symbol, import, or call site changes.
- `REQ-005`: `registry/manifests/eventbus_api.yaml` and `docs/24_eventbus/eventbus_08_reference_api.md` change only through `uv run python tools/generate_reference_table.py --manifests`, and the generated block stays inside its guard comments.
- `REQ-006`: The reworded rows stay a single sentence each, contain no `|` character, and add no destination narrative to the document beyond the tool's own summary.
- `REQ-007`: No document under `docs/` keeps the phrase "JSON-lines audit record".

## Implementation Target Files
**Freeze status**: Frozen (all three rows `Verified` per `rules/workflow-lifecycle.md` "Implementation Target Files Validation (Plan Freeze)"; `tools/finalize_plan.py` pre-freeze checks passed and the post-freeze overlap report is recorded in Assumptions)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/audit.py` | Reword the three emission docstring first lines, add the not-an-audit-store-record paragraph, and reword the two payload class docstrings | Lines 115, 146, 183 say "Emit one JSON-lines audit record …" while lines 135, 169, 216 write a JSON line through the module logger; lines 47 and 63 call the payloads audit records | REQ-001 to REQ-004, REQ-006, REQ-007; AC-1, AC-2, AC-4, AC-5 | `logger = logging.getLogger(__name__)` at line 38; `logger.warning(...)` at line 135 and `logger.info(...)` at lines 169 and 216; `rg -rn "audit_store\|AuditClient" scripts/eventbus/` reports no hit (checked in Step 2) | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Verified |
| `registry/manifests/eventbus_api.yaml` | Carry the regenerated summaries for the five rows of this module | Lines 40-47 and 50-65 store the generated copy of the docstring first lines, which the drift check compares with the source | REQ-005, REQ-006; AC-3 | `entries` rows at lines 40-47 (`AuditRecord`, `AuthzChangeRecord`) and 50-65 (the three emission functions); `_first_docstring_line` at `tools/generate_reference_table.py` line 296 (checked in Step 2) | `tests/tools/test_generate_reference_table.py`, itself | Verified |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Carry the regenerated rows for the five symbols of this module | Lines 56-60 read "… audit record …", generated from the docstrings through this manifest | REQ-005, REQ-006, REQ-007; AC-3, AC-6 | Lines 56-60; guard comment "Generated from `registry/manifests/eventbus_api.yaml`" above the block (checked in Step 2) | `tests/tools/test_generate_reference_table.py`, itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/24_eventbus/eventbus_00_document-guide.md` | Line 77 states that structured security audit logs are separate operational logs, which the new wording must match | REQ-001, REQ-006 |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Line 196 owns the statement that the destination is defined by the deployment, which the reference table must not restate | REQ-006 |
| `docs/24_eventbus/eventbus_09_publish_durability.md` | Line 21 states the same operational-log boundary for the durability discussion | REQ-006 |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Lines 279-289 define the term this Plan stops applying to the EventBus output: an audit record is appended through the audit client and an application log line is never one | REQ-001, REQ-002 |
| `docs/41_db/db_10_audit_store.md` | Owner of the record contract and of the normalization map whose names the payload keeps (`UNK-02`) | REQ-002, UNK-02 |
| `tools/generate_reference_table.py` | Defines how a docstring first line becomes a manifest summary and then a table row, and what `--manifests` and `--check` do | REQ-005, REQ-006 |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | The ADR the Issue's first Unresolved Question cites, and the chapter statements' authority for keeping this output outside the store | UNK-01 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg -n "JSON-lines audit record" scripts/eventbus/audit.py` reports no hit, and each of the three emission docstrings names the application log as the destination and states that the line is not an audit-store record.
- `AC-2` (REQ-003): `rg -n "audit record" scripts/eventbus/audit.py` reports no hit for a payload or an emitted line; the symbols `AuditRecord` and `AuthzChangeRecord` still exist with the same names and fields.
- `AC-3` (REQ-005): `uv run python tools/generate_reference_table.py --manifests` then `uv run python tools/generate_reference_table.py --check` exit 0, and `git diff` shows `registry/manifests/eventbus_api.yaml` and `docs/24_eventbus/eventbus_08_reference_api.md` changed only in the summary cells of the five rows of this module.
- `AC-4` (REQ-004): every changed line of `git diff scripts/eventbus/audit.py` lies inside a docstring; the `logger.warning`, `logger.info`, `orjson.dumps(record, option=orjson.OPT_SORT_KEYS)`, record-key, signature, and import lines are unchanged.
- `AC-5` (REQ-004): `uv run pytest tests/eventbus/test_eventbus_auth.py tests/eventbus/test_eventbus_dlq.py tests/eventbus/test_authz_generation_ttl.py tests/eventbus/test_admin_topics_authorization.py tests/eventbus/test_eventbus_replay_pagination.py` passes, and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new error.
- `AC-6` (REQ-006, REQ-007): `rg -rn "JSON-lines audit record" docs/` reports no hit, and each of the five regenerated rows in `docs/24_eventbus/eventbus_08_reference_api.md` is a single sentence with no `|` inside it.
- `AC-7`: `uv run ruff format --check scripts/eventbus/audit.py`, `uv run ruff check scripts/eventbus/audit.py`, `uv run bandit scripts/eventbus/audit.py -c pyproject.toml -ll`, `uv run python tools/check_docstrings.py`, and `uv run python tools/run_validation_gates.py` pass, and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` passes for the changed lines.

## Tests
- `REQ-001` to `REQ-003`: read each reworded docstring against the call sites at `scripts/eventbus/audit.py` lines 135, 169, 216; a docstring that names a destination the code does not implement, or that names one uniform log level, is a finding.
- `REQ-004`: the diff review of `AC-4` plus the impact-based run of `AC-5`. Coverage state recorded: no test asserts on the text of these docstrings, and the five test modules above exercise the functions through the EventBus routes; the Plan adds no test for a docstring, per the Issue's Testing Expectations.
- `REQ-005`, `REQ-006`: `tools/generate_reference_table.py --manifests` and `--check`, and the row review of `AC-3` and `AC-6`.
- `REQ-007`: the `rg` search of `AC-6` with its hit list recorded.
- Regression: the five test modules of `AC-5` are the impact-based regression check for a change to this module.

## Documentation Impact
One generated document changes, and only through regeneration: `docs/24_eventbus/eventbus_08_reference_api.md`, located through `docs/00_index.md` "Document References by Task" (EventBus spec rows). The affected information is the destination of the EventBus audit output. `docs/24_eventbus/eventbus_00_document-guide.md`, `eventbus_01_system-overview.md`, `eventbus_06_persistence_schema_and_replay.md`, `eventbus_07_configuration-and-operations.md`, and `eventbus_09_publish_durability.md` already state that this output is an operational log and are not edited. No Known Issue or Needs Confirmation entry is added, and no change history is recorded.

## Assumptions
- The EventBus audit output stays outside the audit store, so this Plan changes wording only (`UNK-01`, recommended). Falsifiable by the owner of the EventBus chapter deciding to route this output through the audit client.
- The payload field names stay as they are, because the normalization map governs store records and this output is not one (`UNK-02`, recommended).
- The generator keeps copying the docstring's first line into the manifest and the table; verified at the current revision in `tools/generate_reference_table.py` lines 296-343.
- Step 8b overlap report: no other `Frozen` Plan in `plans/` targets `scripts/eventbus/audit.py`, `registry/manifests/eventbus_api.yaml`, or `docs/24_eventbus/eventbus_08_reference_api.md` (checked after the freeze).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether EventBus audit output should reach the audit store at all | No repository decision routes this output through the audit client, and none states that it must not | Recommended: no. `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` line 52 and its INV-18 at line 215 state that structured security audit records are operational logs rather than an EventBus store, and the five chapter statements repeat it, so this Plan changes wording only. Owner of the EventBus chapter confirms | False |
| UNK-02 | Whether the payload field names (`event`, `ts`, `error_type`, `detail`) should migrate to the contract names in the normalization map | The map governs store records; no document states whether it also governs this log payload | Recommended: keep them, because the output is not a store record and renaming the keys would change emitted JSON. Owner confirms; a rename is a separate Issue | False |
| UNK-03 | Whether the two payload class docstrings should also stop using "audit record" | No document states the wording for a payload type that is not a store record | Recommended: yes, word them as the payload for one EventBus audit log line, keeping the symbol names; this Plan includes them in scope on that basis and the owner confirms during procedure review | False |
| UNK-04 | Whether a docstring first line should name the emitted log level | The three call sites use two levels: `logger.warning` at line 135, `logger.info` at lines 169 and 216; no document states which level each event class uses | Recommended: name the destination, not the level, so the generated one-sentence row stays accurate for all three and no level is implied | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/audit.py` | Modify | Medium: code, 18 call sites under scripts/eventbus and five EventBus test modules exercise these functions | 1 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/eventbus_api.yaml` | Modify | Low: generated manifest, read by the generator and the drift check | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Low: generated documentation table | 10 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (3 target files; one Python target, so the validation quality baseline applies).

- Verification: every claim of the Issue was re-read at the current revision (Background). Three corrections came out of it: the log levels are not uniform, the manifest is a generated target rather than an optional one, and two class rows carry the same term without the "JSON-lines" prefix (`UNK-03`).
- Generated-surface pipeline: docstring first line → `registry/manifests/eventbus_api.yaml` summary → guarded table block in `docs/24_eventbus/eventbus_08_reference_api.md`. `--manifests` rewrites both generated files from the source; `--check` reports drift in either direction. The fix therefore starts in the docstrings and the two generated files are touched only by the tool, which is what `REQ-005` and `AC-3` enforce.
- Ownership boundary: `docs/24_eventbus/eventbus_07_configuration-and-operations.md` line 196 owns where the log goes in a deployment, and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289 own the audit-record term. The docstring names the destination the code implements and cites nothing; the reference table stays the tool's own one-sentence summary, per `skills/DESIGN.md` "Docs content policy — remove".
- Layer contract: `scripts/eventbus/` may depend on `shared/` only (`rules/env.md` "Architecture", `.importlinter`). This Plan adds no import, and routing this output to the audit client would be a layer and ADR decision (`UNK-01`), not a wording change.
- Historical analysis: churn per target file is the `Churn (30d)` column above, reported by `tools/fill_affected_areas.py`; each file has a single author (`Bus Factor` High).
- Operational dependency inspection: `N/A` — no process, port, or database file is involved. `registry/manifests/eventbus_api.yaml` is read by the generator and the drift check, not at runtime.
- Validation quality baseline (run because `scripts/eventbus/audit.py` is a Python target): `uv run radon cc scripts/eventbus/audit.py -s` reports every block at grade A, maximum cyclomatic complexity 3 at `_build_audit_record` (line 69); `uv run vulture scripts/eventbus/audit.py --min-confidence 80` reports no finding with exit 0 and the target file scanned; `uv run bandit scripts/eventbus/audit.py -c pyproject.toml` reports 0 issues of every severity and confidence, with the file scanned and none skipped. diff-cover baseline, measured with the `rules/toolchain.md` section 7 sequence run without `--fail-under` at this revision: `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` (19621 passed, 1 skipped) then `uv run coverage xml` gives `TOTAL 36385 statements, 1193 missed, 97%`, and `scripts/eventbus/` alone reports 95% with `scripts/eventbus/audit.py` fully covered; `uv run diff-cover coverage.xml --compare-branch=origin/master` reports no changed lines at the plan revision, which is the expected empty-diff baseline. The Plan's implementation gate raises the comparison to `--fail-under=90`. One test, `tests/tools/test_check_workitem_structure.py::test_the_live_active_documents_hold_no_template_leftover`, failed inside that run because it scans `plans/*.md` while this Plan's own traceability table was being inserted at the same time; it passed when re-run standalone after the insertion, so it is a timing artifact of the baseline run and not a repository failure.

## Implementation steps
1. **Phase 1: docstrings**
   - [ ] Re-read `scripts/eventbus/audit.py` immediately before editing, and re-check the three call sites at lines 135, 169, 216 (REQ-001, REQ-004; `scripts/eventbus/audit.py`)
   - [ ] Reword the three emission docstring first lines to name the application-log destination, and add the one-sentence not-an-audit-store-record paragraph above each `Args:` block (REQ-001, REQ-002; `scripts/eventbus/audit.py`)
   - [ ] Reword the `AuditRecord` and `AuthzChangeRecord` class docstrings to the payload wording, keeping both symbol names and every field (REQ-003; `scripts/eventbus/audit.py`)
2. **Phase 2: regeneration**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests`, then `--check`, and confirm the changed cells are the five rows of this module (REQ-005, REQ-006; `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md`)
3. **Phase 3: verification**
   - [ ] Run the docstring searches of `AC-1` and `AC-2`, the diff review of `AC-4`, and the phrase search of `AC-6`, recording each command and its hit list (REQ-004, REQ-007; `scripts/eventbus/audit.py`, `docs/24_eventbus/eventbus_08_reference_api.md`)
   - [ ] Run the five impact-based test modules and the CI mypy invocation of `AC-5` (REQ-004; `scripts/eventbus/audit.py`)
   - [ ] Run the ruff, bandit, `check_docstrings`, and `run_validation_gates.py` gates and the diff-cover gate at `--fail-under=90` (REQ-004, REQ-006; `scripts/eventbus/audit.py`, `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/audit.py` | Docstring review against the call sites | `rg -n "JSON-lines audit record" scripts/eventbus/audit.py` and `rg -n "logger\.(warning|info)" scripts/eventbus/audit.py` | No hit for the retired phrase; the three call lines are the same two warning and info lines as before |
| `scripts/eventbus/audit.py` | Impact-based regression | `uv run pytest tests/eventbus/test_eventbus_auth.py tests/eventbus/test_eventbus_dlq.py tests/eventbus/test_authz_generation_ttl.py tests/eventbus/test_admin_topics_authorization.py tests/eventbus/test_eventbus_replay_pagination.py` | All pass; no test change |
| `scripts/eventbus/audit.py` | Type and lint gates | `uv run ruff format --check scripts/eventbus/audit.py`, `uv run ruff check scripts/eventbus/audit.py`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run python tools/check_docstrings.py` | All exit 0, no new finding; the module docstring standard stays satisfied |
| `scripts/eventbus/` | Security gate | `uv run bandit scripts/eventbus/audit.py -c pyproject.toml -ll` | 0 issues, file scanned |
| `scripts/eventbus/audit.py` | Complexity and dead-code baseline comparison | `uv run radon cc scripts/eventbus/audit.py -s` and `uv run vulture scripts/eventbus/audit.py --min-confidence 80` | Same grades as the recorded baseline: all A, maximum 3; no vulture finding |
| `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md` | Generated-surface gate | `uv run python tools/generate_reference_table.py --manifests` then `uv run python tools/generate_reference_table.py --check` | Exit 0; the changed cells are the five summaries of this module, in both files |
| `docs/24_eventbus/` | Phrase gate | `rg -rn "JSON-lines audit record" docs/` | No hit |
| Changed lines | Coverage gate | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Baseline number recorded in Design; the changed lines meet 90% |
| Whole change | Gate | `uv run python tools/run_validation_gates.py` | Every selected gate passes |

## Risks
- **Risk**: the corrected wording implies the output is an audit record of a different kind, and a later reader routes it into the store → **Mitigation**: `REQ-002` and `AC-1` require each docstring to state that the line is not an audit-store record, and `UNK-01` keeps the routing decision with the chapter owner rather than in a docstring.
- **Risk**: hand-editing the guarded table block or the manifest produces drift the next regeneration overwrites → **Mitigation**: `REQ-005` and `AC-3` allow only the `--manifests` regeneration, and `--check` is the gate that catches either file out of step with the source.
- **Risk**: the reworded first lines describe a uniform log level, contradicting the two levels at lines 135, 169, 216 → **Mitigation**: `UNK-04`'s recommended answer names the destination only, and `AC-4` requires every changed line to lie inside a docstring.
- **Risk**: rewriting a docstring breaks its Google-style `Args:` block or the module docstring standard that `tools/check_docstrings.py` enforces → **Mitigation**: the edit is scoped to the summary line and the paragraph above `Args:`; `AC-7` runs `tools/check_docstrings.py` and the ruff gates.
- **Risk**: a payload key rename or a store routing change sneaks in with the wording change → **Mitigation**: both are named Out-of-Scope with the recommended answers in `UNK-01` and `UNK-02`, and `AC-4` gates the diff to docstring lines.
- **Risk**: the class docstring rewording is rejected by the owner after regeneration, leaving the manifest and the document describing symbols the Plan no longer touches → **Mitigation**: `UNK-03` is a non-blocking Unknown confirmed at procedure review, and reverting the two class docstrings plus re-running `--manifests` returns both generated files to the prior rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `scripts/eventbus/audit.py` and its three call sites | In Progress | — | — |  |
| 2 | Reword the three emission docstrings and add the not-an-audit-store-record paragraph | In Progress | — | — |  |
| 3 | Reword the `AuditRecord` and `AuthzChangeRecord` class docstrings | In Progress | — | — |  |
| 4 | Regenerate the manifest and the reference table with `--manifests` | In Progress | — | — |  |
| 5 | Run the searches, the impact-based tests, and the gates including diff-cover at 90% | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-082117_01_scripts_eventbus_audit.py.md | 1,3 | Procedure | Pending | — | — |
| implementations/20261214-082117_02_registry_manifests_eventbus_api.yaml.md | 2,3 | Procedure | Pending | — | — |
| implementations/20261214-082117_03_docs_24_eventbus_eventbus_08_reference_api.md.md | 2,3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261213-134937_doc003_eventbus-audit-record-wording.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-215340
- **Evidence revision**: 7e42ef3bef895ee1f5d83519c660e26752c60807
- **Related target files**: `scripts/eventbus/audit.py`, `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `scripts/eventbus/audit.py` lines 115, 146, 183 against lines 135, 169, 216 (Step 2) | `scripts/eventbus/audit.py` | 1, 3 | AC-1, AC-2, AC-4, AC-5 | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent; `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` lines 279-289 (Step 2) | `scripts/eventbus/audit.py` | 1, 3 | AC-1, AC-2, AC-4, AC-5 | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Confirmed by repository evidence |
| REQ-003 | Step 2 finding: `docs/24_eventbus/eventbus_08_reference_api.md` lines 56-57; UNK-03 | `scripts/eventbus/audit.py` | 1, 3 | AC-1, AC-2, AC-4, AC-5 | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Needs confirmation |
| REQ-004 | Issue Constraints; `scripts/eventbus/audit.py` lines 135, 169, 216 (Step 2) | `scripts/eventbus/audit.py` | 1, 3 | AC-1, AC-2, AC-4, AC-5 | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Confirmed by repository evidence |
| REQ-006 | Issue Constraints and `skills/DESIGN.md` "Docs content policy - remove"; `docs/24_eventbus/eventbus_07_configuration-and-operations.md` line 196 | `scripts/eventbus/audit.py` | 1, 3 | AC-1, AC-2, AC-4, AC-5 | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Explicit in issue |
| REQ-007 | Issue Summary; Step 2 `rg` count of the phrase in `docs/` (three hits, lines 58-60) | `scripts/eventbus/audit.py` | 1, 3 | AC-1, AC-2, AC-4, AC-5 | `tests/eventbus/test_eventbus_auth.py`, `tests/eventbus/test_eventbus_dlq.py`, `tests/eventbus/test_authz_generation_ttl.py`, `tests/eventbus/test_admin_topics_authorization.py`, `tests/eventbus/test_eventbus_replay_pagination.py` | Confirmed by repository evidence |
| REQ-005 | Step 2 verification of `tools/generate_reference_table.py` lines 296-300, 323-343; `registry/manifests/eventbus_api.yaml` lines 40-47, 50-65 | `registry/manifests/eventbus_api.yaml` | 2, 3 | AC-3 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-006 | Issue Constraints and `skills/DESIGN.md` "Docs content policy - remove"; `docs/24_eventbus/eventbus_07_configuration-and-operations.md` line 196 | `registry/manifests/eventbus_api.yaml` | 2, 3 | AC-3 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-005 | Step 2 verification of `tools/generate_reference_table.py` lines 296-300, 323-343; `registry/manifests/eventbus_api.yaml` lines 40-47, 50-65 | `docs/24_eventbus/eventbus_08_reference_api.md` | 2, 3 | AC-3, AC-6 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-006 | Issue Constraints and `skills/DESIGN.md` "Docs content policy - remove"; `docs/24_eventbus/eventbus_07_configuration-and-operations.md` line 196 | `docs/24_eventbus/eventbus_08_reference_api.md` | 2, 3 | AC-3, AC-6 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-007 | Issue Summary; Step 2 `rg` count of the phrase in `docs/` (three hits, lines 58-60) | `docs/24_eventbus/eventbus_08_reference_api.md` | 2, 3 | AC-3, AC-6 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-082117 -->
