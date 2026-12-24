---
title: "ADR-015: Reference Document Class Disposition"
area: governance
tags:
  - documentation
  - governance
  - reference
related:
  - governance_01_documentation-policy.md
  - agent_08_01_configuration-loading-agent-config.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - agent_11_04_memory-module-reference-generated.md
  - agent_13_reference-api-generated.md
  - deployment_01_deployment.md
  - eventbus_08_reference_api.md
  - mcp_01_tool_ownership_matrix.md
---

# ADR-015: Reference Document Class Disposition

## Keywords

- reference document
- document class
- generated reference
- disposition

## Status

Accepted

## Summary

The mechanical-content removal criteria of `docs/00_governance/governance_01_documentation-policy.md` conflict with hand-written documents of its "Reference" class (see Problem). This ADR adopts treating Reference-class documents as generated artifacts (Option B), produced from source code via `tools/generate_reference_table.py`, rather than retiring the class or accepting continued drift.

## Context

### Problem

The documentation policy's Document Classification defines a "Reference" class (API/command/configuration reference material), whose entire hand-written content is exactly the kind of code-derivable listing the mechanical-content removal criteria want removed. It must be decided whether that content is deleted, generated, or left alone. Three options exist:

- **Option A**: Retire the Reference class; keep only canonical-source pointers.
- **Option B**: Treat Reference documents as generated artifacts (auto-produced from code/docstrings; hand-editing prohibited).
- **Option C**: Keep the status quo and accept drift between Reference documents and the code they describe.

`tools/generate_reference_table.py` already implements Option B's pattern through its `DOMAIN_GENERATORS` (see Implementation Notes for the current domains) (guard-commented blocks, format `<!-- AUTO-GENERATED: <generator>.py <purpose> -->`, e.g. `GUARD_START_MCP`/`GUARD_START_DEPLOYMENT`, refreshed from `config/agent.toml` and source).

### Constraints

- This ADR records the disposition decision only; generation tooling and the content of individual Reference documents are defined elsewhere.
- `GV-018` (`tools/check_docs_content_policy.py`) exempts guarded, auto-generated content (blocks opened by a `<!-- AUTO-GENERATED: <generator>.py <purpose> -->` comment) from its mechanical-content warnings.

## Assumptions

- The existing generator pattern in `tools/generate_reference_table.py` is adoptable for Reference-class content in any domain.
- The same generator pattern is reused for further domains (the generator also covers `agent`, `eventbus`, and `memory`).

## Decision

### Decision Details

Adopt **Option B**: Reference-class documents are treated as generated artifacts. Their content between guard comments is produced only by running the corresponding `tools/generate_reference_table.py --type <domain>` generator from current source — it MUST NOT be hand-edited between the guard comments. A Reference-class document may still carry surrounding hand-written prose outside the guarded block (e.g. an introduction or cross-references), but the mechanically-derivable listing itself is generated.

### Scope

Applies to every document that carries a generated guarded block (a `<!-- AUTO-GENERATED: <generator>.py <purpose> -->` comment). Such a document SHOULD also declare `class: Reference` in its front matter; the guarded block, not the class field, decides where this ADR applies. Guard blocks produced by `tools/generate_adr_authority.py` are governed by ADR-016 (Decision 6 and INV-03); this ADR's INV-01 governs blocks produced by `tools/generate_reference_table.py`.

### Out of Scope

Selecting which Reference-class documents migrate to generated status, and when, and performing that migration, are outside this ADR; Implementation Notes lists the documents currently generated.

## Rationale

### 1. Preserves the "one place to look" value — Maintainability

A generated Reference document still gives a reader one place to look for a domain's API/configuration surface, without requiring them to read source code directly — Option A (retiring the class) would lose this value entirely.

### 2. Keeps the canonical source unique — Correctness

A generated projection is not a competing copy: the code remains the sole canonical source, and the generated block is mechanically kept in sync with it. This directly addresses the drift Option C (status quo) already produces.

### 3. Reuses a working precedent — Consistency

`tools/generate_reference_table.py` already implements this pattern for several domains; extending it is lower-risk than inventing a new mechanism.

## Alternatives Considered

### Alternative A: Retire the Reference class

- Replace existing Reference documents with pointers directly into source code (e.g. a short doc naming the module to read).
- **Reason for Rejection:** this loses the "one place to look" value Reference documents provide today, and does not by itself resolve the mechanical-content policy conflict for any Reference document still in active use during a transition period.

### Alternative C: Keep the status quo

- Leave Reference-class documents hand-maintained and accept ongoing drift risk, treating each drift instance as a documentation bug to fix individually (per `rules/coding.md`'s "Documentation notes" classification).
- **Reason for Rejection:** the mechanical-content removal policy has no answer for Reference-class content under this option, since removing it would delete real information with no generation path to replace it.

## Consequences

### Positive Consequences

- Reference-class documents stop drifting from the code they describe once migrated.
- The mechanical-content removal policy gains a concrete disposition for Reference-class content instead of an open conflict.

### Negative Consequences

- A Reference document can be migrated to generated status only for a domain that has a generator function in `tools/generate_reference_table.py`.

## Invariants

- INV-01: A Reference-class document migrated to Option B has its guarded-block content produced only by its corresponding `tools/generate_reference_table.py --type <domain>` generator — it is never hand-edited between the guard comments.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| The guarded block of every generated document is regenerated in memory and exit 1 when a document's block is missing or differs from the generator output, so a hand edit or a code change without regeneration is detected; runs in the CI `lint` job on every pull request | INV-01 | Static Check | Yes | `uv run python tools/generate_reference_table.py --check`, `tests/tools/test_generate_reference_table.py::TestCheckDrift::test_live_docs_have_no_drift` |

## Implementation Notes

Documents carrying a generated guarded block (Explicit in code — `tools/generate_reference_table.py` `DOMAIN_GENERATORS` and its `REFERENCE_DOC_*` targets):

- `mcp` — `docs/22_mcp/mcp_01_tool_ownership_matrix.md`
- `deployment` — `docs/90_deployment/deployment_01_deployment.md`
- `agent` — `docs/23_agent/agent_13_reference-api-generated.md` (top-level `scripts/agent/*.py` symbols) and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (`scripts/agent/` subpackage symbols)
- `eventbus` — `docs/24_eventbus/eventbus_08_reference_api.md`
- `memory` — `docs/23_agent/agent_11_04_memory-module-reference-generated.md`
- `mandatoriness` — `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
- `agent_config_migration` — `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

See Implementation References for the tool list.

### Contract Manifest Extension

`generate_reference_table.py` manifest mode extends this document class with machine-readable outputs: `registry/manifests/*.yaml` (schema `schemas/contract_manifest.json`) hold the entries that the guarded Markdown blocks are rendered from, so the guard-block renderers consume manifests instead of regenerating tables directly. Manifests follow the same rule as the blocks — generated from live code, never hand-edited, drift-checked by the same tool: `--check` fails when a committed manifest diverges from its live sources or a guarded block diverges from its committed manifest.

- Fact manifests: `tool_ownership`, `mcp_endpoints`, `eventbus_route_roles`, `db_schema_versions`, `config_ownership`, `health_contracts`, `invariant_coverage`, `component_mandatoriness`, `agent_config_migration`.
- Rendering manifests for the symbol reference documents (`agent_api`, `eventbus_api`, `memory_api`) are internal to the class mechanism; they are inputs to the guarded blocks, not separate published outputs.
- The `component_mandatoriness` manifest renders the component-mandatoriness table of `agent_08_04`; `adr_authority` has its source (`config/adr_authority.toml`) and no manifest, and whether one is produced is a maintainer decision.
- The `architecture_assumptions` manifest is deferred until its source module lands; its absence is an explicit deferred-state, not a pipeline failure.
- Entry field contract (manifest envelope `version: 2`):
  - `invariant_coverage` entries carry `gate` read from the matrix Gate cell, enumerated as `Blocking`, `Deployment Blocking`, `Non-Blocking`, and `check_type` read from the matrix Type cell, enumerated as `Unit Test`, `Startup Validation`, `Manual Review`, `Integration Test`, `Static Check`, `Unit/Integration Test`.
  - `eventbus_route_roles` entries carry `method` (`GET` or `POST`) beside `route` and `roles`, and `route` is a registered FastAPI path template including `{param}` segments.
  - `health_contracts` entries carry no `disposition` field: the value it held was a generator constant, not a fact read from its source module.
  - `db_schema_versions` `version` records `unversioned` for sources with no stamping mechanism, where `content_hash` carries the fingerprint (ADR-008).

## Known Deviations

Not applicable

## Review Triggers

- A new Reference-class document is proposed.
- The generated-artifact tooling's scope changes materially (e.g. a new domain is added, or the guard-comment format changes).

## Approval

### Required Reviewers
- Documentation Governance Owner

### Approval Record

- **Approved By**: repository owner
- **Approval Date**: 2026-09-19
- **Approval Reference**: Reviewed and approved by the repository owner via chat, content presented in full (Summary, Context, Decision, Alternatives Considered, Consequences) before approval
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-08; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-04)**: The correction of the manifest status (the `component_mandatoriness` manifest is produced, the `adr_authority` manifest is undecided) and the addition of `agent_08_04` to the generated-document list. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-017.
- **Current Decision Approval (amendment, 2026-12-04)**: Attributing the `tools/generate_adr_authority.py` guard blocks cited by this ADR's Scope to ADR-016 (Decision 6, INV-03). Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-038.
- **Current Decision Approval (amendment, 2026-12-06)**: Adding the `agent_config_migration` domain to the generated-document list (its guarded block in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`) and the `agent_config_migration` manifest to the fact-manifest list in Implementation Notes, so the lists match the domains and manifests that `tools/generate_reference_table.py` produces. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (2026-11-19)**: The entry field contract recorded in Implementation Notes (envelope `version: 2`, the enumerated `gate` values, the `check_type` field, the `eventbus_route_roles` `method` field, the removed `health_contracts` `disposition`) and the addition of `agent_14_reference-api-subpackages-generated.md` to the generated-document list were approved by the repository owner via chat on 2026-11-19 under plan `20261119-181257_adrchk014_contract-manifest-sources`; individual reviewer names are not recorded.

This ADR reached `Accepted` via a Named Approval Record per the ADR Acceptance Evidence Standard (`docs/00_governance/governance_01_documentation-policy.md`) — not the task-level fallback path.

## Related ADRs

- ADR-016: Decision 6 and INV-03 govern the `tools/generate_adr_authority.py` guarded sections of the ADR index.

## Implementation References

- `tools/generate_reference_table.py` — `DOMAIN_GENERATORS`, `--type <domain>`, `--dry-run`, guard comments (`<!-- AUTO-GENERATED: ... -->` / `<!-- END AUTO-GENERATED -->`)
- `tools/check_docs_content_policy.py` — exemption of guarded auto-generated content (`GV-018`)
- `scripts/agent/*.py` — symbol source of the `agent` and `agent-subpackages` guarded reference tables rendered by `tools/generate_reference_table.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated (Not applicable — this ADR covers only the classification policy for governance documents and does not affect code or runtime)
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated (Not applicable — same as above)
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Each Invariant has a corresponding Verification
- [x] Automatable verification does not rely only on Manual Review
- [x] Discrepancies with the current implementation are registered as Known Issues (none applicable; see Known Deviations)
- [x] The Owner and required Reviewers are defined (see Approval Record — review completed through a Named Approval Record)
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
- [x] The documents listed in Implementation Notes declare `class: Reference` in their front matter, except `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, which does not (Scope states this as SHOULD)
