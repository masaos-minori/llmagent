#!/usr/bin/env python3
"""scripts/db/__init__.py — SQLite database layer for RAG and session management.

Public API (import from db.* submodules directly for clarity):
  - db.config:     DbConfig, build_db_config
  - db.helper:     SQLiteHelper
  - db.models:     DTO dataclasses
  - db.store_protocols: Protocol definitions + embedding helpers
  - db.store_impl:  SQLite-backed implementations
  - db.maintenance: WAL checkpoint, vacuum, purge, rotation, recovery
  - db.artifact_retention: bounded retention sweeps for non-corrupt artifacts
  - db.episodic_retention: state-aware Episodic eligibility and the bounded delete
  - db.schema_sql:  DDL templates for schema creation
  - db.write_gate:  WriteGate, WriteGateClosed, get_write_gate
"""

from db.artifact_retention import (
    ArtifactRetentionConfig,
    purge_archive_artifacts,
)
from db.config import DbConfig, build_db_config
from db.episodic_retention import (
    EpisodicRetentionPolicy,
    EpisodicRetentionResult,
    count_blocked_events,
    run_retention,
    select_deletable_events,
)
from db.helper import SQLiteHelper
from db.maintenance import (
    CorruptArchiveRetentionConfig,
    RetentionConfig,
    checkpoint_wal,
    prune_old_memories,
    purge_corrupt_archives,
    purge_old_sessions,
    vacuum_db,
)
from db.models import (
    DbHealthMetrics,
    DocumentRow,
    MessageRow,
    PurgeCounts,
    RagConsistencyReport,
    RecoveryResult,
    SessionRow,
    WalCheckpointCounts,
)
from db.rag_consistency import (
    check_rag_consistency,
    is_consistent,
    summarize_issues,
)
from db.recovery import recover_corruption
from db.rotation import (
    rotate_all_dbs,
    rotate_db,
    rotate_session_db,
    rotate_workflow_db,
)
from db.store_impl import (
    SQLiteDocumentStore,
    SQLiteMemoryDeleteStore,
    SQLiteVectorStore,
)
from db.store_protocols import (
    DocumentStore,
    MemoryDeleteResult,
    MemoryDeleteStore,
    VectorStore,
    get_embedding_bytes,
    get_embedding_dims,
    validate_embedding_blob,
)
from db.write_gate import WriteGate, WriteGateClosed, get_write_gate

__all__ = [
    "ArtifactRetentionConfig",
    "CorruptArchiveRetentionConfig",
    "DbConfig",
    "DbHealthMetrics",
    "DocumentRow",
    "DocumentStore",
    "EpisodicRetentionPolicy",
    "EpisodicRetentionResult",
    "MessageRow",
    "MemoryDeleteResult",
    "MemoryDeleteStore",
    "PurgeCounts",
    "RagConsistencyReport",
    "RecoveryResult",
    "RetentionConfig",
    "SessionRow",
    "SQLiteDocumentStore",
    "SQLiteHelper",
    "SQLiteMemoryDeleteStore",
    "SQLiteVectorStore",
    "VectorStore",
    "WalCheckpointCounts",
    "WriteGate",
    "WriteGateClosed",
    "build_db_config",
    "check_rag_consistency",
    "checkpoint_wal",
    "count_blocked_events",
    "get_embedding_bytes",
    "get_embedding_dims",
    "get_write_gate",
    "is_consistent",
    "prune_old_memories",
    "purge_archive_artifacts",
    "purge_corrupt_archives",
    "purge_old_sessions",
    "recover_corruption",
    "rotate_all_dbs",
    "rotate_db",
    "rotate_session_db",
    "rotate_workflow_db",
    "run_retention",
    "select_deletable_events",
    "summarize_issues",
    "validate_embedding_blob",
    "vacuum_db",
]
