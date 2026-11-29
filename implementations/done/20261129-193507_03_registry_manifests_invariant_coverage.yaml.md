## Goal

Regenerate `registry/manifests/invariant_coverage.yaml` so its `ADR-002 INV-04` entry mirrors the
promoted matrix row written by procedure 01: `gate: Blocking`, `status: Partial`, the three cited
node ids, and the `cadence` / `expected_evidence` fields (`REQ-003`).

## Scope
**Release unit**: adr002-inv04-promotion-commit

Plan Phase 3. The manifest is derived from `docs/10_adr/adr_01_index.md`, so it can only be
regenerated after procedure 01 is written, and it must land in the same commit as procedures 01-05
(`AC-003`).

## Assumptions

- The current entry is `registry/manifests/invariant_coverage.yaml:71-76` (re-verified 2026-11-29):
  `gate: Non-Blocking`, `status: Not verified`, no `cited`, `cadence`, or `expected_evidence` key.
- The file is generated output; entry keys are `adr`, `cadence`, `check_type`, `cited`,
  `expected_evidence`, `gate`, `invariant`, `status`, `timing` in sorted-key order:
  `yaml.safe_dump(..., sort_keys=True)` in `dump_manifest` (`tools/_contract_manifests.py:71-74`),
  entries sorted by `(adr, invariant)` (`tools/generate_reference_table.py:979`), and `cited:`
  written as `sorted(set(...))` (`tools/generate_reference_table.py:966-968`). It is never
  hand-edited.
- Entry count stays 64: this Plan edits an existing entry, it does not add a matrix row.
- Overlap judgment (`tools/check_plan_target_overlaps.py`, re-run 2026-11-29): Plans `adrr008`,
  `adrr009`, and `adrr012` also target this file. Judged **compatible**: each Plan regenerates the
  whole file from the index as it exists at its own commit, so whoever lands last produces the file
  for the then-current index; no hand-written entry is shared between Plans.

## Design decisions

- Regenerate rather than patch the entry: the generator reuses the matrix checker's row parsers
  (`tools/generate_reference_table.py:927`, `:930-936`), which is the repository rule of one parsing
  implementation, and a hand-written entry would drift from the row the next regeneration produces.
- Run the generator once, then verify with `--check` and a file-scoped `git diff`: idempotence is
  the proof that the manifest matches the index exactly, which is what `AC-003` claims.

## Alternatives considered

- Edit the six YAML lines by hand: rejected, it produces a file the next generator run silently
  rewrites, and it is the failure mode `tools/test_taxonomy_baseline.txt`-style regeneration guards
  exist to prevent.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure

1. Apply procedure 01 to `docs/10_adr/adr_01_index.md` first (the generator reads the index).
2. Run `uv run python tools/generate_reference_table.py --manifests`.
3. Confirm the regenerated `ADR-002 INV-04` entry matches the Before/After shape in Method.
4. Run `uv run python tools/generate_reference_table.py --manifests` a second time and confirm the
   file is byte-identical (idempotence).
5. Run `uv run python tools/generate_reference_table.py --check` -> exit 0.
6. Confirm `git diff --stat registry/manifests/invariant_coverage.yaml` reports only this file, and
   that the generator touched no other file in this Plan's scope.

### Method

```text
# Before (:71-76):
- adr: ADR-002
  check_type: Integration Test
  gate: Non-Blocking
  invariant: INV-04
  status: Not verified
  timing: CI
# After (generated):
- adr: ADR-002
  cadence: each release review.
  check_type: Integration Test
  cited:
  - tests/agent/test_security_audit_config_isolation.py::test_agent_config_holds_only_connection_keys
  - tests/agent/test_security_audit_config_isolation.py::test_empty_control_auth_token_closes_control_paths_without_abort
  - tests/agent/test_security_audit_config_isolation.py::test_enabled_server_with_empty_auth_token_is_fatal
  expected_evidence: coverage proving the remaining Agent-side MCP transports carry
    no server-owned settings.
  gate: Blocking
  invariant: INV-04
  status: Partial
  timing: CI
```

### Details

- `cadence` and `expected_evidence` come from the row cell through `_COV_CADENCE_RE` and
  `_COV_EXPECTED_RE` (`tools/generate_reference_table.py:922-923`); each captured value keeps its
  trailing period, so procedure 01 must write `Cadence: each release review.` and end the evidence
  sentence with a period before `Owner:`.
- `status` is the first token in `_MATRIX_STATUS_TOKENS` that the cell starts with
  (`tools/generate_reference_table.py:919`, `:953-955`), which is why the cell must start with
  `Partial` and not merely contain it.
- The `expected_evidence` line wraps because `yaml.safe_dump(..., sort_keys=True)` folds long
  scalars (`tools/_contract_manifests.py:71-74`); the wrapped shape above is the generator's output
  (reproduced locally 2026-11-29 from the exact `Partial` cell text), not a hand-written choice.
- The manifest envelope itself is unchanged: `manifest: invariant_coverage`,
  `sources: [docs/10_adr/adr_01_index.md]`, `version: 2`, 64 entries
  (`registry/manifests/invariant_coverage.yaml` tail, verified 2026-11-29).
- The generator raises `ManifestError` if the row has a cell count other than six
  (`tools/generate_reference_table.py:948-951`), so a malformed row from procedure 01 fails loudly
  here rather than producing a wrong manifest.

## Compatibility considerations

- `validate_manifest` (`tools/_contract_manifests.py:59-67`) checks every written manifest against
  `schemas/contract_manifest.json` (`:21`) before `write_manifest` writes it
  (`tools/_contract_manifests.py:77-86`). The added keys are already legal: `cadence` and
  `expected_evidence` appear in committed `ADR-004` entries at
  `registry/manifests/invariant_coverage.yaml:123-126` and `:141-144`, and `cited` lists are present
  throughout the file (for example `:60-64`).
- The freshness side is `check_manifest_drift` (`tools/generate_reference_table.py:1144-1155`),
  which compares the committed manifest against a manifest rebuilt from live sources; `--check` runs
  it for `invariant_coverage` because that manifest is listed in `UNBOUND_MANIFESTS` (`:546-550`,
  applied at `:1213-1216`). A stale committed manifest prints `DRIFT: registry/manifests/
  invariant_coverage.yaml (manifest stale)` and exits 1.
- `tests/tools/test_generate_reference_table.py` is the generator's test module and covers the
  invariant-coverage entry shape.

## Security considerations

`N/A: generated data file derived from the index.`

## Rollback considerations

`N/A: revert the commit`, which restores the entry together with the matrix row it mirrors.

## Validation plan

1. `uv run python tools/generate_reference_table.py --manifests` -> exit 0, the manifest is written.
2. Second `--manifests` run -> the file is unchanged (`git diff` empty for this path after both runs)
   (AC-003).
3. `uv run python tools/generate_reference_table.py --check` -> exit 0.
4. `uv run pytest tests/tools/test_generate_reference_table.py -q` -> all pass.
5. `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` -> exit 0 with the
   ceiling procedure 04 records.

## Completion criteria

- The manifest contains exactly one `ADR-002` `INV-04` entry with `gate: Blocking`,
  `status: Partial`, three `cited` node ids identical to the matrix row, and non-empty `cadence` and
  `expected_evidence`.
- Two consecutive `--manifests` runs leave the file byte-identical, and `--check` exits 0.
- The entry count is unchanged at 64.

## Out of Scope

- `docs/10_adr/adr_01_index.md` (procedure 01) and `docs/10_adr/adr_02_01_002_platform-config-isolation.md`
  (procedure 02), which the generator reads but this procedure does not write.
- Every other manifest entry, and the `docs/11_reference/` tables the same generator can write.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `generate_reference_table.py --manifests` after procedure 01 and verify the entry | Completed | 20261129-201901 | 20261129-201901 | Generator run wrote six manifests; only invariant_coverage.yaml changed. INV-04 entry now gate: Blocking, status: Partial, cadence and expected_evidence present, three sorted cited node ids; entry count 64 unchanged; file 21402 -> 21880 bytes. |
| 2 | Verify idempotence and `--check`, then run the manifest tests in the Validation plan | Completed | 20261129-201901 | 20261129-201901 | validation results: a second generator run left the manifest byte-identical; generate_reference_table.py --check reports no drift; pytest tests/tools/test_generate_reference_table.py -q -> 33 passed. |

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
- **Requirement ID**: `REQ-003` (the invariant coverage manifest mirrors the promoted row)
- **Source issue**: issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-193507
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
