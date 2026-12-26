"""scripts/shared/memory_defaults.py — one definition per Episodic Memory default.

The config dataclass, the section builder, and the memory package all import these
values, so a default exists in one place and the config layer never imports the
memory package. The module imports nothing.
"""

MEMORY_MAX_INJECT_EPISODIC = 3
# Schema limit of one stored event's content; the configured bound cannot exceed it.
MEMORY_MAX_CONTENT_CHARS = 500
# Summary length rule; the DTO enforcement and the extraction default both read it.
MEMORY_MAX_SUMMARY_CHARS = 120
MEMORY_EMBED_TIMEOUT_SEC = 5.0
# Characters of a recall query that are sent to the embedding service.
MEMORY_EMBED_QUERY_MAX_CHARS = 2000
MEMORY_FTS_LIMIT = 50
MEMORY_RRF_K = 60
# Largest vector distance recalled; 0 disables the floor (the scale depends on the model).
MEMORY_VECTOR_MAX_DISTANCE = 0.0
MEMORY_RECENCY_DAYS = 7.0
MEMORY_MAX_EVENTS_PER_SESSION = 20
# L2 distance below which a nearest neighbor is recorded as `duplicate_of`.
MEMORY_DEDUP_THRESHOLD = 0.3
