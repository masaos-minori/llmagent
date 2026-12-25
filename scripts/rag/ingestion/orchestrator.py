#!/usr/bin/env python3
"""scripts/rag/ingestion/orchestrator.py

CrawlOrchestrator: owns BFS queue/semaphore loop concern.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

import httpx
from db.helper import SQLiteHelper
from shared.json_utils import now_iso

from rag.ingestion.crawl_persister import CrawlPersister
from rag.ingestion.crawler_utils import (
    _SUPPORTED_LANGS,
    CRAWLER_REQUEST_HEADERS,
    normalize_url,
    origin_of,
)
from rag.ingestion.http_fetcher import Fetched, FetchFailed, HttpFetcher, NotModified
from rag.ingestion.link_discovery import LinkDiscovery
from rag.ingestion.page_content import ContentExtractor, LanguageResolver
from rag.ingestion.robots import RobotsCache

logger = logging.getLogger(__name__)

# Scheduling bound as a multiple of the persisted-page budget (raging009): non-persisted
# fetches (304, empty content, rejected language, failures) consume scheduling only.
SCHEDULED_BUDGET_MULTIPLIER = 2


@dataclass
class _CrawlBudget:
    """Per-crawl_site page-budget state: persisted count and scheduling bound."""

    persisted: int = 0
    scheduled: int = 0
    max_persist: int = 0
    max_scheduled: int = 0


@dataclass
class _CrawlSession:
    """Per-crawl_site state, built once in ``crawl_site`` and read by the loop helpers.

    The four bounds the crawl relies on are recorded here: ``budget.max_persist``
    caps persisted pages, ``budget.max_scheduled`` caps scheduled URLs at
    ``SCHEDULED_BUDGET_MULTIPLIER`` times that cap and is owned by the
    ``budget.scheduled`` schedule-point counter (incremented only at the drain
    scheduling point), ``visited`` holds normalized URLs only and dedups them,
    and the depth bound is decided by ``LinkDiscovery`` (crawlrev004). Shared
    access by concurrent tasks is safe on these fields: ``Queue`` is filled by
    the enqueue point and drained by one dequeuer, ``set.add`` is atomic, and
    the budget counter is incremented by one helper at a time inside the
    semaphore.
    """

    queue: asyncio.Queue[tuple[str, int]]
    visited: set[str]
    budget: _CrawlBudget
    origin: str
    sem: asyncio.Semaphore
    client: httpx.AsyncClient
    session_db: SQLiteHelper | None
    start_url: str
    hint_lang: str


class CrawlOrchestrator:
    """Owns BFS queue/semaphore loop coordination."""

    def __init__(
        self,
        http_fetcher: HttpFetcher,
        content_extractor: ContentExtractor,
        link_discovery: LinkDiscovery,
        robots_cache: RobotsCache | None,
        language_resolver: LanguageResolver,
        persister: CrawlPersister,
        fetch_timeout: float,
        crawl_delay: float,
        crawl_concurrency: int,
        max_pages: int,
        rag_db_path: str,
        sqlite_timeout: int,
        sqlite_busy_timeout_ms: int,
    ) -> None:
        self._http_fetcher = http_fetcher
        self._content_extractor = content_extractor
        self._link_discovery = link_discovery
        self._robots_cache = robots_cache
        self._language_resolver = language_resolver
        self._persister = persister
        self._fetch_timeout: float = float(fetch_timeout)
        self._crawl_delay: float = float(crawl_delay)
        self._concurrency: int = int(crawl_concurrency)
        self._max_pages: int = int(max_pages)
        # Session-scoped SQLite connection settings (crawl004); supplied by the
        # single parse point in scripts/rag/ingestion/crawler.py.
        self._rag_db_path: str = str(rag_db_path)
        self._sqlite_timeout: int = int(sqlite_timeout)
        self._sqlite_busy_timeout_ms: int = int(sqlite_busy_timeout_ms)

    async def crawl_site(self, start_url: str, hint_lang: str) -> None:
        """Async BFS crawl within the same origin visiting depths 0..max_depth inclusive via asyncio.Semaphore concurrency and FIRST_COMPLETED loop; the depth bound is decided by the LinkDiscovery owner; max_pages bounds persisted pages and 2 * max_pages bounds scheduled URLs."""
        pending: set[asyncio.Task] = set()

        async with httpx.AsyncClient(
            # The page request's base headers (identity, language preference, encoding,
            # connection) come from this client. HttpFetcher adds only the conditional
            # headers and the per-hop Host, and httpx merges the per-request headers over
            # the client's, so a header change is made in the shared definition only.
            headers=CRAWLER_REQUEST_HEADERS,
            timeout=self._fetch_timeout,
            follow_redirects=False,
        ) as client:
            # One SQLite connection per crawl_site session (crawl004): opened here,
            # reused by every conditional-header lookup, closed on any exit path.
            session_db = self._open_session_db()
            # The crawl start origin (scheme://netloc) is the hop-policy anchor for
            # every fetch; robots enforcement is layered on top when configured.
            origin = origin_of(start_url)
            try:
                # One named owner for the per-crawl state (crawlrev009): the nine
                # values this method creates, recorded once here.
                session = _CrawlSession(
                    queue=asyncio.Queue(),
                    visited=set(),
                    budget=_CrawlBudget(
                        max_persist=self._max_pages,
                        max_scheduled=self._max_pages * SCHEDULED_BUDGET_MULTIPLIER,
                    ),
                    origin=origin,
                    sem=asyncio.Semaphore(self._concurrency),
                    client=client,
                    session_db=session_db,
                    start_url=start_url,
                    hint_lang=hint_lang,
                )
                session.queue.put_nowait((normalize_url(start_url), 0))
                # crawl005: eagerly load robots.txt for the start host so the policy
                # is enforced before the first page request. No-op when disabled.
                if self._robots_cache is not None:
                    await self._robots_cache.fetch_host(origin, client)
                await self._run_crawl_loop(session, pending)
                logger.info(
                    "BFS stop: scheduled=%d persisted=%d max_pages=%d",
                    session.budget.scheduled,
                    session.budget.persisted,
                    session.budget.max_persist,
                )
            finally:
                await self._cancel_and_drain_pending(pending)
                if session_db is not None:
                    session_db.close()

    def _open_session_db(self) -> SQLiteHelper | None:
        """Open the crawl session's cache connection, or None without a rag DB path."""
        if not self._rag_db_path:
            return None
        return SQLiteHelper(
            db_path=self._rag_db_path,
            sqlite_timeout=self._sqlite_timeout,
            sqlite_busy_timeout_ms=self._sqlite_busy_timeout_ms,
        ).open(reuse_connection=True, row_factory=True)

    async def _run_crawl_loop(
        self, session: _CrawlSession, pending: set[asyncio.Task]
    ) -> None:
        """Schedule crawl tasks until the queue drains or a budget is reached.

        `pending` is updated in place so the caller can cancel what is left.
        """
        while not session.queue.empty() or pending:
            if self._budget_reached(session):
                return
            pending.update(self._drain_queue_to_tasks(session))
            if not pending:
                return
            done, still_pending = await asyncio.wait(
                pending,
                return_when=asyncio.FIRST_COMPLETED,
            )
            pending.clear()
            pending.update(still_pending)
            for t in done:
                if exc := t.exception():
                    logger.error("Crawl task error: %s", exc)

    def _budget_reached(self, session: _CrawlSession) -> bool:
        """Log and return True when the persisted or scheduling budget is spent."""
        if session.budget.persisted >= session.budget.max_persist:
            logger.warning(
                "persisted budget reached: persisted=%d max_pages=%d for %s",
                session.budget.persisted,
                session.budget.max_persist,
                session.start_url,
            )
            return True
        if session.budget.scheduled >= session.budget.max_scheduled:
            logger.warning(
                "scheduling budget reached: scheduled=%d max_pages=%d for %s",
                session.budget.scheduled,
                session.budget.max_persist,
                session.start_url,
            )
            return True
        return False

    async def _cancel_and_drain_pending(self, pending: set[asyncio.Task]) -> None:
        """Cancel not-yet-done tasks, await all with gathered results, and log a non-cancellation error once; never raises.

        `Task.exception()` raises `CancelledError` for cancelled tasks, so results are collected with `gather(..., return_exceptions=True)` instead (ragrev013).
        """
        for t in pending:
            if not t.done():
                t.cancel()
        results = await asyncio.gather(*pending, return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException) and not isinstance(
                result, asyncio.CancelledError
            ):
                logger.error("Crawl cleanup error: %s", result)

    def _drain_queue_to_tasks(
        self,
        session: _CrawlSession,
    ) -> set[asyncio.Task]:
        """Dequeue all pending URLs and create fetch tasks for unvisited ones, stopping as soon as the scheduling bound is reached."""
        tasks: set[asyncio.Task] = set()
        while not session.queue.empty():
            url, depth = session.queue.get_nowait()
            if url in session.visited:
                continue
            if session.budget.scheduled >= session.budget.max_scheduled:
                break
            session.visited.add(url)
            session.budget.scheduled += 1
            tasks.add(
                asyncio.create_task(self._process_crawl_url_async(session, url, depth)),
            )
        return tasks

    async def _process_crawl_url_async(
        self,
        session: _CrawlSession,
        url: str,
        depth: int,
    ) -> None:
        """Fetch, extract, save one URL and enqueue its outbound links; counts the saved page against the persisted budget.

        A not-modified page is re-fetched for link discovery only: it is not extracted, saved, or counted. A failed fetch enqueues nothing. The page is persisted and discovered under its final accepted URL.
        """
        async with session.sem:
            if not await self._robots_permit(session, url):
                return
            logger.info("[depth=%s] %s", depth, url)
            await asyncio.sleep(self._crawl_delay)

            result = await self._fetch_page(session, url)
            if isinstance(result, NotModified):
                logger.info("not modified: %s", url)
                await self._discover_links_of_unchanged_page(session, url, depth)
                return
            if isinstance(result, FetchFailed):
                logger.warning("fetch failed, subtree not discovered: %s", url)
                return
            self._persist_page(session, url, depth, result)

    async def _robots_permit(self, session: _CrawlSession, url: str) -> bool:
        """Apply the fetch-time robots guard (ragrev014).

        ensure_host is idempotent per host, so this covers hosts reached through
        external links with one robots.txt fetch each, and refuses disallowed URLs
        (including the start URL) before any HTTP request is issued.
        """
        if self._robots_cache is None:
            return True
        url_origin = origin_of(url)
        await self._robots_cache.ensure_host(url_origin, session.client)
        if not self._robots_cache.is_allowed(url):
            logger.info("robots disallowed: url=%s host=%s", url, url_origin)
            return False
        return True

    async def _fetch_page(
        self, session: _CrawlSession, url: str
    ) -> Fetched | NotModified | FetchFailed:
        """Fetch one page, sending cache validators when a session DB is open."""
        # No session connection means no cache lookup: the fetch proceeds
        # without validators, which fetch_html() handles as extra_headers=None,
        # and the per-hop lookup is None under the same rule.
        extra_headers: dict[str, str] | None = None
        conditional_lookup = None
        if session.session_db is not None:
            db = session.session_db
            extra_headers = self._http_fetcher.get_conditional_headers(url, db=db)

            def hop_lookup(target: str) -> dict[str, str]:
                return self._http_fetcher.get_conditional_headers(target, db=db)

            conditional_lookup = hop_lookup
        # HttpFetcher is not the loop owner, so it still takes robots_cache per call.
        return await self._http_fetcher.fetch_html(
            url,
            session.client,
            extra_headers,
            session.origin,
            self._robots_cache,
            conditional_lookup=conditional_lookup,
        )

    def _persist_page(
        self, session: _CrawlSession, url: str, depth: int, result: Fetched
    ) -> None:
        """Save the content of a fetched page and enqueue its links."""
        html, etag, last_modified = (
            result.html,
            result.etag,
            result.last_modified,
        )
        final_url = result.final_url

        title, text, code_blocks = self._content_extractor.extract_content(html, url)
        if not text and not code_blocks:
            logger.debug("no content: %s", url)
            return

        resolved_lang: str = self._language_resolver.resolve_lang(
            text, session.hint_lang
        )
        if resolved_lang not in _SUPPORTED_LANGS:
            logger.debug("lang=%r not supported: %s", resolved_lang, url)
            return

        fetched_at = now_iso()
        saved = self._persister.save_http(
            final_url,
            title,
            resolved_lang,
            text,
            code_blocks,
            etag,
            last_modified,
            fetched_at,
        )
        if saved is None:
            return
        session.budget.persisted += 1
        session.visited.add(normalize_url(final_url))
        self._link_discovery.enqueue_links(
            html, final_url, session.start_url, depth, session.queue
        )

    async def _discover_links_of_unchanged_page(
        self,
        session: _CrawlSession,
        url: str,
        depth: int,
    ) -> None:
        """Re-fetch a not-modified page without conditional headers and enqueue its links; nothing is extracted, saved, or counted."""
        if not self._link_discovery.depth_within_bound(depth + 1):
            return
        await asyncio.sleep(self._crawl_delay)
        result = await self._http_fetcher.fetch_html(
            url, session.client, None, session.origin, self._robots_cache
        )
        if isinstance(result, Fetched):
            session.visited.add(normalize_url(result.final_url))
            self._link_discovery.enqueue_links(
                result.html,
                result.final_url,
                session.start_url,
                depth,
                session.queue,
            )
            return
        logger.warning("discovery fetch did not return a body: %s", url)
