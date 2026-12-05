"""scripts/agent/memory/__init__.py — Persistent memory layer.

Sub-modules:
  embedding_client  : HTTP embedding client with retry/circuit-breaker
  enums             : Domain enums (DedupAction, DedupPolicy, etc.)
  exceptions        : Domain exceptions
  extract           : Rule-based extraction from conversation history
  ingestion         : MemoryIngestionService (extract, dedup, persist)
  injection         : MemoryInjectionService (inject snippets into context)
  mapper            : SQLite row conversion + shared utils
  models            : Frozen DTOs (HistoryMessage, MemorySnippet, etc.)
  retriever         : FTS5/KNN/Hybrid search
  services          : MemoryServices facade
  store             : CRUD layer for the canonical episodic tables
  types             : Runtime types (SourceType, EmbeddingResult)
"""

from agent.memory.embedding_client import EmbeddingClient, EmbeddingClientConfig
from agent.memory.enums import DedupAction, DedupPolicy
from agent.memory.exceptions import (
    EmbeddingProtocolError,
    EmbeddingTransportError,
    ExtractionError,
    InjectionValidationError,
    MemorySchemaError,
)
from agent.memory.extract import ExtractionPolicy, extract_memories
from agent.memory.ingestion import MemoryIngestionService
from agent.memory.injection import InjectionPolicy, MemoryInjectionService
from agent.memory.mapper import _floats_to_blob
from agent.memory.models import ConsistencyReport, HistoryMessage, MemorySnippet
from agent.memory.retriever import FtsRetriever, HybridRetriever, VectorRetriever
from agent.memory.services import MemoryServices
from agent.memory.store import MemoryStore
from agent.memory.types import (
    EmbeddingErrorKind,
    EmbeddingResult,
    SourceType,
)

__all__ = [
    # types
    "EmbeddingErrorKind",
    "EmbeddingResult",
    "SourceType",
    # enums
    "DedupAction",
    "DedupPolicy",
    # exceptions
    "EmbeddingProtocolError",
    "EmbeddingTransportError",
    "ExtractionError",
    "InjectionValidationError",
    "MemorySchemaError",
    # models
    "ConsistencyReport",
    "HistoryMessage",
    "MemorySnippet",
    # services
    "MemoryIngestionService",
    "MemoryInjectionService",
    "MemoryServices",
    # store
    "MemoryStore",
    # retriever
    "FtsRetriever",
    "HybridRetriever",
    "VectorRetriever",
    # mapper / utils
    "_floats_to_blob",
    # extract
    "ExtractionPolicy",
    "extract_memories",
    # embedding_client
    "EmbeddingClient",
    "EmbeddingClientConfig",
    # injection policy
    "InjectionPolicy",
]
