---
title: "Documentation Checks"
area: governance
tags:
  - governance
related:
  - 00_index.md
  - overview_00_document-guide.md
  - governance_03_issue-and-uncertainty-management.md
  - adr_01_index.md
  - governance_01_documentation-policy.md
  - governance_05_change-impact-and-dependency-graphs.md
  - governance_02_documentation-metadata.md
  - rag_00_document-guide.md
  - adr_02_02_001_agent-workflow-engine-mandatory.md
---

# Documentation Checks

## Purpose

This document defines the automated and manual checks that validate the quality, consistency, and correctness of the LLM agent design documentation set. It ensures documentation remains aligned with implementation and maintains structural integrity.

## Automated Checks

The full list of checkers and when to run each is in `rules/tool-gates.md` "When to run which tool"; that table is authoritative. The sections below describe what each governance-relevant check verifies and where it is enforced (pre-commit or CI).

### 1. Document Quality Check (`check_docs_quality.py`)

Checks all documents under `docs/*.md` for quality issues.

**Core checks:**
- Broken headings (malformed section headers)
- Malformed Markdown tables
- Unclosed inline code blocks
- JSON examples without fence markers
- Duplicate heading numbers

**Custom rules:**
- Dynamically loaded from `config/doc_quality_rules.json`
- Exemption scope: a default-exempt rule (`exempt_historical_context` unset) reports every match except three incidental shapes — a Markdown table row mapping an old form to its current replacement, a line whose history marker (`legacy`, `historical`, `archive only`, `resolved`, `was:`, `removed`) precedes the match in the same sentence, and a match in an approved ADR record position (`## Approval` or `## Known Deviations` section of a `docs/10_adr/` document) or an auto-generated guarded block. Prose lines carrying only an incidental history word, or pairing a stale form with a `/session ` replacement on the same line, are reported. Opted-out rules (`exempt_historical_context: false`) report every match.
- Specific change-history forms in active documents are rejected (ERROR): `(Added <date>` annotations, `issues/`/`plans/`/`implementations/` `done/` paths, `REQ-NNN` identifiers, `- **Resolved**:` bullets, strikethrough text, and `Traceability` headings. These rules are not exempted by historical-context words, and the allowlist in section 4 does not apply to them
- Change-history phrasing (`history_phrasing_in_active_doc`): amendment annotations carrying dates, supersession annotations carrying dates, claims that one design replaces an earlier one, past-removal wording, and former-state wording are rejected (ERROR); likewise not exempted by historical-context words
- Unverified-claim wording outside the Needs Confirmation inventory is reported (WARNING)
- Lexical signatures of the resolved ADR contradictions are rejected (ERROR, not exempted by historical-context words): `dlq_threshold_exceeded_operator` (the exceeded-max_retry wording — ADR-006 conditions DLQ promotion on `>= max_retry`), `offset_strictly_monotonic` (the strictly-monotonic offsets claim — ADR-006 guarantees non-decreasing stored offsets), `empty_token_startup_statement` (empty-token startup wording — ADR-017 makes an empty token a fatal startup misconfiguration). Free-text contradictions are detected only by these lexical signatures; semantic comparison is out of scope

### 2. Domain Consistency Check (`check_docs_consistency.py`)

Checks consistency between documentation and source code for each domain.

**Domains:**
- `agent` — Agent-related docs vs `scripts/agent/`
- `mcp` — MCP server docs vs `scripts/mcp_servers/`
- `rag` — RAG docs vs `scripts/rag/`
- `deployment` — Deployment docs vs config/deployment files
- `overview` — Overview docs vs overall project structure
- `eventbus` — EventBus docs vs `scripts/eventbus/`
- `shared` — Shared docs vs `scripts/shared/`
- `db` — DB docs vs `scripts/db/`

The `eventbus`, `shared`, and `db` domains run only the generic checks and have no domain-specific drift check. Each domain runs only the checks the checker wires to it, and the generic set differs per domain (`deployment` and `overview` run none). CI runs the check once per domain. Each docs checker workflow installs its third-party dependencies before its first checker step, because the checker chain imports them through `tools/_docs_markdown.py` (`PyYAML>=6.0`; `orjson>=3.10` is additionally required by the governance chain, whose checks run in `governance-docs-consistency.yml`).

**Checks performed per domain:**
- Schema drift (DB schema vs documented schema)
- Config key presence (documented config keys exist in actual config)
- Port drift (documented ports match actual configuration); `check_port_drift()` and
  `check_port_range_claim()` stay active pending a documented exemption list.
- Tool name drift (documented tool names match actual implementations)
- Crawler config drift (documented crawler configs match actual configs)
- Debug output existence (documented debug outputs exist)
- DB count claim (documented DB counts match actual)
- DB table completeness (documented tables exist in actual DB)
- Command drift (documented commands match actual CLI commands)
- Command coverage (Agent domain, `GV-023`): every `_COMMANDS` command is in the `agent_07_03` index and a per-command chapter; every index row is registered or REPL-reserved. `ERROR`; `--skip commandcoverage` disables it
- Command contract (`GV-023`): registry usages and documented `/<command> ...` forms match both ways, with defaults. `ERROR`; `--skip commandcontract`
- File path references (documented file paths exist)
- Function references (documented function signatures match actual)
- Broken internal links (a `.md` link carrying a path resolves relative to the linking document and a missing target file under `docs/` is an error; a bare name that does not resolve relative to the linking document falls back to a unique basename match; an `#anchor` matching no heading of its resolved target, same-page links included, is a Warning; documents sharing a basename are reported once as a collision naming every relative path)
- Removed file references (references to deleted files detected)

### 3. Needs Confirmation Inventory Check (`check_needs_confirmation_inventory.py`)

Verifies the NC inventory stays in sync with `docs/*.md`.

**Checks:**
- "Needs confirmation" mentions in docs are registered in the centralized inventory (`governance_03_issue-and-uncertainty-management.md`)
- Resolved NC items do not leave markers in source documents
- Field count declarations match actual list item counts
- An open entry's `Line Number` is a non-blank line inside its cited `Section` (reported as a WARNING)

**Exit behavior:** WARNING findings (including untracked inline markers) do not cause a non-zero exit; only ERROR findings produce a non-zero exit.

### 4. Backward Compatibility Check (`check_compat_shims.py`)

Checks for stale compatibility layers left behind after API migrations.

**Scanned directories:**
- `scripts/`
- `docs/`
- `tests/`
- `tools/`

**Why the scan cannot be narrowed:**

Every stage is whole-tree by design, and the live corpus reports zero findings, so narrowing the
scan would remove coverage instead of cost. Shares below are of the serial stage total (4.05 s),
measured 2026-12-14 at `62bfeb160` over the default scan set `main()` builds, 1,641 files and
505,761 lines. Narrowing is permitted only per pattern inside a file, never per file.

- `check_doc_symbols` (`tools/check_compat_shims.py:299-302`) cannot be scoped at all: it takes the
  repository root and the docs directory and ignores file arguments, because it collects definitions
  from `tools/` and resolves references against `scripts/`. Measured 0.25 s, 6%.
- `check_compat_patterns` (`tools/check_compat_shims.py:555`) must see every scanned file, since a
  pattern hit can appear in any of them and a corpus with zero findings cannot show which file a
  narrowed scan would have missed. Measured 1.34 s, 33%. Its narrowing is per pattern, not per file:
  `live_patterns` keeps only the patterns whose required literals appear in that file.
- The AST rules share one parse through `python_nodes` (`tools/_compat_leftover_phrases.py:116`) and
  must see every scanned file, because each rule reacts to its own guarded name wherever it is
  defined. Measured 0.85 s for the three rules together, 21%. The parse itself is skipped for a file
  that contains none of `AST_RULE_ANCHORS` (`tools/_compat_pattern_prefilter.py:65`), which is a
  per-file skip proven safe by the anchor set, not a narrowing of the scan set.
- `check_removed_name_reintroduction` (`tools/check_compat_shims.py:493`) is the narrowest scope in
  the checker, `*.md` files only, but the whole corpus is still its baseline: a name is presented as
  current only when it is confirmed absent from source, which is a whole-tree fact. Measured 0.97 s,
  24%.
- `check_leftover_phrases` (`tools/_compat_leftover_phrases.py:163`) is path-scoped by prefix, yet a
  prefix is a directory, so scope means every file under it. Measured 0.26 s, 6%.
- `check_adr_prohibited_patterns` (`tools/check_compat_shims.py:577`) is content-keyed to an ADR and
  has no path scope. Measured 0.34 s, 8%.

**Trigger set versus scan set:** the `check-compat-shims` hook's `files:` regex
(`.pre-commit-config.yaml:41`) matches 1,477 tracked paths (measured 2026-12-23 at
`82b1135f9`), of which 1,476 are scanned files
(`tools/compat_exceptions.toml` matches the regex but is neither `.py` nor `.md`), while the tool's
default scan set is 1,644 files, so 168 scanned files are checked by the CI job yet never trigger
the hook: 166 `tools/*.py` beyond the two tool files the regex names (including the helper
`tools/_compat_pattern_prefilter.py`), `scripts/eventbus/README.md`, and
`tools/TOOL_DESCRIPTIONS.md`. The hook's set is the narrower one, so the CI scan is the broader
gate, not the weaker one.

**Measured wall time** (measurement, not a rule; dated so a later reader can tell it from the
policy above): on 2026-12-13 the tool run measured 24.58 s and the hook run 25.04 s, 24.95-25.11 s
across repeats. The `19.83 s` figure quoted for this checker on 2026-12-12 is not reproducible: the
checker source is byte-identical between the revision that recorded it and `06fdd8112`, and that
revision's checker run against that revision's corpus on the same host measures 24.76 s today, so the
difference is measurement conditions rather than a behaviour change. After the per-pattern literal
prefilter and the shared-parse guard, the same two commands measure 1.67 s and 1.92 s at
`62bfeb160` on 2026-12-14, with identical findings.

**Removed-name reintroduction detection** (`check_removed_name_reintroduction()`,
opt-in via `--check-removed-names`, default off): flags a name confirmed absent
from source code being presented as current in `docs/*.md`, outside historical
context. Two cases require different detection strategies:
- **Name confirmed fully absent from source** (e.g. `_update_null_fill`;
  `ToolRouteResolver`+`server_configs` co-occurrence, section-scoped) — a simple
  grep-vs-source-absence check suffices. Implemented.
- **Name that remains in source but is no longer the current production path**
  (a function that is still defined in source but whose purpose is now served by
  another mechanism) — not detected by this check; manual review covers it (see
  Accepted Limits).

**Historical-reference allowlist**: a line within 10 lines of an explicit marker
(`legacy`, `historical`, `archive only`, `resolved`, `was:`, `removed`) is exempt
from this removed-name check only (`_HISTORICAL_CONTEXT_MARKERS` /
`_is_historical_context()`). It does not exempt a line from the change-history
rules of `check_docs_quality.py` (section 1).

**Classification before removal**: before filing a compatibility removal issue, classify every `fallback`, `legacy`, or `compatibility` hit as backward compatibility, operational fallback, replay, idempotency, or other per `governance_02`, recording evidence. Operational fallback, replay, and idempotency describe runtime resilience, not backward compatibility, so they must not be removed.

### 5. Suppression Justification Check (`check_suppression_justification.py`)

Validates that `# noqa`, `# type: ignore`, and `# nosec` comments have proper rule/error-code justification with em-dash separator.

**Scanned directories:**
- `scripts/`
- `tests/`

### 6. Docstring Format Check (`check_docstrings.py`)

Validates Python module-level docstring format in `scripts/`.

**Checks:**
- Presence of em-dash (U+2014)
- Correct `scripts/<path> — description` format

**Note:** This script only validates existing docstrings; it does NOT add or modify them.

### 7. Tool Descriptions Sync Check (`check_tool_descriptions_sync.py`)

Compares file names listed in `tools/TOOL_DESCRIPTIONS.md` against actual `tools/*.py` files to detect drift in both directions (unlisted additions / deleted references).

### 8. Documentation Structure Validation (`check_docs_structure.py`)

Validates structural conventions for `docs/*.md`:
- File size limits (per-file exceptions are owner-approved)
- H1 heading count (exactly one per document)
- Front Matter presence and required fields
- Keywords section; no body Related section in any document (general or ADR); ADRs keep `## Related ADRs` and `## Implementation References` as ordinary sections
- Front matter `related:` of each ADR covers the documents its body `.md` references
- Internal `.md` link reachability
- Globs: a pattern matching no file is an error (exit 1)
- Opt-in `--schema <file>`: Front Matter schema compliance; CI runs it as a blocking step. Opt-in `--check-duplicates`: repeated body links, reported by an informational CI step

### 9. Docs Content Policy Check (`check_docs_content_policy.py`)

Checks all `docs/*.md` for implementation-detail content the docs content
policy prohibits: full file trees, per-file descriptions embedded in a tree
or table, class/function/method index tables — including inventory tables
whose header starts with a `File` or `Module` column and ends with a
`Signature`, `Description`, or `Summary` column — implementation-location
mappings, and literal port numbers (see `skills/DESIGN.md` Docs content
policy — remove). Auto-generated guarded blocks are exempt. `--strict` exits
1 on any warning (CI); see `GV-018`.

### 10. ADR Structure Check (`check_adr_structure.py`)

Validates `docs/10_adr/*.md` structure:
- `## Known Deviations` heading presence (missing → Error)
- Notes vs References path drift (a `scripts/`/`tests/` path in
  Implementation Notes absent from Implementation References → Warning;
  skipped if Notes cites zero such paths)
- Section headings: only the headings of the ADR Section Header Standardization, in that order; `Alternatives Considered` is optional and allowed only between `Rationale` and `Consequences` (Error)
- Template instruction text and global `INV-NNN` invariant ids in an ADR body (Error)
- `## Status` value must be one the ADR Status Definitions of the policy document allow (Error)
- An Accepted ADR must carry a `### Approval Record` with non-empty `Approved By`, `Approval Date` (a `YYYY-MM-DD` date or the legacy `Not recorded` form), and `Approval Reference` bullets, none of them a placeholder (Error)
- A `Current Decision Approval (pending)` bullet under `### Approval Record` must cite an ADR approval ledger ID that has an entry in the ledger (Error)
- Decision-item identifier `DD-NN` written after an item's number must equal that number (Error)
- One `DD-NN` identifies exactly one decision item in an ADR's decision list (Error)
- A `DD-NN` cited as `ADR-NNN DD-NN` must name an ADR body file whose decision list carries that identifier
  (Error)
- A number declared unused inside the decision list (`DD-NN is not used.`) must not appear as an item
  identifier or as a citation target (Error)
- A decision list that carries an identifier for one item must carry one for every item (Error)
- A `DD-NN` citation must name the ADR whose item it refers to; a `DD-NN` written with no ADR name is not a
  citation (Error)
- Every entry under the ledger's `### Active Items` must be cited by a `Current Decision Approval (pending)`
  bullet in the ADR the entry names (Error)
- A ledger ID cited by a `### Approval Record` bullet that is not a pending bullet must have no entry still
  listed, because such a citation records the approval (Error)
- Remediation: add the missing pending-bullet citation for an entry that has none, and delete an entry whose
  approval is already recorded in the ADR it names

### 11. Known Deviation Sync Check (`check_known_deviation_sync.py`)

Verifies that Known Issue IDs cited by an ADR's `## Known Deviations` section exist as entries in `governance_03_issue-and-uncertainty-management.md` Part 1 (a cited ID with no entry is a dangling reference, Warning), that a Known Issue whose `Target` is an ADR is cited in that ADR's `## Known Deviations` (the reverse direction, Warning), rejects resolved-item bullets in `## Known Deviations` (Error), rejects a top-level `## Known Deviations` bullet that cites no Known Issue ID (Error; an open deviation must cite its ledger ID), and rejects a Known Issue ID cited anywhere else under `docs/` that has no entry in Part 1 (Error; typically an ID deleted when the issue was resolved). The canonical set is the ledger documents found by the `_CANONICAL_SUFFIX` name plus the consolidated governance ledger, and the dangling-reference scan covers every other document under `docs/`; the `### Approval Record` body is excluded from that scan (an accepted limit, see Accepted Limits). The ID prefixes are read from Part 1's own ordering convention.

**Enforcement:** pre-commit (`known-deviation-sync`) and `.github/workflows/governance-docs-consistency.yml`. Rule ID `GV-022`: an Error (resolved-item bullet, a Known Deviations bullet without a Known Issue ID, or an `UNK-`/`NC-` identifier cited in an ADR that fails to resolve to exactly one ledger heading) fails the run; a Warning (dangling reference in an ADR's Known Deviations, or a Known Issue missing from its Target ADR's Known Deviations) does not.

### 12. ADR Invariant Matrix Checks (`check_adr_invariant_matrix.py`, `check_adr_reference.py`)

Verify the ADR Invariant Verification Matrix in `docs/10_adr/adr_01_index.md`: every pytest node id or test path cited in a `Verification Status` cell, and every `file.py::node` citation in an ADR body, names an existing file and an existing class or function (checked by AST; a body citation without the full repository path fails the file check). Matrix cells split on unescaped pipes; a data row whose cell count differs from the header row is reported with its file and line, and a missing or empty invariant matrix is reported. `check_adr_invariant_matrix.py` also reports an ADR body `### Automated Tests` table whose header lacks the `Verifies` or `Implementation` column, an empty `Implementation` cell in such a table, an invariant whose body-cited test files are not covered by the citations of the matrix rows naming that invariant (containment; extra index citations on shared rows are not errors), an invariant whose index row cites test files while its ADR body records no test evidence for it, a `Not verified` row recorded as Blocking (an index row must be `Non-Blocking` unless it carries an approved `Exception: <id>` reference; a body row must not be Blocking), and a Manual or Partial matrix row missing the `Cadence:` or `Expected evidence:` field; each finding is an error that fails the check. `check_adr_reference.py` requires every `scripts/` source file cited there to carry a `# ADR-XXX` comment marker, and fails when the matrix yields no source references. It also cross-checks ADR front matter `related` edges against the authority model `config/adr_authority.toml` (ADR-016 Decision 7): every ADR-to-ADR related edge must exist in the model as an edge, and every non-`Reference` model edge must appear in the owning ADR's front matter; a model-only `Reference` edge is clean.

**Enforcement:** pre-commit.

### 13. Canonical Source Registry Checks (`check_canonical_source_registry.py`, `check_canonical_source_conflicts.py`)

Validate `config/documentation_canonical_sources.toml`: schema conformance, path existence, a single normative source per claim type, ADR-status conformance, and semantic conflicts between registered sources (`GV-019`, `GV-020`, `GV-021`). The semantic checks take the registry as input: they detect duplicate or multiple normative sources for the same target and claim type, an area guide that contradicts the registry, reintroduced universal-precedence wording, and warning-level authority-wording findings. They do not compare unregistered claims or free prose across documents; a conflict that exists only in prose is found by human review (`GV-009`, `GV-010`) and handed over as a Known Issue or a documentation-correction task. `check_canonical_document_prose.py` is a warning-level scan for prose that asserts an unregistered document or path is canonical; it runs in the same workflow.

**Enforcement:** `.github/workflows/governance-docs-consistency.yml`.

### 14. Issue Inventory Conformance Check (`check_issue_inventory_conformance.py`)

Verifies `governance_03_issue-and-uncertainty-management.md` against its own template: vocabulary values (including the Status value sets of every Part, so no closed-out status such as `resolved` is accepted), per-entry field counts, and referential integrity (`GV-007`).

For the ADR approval ledger it checks each entry under `### Active Items`: every field the ledger names is present and the `ID` value equals the entry heading, no entry id repeats, entry ids ascend in document order, and no Approver or Date value is recorded, because a recorded value means the entry's removal condition already holds (Error).

**Enforcement:** `.github/workflows/governance-docs-consistency.yml`.

**Remediation:** complete the missing field or make the `ID` value equal its heading, renumber or merge a repeated id so the entries ascend in document order, and delete an entry once its approval is recorded in the ADR it names.

### 15. ADR Authority Model Checks (`check_adr_authority.py`, `generate_adr_authority.py --check`)

Validate `config/adr_authority.toml` (ADR-016): exactly one primary ADR per governed decision target, resolvable ADR IDs, an acyclic authority graph (normative edges), intentional bidirectional reference pairs flagged with ownership-split notes, known edge types, and `config-check` assumptions matching live configuration; and confirm the generated graph sections of `docs/10_adr/adr_01_index.md` match the model, so a hand edit inside the guard comments is detected as drift.

**Enforcement:** `.github/workflows/ci.yml` (`lint` job).

### 16. Contract Drift Check (`check_contract_drift.py`)

Compare the three mirrored contract source pairs: each `config/tool_catalog.toml` `[server.<key>]` `owned_tools` list versus the live `TOOL_LIST` entries of the mapped registry file; the documented top-level keys of each mapped `config/*.toml` versus the mapped DTO class's dataclass fields; and the payload dict keys each mapped artifact writer emits versus the key set its strict reader requires.

A finding names the mismatched key and both source files, findings are sorted so output is byte-stable, and the run exits 1 on any finding. A domain absent from the pairing mapping fails closed instead of being skipped.

**Enforcement:** `.github/workflows/ci.yml` (`lint` job) and `tools/run_validation_gates.py`. The domain pairing mapping lives in `tools/_contract_manifests.py`.

### 17. Test Taxonomy Check (`check_test_taxonomy.py`)

Verify that every test module in a classified area carries a taxonomy marker or a baseline entry,
that `contract` modules carry a requirement citation, that no module or test claims both kinds,
that markers are registered in `pyproject.toml`, and that baseline entries shrink. Six finding
categories are hard failures. The check additionally reports unconditional `skip` and
`skipif(<literal true>)` markers at module, class, and function level as an informational printed
list: that list never adds a finding and never changes the exit code. The rule and its
classification semantics are in
[governance_01_documentation-policy.md](governance_01_documentation-policy.md#test-taxonomy-contract-versus-characterization).

## Manual Checks

Numbering continues from `## Automated Checks` above (items 1-17); the manual checks are items 18-23.

### 18. Canonical Source Verification

When conflicts arise between documentation and code/config, apply the precedence hierarchy defined in `governance_01_documentation-policy.md`:

1. Canonical authority resolved per claim type and decision target — see `governance_01_documentation-policy.md`'s Claim Type Taxonomy and its Resolution Matrix
2. Recency (review/modification/commit date) never determines canonical authority — see `governance_01_documentation-policy.md`'s Recency Is Not Authority subsection
3. The area's document-guide identifies the canonical source within that area

### 19. Evidence Label Validation

Verify evidence labels on statements match their actual grounding level:

Notation: write the label in parentheses, optionally followed by an em dash and the supporting reference, for example (Explicit in code — `scripts/rag/pipeline.py::RagPipeline`). Do not use square brackets, a prefix such as `Evidence:` or `Evidence classification:`, or labels outside the list below (for example `Confirmed by code`).

1. **Explicit in code** — Directly observable in source code
2. **Strongly implied by code** — Inferred from code structure/patterns
3. **Documentation only** — Exists only in documentation without code verification
4. **Needs confirmation** — Accuracy unverified against implementation
5. **Verified by test** — Confirmed through automated tests
6. **Operationally observed** — Based on runtime behavior observations

### 20. ADR Section Header Compliance

The heading list, heading order, template-instruction residue, global `INV-NNN` ids, and the decision-item `DD-NN` identifier rules are verified automatically by `check_adr_structure.py` (section ADR Structure Check above). The single normative source of the headings is the `check_adr_structure.py` constants; the readable list in [Policy's ADR Section Header Standardization](governance_01_documentation-policy.md#adr-section-header-standardization) is a generated mirror of those constants written only by `generate_adr_authority.py` inside a guard block, with drift gated by `generate_adr_authority.py --check`. That Policy section also lists the duplicate notes shared across all ADRs. The `DD-NN` notation those rules read is stated in Policy's "ADR Decision and Invariant Identifiers" subsection; the rules read that notation form only, so a decision list that carries no identifier produces no finding, and a positional `Decision Details #N` citation stays review-only until a citation migration names the ADR it refers to. The review below covers what the tool cannot check.

### 21. Area Dependency Graph Validation

Canonical source: the dependency-graph taxonomy (Software Runtime Dependency Graph,
Deployment Management Graph, Documentation Reference Graph, Governance Applicability
Matrix) is defined in `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` — see that
document's sections by these names; this document does not duplicate its edge list.

**Automated** (Software Runtime Dependency Graph only): `tools/check_dependency_graph_cycles.py`
parses the Software Runtime Dependency Graph's edge list from
`docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` and fails if a cycle exists among its
5 in-scope nodes (Agent, MCP, RAG, EventBus, Shared/DB). Wired into
`.github/workflows/governance-docs-consistency.yml`.

**Manual** (all other relation types): the Deployment Management Graph, Documentation
Reference Graph, and Governance Applicability Matrix are not cycle-checked by any
tool — see each section's own cycle-tolerance statement in
`docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` — and remain subject to human review
only.

### 22. Merge Condition Validation

Merge is gated on [Policy's Merge Conditions](governance_01_documentation-policy.md#merge-conditions)
(Blocking/Non-Blocking conditions and the Merge Workflow) — see that
section for the full list, including the `GV-017`-specific
removed-name-reintroduction condition this checker enforces.

A `GV-017` finding blocks the merge because `check_compat_shims.py` is wired at three enforcement points: the
`Backward Compatibility Check` workflow (`backward-compat-check.yml`, which installs `PyYAML>=6.0` before its
checker step and fails on any finding), the `check-compat-shims` pre-commit hook (`.pre-commit-config.yaml`,
which passes both opt-in flags), and the validation-gates row of `rules/tool-gates.md` for the no-leftovers claim
(which runs the checker without the opt-in flags). The workflow is the only point that a local
`git commit --no-verify` cannot bypass; the owner re-enabled it on 2026-12-11 (plan ci005) and its
confirming run concluded `success` with no import failure, so the CI point carries the blocking claim
alongside the pre-commit hook and the validation gate.
Every finding must be resolved or covered by an approved temporary exception before merge — an unexplained finding
left neither fixed nor excepted is treated as incomplete review, not a passing PR.

### 23. Cross-Area Reference Validation

Verify cross-document links against the Link Rules in [governance_02_documentation-metadata.md](governance_02_documentation-metadata.md#link-rules).

## Governance Verification Matrix

Maps governance rules to their enforcement methods, distinguishing auto-validated
rules from Manual Review rules. Tracks whether each rule currently has an inspection
tool and identifies follow-up work needed.

Canonical document codes: **Pol** = `governance_01_documentation-policy.md`, **Meta**
= `governance_02_documentation-metadata.md`, **Iss** =
`governance_03_issue-and-uncertainty-management.md`, **Chk** = this document, **Imp** =
`governance_05_change-impact-and-dependency-graphs.md`, **Adr** =
`10_adr/adr_02_07_016_adr-authority-model.md`.

| Rule ID | Rule | Doc | Method | Tool/Review | Timing | Gate | Status | Follow-up |
|---------|------|-----|--------|--------------|--------|------|--------|-----------|
| GV-001 | Required Front Matter | Meta | Auto | `check_docs_structure.py` | PR | Blocking | Existing | None |
| GV-002 | Valid Document Status | Meta | Auto | `check_docs_structure.py` | PR | Blocking | Existing | None |
| GV-003 | Unique ADR ID | Pol | Auto | `check_docs_structure.py` | PR | Blocking | Existing | None |
| GV-004 | Related section placement (no body Related section anywhere; ADRs keep `## Related ADRs`/`## Implementation References`; ADR front matter `related:` covers body `.md` references; general documents are not required to) | Meta | Auto | `check_docs_structure.py` | PR | Warning | Existing | None |
| GV-005 | Self-reference prohibition (Metadata Related Rules) | Meta | Auto | `check_docs_structure.py` | PR | Warning | Existing | None |
| GV-006 | Duplicate Related Link prohibition (Metadata Related Rules) | Meta | Auto | `check_docs_structure.py` | PR | Warning | Existing | None |
| GV-007 | Issue inventory conformance: vocabulary, template, referential integrity, and the ADR approval-ledger entry checks (six fields, no repeated id, ascending ids, no recorded Approver or Date in an Active Items entry) | Iss | Auto | `check_issue_inventory_conformance.py` | PR | Blocking | Existing | None |
| GV-008 | Needs Confirmation assignment, review metadata, priority, and resolution target (`Assigned To`, `Last Reviewed`, `Priority`, `Resolution Target`, and Status/Blocking consistency) | Iss | Auto | `check_needs_confirmation_inventory.py` | PR | Warning | Existing | None |
| GV-009 | Duplicate canonical document specification | Pol | Manual | Human review | PR | Warning | Existing | Manual review by design (warning-only) |
| GV-010 | Multiple Primary Canonical Sources within the same area | Pol | Manual | Human review | PR | Warning | Existing | Manual review by design (warning-only) |
| GV-011 | References to non-existent canonical documents | Pol | Auto | `check_docs_structure.py` + `check_docs_quality.py` | PR | Warning | Existing | Existing auto detection only; no stale_patterns extension by design |
| GV-012 | Code is NOT canonical for adopted design decisions | Pol | Auto | `check_compat_shims.py`, `check_adr_invariant_matrix.py`, `check_adr_reference.py` | PR | Blocking | Existing | None |
| GV-013 | Software vs Documentation dependency graph separation | Imp | Manual | Human review | PR | Warning | Existing | None |
| GV-014 | No unimplemented auto-checks documented as implemented | Chk | Manual | Human review; `check_auto_check_inventory.py` (existence and name drift only; runs in CI) | Periodic | Warning | Existing | None |
| GV-015 | Glossary limited to project-specific terms | Meta | Manual | Human review | Periodic | Warning | Existing | None |
| GV-016 | No unnecessary Metadata or Status fields added | Meta | Auto | `check_metadata_field_policy.py` | Pre-commit | Warning | Existing | Run by pre-commit and CI (warning, non-blocking) |
| GV-017 | Removed-name reintroduction in current specifications | Chk | Auto | `check_compat_shims.py --check-removed-names` | PR | Blocking | Existing | Opt-in flag, which the `Backward Compatibility Check` workflow and the `check-compat-shims` pre-commit hook pass; an approved temporary exception can cover a finding; context-aware case: Accepted Limit |
| GV-018 | Docs content policy violation (implementation detail in docs/*.md; index-table detection includes `File`/`Module`-first inventory headers) | Chk | Auto | `check_docs_content_policy.py --strict` | PR | Blocking | Existing | None |
| GV-019 | Canonical source conflict routing and deduplication | Pol | Auto | `check_canonical_source_conflicts.py` | PR | Blocking | Existing | None |
| GV-020 | Canonical Source Registry schema/path/ADR-status conformance | Pol | Auto | `check_canonical_source_registry.py` | PR | Blocking | Existing | None |
| GV-021 | Canonical source registry schema wrapping (missing/invalid source, unknown claim type, Draft/Proposed normative source) | Pol | Auto | `check_canonical_source_conflicts.py` | PR | Blocking | Existing | None |
| GV-022 | ADR Known Deviations stay in sync with the Known Issue inventory: no resolved-item bullets (Error), no top-level Known Deviations bullet without a Known Issue ID (Error), no Known Issue ID cited outside the ledger that lacks a ledger entry (Error; dangling ID in an ADR's Known Deviations: Warning), every Known Issue targeting an ADR is cited in that ADR's Known Deviations (Warning), no `UNK-`/`NC-` identifier cited in an ADR that fails to resolve to exactly one ledger heading (Error) | Iss | Auto | `check_known_deviation_sync.py` | PR | Blocking (Error) / Warning | Existing | None |
| GV-023 | Agent command docs match `_COMMANDS` by name, subcommand, and argument | Chk | Auto | `check_docs_consistency.py --domain agent` | PR | Blocking | Existing | None |
| GV-024 | ADR authority model: one primary ADR per governed decision target, resolvable ADR IDs, acyclic authority graph, intentional reference pairs flagged with ownership-split notes, `config-check` assumptions match live configuration | Adr | Auto | `check_adr_authority.py`, `check_adr_reference.py` | PR | Blocking | Existing | None |
| GV-025 | ADR index graph sections match the generated output of `config/adr_authority.toml`; hand edits inside the guard comments are detected as drift | Adr | Auto | `generate_adr_authority.py --check` | PR | Blocking | Existing | None |
| GV-026 | Tool-catalog `owned_tools`, documented configuration keys, and artifact writer and reader key sets stay in sync with the definitions they mirror; each drift reports the mismatched key and both source files | Chk | Auto | `check_contract_drift.py` | PR | Blocking | Existing | None |

### Follow-up Work Needed

No follow-up work is currently tracked. Every rule in the matrix above is enforced by design (manual review or warning-only) or by existing automation. An open Verification Gap, if one exists, is follow-up work and is listed under Verification Scope and Limits.

## Accepted Limits

The following gaps are accepted limits, not open follow-up work. Each states current behavior
factually with its owner and rationale.

- **Enumeration-generalization detection (compressverify)**: A docs compression that replaces
  an explicit list with a general statement is not mechanically checked for dropped concrete
  requirements when the generalization omits a universal word (`each`/`every`). Owner:
  Repository owner (reviewed quarterly). Rationale: high false-positive risk against prose words in backticks;
  requires an allowlist; no observed gap on the current corpus.
- **Identifier-matching coverage (identmatch)**: `check_docs_consistency.py` covers `name()`
  function calls and `*_db_path` config keys; bare snake_case variable references and
  non-`*_db_path` config-key names are not mechanically verified against `scripts/` /
  `config/`. Owner: Repository owner (reviewed quarterly). Rationale: high false-positive risk against prose words in
  backticks; requires an allowlist; no observed gap on the current corpus.
- **Context-aware removed-name detection**: A name that remains defined in source but
  is no longer the production path is not detected by `--check-removed-names`; manual
  review covers it. Owner: Repository owner (reviewed quarterly). Rationale: deciding
  whether a current-specification section presents it as production needs context that
  a name search lacks. Re-evaluate when: manual review finds such a stale name.
- **Repeated body links (`--check-duplicates`)**: a document that repeats a link to the same target is reported by an informational CI step and does not block a merge. Owner: Repository owner (reviewed quarterly). Rationale: navigation documents repeat a link on purpose, and removing the repeats would lower their usefulness. Re-evaluate when: a repeated link hides a broken reference.
- **Semantic contradictions in prose**: no checker compares unregistered prose across documents; detection is limited to the lexical signatures (section 1) and the registered claims (section 13). Owner: Repository owner (reviewed quarterly). Rationale: a prose comparison needs context a text search lacks and would report many false positives. Manual review reads the owning ADR of the decision target (`config/adr_authority.toml`) and the ADRs the changed statement cites. Re-evaluate when: review finds a contradiction that the lexical signatures missed.
- **Approval-record exclusion in the dangling-ID scan (`GV-022`)**: the `### Approval Record` body of an ADR is a
  historical record and the whole-corpus dangling-ID scan of `check_known_deviation_sync.py` does not read it; an ID
  removed from the ledger may stay cited there without being reported. Owner: Repository owner (reviewed quarterly).
  Rationale: governance_01 treats an Approval Record as historical content a cleanup never removes, and the ADR
  structure and decision-identifier rules (`check_adr_structure.py`, `_adr_decision_identifier_rules.py`) do not read
  approval bodies for ID matching either, so the scan follows the same convention. Re-evaluate when: the owner
  approves amending the protected historical citation instead (an `AAL-` ledger entry is required for that).
- **Markdown-linter coverage (markdownlint)**: no Markdown linter is configured in this repository (no `.markdownlint*` file, and none in `.pre-commit-config.yaml` or `.github/workflows/ci.yml`); the document-structure and document-quality checks are the document gate. Owner: Repository owner (reviewed quarterly). Rationale: the existing checks already gate the structural rules the repository enforces, and a linter would add a second, overlapping rule set. Re-evaluate when: a formatting class of defect appears that `check_docs_quality.py` and `check_docs_structure.py` do not detect.

## Verification Scope and Limits

A passing checker means only that the checks it implements found no violation. It does not establish that design, implementation, and documentation agree. Each rule is in one of five states:

- **Automated verification**: a named checker examines it (the `Auto` rows of the Governance Verification Matrix).
- **Manual verification**: a review procedure in Manual Checks examines it.
- **Accepted limitation**: listed under Accepted Limits with an owner and a rationale.
- **Unverified**: no checker and no review examines it; it stays a Needs Confirmation item.
- **Verification gap**: a check is absent, opt-in, or non-blocking, and no owner has accepted the gap. Only the owner moves a gap to Accepted Limits.

### Verification Gaps

No Verification Gap is open. A check that is absent, opt-in, or non-blocking and that no owner has accepted is listed here, with the decision the owner makes: add the check, make it blocking, or accept it under Accepted Limits.

## Change Impact Assessment

See [Change Impact Rule and Change-Impact Matrix](governance_05_change-impact-and-dependency-graphs.md#change-impact-rule)
for the full procedure and matrix determining which documents are
affected by a change.

## Review Gate Conditions

See [Policy's Review Rule](governance_01_documentation-policy.md#review-rule)
for the conditions that require review before merging.

## Maintenance Rules

See [Policy's Maintenance Rules](governance_01_documentation-policy.md#maintenance-rules).

## Non-Goals

This document does not:

- Define the underlying documentation policies or metadata rules.
- Define area-specific implementation or testing strategies.
- Resolve individual Known Issues, Needs Confirmation items, canonical-source conflicts, or configuration drift.
- Replace the canonical rules in governance_01, governance_02, governance_03, or governance_05.
- Treat the existence of a checker as authority to create a new policy rule.

## Keywords

- documentation checks
- validation
- automated checks
- manual checks
- quality assurance
- consistency
- ADR compliance
- evidence validation
- verification matrix
