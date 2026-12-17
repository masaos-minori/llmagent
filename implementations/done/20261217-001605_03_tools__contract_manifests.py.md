## Goal
- Point the crawl artifact pair at the single payload builder this plan creates, so the writer key set still resolves, and collapse the two crawl rows into one (REQ-003).

## Scope
**Release unit**: the single write path and its contract manifest row

## Assumptions
- `UNK-05` recommendation taken, not owner-confirmed: the mapped symbol moves to the builder. Keeping the two public symbols while the literal moves leaves the writer key set empty and fails `test_main_returns_0_for_live_repository` at `tests/tools/test_check_contract_drift.py:273`.
- Row 2 defines the builder name, and this row must carry the same value; the two rows are one release unit because neither passes validation alone — this row names a symbol that does not exist until row 3 of that document runs.
- No test asserts the number of artifact pairs, so collapsing two crawl rows into one changes no assertion; the live-repository test is the only enforcement.
- The recorded experiment at the evidence revision moved the crawl literal into a private builder and the checker reported all twelve required keys as missing for `save` and `save_http`, while naming the builder resolved all twelve. Not re-run this cycle; it is the basis of the row.

## Design decisions
- One pair per artifact writer: after the extraction there is one writer symbol for the crawl artifact, so the two rows that named `save` and `save_http` become redundant (REQ-003).
- The reader side stays `read_crawl_json` in `scripts/rag/ingestion/pipeline_utils.py`, which is the key set the writer is compared against.

## Alternatives considered
- Keeping the two rows on the public methods: rejected, because the dict literal no longer exists inside them after the extraction, which is a drift finding.

## Implementation
### Target file
`tools/_contract_manifests.py`

### Procedure
- Replace the two crawl pairs at `tools/_contract_manifests.py:145-157` with one pair: `writer_file="scripts/rag/ingestion/crawl_persister.py"`, `writer_symbol="_build_crawl_payload"`, `reader_file="scripts/rag/ingestion/pipeline_utils.py"`, `reader_symbol="read_crawl_json"`, `artifact_type="crawl"`, matching the builder name row 2 creates (REQ-003).

### Method
- The checker reads the writer key set from a dict literal inside the mapped symbol, or from a `**` expansion whose operand is a parameter annotated with a TypedDict defined in the same module; the builder is a module-level function containing the literal, so the first form resolves.

### Details
- `writer_symbol` stays a `str` field at `tools/_contract_manifests.py:61`; no type or schema change.
- `tools/generate_reference_table.py` imports only the shared helpers of this module (`load_manifest`, `render_symbol_table`, `write_manifest`), not the artifact pairs, so no generated reference block changes.

## Compatibility considerations
- `tools/TOOL_DESCRIPTIONS.md` and `rules/tool-gates.md` are unchanged: no tool is added or removed and the checker's logic is untouched, only its mapping source.
- The change is repository-side: `tools/` is not rsynced by `deploy/deploy.sh`, so no deploy action follows from this row.

## Security considerations
- N/A: the manifest is a static mapping; no runtime behavior or trust boundary changes.

## Rollback considerations
- N/A: revert the commit; the row is a single-value change that must revert together with the builder it names.

## Validation plan
- `uv run python tools/check_contract_drift.py` exits `0` with the builder in place (green at the current HEAD before the change, exit `0`).
- `uv run pytest tests/tools/test_check_contract_drift.py -q` is green at the 11 passed baseline, including the live-repository exit-code test (AC-3).
- `uv run ruff check` and `uv run ruff format --check` are green for this file.

## Completion criteria
- The crawl artifact has exactly one pair, its `writer_symbol` names the builder that holds the literal, the checker resolves all twelve keys against it, and both checker commands pass (AC-3).

## Out of Scope
- The extraction itself, which is row 2, and the reader key sets in `scripts/rag/ingestion/pipeline_utils.py`, which this row does not change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the two crawl pairs with one pair naming the builder | Completed | 20261217-182000 | 20261217-182500 | Executed, in the same commit as row 2's extraction. Finding at HEAD: the two crawl pairs are at `:148-160`, not `:145-157`; `writer_symbol` at `:61` matches. Before the change the checker reported 24 findings, the twelve keys once per row, which matches the recorded experiment; after the change it exits `0`. |
| 2 | Add or update tests per Validation plan | Completed | 20261217-182500 | 20261217-182600 | No new test, as the document states. `uv run pytest tests/tools/test_check_contract_drift.py -q` reads 11 passed, matching the recorded baseline, including the live-repository exit-code test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-182600 | 20261217-183000 | Gate green: ruff and ruff format check clean for this file, `check_contract_drift` exits 0, `check_tool_descriptions_sync` and `check_module_size_tools` pass, and `run_validation_gates.py` passes on this file. `tools/generate_reference_table.py` reads only the shared helpers, so no generated block changes, confirmed by the read-back. |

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
- **Requirement ID**: `REQ-003` (the contract manifest row names the single builder)
- **Source issue**: issues/done/20261214-221007_crawlrev007_crawl-persister-write-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-135506_crawlrev007_crawl-persister-write-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-001605
- **Related target files**: `tools/_contract_manifests.py`
