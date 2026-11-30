## Goal

Make the MDQ request models the single source of the published input contract (`REQ-001`, purpose: one source for advertised schema and enforced validation), give every read metadata shape a machine-readable consistency state (`REQ-003`), define the `get_chunk` metadata shape (`REQ-004`), and drop `with_neighbors` (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- The 7 tool request models change base class and gain field constraints; no behavior is added to this module.
- Read metadata shapes gain `refresh_in_progress` (new) and `index_generation` (new); `GetChunkMetadata` (new) is added.
- `with_neighbors` is removed from `GetChunkRequest` (line 224).
- The per-property descriptions the current blocks advertise are declared as `Field(description=...)` on the models, so the generated schema keeps the same wording (owner decision 2026-11-29, per the pattern `scripts/mcp_servers/github/github_models_file.py:24-67`).
- The metadata shapes are declared in `scripts/mcp_servers/mdq/mdq_models_audit.py` (new), not in `mdq_models.py`, per the size-gate finding under Step 3a verification. The request models, response models, and domain exceptions stay in `mdq_models.py`.
- Fallout of that split: the import lines naming a metadata shape are updated in `scripts/mcp_servers/mdq/db_grep.py`, `index_decision.py`, `indexer.py`, `search.py`, `mdq_service.py`, and `tests/mcp_servers/mdq/test_mdq_incremental_refresh.py`. `mdq_service.py` is row 04's target; the other five are not Plan targets and cannot be added to the frozen table (the Plan is archived, `amend_plan.py` refuses `plans/done/`), so the amendment is recorded here and in the Final Report (owner decision 2026-11-29).

## Assumptions

- The advertised values stay identical to the current hand-written blocks (`AC-2`): maxima 100, 100000, 10000, 500, 200, 6, `enum: ["bm25"]`, `minItems: 1`; the config cross-check in `tests/mcp_servers/mdq/test_mdq_tool_schema.py` (lines 100-121) continues to pass against the generated schema.
- Optional fields render as `anyOf` in the generated schema; the representation changes, the values do not. `tests/mcp_servers/mdq/test_mdq_tool_schema.py` is updated by its own row.
- Strict typing is required for wrong-type parity: verified at current HEAD that `SearchDocsRequest.model_validate({"limit": "5"})` coerces the string to `int`, while `validate_tool_arguments()`'s jsonschema type check rejects the same argument (`scripts/agent/tool_arg_validator.py:62-66`). `StrictRequestModel` sets `extra="forbid"` only, so `strict=True` has to be declared on each MDQ model; the Plan's Risks carry this as the mitigation.
- `index_generation` (new) is a service-level value that does not survive a restart (Plan UNK-05), so the field is nullable and reports the unknown-after-restart case rather than a persisted generation.
- The truncation fields named by `GetChunkMetadata` (new) come from the mdqmcp003 and mdqmcp004 plans' vocabularies; this document consumes them and does not extend them.
- `outline` and `stats` have no metadata shape today, so `OutlineMetadata` (new) and `StatsMetadata` (new) are declared here; the service rows return them.
- The two consistency fields are declared once on a shared `ConsistencyMetadata` base (`NotRequired[bool]`, `NotRequired[int | None]`) that the read shapes inherit (owner decision, 2026-11-29). Required fields would make the shape-level constructors in `scripts/mcp_servers/mdq/search.py`, `db_grep.py`, and `indexer.py` mypy findings, and those three files are not rows of the Plan's frozen target table; `NotRequired` keeps the construction sites clean while row 04's service helper writes the values on every call. `PlannedOutcomeMetadata` does not inherit the base. Recorded as a Step 3b finding; the plan is archived and cannot be amended, so this is recorded here and in the Final Report.
- `OutlineMetadata` (new) also carries `stale: bool`, the machine-readable consistency state rows 16 and 17 assert through metadata. `REQ-003` names only `refresh_in_progress` and `index_generation`; the field was reported for confirmation and the owner confirmed it on 2026-11-29. `OutlineResponse.stale_warning` stays display text.

### Step 3a verification (2026-11-29, HEAD `4f968131a`)

- Line citations in this document were stale relative to current HEAD (drift since evidence revision `4504b4fd6b2a`). Re-verified: request models are `SearchDocsRequest` 207, `GetChunkRequest` 220, `OutlineRequest` 228, `IndexPathsRequest` 236, `RefreshIndexRequest` 243, `StatsRequest` 251, `GrepDocsRequest` 257; `with_neighbors` is at 224; audit metadata TypedDicts are `SearchDocsMetadata` 562, `IndexPathsMetadata` 578, `GrepDocsMetadata` 611; `OutlineResponse.stale_warning` is at 319. `ParseMarkdownRequest` (201) is not one of the 7 tool request models and is not changed.
- The request models carry no field constraints today (`SearchDocsRequest` is a plain `BaseModel`), and `build_input_schema()` passes validation keywords through unchanged (`scripts/mcp_servers/request_contract.py:44-52`).
- `min_length=1` applies only to `IndexPathsRequest.paths` and `RefreshIndexRequest.paths`, the two properties whose current blocks carry `minItems` (`mdq_tools.py:162,195`). It must not be added to `tag_filter` or `GrepDocsRequest.paths`: the current blocks publish no `minItems` there, and `tests/mcp_servers/mdq/test_mdq_tool_schema.py:104` asserts `minItems` is absent for `grep_docs.paths`. Applying it to all `list[str]` fields would advertise a new value, which `AC-2` does not allow.
- Measured at current HEAD: a single-value `Literal["bm25"]` generates `{"const": "bm25"}`, not `{"enum": ["bm25"]}`. The accepted value set is unchanged; the schema keyword changes, so row 06 asserts `const` instead of `enum` (its Assumption is corrected by its own row).
- Measured at current HEAD: a model with `extra="forbid"` adds `additionalProperties: false` at the top level, which the hand-written blocks do not publish, and each field with a default publishes `default`. Both are additions to the advertised shape, not value changes.
- `tests/mcp_servers/mdq/test_mdq_get_chunk_behavior.py:79-83` currently pins the opposite behavior ("extra kwargs are silently ignored"); the flip is row 08's, so this cycle's targeted run has one known failure owned by a later row of the same Plan.
- `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` asserts no exact key set (its only set assertion is `test_no_stub_keys_in_tools`, line 17), so the added keys do not break it.
- `tests/mcp_servers/mdq/test_mdq_routing.py` compares tool names at lines 165 and 241, not schema content; the citation 209 is drift.
- Module size gate (`rules/tool-gates.md` `check_module_size.py` row, `skills/python-lint-typecheck/workflow.md` Module size row: split, never raise the baseline): `mdq_models.py` is 22,761 B at HEAD, under the 24,576 B gate, and measured 27,087 B with this row's field constraints, including the 1,411 B of property descriptions; the minimum form without descriptions is 25,676 B, still over. So the row cannot pass the gate without a split, which falsifies the Plan's Predictable fallout check (line 181) that measured 12,071 B at evidence revision `4504b4fd6b2a`. The owner chose the split on 2026-11-29; the metadata shapes move to `scripts/mcp_servers/mdq/mdq_models_audit.py` (new, 4,558 B), leaving `mdq_models.py` at 24,174 B.
- `docs/22_mcp/mcp_04_04_mdq.md:171` names `PlannedOutcomeMetadata` with `scripts/mcp_servers/mdq/mdq_models.py` as its file; after the split that reference names `mdq_models_audit.py`. The fix belongs to row 14, which is that document's target row.


## Design decisions

- Inherit `StrictRequestModel` (`scripts/mcp_servers/request_contract.py:34`) rather than defining an MDQ-specific strict base: one posture, `extra="forbid"`, the same as the wire models.
- Declare `strict=True` per MDQ model rather than changing `StrictRequestModel`'s config: the shared base is out of this Plan's scope, and the parity requirement (`AC-1`) needs coercion off only for the MDQ models.
- Bounds, the mode enum, and `minItems` are declared as `Field` constraints so `build_input_schema()` (`scripts/mcp_servers/request_contract.py:44`) passes them through unchanged; a hand-written schema block would recreate the drift `REQ-001` closes.
- Consistency state is added to the existing metadata `TypedDict` shapes, not to a new parallel record, because the audit detail builder already consumes metadata as a mapping.

## Alternatives considered

- Keep plain `BaseModel` and add an explicit extra-field check in the handler: rejected, the Agent path already rejects extra fields (`scripts/agent/tool_arg_validator.py`, checks 1-3) and `RuntimeTool.allow_extra_fields` defaults to `False` (`scripts/shared/runtime_tool.py:102`), so the model must carry the posture.
- Add a new `ResourceKeyKind` value or a store-identity contract field for the metadata: rejected, both need the contract owner (Plan UNK-03) and are outside this row.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_models.py`

### Procedure
1. Change the base of `SearchDocsRequest` (207), `GetChunkRequest` (220), `OutlineRequest` (228), `IndexPathsRequest` (236), `RefreshIndexRequest` (243), `StatsRequest` (251), `GrepDocsRequest` (257) to `StrictRequestModel`, and declare `model_config = ConfigDict(extra="forbid", strict=True)` on each of them so the model makes the same accept/reject decision as the Agent-side jsonschema check.
2. Express each advertised bound as a `Field` constraint on the model field it belongs to, and carry each advertised property description as `Field(description=...)`.
3. Delete `with_neighbors` from `GetChunkRequest` (line 224).
4. Declare the metadata shapes in `scripts/mcp_servers/mdq/mdq_models_audit.py` (new) and add `refresh_in_progress: bool` and `index_generation: int | None` to `SearchDocsMetadata`, `IndexPathsMetadata`, `GrepDocsMetadata`, `OutlineMetadata` (new), `StatsMetadata` (new). `OutlineMetadata` (new) also carries `stale: bool` (owner decision, see Assumptions). The audit metadata section leaves `mdq_models.py`.
5. Add `GetChunkMetadata` (new).
6. Keep `min_length` off `tag_filter` and `GrepDocsRequest.paths`; declare it only on `IndexPathsRequest.paths` and `RefreshIndexRequest.paths`.
7. Update the import lines that name a metadata shape in the six consumer files listed under Scope.

### Method

- This module holds declarations only; the enforcement stays in `scripts/mcp_servers/mdq/mdq_server.py` (whole-mapping validation) and the consistency values are filled by `scripts/mcp_servers/mdq/mdq_service.py`.
- Constraint mapping, so the generated schema publishes the same values the current blocks publish (the current blocks carry `minimum`, `maximum`, and `minItems`, verified at `mdq_tools.py:28-29,56-57,62-63,96-97,126-127,132-133,162,195,255-256,261-262,267,272`): maxima — `limit` and `max_results_limit` le 100, `max_total_result_chars` le 100000, `max_chars_per_chunk` le 10000, `max_outline_items` le 500, `max_depth` le 6, `max_grep_matches` le 200, `max_chars_per_match` le 500; minima — ge 1 on every bounded numeric field, ge 0 on `context_before` and `context_after`; `min_length=1` on the two `paths` fields only (`IndexPathsRequest`, `RefreshIndexRequest`), not on `tag_filter` or `GrepDocsRequest.paths`; `Literal["bm25"]` for the search mode, which the generator publishes as `const` rather than `enum` for a single value.
- `StrictRequestModel` makes unknown fields a validation error, which is what the flipped characterization test asserts (`tests/mcp_servers/mdq/test_mdq_get_chunk_behavior.py:81`).

### Details

- `GetChunkMetadata` (new) fields: `chunk_id`, `truncated`, `truncation_char_count` (new), `char_count`, `refresh_in_progress` (new), `index_generation` (new) — the persisted truncation fields come from the mdqmcp004 plan, the read-time cap that was applied is the effective value of `max_chars_per_chunk` after `MdqConfig` bounds.
- `OutlineMetadata` (new) and `StatsMetadata` (new) carry only the consistency fields; existing outline and stats output shapes are unchanged.
- `stale_warning` (line 292) keeps its field and meaning as display text; the state it describes is now also carried by `refresh_in_progress` (new).

## Compatibility considerations

- `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` reads existing metadata keys and does not assert an exact key set, so the added keys do not break it.
- `tests/mcp_servers/mdq/test_mdq_routing.py:209` compares tool names, not schema content, and is unaffected.
- Handlers that construct models field-by-field must switch to whole-mapping validation (row 03); any caller that passes an undeclared argument starts failing, which is the intended contract change.

## Security considerations

- Rejecting unknown arguments closes the divergence between the Agent path and the direct path; no secret or path fields are added.
- `refresh_in_progress` (new) and `index_generation` (new) expose only internal state counters, already visible through the health endpoint.

## Rollback considerations

- Revert the commit; no persisted state or migration depends on these declarations.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_tool_schema.py tests/mcp_servers/mdq/test_mdq_get_chunk_behavior.py`
- `uv run ruff check scripts/mcp_servers/mdq/mdq_models.py && uv run mypy scripts/mcp_servers/mdq/mdq_models.py`
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- Unknown fields raise a validation error on a model built from the whole argument mapping (`AC-1`).
- A string-encoded number is rejected by the model, so the model and the Agent-side check make the same decision on a wrong-type input (`AC-1`).
- The generated schema publishes the same bounds, enum, and `minItems` values the current blocks publish (`AC-2`).
- `with_neighbors` is absent from the model, the generated schema, and the tool description (`REQ-005`).

## Out of Scope

- The schema generator and the strict base themselves (`scripts/mcp_servers/request_contract.py`): consumed, not redefined.
- The handler validation path (`scripts/mcp_servers/mdq/mdq_server.py`) and the values that fill the consistency fields (`scripts/mcp_servers/mdq/mdq_service.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-190203 | 20261129-193459 | Plan Phase 2 and Phase 4 Files: scripts/mcp_servers/mdq/mdq_models.py. Step 3b corrections applied (line drift, const vs enum, min_length scope, property descriptions, OutlineMetadata.stale confirmed by owner 2026-11-29). Files: scripts/mcp_servers/mdq/mdq_models.py, scripts/mcp_servers/mdq/mdq_models_audit.py (new), scripts/mcp_servers/mdq/db_grep.py, index_decision.py, indexer.py, search.py, mdq_service.py, tests/mcp_servers/mdq/test_mdq_incremental_refresh.py, tests/mcp_servers/mdq/test_mdq_search_limits.py. Metadata shapes declared in the new module per the owner-approved size-gate split; consumer import lines updated as fallout (archived plan cannot be amended). |
| 2 | Add or update tests per Validation plan | Completed | — | 20261129-194214 | Assertions live in rows 06, 08, 09, 13 Targeted run 21 passed / 1 failed. Failure Log: test_mdq_get_chunk_behavior.py::test_use_summary_field_silently_ignored still pins silent ignoring; the flip is row 08's, so this is a known-red of the same Plan, not an Attempt-Limit fix attempt. test_mdq_search_limits.py:78 was fixed here (limit=10000 is now a validation error; the SQL-layer cap intent is kept with the model maximum). Owner decision 2026-11-29: a targeted failure owned by a later row is recorded and the batch continues. Per-cycle Steps 5 and 6: N/A in Batch mode (plan batch) — the test gate runs once at end of batch; no docs/ or tools/ file was changed by this row. Fallout in a non-target test file (owner decision 2026-11-29): tests/mcp_servers/mdq/test_mdq_search_modes.py::test_max_search_results_kwarg_ignored pinned silent ignoring of an unknown kwarg, which extra="forbid" removes; flipped to test_max_search_results_kwarg_is_rejected as the archived procedure implementations/done/20260716-131852_test_mdq_search_modes.py.md:145-151 anticipated. The two invalid-mode cases and the extra-kwarg case build the request through model_validate() so the runtime check survives without a static type error. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-192900 | 20261130-073844 | Step 3e passed for this row's files: ruff format --check, ruff check, mypy, bandit, check_module_size, check_docstrings, run_validation_gates.py (fast), lint-imports. Row 3 stays In Progress until the end-of-batch full-suite run (Batch mode, plan batch). mypy findings left open in files later rows fix: search.py:187,195 and indexer.py:311 (metadata constructors, row 04 fills the new keys), mdq_server.py:231 (with_neighbors call site, row 03). Archival is deferred to the end of the batch: check_workitem_structure.py --archived-status refuses a procedure archived with an unfinished row, so the per-file archive happens after the end-of-batch full-suite run completes this step (tools/close_procedures_batch.py). End-of-batch run: full suite 16764 passed, 4 skipped, no failures (224s); diff-cover 94% against master, above the 90 gate. Uncovered diff lines: scripts/mcp_servers/mdq/mdq_server.py 231-232,236,266-267 (validation-error branch, outline handler body), recorded in the Final Report. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | 20261129-193515 | Row 14 states the contract in the mdq doc N/A: the docs edit is row 14's target. Row 14 must also change the file reference at docs/22_mcp/mcp_04_04_mdq.md:171, which names mdq_models.py for PlannedOutcomeMetadata and now names mdq_models_audit.py. |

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
- **Requirement ID**: REQ-001 (request models as the single source of the contract), REQ-003 (machine-readable read consistency), REQ-004 (`get_chunk` metadata), REQ-005 (remove `with_neighbors`)
- **Source issue**: `issues/20261119-142130_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-184702_mdqmcp008_mdq-schema-scope-consistency.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-084218
- **Related target files**: `scripts/mcp_servers/mdq/mdq_models.py`