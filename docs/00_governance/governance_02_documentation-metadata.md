---
title: "Documentation Metadata"
area: governance
tags:
  - governance
related:
  - 00_index.md
  - overview_00_document-guide.md
  - governance_01_documentation-policy.md
  - rag_03_01_query_pipeline-overview.md
  - db_03_architecture_and_schema-migration-and-scaling.md
  - mcp_03_01_dispatch-and-routing.md
  - rag_00_document-guide.md
  - adr_02_02_001_agent-workflow-engine-mandatory.md
---

# Documentation Metadata

## Purpose

This document consolidates metadata conventions for AI agents to select relevant documents, terminology glossary, link rules, and markdown syntax rules for the LLM agent design documentation set.

## Existing Metadata Fields

The following four metadata fields are required in every document's front matter:

- **title** — Document title
- **area** — Document area: one of `overview`, `deployment`, `rag`, `mcp`, `agent`, `eventbus`, `shared`, `governance`. ADR documents (`docs/10_adr/`) and security documents (`docs/91_security/security_*.md`) use `area: governance`, since both are cross-cutting governance/policy content rather than a distinct runtime area. `schemas/doc_front_matter.json` additionally permits `adr` and `security` as area values; the active documentation set does not use them.
- **tags** — Keywords describing the document content
- **related** — Filenames of related documents (basenames). Front matter `related:` is the single
  authoritative store of cross-references: general documents carry no body Related section.
  ADR documents also carry no body Related section; `related:` is the sole cross-reference store
  for ADRs, which keep `## Related ADRs` and `## Implementation References` as ordinary
  top-level sections. For ADR documents `related:` must cover every `.md` file the body
  references (GV-004); for general documents it lists the principal cross-references and is
  not required to cover every body link. Human-oriented navigation lives in the index and
  the per-area document guides.

### Related Rules

- A document MUST NOT list itself in `related`, and MUST NOT link to itself by file path in the body. In-document navigation uses an anchor-only link (`#section-name`), which is not a self-reference.
- The same related document MUST NOT appear more than once in `related`.
- Paths that resolve to the same document are duplicates even when they use different equivalent relative-path forms.

`category` is not a front-matter key either; do not use it. `keywords` is not a front-matter key. Every document instead uses a `## Keywords` body-section heading — see `tools/check_docs_structure.py`'s own check, which looks for that heading, not a front-matter key. The section body is a bulleted list with one term per item (no comma-separated lines and no sub-headings).

## Recommended Additional Fields

Two optional metadata fields beyond the four required fields in "Existing Metadata Fields":

### status

Current state of the document. Optional — defaults to `stable` when absent. A
document that would otherwise need `deprecated` or `superseded` is removed from
the active set rather than marked with a historical status. The `## Status` values of an ADR are
defined in [Documentation Policy](governance_01_documentation-policy.md) (ADR Status Definitions) and are
independent of this field.

- Allowed values: `stable` (default), `draft`
- Example:
```yaml
status: stable
```

### class

Document class (see `governance_01_documentation-policy.md`'s Document
Classification). Optional unless explicitly required for that document. When
omitted, `unclassified` describes only the front-matter state; the document
still has a conceptual class under the Documentation Policy.

- Allowed values: `Governance`, `Guide`, `Specification`, `Reference`, `Operations`, `Note`, `Known Issues`
- Example:
```yaml
class: Reference
```

## Front Matter Example

Complete Front Matter block showing the four required fields plus the two
optional fields (`status`, `class`):

```yaml
---
title: Agent Reorganization
area: agent
tags: [architecture, reorganization]
related: [governance_01_documentation-policy.md]
status: stable
class: Reference
---
```

## Metadata Requirements for Active Documents

Every document in the active documentation set must carry the four required
metadata fields (title, area, tags, related). `status` is optional: when
present, it must use one of the two allowed values (`stable`, `draft`); when
absent, it defaults to `stable`.

## Non-Goals

Topics explicitly excluded from this document:

- Defining how AI agents parse or use these metadata fields
- Specifying enforcement mechanisms for metadata compliance
- Defining metadata for non-document assets (code, configuration files)

## Terminology Glossary

The glossary holds project-specific terms only (see the Compatibility and Lifecycle Terminology table below). General English words are not defined here; the one wording convention that applies to them is American English spelling (for example `Authorization`, `Behavior`, `Standardization`). The glossary defines terms and is not a register of code status; its examples describe categories and name no specific symbol.

### Usage Rules

1. **Proper nouns**: Always capitalize CamelCase terms (EventBus, ToolRegistry, WorkflowEngine).
2. **Abbreviations**: Always use uppercase form (MQ, NC, DLQ, ACK, DTO, etc.).
3. **Bilingual text**: Do not add non-English alternatives; all `docs/` text is English per `rules/skill-runtime.md` Output language.
4. **Hyphenation**: Use hyphens for compound adjectives (at-least-once delivery, fail-closed mode).
5. **Plurals**: Plural forms are acceptable when referring to multiple items (Known Issues, Needs Confirmations).

### Compatibility and Lifecycle Terminology

| Term | Definition | Example |
|------|------------|---------|
| Backward Compatibility | Preserving an old public interface or API surface so existing callers continue to work unchanged after the underlying implementation changes. | A package `__init__.py` that re-exports names from its submodules so that callers' old import statements keep working after the modules are reorganized. |
| Operational Fallback | A runtime behavior that automatically switches to an alternate code path when a primary path fails or is unavailable, without requiring manual intervention. Distinct from Backward Compatibility (a static interface-preservation property): a fallback is a live, per-call runtime decision. | A call to a remote service that falls back to in-process execution when the remote call fails; the decision is made per call at runtime. |
| Default | A value substituted when a configuration key is absent or `None`, applied at load time. Distinct from Lenient Parsing: a present-but-wrong-typed value still raises rather than silently falling back to the default. | An optional integer configuration key that is absent from the configuration file is read as its declared default; a present value of the wrong type raises instead of using the default. |
| Lenient Parsing | Tolerating an unexpected or partially-invalid input by skipping or degrading gracefully rather than raising, when that input is not itself the primary contract being validated. | A best-effort lookup run during a validation pass is skipped, not failed, when it raises an unexpected exception, because the lookup is not the contract being validated. |
| Migration | A structural or schema change applied incrementally to an existing system's persisted state, without discarding existing data. | Adding a column to an existing database table by an ordered, idempotent change that keeps the stored rows; a new database already has the column, so the change is a no-op. |
| Obsolete | A named entity (function, class, config key) that still exists in source and remains callable, but is no longer the current production path for its original purpose — superseded by a different mechanism. | A function that is still defined and callable but whose original purpose is now served by a different mechanism, so no current specification presents it as the production path. |
| Dead Code | A named entity that exists in source with zero current callers anywhere in the codebase — distinct from Obsolete, which may still be reachable via a legacy path. | a helper whose only call sites are under `tests/`. |
| Replay | Resuming a consumer or stream from a stored position and re-delivering the events it had not yet acknowledged, rather than continuing from the current tip. Distinct from Operational Fallback (a per-call runtime alternate-path decision): replay restores a prior position across a reconnect rather than switching to an alternate path. | A reconnecting subscriber resumes from its last stored offset and is re-delivered the events it sent but did not acknowledge. |
| Idempotency | Treating a repeated, otherwise-duplicate operation as a single effect by recognizing it as a re-send of an already-processed request, rather than applying the effect again. Distinct from Backward Compatibility (interface preservation) and Operational Fallback (an alternate runtime path). | A re-sent write carrying a deterministic key is recognized as a duplicate and discarded instead of being applied twice. |

## Link Rules

When referencing other documents:

- Use relative paths from the current document's directory
- Include anchor links where applicable (e.g., `#section-name`)
- For cross-area references, use the relative path including the file's `.md` extension
- For same-area references, use just the filename including its `.md` extension (no directory path)
- For ADR references in prose, use the ADR number format (ADR-001); a link to an ADR uses its file path

### Link Format Examples

Same area: `[Documentation Policy](governance_01_documentation-policy.md)`
Cross area: `[RAG Guide](../21_rag/rag_00_document-guide.md)`
ADR: `[ADR-001](../10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md)`
Internal anchor: `[Section](governance_01_documentation-policy.md#review-rule)`

## Markdown Syntax Rules

### Code Blocks

- Wrap Python code with ```python
- Wrap shell commands with ```bash
- Wrap JSON with ```json

### Tables

- Use English headings for tables
- Include original (English) terminology alongside technical terms where necessary

### Keywords

- Mandatory: Must, Prohibited, Always
- Recommended: Recommended, Should, Avoid
- Optional: Optional, As needed

### Document Boundaries

- Separate sections using `##`; use `###` and deeper levels for subsections without skipping a level
- Clearly separate sections with blank lines

## Guidelines for Recording Information Verifiable via Implementation Reference

Criteria for deciding whether to include implementation details in design documents.

Content in the "Delete or Compress" category below is removable when all three
conditions hold: it is verifiable from code, configuration, or schema alone; it
changes only when the code changes; and a wrong statement about it is caught by
execution (a test failing, a config load erroring), not by review.

### Information to be Deleted or Compressed Normally

- Implementation details at the file path or line number level
- Detailed module dependency structures or import hierarchies
- Default values of configuration settings (if verifiable in code)
- Enumeration of existing file structures
- Complete references to CLI arguments
- Redundant descriptions of JSON examples
- Full definitions of API schemas

### Information to be Retained

- Design intent and reasons for architectural decisions
- Boundaries and responsibilities between components
- Design decisions regarding error handling
- Design decisions regarding performance
- Design decisions regarding security
- Decisions regarding future extensibility
- Correlated constraints and their rationale (e.g. why two fields must satisfy a relationship, not just that they do)
- Security-boundary defaults and why they are set that way
- The absence of a documented rationale, when that absence is itself operationally significant (e.g. "no retry policy is intentional, not an oversight")
- Operational pitfalls (a config combination that is valid but inadvisable)

### Decision Categories

| Category | Condition | Example |
|----------|-----------|---------|
| Delete | Details verifiable through implementation alone | File paths, line numbers, import structures |
| Compress | Context is needed but details are not | CLI arguments → main options only |
| Replace with Source Reference | Implementation is the sole authority | Schema definition → "Refer to implementation" |
| Retain | Design decisions and intent | Error handling design decisions |
| Move to Known Issues | Discrepancy between implementation and documentation | Inconsistency between docs and code |
| Move to Needs Confirmation | Unknown matters | Unclear implementation intent |

## Keywords

- metadata
- terminology
- glossary
- link rules
- markdown syntax
- front matter
- evidence labels
