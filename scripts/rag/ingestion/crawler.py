#!/usr/bin/env python3
"""scripts/rag/ingestion/crawler.py

BFS web crawler that saves extracted text and code blocks to rag-src/.
Entry point: uv run python scripts/rag/ingestion/crawler.py [--url URL ...] [--lang {en,ja,auto}]

Output: rag-src/yyyymmddhhmmss-{slug}-{hash8}.json — JSON payload (not plain text),
where hash8 is the first eight hex characters of the SHA-256 of the canonical URL.
Payload shape: pipeline_utils.CrawlJsonPayload (the authority).

Pipeline position: crawler → chunk_splitter → ingester
"""

import argparse
import asyncio
import logging
from pathlib import Path

import httpx
from shared.config_loader import ConfigLoader
from shared.config_validator import RagConfigValidator
from shared.logger import Logger

from rag.ingestion.crawl_persister import CrawlPersister
from rag.ingestion.crawler_utils import (
    _VALID_HINT_LANGS,
    CRAWLER_USER_AGENT,
    parse_target_urls,
    parse_targets_file,
    validate_url,
)
from rag.ingestion.http_fetcher import HttpFetcher
from rag.ingestion.link_discovery import LinkDiscovery
from rag.ingestion.orchestrator import CrawlOrchestrator
from rag.ingestion.page_content import ContentExtractor, LanguageResolver
from rag.ingestion.robots import RobotsCache
from rag.utils import is_local_file_url, local_file_url_path

logger = Logger(__name__, "/opt/llm/logs/crawl.log", structured_log=True)


# Config keys that must be present; a missing key is a startup configuration
# error, rejected with one ValueError naming every missing key (ragrev019).
_REQUIRED_KEYS: tuple[str, ...] = (
    "rag_src_dir",
    "crawl_delay",
    "max_depth",
    "min_chunk",
    "fetch_retry",
    "target_urls",
    "allowed_private_hosts",
    "max_body_bytes",
)


# ──────────────────────────────────────────────────────────────────────────────
# Crawler class (thin composition facade)
# ──────────────────────────────────────────────────────────────────────────────
class WebCrawler:
    """Thin composition facade: delegates to HttpFetcher, ContentExtractor,
    LinkDiscovery, LanguageResolver, and CrawlPersister components."""

    def __init__(self, config: dict | None = None) -> None:
        """Initialize with optional config override and load crawler settings.

        Raises:
            ValueError: If any key in _REQUIRED_KEYS is missing from the config, or a
                value in the shared numeric minimum set is out of range.
        """
        # Local read of config/crawler.toml; the config attribute is gone (REQ-002).
        cfg: dict = config or ConfigLoader().load("crawler.toml")
        missing = [key for key in _REQUIRED_KEYS if key not in cfg]
        # The shared validator owns the numeric minimums (crawlrev004); the crawl path
        # executes them here. One ValueError names every problem, missing keys first.
        errors = RagConfigValidator().validate(cfg).errors
        if missing or errors:
            problems = []
            if missing:
                problems.append(
                    f"crawler config is missing required keys: {', '.join(missing)}"
                )
            problems.extend(errors)
            raise ValueError("; ".join(problems))
        # Required keys, read once here: this is the single parse point (REQ-001).
        rag_src_dir: str = str(cfg["rag_src_dir"])
        crawl_delay: float = float(cfg["crawl_delay"])
        max_depth: int = int(cfg["max_depth"])
        min_chunk: int = int(cfg["min_chunk"])
        fetch_retry: int = int(cfg["fetch_retry"])
        allowed_private_hosts: tuple[str, ...] = tuple(cfg["allowed_private_hosts"])
        max_body_bytes: int = int(cfg["max_body_bytes"])
        # Optional keys; each documented default is written once, here (REQ-005).
        fetch_timeout: float = float(cfg.get("fetch_timeout", 15))
        concurrency: int = int(cfg.get("crawl_concurrency", 3))
        max_pages: int = int(cfg.get("max_pages", 200))
        rag_db_path: str = str(cfg.get("rag_db_path", ""))
        sqlite_timeout: int = int(cfg.get("sqlite_timeout", 30))
        sqlite_busy_timeout_ms: int = int(cfg.get("sqlite_busy_timeout_ms", 30000))
        skip_nofollow: bool = bool(cfg.get("skip_nofollow", False))
        # Skip cross-origin links and hops when True (default: True = same-origin only)
        skip_external: bool = bool(cfg.get("skip_external", True))
        respect_robots: bool = bool(cfg.get("respect_robots", False))
        self._target_urls: list[tuple[str, str]] = parse_target_urls(cfg["target_urls"])

        # Only the values this file itself reads stay as attributes (REQ-002).
        self._min_chunk: int = min_chunk
        # Skip links with rel="nofollow" when True
        self._skip_nofollow: bool = skip_nofollow
        self._skip_external: bool = skip_external
        self._respect_robots: bool = respect_robots
        # Read by _ensure_rag_db_for_http for the conditional-header cache lookup
        self._rag_db_path: str = rag_db_path

        # Wire components via constructor injection, from the parsed values
        self.http_fetcher = HttpFetcher(
            fetch_retry=fetch_retry,
            fetch_timeout=fetch_timeout,
            rag_db_path=rag_db_path,
            allowed_private_hosts=allowed_private_hosts,
            max_body_bytes=max_body_bytes,
            skip_external=skip_external,
        )
        self.content_extractor = ContentExtractor(self._min_chunk)
        robots_cache = RobotsCache(CRAWLER_USER_AGENT) if self._respect_robots else None
        self.link_discovery = LinkDiscovery(
            skip_nofollow=self._skip_nofollow,
            skip_external=self._skip_external,
            max_depth=max_depth,
            robots_cache=robots_cache,
        )
        self.language_resolver = LanguageResolver()
        self.crawl_persister = CrawlPersister(rag_src_dir=rag_src_dir)
        self.orchestrator = CrawlOrchestrator(
            http_fetcher=self.http_fetcher,
            content_extractor=self.content_extractor,
            link_discovery=self.link_discovery,
            robots_cache=robots_cache,
            language_resolver=self.language_resolver,
            persister=self.crawl_persister,
            fetch_timeout=fetch_timeout,
            crawl_delay=crawl_delay,
            crawl_concurrency=concurrency,
            max_pages=max_pages,
            rag_db_path=rag_db_path,
            sqlite_timeout=sqlite_timeout,
            sqlite_busy_timeout_ms=sqlite_busy_timeout_ms,
        )

    # ── Public interface ──────────────────────────────────────────────────────

    def crawl_file(self, path: Path, lang: str) -> int:
        """Save a local file as a crawl result JSON in rag-src/; .py files stored as code blocks; returns 1 on success, 0 on failure."""
        return self.crawl_persister.save(path, lang)

    async def crawl_site(self, start_url: str, hint_lang: str) -> None:
        """Crawl a single site starting from start_url with optional language hint."""
        await self.orchestrator.crawl_site(start_url, hint_lang)

    async def crawl(self, targets: list[tuple[str, str]] | None = None) -> None:
        """Crawl all given targets, or config target_urls when targets is None."""
        self._ensure_rag_db_for_http(targets)
        for url, lang in targets or self._target_urls:
            logger.info("=== start: %s (lang=%s) ===", url, lang)
            try:
                if is_local_file_url(url):
                    path = local_file_url_path(url)
                    if path is None:
                        logger.warning(
                            "refused file URL target: %s "
                            "(file authority must be empty or localhost)",
                            url,
                        )
                        continue
                    self.crawl_file(path, lang)
                else:
                    await self.orchestrator.crawl_site(url, lang)
            except (httpx.RequestError, httpx.HTTPStatusError, OSError) as _crawl_err:
                logger.exception("crawl failed: %s: %s", url, _crawl_err)
            logger.info("=== done:  %s ===", url)

    def _ensure_rag_db_for_http(
        self,
        targets: list[tuple[str, str]] | None,
    ) -> None:
        """Raise if any target is an HTTP URL but rag_db_path is unconfigured.

        HTTP crawls consult the conditional-header cache, which requires a
        configured rag_db_path. file:// targets never reach that cache, so they
        are exempt. This converts a silent per-URL collapse into one loud startup error.
        """
        urls = [url for url, _ in (targets or self._target_urls)]
        needs_cache = any(url.startswith(("http://", "https://")) for url in urls)
        if needs_cache and not self._rag_db_path:
            raise RuntimeError(
                "rag_db_path is not configured in crawler.toml; "
                "set rag_db_path before crawling HTTP URLs"
            )


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────
def _route_package_logs() -> None:
    """Send the INFO+ records of the other rag modules to this process's crawl log.

    Those modules use plain logging.getLogger loggers, which have no handler of
    their own. The handlers (and their redacting formatter) are the crawler's.
    """
    package_logger = logging.getLogger("rag")
    for handler in logger.handlers:
        package_logger.addHandler(handler)
    package_logger.setLevel(logging.INFO)


def main() -> None:
    """CLI entry point for BFS web crawling with language detection."""
    parser = argparse.ArgumentParser(
        description="BFS crawler: saves documents to rag-src/yyyymmddhhmmss-{slug}-{hash8}.json",
    )
    parser.add_argument(
        "--url",
        nargs="+",
        metavar="URL",
        help=(
            "URLs to crawl (multiple allowed; defaults to all target_urls from config)"
        ),
    )
    parser.add_argument(
        "--lang",
        choices=sorted(_VALID_HINT_LANGS),
        default="en",
        help=(
            "Hint language when --url is given (default: en). 'auto' detects per-page language by CJK character ratio."
        ),
    )
    parser.add_argument(
        "--targets-file",
        metavar="PATH",
        help=(
            "Path to a TOML file containing target_urls = [[url, lang], ...] pairs. Mutually exclusive with --url."
        ),
    )
    args = parser.parse_args()
    _route_package_logs()

    if args.url and args.targets_file:
        parser.error("--url and --targets-file are mutually exclusive")

    crawler = WebCrawler()

    if args.targets_file:
        try:
            targets = parse_targets_file(Path(args.targets_file))
        except FileNotFoundError as e:
            parser.error(f"--targets-file not found: {e}")
        except ValueError as e:
            parser.error(f"--targets-file parse error: {e}")
    elif args.url:
        invalid = [u for u in args.url if not validate_url(u)]
        if invalid:
            parser.error(f"Invalid URLs (must be http/https): {invalid}")
        targets = [(u, args.lang) for u in args.url]
    else:
        targets = None

    asyncio.run(crawler.crawl(targets))


if __name__ == "__main__":
    ConfigLoader.restrict_to("crawler.toml")
    main()
