## Goal
- Carry the regenerated rows for the five `scripts/eventbus/audit.py` symbols in the guarded block of `docs/24_eventbus/eventbus_08_reference_api.md`, so the reader-facing table says what the code does instead of calling the output an audit record (`REQ-005`: the rows are regenerated through the manifest, never hand-edited; `REQ-006`: each row stays a single sentence; `REQ-007`: the retired phrases leave `docs/`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- This procedure depends on `20261214-082117_01` (reworded docstrings) and `20261214-082117_02` (regenerated manifest): the doc block is rendered from `registry/manifests/eventbus_api.yaml`, so running it before the manifest is regenerated reproduces the retired phrases.
- `tools/generate_reference_table.py --manifests` re-renders the guarded doc blocks from the committed manifests in the same run, so procedure 02's command performs this file's edit; this procedure records and verifies the doc-side result and is the row the Plan's `AC-6` names.
- Measured 2026-12-14: the five rows sit at `docs/24_eventbus/eventbus_08_reference_api.md` lines 56-60, and the guard comment "Generated from `registry/manifests/eventbus_api.yaml` … run `python tools/generate_reference_table.py --manifests` to refresh" sits at lines 45-46. The Plan's line references match the current file.
- The surrounding prose is prose, not generated output: the module-level note at line 34 already states the listing "is a generated reference of top-level symbols, not a statement of which symbols are a public contract". No prose edit is part of this procedure.

## Design decisions
- Refresh with the tool named in the guard comment, which is the only sanctioned way to change the block (`REQ-005`, and `docs/24_eventbus/eventbus_00_document-guide.md`'s never-hand-edit rule under ADR-015).
- Change no prose in this document: the chapter's statements about where the EventBus operational log lives are owned by `docs/24_eventbus/eventbus_07_configuration-and-operations.md`, and the "operational log outside the database" framing is already stated at `eventbus_00_document-guide.md` line 77 and `eventbus_09_publish_durability.md` line 21 (Plan Design Ownership boundary).

## Alternatives considered
- Add a hand-written note under the table explaining the application-log destination: rejected — the table rows already carry that wording after regeneration, and a second statement would duplicate the owner documents (`REQ-006`, docs content policy on duplication).
- Move the five rows out of the generated block into hand-written prose: rejected — it breaks the ADR-015 regeneration contract the guard comment states.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure
- Confirm the block refreshes to the new summaries and that nothing outside the five summary cells changed inside the guard comments.

### Method
- Run the refresh (the same command procedure 02 runs, safe to re-run because it is idempotent):

  `uv run python tools/generate_reference_table.py --manifests`

- Then inspect `git diff docs/24_eventbus/eventbus_08_reference_api.md`.

### Details
- Expected regenerated Summary cells for the five rows (lines 56-60 today):
  - `AuditRecord`: "Structured payload for one EventBus audit log line."
  - `AuthzChangeRecord`: "Audit log-line payload for an authorization change; both generations are required."
  - `log_auth_failure`: "Write one structured EventBus audit log line to the application log for an authorization failure."
  - `log_privileged_action`: "Write one structured EventBus audit log line to the application log for a privileged action."
  - `log_authorization_change`: "Write one structured EventBus audit log line to the application log for an authorization change."
- The Signature cells must stay as they are today (the `log_authorization_change` signature keeps its full keyword-only parameters, the generator does not shorten it).
- Each Summary stays a single sentence with no `|` character, which is what keeps the Markdown row intact (`REQ-006`).
- Do not edit the guard comments at lines 45 and 150, the "Module Class/Function Reference (auto-generated)" heading, or the prose at line 34.
- Verification results for this cycle, measured before the refresh at head 17ffba811. In `docs/24_eventbus/eventbus_08_reference_api.md`, the five guarded rows read at lines 56 to 60, the guard comments at lines 45 and 150, and the prose at line 34, and each of the five rows carried a retired or stale summary.
- Verification results after the refresh. Only the five Summary cells changed inside the guard comments, each stays one sentence without a pipe character, and the Signature cells are unchanged. Both phrase searches report no hit in the file.
- Chapter search after the refresh reports only prose owned by other documents, `docs/24_eventbus/eventbus_01_system-overview.md`:38, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`:56, `docs/24_eventbus/eventbus_07_configuration-and-operations.md`:94 and 101, and `docs/24_eventbus/eventbus_09_publish_durability.md`:21. None describes the helper output as a store record.

## Compatibility considerations
- Until both generated files are refreshed, `tools/generate_reference_table.py --check` reports drift between the reworded source and the committed copies, so procedures 01, 02 and 03 must land in the same commit (`REQ-005`).
- `check_docs_consistency.py --domain eventbus` and the docs quality gates read this document; the regenerated rows must not introduce a phrase the chapter's other documents contradict (Plan `AC-6`).

## Security considerations
N/A: documentation-only regeneration.

## Rollback considerations
- Revert the commit. Re-running `uv run python tools/generate_reference_table.py --manifests` after reverting procedure 01 restores the prior rows; never hand-edit the block (Plan Risk 6 mitigation).

## Validation plan
- `rg -n "JSON-lines audit record" docs/24_eventbus/eventbus_08_reference_api.md` — no hit (`REQ-007`).
- `rg -n -i "audit record" docs/24_eventbus/eventbus_08_reference_api.md` — no hit in the five regenerated rows (`REQ-007`; case-insensitive because the current `AuthzChangeRecord` row begins `Audit record`).
- `git diff docs/24_eventbus/eventbus_08_reference_api.md` — only the five Summary cells changed; the guard comments, heading, prose at line 34, and all other rows unchanged (`REQ-005`).
- `rg -n "audit record" docs/24_eventbus/` — reports only prose statements owned by other documents, none describing the EventBus helper output as a store record (`AC-6`).
- `uv run python tools/generate_reference_table.py --check` — exit 0 (all domains, `AC-3`).
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain eventbus` — all exit 0 (`AC-6`).

## Completion criteria
- The five rows carry the regenerated summaries that name the application-log destination, each a single sentence; the file contains no "JSON-lines audit record" phrase and no "audit record" phrase in this module's rows; nothing outside the guard block changed; `generate_reference_table.py --check` and the three documentation gates exit 0.

## Out of Scope
- `scripts/eventbus/audit.py` (procedure 01) and `registry/manifests/eventbus_api.yaml` (procedure 02); the document's prose sections and HTTP-contract documents; the chapter's operational-log ownership statements in `eventbus_00_document-guide.md`, `eventbus_07_configuration-and-operations.md`, and `eventbus_09_publish_durability.md`; the MCP chapter's audit wording (doc001, doc002); any hand edit inside the guard comments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refresh the guarded block with `generate_reference_table.py --manifests` after procedures 01 and 02, and inspect the diff | Completed | 20261214-152500 | 20261214-152500 | same command as procedure 02; idempotent The guarded block refreshed to the new summaries. Only the five Summary cells changed inside the guard comments, and the guard comments, heading, and prose at line 34 were not edited. |
| 2 | Run the searches, the diff-scope check, and the documentation gates in the Validation plan | Completed | 20261214-152500 | 20261214-152500 | generated block: no test change applies (the Plan adds none) Searches report no retired phrase in the file, the chapter search returns only prose owned by other documents, and the docs quality, content policy, eventbus consistency, and reference table checks all exit 0. |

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
- **Requirement ID**: `REQ-005` (rows regenerated through the manifest), `REQ-006` (single-sentence row), `REQ-007` (retired phrase removed from `docs/`)
- **Source issue**: `issues/done/20261213-134937_doc003_eventbus-audit-record-wording.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-215340_doc003_eventbus-audit-record-wording.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-082117
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`
