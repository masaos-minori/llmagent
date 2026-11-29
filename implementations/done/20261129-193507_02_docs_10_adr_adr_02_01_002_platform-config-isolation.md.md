## Goal

Flip the `ADR-002 INV-04` row of the `### Automated Tests` table in
`docs/10_adr/adr_02_01_002_platform-config-isolation.md` to Blocking `Yes` with an Implementation
cell citing the same three boundary-test nodes that procedure 01 cites in the matrix, so the body
row carries the evidence the index row claims (`REQ-002`).

## Scope
**Release unit**: adr002-inv04-promotion-commit

Plan Phase 2. Lands in the same commit as procedures 01, 03, 04, 05 and the `adrr017`
approval-record bullet: the matrix cross-check (`Rule 4`, `tools/_adr_matrix_core.py:252`) reports
index-only evidence until this row carries the citations.

## Assumptions

- The target row is `docs/10_adr/adr_02_01_002_platform-config-isolation.md:232`, re-verified
  2026-11-29; the `### Automated Tests` heading is `:223`, its table header row is `:225` with the
  five columns `Test | Verifies | Type | Blocking | Implementation`, and the separator row is `:226`.
  Re-read the line numbers if another Plan lands first.
- Overlap judgment (`tools/check_plan_target_overlaps.py`, re-run 2026-11-29): `adrr017` targets
  the same file and adds one `- **Current Decision Approval**:` bullet under
  `### Approval Record` (`:300-309`, inside the `## Approval` H2 at `:290`) in the same commit.
  Judged **compatible**: this document changes only `:232`, so no line of the file is edited by
  both, and the file stays under its ceiling either way (predicted 25572 B for this edit plus the
  one bullet, against the 32768 B `MAX_SIZE`, `tools/check_docs_structure.py:41`; no
  `adr_02_01_002_platform-config-isolation.md` key exists in `SIZE_EXCEPTIONS`,
  `tools/_docs_size_exceptions.py:17`).
- `tools/check_adr_preservation.py` compares this file against `HEAD`: three `test citation
  added` ERRORs from `:155-161` and one `section 'Approval' text changed` ERROR from the `adrr017`
  bullet (`_ERROR_SECTIONS` at `:70`, H2 section bodies at `:96-104`) are expected. They are
  intentional per `rules/tool-gates.md` and recorded in the commit message
  (precedent `implementations/done/20261019-095521_01_docs_10_adr_adr_02_008_sqlite-4db-separation.md.md`);
  the checker is not bypassed.
- The `Partial` prefix in the Implementation cell is required by Rule 5's body side
  (`tools/check_adr_invariant_matrix.py:354-375`): an Implementation cell starting `Not verified`
  with Blocking `Yes` is reported.

## Design decisions

- Cite the three node ids rather than a directory: the matrix checker's reverse rule demands the
  same evidence on both sides, and a bare directory cell (the INV-01 row at `:229` uses
  `tests/mcp_servers/`) names no node the CI runner could execute.
- State the remaining gap in the same cell (`no automated test yet proves the remaining
  Agent-side MCP transports carry no server-owned settings`) so the body row explains why the
  matrix row is `Partial` and not `Confirmed`.

## Alternatives considered

- Leave the body row `Not verified` and flip only the index row: rejected, Rule 5 reports that
  combination and Rule 4 would keep reporting index-only evidence.
- Cite only the two startup-facing tests: rejected, `REQ-002` names the same three nodes the index
  row cites, and the third node is the control-path closure case the matrix cell names.

## Implementation
### Target file
`docs/10_adr/adr_02_01_002_platform-config-isolation.md`

### Procedure

1. Replace the single line at `:232` with the line in Method.
2. Touch no other line of the file: the invariant text, `## Invariants`, `## Known Deviations`,
   `## Approval`, front matter, and the other five `### Automated Tests` rows stay byte-identical.

### Method

```text
# Before (:232, 285 B):
| The Agent configuration contains no MCP-server-owned settings, and the Agent receives only each enabled server's connection token through the approved environment-variable mechanism | INV-04 | Integration | No | Not verified (no complete automated test proves the amended contract) |
# After (775 B):
| The Agent configuration contains no MCP-server-owned settings, and the Agent receives only each enabled server's connection token through the approved environment-variable mechanism | INV-04 | Integration | Yes | Partial — the connection-only key set (`tests/agent/test_security_audit_config_isolation.py::test_agent_config_holds_only_connection_keys`), the empty-token startup abort (`tests/agent/test_security_audit_config_isolation.py::test_enabled_server_with_empty_auth_token_is_fatal`), and control-path closure without startup (`tests/agent/test_security_audit_config_isolation.py::test_empty_control_auth_token_closes_control_paths_without_abort`), all passing; no automated test yet proves the remaining Agent-side MCP transports carry no server-owned settings |
```

### Details

- Keep exactly five cells and keep `Type` as `Integration`: the index `:176` note makes the ADR
  body the canonical source of the row's type, and procedure 01 keeps `Integration Test` there.
- The Implementation cell carries no `Cadence:` or `Expected evidence:` field: those fields are
  enforced on the matrix Verification Status cell only
  (`tools/check_adr_invariant_matrix.py:299-315`), and the generator reads them from the index.
- Predicted file size after this edit: 25572 B. The `adrr017` bullet adds one further line in the
  same commit; both stay below the 32768 B ceiling, so no `tools/_docs_size_exceptions.py` entry
  is added for this file.

## Compatibility considerations

- `tests/tools/test_check_adr_invariant_matrix.py` asserts body-rule behavior on fixtures; it
  contains no real-matrix `ADR-002 INV-04` assertion (grep-verified 2026-11-29), so it passes
  unchanged.
- The three citations are added to the ADR body only in this file; the pinned cited-node count in
  `tests/test_run_cited_adr_tests.py:163` counts index citations only, and procedure 05 updates it.

## Security considerations

`N/A: documentation row; it records evidence produced by the cited tests.`

## Rollback considerations

`N/A: revert the commit`, which restores the row together with the index row and its approval record.

## Validation plan

1. `uv run python tools/check_adr_invariant_matrix.py` -> exit 0, no Rule 1-5 finding and no
   index-only-evidence (Rule 4) finding for `ADR-002` (AC-002).
2. `uv run python tools/check_adr_structure.py` -> exit 0.
3. `uv run python tools/check_adr_reference.py` and `uv run python tools/check_known_deviation_sync.py`
   -> exit 0.
4. `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_002_platform-config-isolation.md`
   -> exit 0 (size under 32768 B).
5. `uv run python tools/check_adr_preservation.py` -> the expected `test citation added` and
   `section 'Approval' text changed` findings only; each named in the commit message (AC-004).
6. `uv run pytest tests/tools/test_check_adr_invariant_matrix.py tests/tools/test_check_adr_preservation.py -q`
   -> all pass.

## Completion criteria

- `:232` reads Blocking `Yes` with an Implementation cell starting `Partial` that names the same
  three node ids as the matrix row and states the remaining unverified scope.
- The diff of this file is one line changed by this procedure (plus the one `adrr017` line), and no
  other section of the ADR moved.
- The matrix checker reports no ADR-002 finding, including no Rule 4 index-only-evidence finding.

## Out of Scope

- `### Approval Record` and every other section of this ADR (the `adrr017` bullet is its own
  procedure; invariant text, `## Known Deviations`, and front matter are Plan Out-of-Scope).
- `docs/10_adr/adr_01_index.md` (procedure 01), `registry/manifests/invariant_coverage.yaml`
  (procedure 03), `tools/_docs_size_exceptions.py` (procedure 04),
  `tests/test_run_cited_adr_tests.py` (procedure 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the `### Automated Tests` INV-04 row at `:232` | Completed | 20261129-201901 | 20261129-201901 | Files: docs/10_adr/adr_02_01_002_platform-config-isolation.md. Evidence row :232 replaced: Blocking, three backticked node ids, confirmation clause. File grew 25082 -> 26191 bytes; the adrr017 bullet also landed in this unit. |
| 2 | Run the ADR gates named in the Validation plan with procedures 01, 03-05 and the `adrr017` bullet applied | Completed | 20261129-201901 | 20261129-201901 | validation results: check_adr_structure, check_adr_invariant_matrix, check_adr_reference, check_docs_quality, and check_docs_structure (path form) pass; check_adr_preservation reports the approved ERRORs named in the commit message; rules run_validation_gates.py and toolchain.md 2-7 recorded in the unit commit message. |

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
- **Requirement ID**: `REQ-002` (the ADR body row must carry the evidence the matrix row cites)
- **Source issue**: issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-193507
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
