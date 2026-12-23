#!/usr/bin/env python3
"""_contract_manifests.py — Shared contract-manifest infrastructure.

Private module for tools/generate_reference_table.py: the manifest envelope
model, JSON Schema validation, YAML load/write, and the shared entry->markdown
renderers. Committed manifests live in registry/manifests/ and are validated
against schemas/contract_manifest.json before every write; generated_at is
never written so committed YAML stays byte-stable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jsonschema
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "contract_manifest.json"

MANIFEST_VERSION = 2
GENERATED_BY = "tools/generate_reference_table.py"


class ManifestError(RuntimeError):
    """A manifest failed schema validation or an internal consistency rule."""


class MappingError(RuntimeError):
    """A server key or config file required by a drift check is not mapped."""


@dataclass(frozen=True)
class ToolRegistrySource:
    """One tool-catalog server key and the repo-relative TOOL_LIST file owning its tools."""

    server: str
    catalog: str
    tool_list_file: str


@dataclass(frozen=True)
class ConfigDtoContract:
    """One config TOML file versus one DTO class, with its documented exceptions."""

    config_file: str
    dto_class: str
    dto_file: str
    excluded_keys: frozenset[str]
    sections: frozenset[str]


@dataclass(frozen=True)
class ArtifactContractPair:
    """One artifact writer symbol versus one reader symbol, pinned by artifact type."""

    writer_file: str
    writer_symbol: str
    reader_file: str
    reader_symbol: str
    artifact_type: str


# Each config/tool_catalog.toml [server.<key>] must map to exactly one TOOL_LIST
# file, or the drift check fails closed via tool_registry_source().
TOOL_REGISTRY_SOURCES: dict[str, ToolRegistrySource] = {
    server: ToolRegistrySource(
        server=server,
        catalog="config/tool_catalog.toml",
        tool_list_file=file,
    )
    for server, file in {
        "file_read": "scripts/mcp_servers/file/read_tools.py",
        "file_write": "scripts/mcp_servers/file/write_tools.py",
        "file_delete": "scripts/mcp_servers/file/delete_tools.py",
        "rag_pipeline": "scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py",
        "cicd": "scripts/mcp_servers/cicd/cicd_tools.py",
        "mdq": "scripts/mcp_servers/mdq/mdq_tools.py",
        "git": "scripts/mcp_servers/git/git_tools.py",
        "shell": "scripts/mcp_servers/shell/shell_server.py",
        # github splits its tools across tools_*.py in the server directory
        # (its TOOL_LIST is an import merge), so its source is the directory.
        "github": "scripts/mcp_servers/github",
        "web_search": "scripts/mcp_servers/web_search/web_search_tools.py",
    }.items()
}

# Documented exceptions (recorded here, never hard-coded in the checker):
# - [dedup] and [control] in rag_pipeline_mcp_server.toml have no RagPipelineConfig
#   counterpart; use_search is fixed in MCP mode, and embed_retry/embed_workers are
#   ingestion-dict keys with no RagConfigImpl counterpart (the rag_pipeline contract
#   already excludes all three).
# - rag_src_dir is consumed directly, not through the DTO, in ingester.toml and
#   chunk_splitter.toml. RagConfigImpl keys outside ingester.toml are supplied by
#   resolve_rag_config layering (rag_pipeline_mcp_server.toml and built-in defaults).
# - The eight capacity keys in ingester.toml and rag_pipeline_mcp_server.toml are resolved
#   through resolve_capacity_values(), not carried as DTO fields (capthr001: the block
#   reaches build_capacity_thresholds, not RagConfigImpl or RagPipelineConfig).
CONFIG_DTO_CONTRACTS: tuple[ConfigDtoContract, ...] = (
    ConfigDtoContract(
        config_file="config/rag_pipeline_mcp_server.toml",
        dto_class="RagPipelineConfig",
        dto_file="scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py",
        excluded_keys=frozenset(
            {
                "use_search",
                "embed_retry",
                "embed_workers",
                "db_size_warning_mb",
                "db_size_critical_mb",
                "wal_size_warning_mb",
                "wal_size_critical_mb",
                "free_disk_warning_mb",
                "free_disk_critical_mb",
                "growth_rate_warning_mb_per_hour",
                "growth_rate_critical_mb_per_hour",
            }
        ),
        sections=frozenset({"dedup", "control"}),
    ),
    ConfigDtoContract(
        config_file="config/ingester.toml",
        dto_class="RagConfigImpl",
        dto_file="scripts/rag/models_data.py",
        excluded_keys=frozenset(
            {
                "rag_src_dir",
                "embed_retry",
                "embed_workers",
                "use_mqe",
                "top_k_search",
                "use_rerank",
                "rag_top_k",
                "max_chunks_per_doc",
                "top_k_rerank",
                "rag_min_score",
                "use_rrf",
                "rrf_k",
                "use_search",
                "use_refiner",
                "refiner_max_tokens",
                "refiner_max_chars_per_chunk",
                "refiner_timeout",
                "llm_url",
                "mqe_prompt_template",
                "mqe_n_queries",
                "rerank_prompt_template",
                "db_size_warning_mb",
                "db_size_critical_mb",
                "wal_size_warning_mb",
                "wal_size_critical_mb",
                "free_disk_warning_mb",
                "free_disk_critical_mb",
                "growth_rate_warning_mb_per_hour",
                "growth_rate_critical_mb_per_hour",
            }
        ),
        sections=frozenset(),
    ),
    ConfigDtoContract(
        config_file="config/chunk_splitter.toml",
        dto_class="ChunkSettings",
        dto_file="scripts/rag/models_data.py",
        excluded_keys=frozenset({"rag_src_dir"}),
        sections=frozenset(),
    ),
)

ARTIFACT_CONTRACT_PAIRS: tuple[ArtifactContractPair, ...] = (
    ArtifactContractPair(
        writer_file="scripts/rag/ingestion/crawl_persister.py",
        writer_symbol="_build_crawl_payload",
        reader_file="scripts/rag/ingestion/pipeline_utils.py",
        reader_symbol="read_crawl_json",
        artifact_type="crawl",
    ),
    ArtifactContractPair(
        writer_file="scripts/rag/ingestion/chunk_splitter.py",
        writer_symbol="_build_chunk_payload",
        reader_file="scripts/rag/ingestion/pipeline_utils.py",
        reader_symbol="read_chunk_json",
        artifact_type="chunk",
    ),
)


def tool_registry_source(server: str) -> ToolRegistrySource:
    """Return the ToolRegistrySource for catalog server key *server*.

    Raises MappingError when the server key has no mapping, so a domain is never
    skipped silently.
    """
    try:
        return TOOL_REGISTRY_SOURCES[server]
    except KeyError:
        raise MappingError(
            f"tool_catalog server {server!r} is missing from TOOL_REGISTRY_SOURCES"
        ) from None


def config_dto_contract(config_file: str) -> ConfigDtoContract:
    """Return the ConfigDtoContract for repo-relative *config_file*.

    Raises MappingError when the config file has no mapping.
    """
    for contract in CONFIG_DTO_CONTRACTS:
        if contract.config_file == config_file:
            return contract
    raise MappingError(
        f"config file {config_file!r} is missing from CONFIG_DTO_CONTRACTS"
    )


def artifact_pairs_for(artifact_type: str) -> tuple[ArtifactContractPair, ...]:
    """Return every ArtifactContractPair pinned to *artifact_type*.

    Raises MappingError when no pair carries the type.
    """
    pairs = tuple(
        p for p in ARTIFACT_CONTRACT_PAIRS if p.artifact_type == artifact_type
    )
    if not pairs:
        raise MappingError(
            f"artifact type {artifact_type!r} is missing from ARTIFACT_CONTRACT_PAIRS"
        )
    return pairs


def envelope(
    manifest: str, sources: list[str], entries: list[dict[str, Any]]
) -> dict[str, Any]:
    """Return the validated manifest envelope for *manifest*.

    generated_at is deliberately absent: committed manifests must be
    byte-stable for the git-diff freshness step.
    """
    data: dict[str, Any] = {
        "manifest": manifest,
        "version": MANIFEST_VERSION,
        "generated_by": GENERATED_BY,
        "sources": sources,
        "entries": entries,
    }
    return validate_manifest(data)


_schema: dict[str, Any] | None = None


def _load_schema() -> dict[str, Any]:
    global _schema
    if _schema is None:
        _schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return _schema


def validate_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Return *manifest* after validating it against the contract schema."""
    try:
        jsonschema.validate(manifest, _load_schema())
    except jsonschema.ValidationError as exc:
        raise ManifestError(
            f"manifest {manifest.get('manifest')!r} rejected by "
            f"{SCHEMA_PATH.relative_to(REPO_ROOT)}: {exc.message}"
        ) from exc
    return manifest


def dump_manifest(manifest: dict[str, Any]) -> str:
    """Return the canonical YAML text for *manifest* (byte-stable output)."""
    text: str = yaml.safe_dump(manifest, sort_keys=True)
    return text


def write_manifest(
    manifest: dict[str, Any], manifest_dir: Path, *, dry_run: bool = False
) -> Path:
    """Validate and write registry/manifests/<name>.yaml; return its path."""
    validate_manifest(manifest)
    path = manifest_dir / f"{manifest['manifest']}.yaml"
    if not dry_run:
        manifest_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(dump_manifest(manifest), encoding="utf-8")
    return path


def load_manifest(name: str, manifest_dir: Path) -> dict[str, Any] | None:
    """Return the committed manifest for *name*, or None when it is absent."""
    path = manifest_dir / f"{name}.yaml"
    if not path.is_file():
        return None
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data


def escape_table_cell(value: str) -> str:
    """Escape `|` so *value* cannot be mistaken for a Markdown table column
    separator (e.g. a `X | None` union-type annotation inside a signature)."""
    return value.replace("|", "\\|")


def render_symbol_table(entries: list[dict[str, Any]]) -> str:
    """Render a `| File | Class/Function | Signature | Summary |` table from
    symbol-manifest entries (agent_api/eventbus_api/memory_api shape).

    Entries arrive grouped by file in source order; the File cell is left
    blank after a file's first row, matching the historical table layout.
    """
    lines = ["| File | Class/Function | Signature | Summary |", "|---|---|---|---|"]
    current_file: str | None = None
    for entry in entries:
        file_cell = f"`{entry['file']}`" if entry["file"] != current_file else ""
        current_file = entry["file"]
        signature = escape_table_cell(entry["signature"])
        summary = escape_table_cell(entry["summary"])
        lines.append(f"| {file_cell} | `{entry['name']}` | `{signature}` | {summary} |")
    return "\n".join(lines)
