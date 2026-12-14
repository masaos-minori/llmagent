## Goal
- Regenerate the five `scripts/eventbus/audit.py` summary cells in `registry/manifests/eventbus_api.yaml` from the reworded docstrings, so the committed manifest matches the source again and the drift check passes (`REQ-005`: the manifest carries the regenerated copy, never a hand-written one; `REQ-006`: each regenerated row stays a single sentence; `REQ-007`: the retired phrases leave the manifest).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- This procedure runs after `20261214-082117_01` writes the reworded docstrings into `scripts/eventbus/audit.py`; running it against the unedited source regenerates the retired phrases and the procedure achieves nothing.
- The regeneration command writes every registered manifest and then re-renders the guarded doc blocks from them (`tools/generate_reference_table.py --manifests` help text), so one run covers this file and `docs/24_eventbus/eventbus_08_reference_api.md`; `20261214-082117_03` records the doc-side result of the same run.
- Measured 2026-12-14: the five rows of this module sit at `registry/manifests/eventbus_api.yaml` lines 38-65 (`AuditRecord` summary at line 42, `AuthzChangeRecord` at 47, `log_auth_failure` at 53, `log_privileged_action` at 59, `log_authorization_change` at 65). The Plan's earlier "50-61" range was corrected this cycle.
- The generator copies the docstring's first line verbatim (`_first_docstring_line` at `tools/generate_reference_table.py` line 296), so a first line that is not one physical line would produce a folded, multi-line summary cell; the recommended lines in procedure 01 are single physical lines for that reason.

## Design decisions
- Regenerate rather than edit: `docs/24_eventbus/eventbus_00_document-guide.md` states that the tables are regenerated from the source and never hand-edited, and the manifest is the committed intermediate the drift check compares against the source (`REQ-005`, Plan Design Ownership boundary).
- Restrict nothing beyond the domain flag when checking (`--type eventbus`), and keep the regeneration run unfiltered so unrelated manifests are rewritten only if the tool finds them stale; the diff scope check catches any such change.

## Alternatives considered
- Hand-edit the five summary cells: rejected — it is forbidden by the document-guide rule and would leave the manifest out of sync with the generator on the next run (`REQ-005`).
- Change the manifest format or add a destination narrative to the summary cells: rejected — the summary is the docstring's first line, and the row must stay a single sentence without a `|` character (`REQ-006`).

## Implementation
### Target file
`registry/manifests/eventbus_api.yaml`

### Procedure
- Run the regeneration once after procedure 01, then confirm only the five summary cells of `scripts/eventbus/audit.py` changed in this file.

### Method
- One command:

  `uv run python tools/generate_reference_table.py --manifests`

- Inspect `git diff registry/manifests/eventbus_api.yaml`; if the tool touched another manifest, re-run `uv run python tools/generate_reference_table.py --check` and record what it reports before committing anything beyond the expected rows.

### Details
- Expected regenerated cells (verbatim copies of the new first lines):
  - `AuditRecord`: "Structured payload for one EventBus audit log line."
  - `AuthzChangeRecord`: "Audit log-line payload for an authorization change; both generations are required."
  - `log_auth_failure`: "Write one structured EventBus audit log line to the application log for an authorization failure."
  - `log_privileged_action`: "Write one structured EventBus audit log line to the application log for a privileged action."
  - `log_authorization_change`: "Write one structured EventBus audit log line to the application log for an authorization change."
- The `file`, `kind`, `name`, and `signature` cells must not change: the signatures are unchanged by procedure 01, and the tool wraps long signature values across lines (lines 51-52, 57-58, 63-64 today) in a folded YAML scalar. A longer summary may fold the same way; folding is expected and is not hand-editing.
- `summary` cells containing a colon or starting with a quote are YAML-quoted by the generator (compare line 36); the recommended summaries contain no colon, so no quoting change is expected.
- Verification results for this cycle, measured before the regeneration at head 17ffba811. `registry/manifests/eventbus_api.yaml`:42, 47, 53, 59, and 65 carried the retired or stale summaries, and the five rows spanned lines 38 to 65, so the corrected range read clean.
- Verification results after the regeneration. The changed cells in this file are the five summaries only, and the three longer ones folded onto a second line as the tool does, which is folding rather than hand editing. No file, kind, name, or signature cell changed, and no summary needed quoting because none contains a colon.
- The run wrote four manifests and the guarded doc block, and git reports content changes only in `registry/manifests/eventbus_api.yaml` and `docs/24_eventbus/eventbus_08_reference_api.md`, so the diff-scope check reads clean.

## Compatibility considerations
- `tools/generate_reference_table.py --check` compares the source docstrings with the committed manifest summaries and the guarded doc blocks; between procedure 01 and this regeneration the check fails by design, so procedures 01, 02 and 03 land in one commit chain (`REQ-005`, Plan Risk about the drift check).
- The five phrases retired by procedure 01 exist in this manifest today (lines 42, 47, 53, 59, 65), which is what makes `REQ-007` measurable in this file.

## Security considerations
N/A: generated metadata only; no executable behavior changes.

## Rollback considerations
- Revert the commit. Re-running `uv run python tools/generate_reference_table.py --manifests` after reverting procedure 01 restores the previous cells; never hand-edit either this manifest or the reference table (Plan Risk 6 mitigation).

## Validation plan
- `rg -n "JSON-lines audit record" registry/manifests/eventbus_api.yaml` — no hit (`REQ-007`).
- `rg -n "audit record" registry/manifests/eventbus_api.yaml` — no hit in the five `scripts/eventbus/audit.py` rows (`REQ-007`).
- `git diff registry/manifests/eventbus_api.yaml` — only the five summary cells changed, no row added or removed, no signature or name change (`REQ-005`).
- `uv run python tools/generate_reference_table.py --check --type eventbus` — exit 0 after procedure 01 and this regeneration (Plan Validation plan; `AC-3` for the manifest side).
- `uv run python tools/generate_reference_table.py --check` (all domains) — exit 0 in the same commit chain (`REQ-005`).

## Completion criteria
- The five summary cells are the regenerated copies of the reworded docstring first lines, each a single sentence; the file contains no "JSON-lines audit record" phrase and no "audit record" phrase in this module's rows; `generate_reference_table.py --check` exits 0.

## Out of Scope
- `scripts/eventbus/audit.py` itself (procedure 01); `docs/24_eventbus/eventbus_08_reference_api.md` (procedure 03); the manifest's other module rows; signatures, kinds, and names; the `registry/manifests/audit_store.yaml` and MCP manifests (doc001); any hand edit of a generated file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `generate_reference_table.py --manifests` after procedure 01 and confirm the five summary cells | Completed | 20261214-152500 | 20261214-152500 | regeneration also re-renders the doc block that procedure 03 verifies The regeneration ran once after procedure 01. The five summary cells changed, three of them folding onto a second line as the tool does, and no file, kind, name, or signature cell changed. |
| 2 | Run the searches, the diff-scope check, and the `--check` gates in the Validation plan | Completed | 20261214-152500 | 20261214-152500 | generated file: no test change applies (the Plan adds none) Phrase searches report no hit, the diff scope is the five summaries, and the reference table check exits 0 for the eventbus domain and for all domains. The run wrote four manifests and the doc block, with content changes only in this file and the file of procedure 03. |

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
- **Requirement ID**: `REQ-005` (manifest carries the regenerated copy), `REQ-006` (single-sentence row), `REQ-007` (retired phrase removed)
- **Source issue**: `issues/done/20261213-134937_doc003_eventbus-audit-record-wording.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-215340_doc003_eventbus-audit-record-wording.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-082117
- **Related target files**: `registry/manifests/eventbus_api.yaml`
