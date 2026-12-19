"""scripts/agent/shared/retry_helper.py

Shared retry-once-with-delay helper for startup.py refactor.

Consolidates duplicated retry logic from _start_servers/_start_http_subprocess_once
and _verify_mcp_health into a single parameterized function.

A first-attempt failure is logged as a masked warning before the retry delay.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from agent.shared.exceptions import StartupInterrupted

T = TypeVar("T")


async def retry_once_with_delay[T](
    fn: Callable[..., Awaitable[T]],
    delay: float,
    shutdown_event: asyncio.Event | None,
    interrupt_msg: str,
    *,
    skip_first_attempt: bool = False,
    fatal_prefix: str,
) -> T:
    """Execute *fn* once; if it raises, wait *delay* seconds and retry once.

    On second failure, re-raises an instance of the original exception type
    (preserving its type) via constructor-safe reconstruction: a stored payload
    when available, else the fatal-prefixed, secret-masked message, else the
    original type with its args preserved without invoking the constructor.

    Always races against *shutdown_event*; raises StartupInterrupted if shutdown
    fires during the retry delay.

    With *skip_first_attempt* set, skip the leading immediate call and make
    exactly one attempt after the delay. StartupInterrupted is raised without
    calling *fn* when shutdown is already set or fires during the delay.
    """
    from shared.logger import AGENT_LOG_PATH, Logger

    logger = Logger(__name__, AGENT_LOG_PATH)

    if not skip_first_attempt:
        try:
            return await fn()
        except Exception as first_err:  # noqa: BLE001 — first attempt failure triggers retry logic below
            logger.warning(_mask_secrets(f"First attempt failed: {first_err}"))

    # Interruptible sleep before retry
    if shutdown_event is not None and shutdown_event.is_set():
        raise StartupInterrupted(interrupt_msg) from None

    if await interruptible_sleep(shutdown_event, delay):
        raise StartupInterrupted(interrupt_msg) from None

    try:
        return await fn()
    except Exception as retry_err:
        masked_msg = _mask_secrets(f"{fatal_prefix} {str(retry_err)}")
        logger.error(masked_msg)
        raise _rebuild_after_retry(retry_err, masked_msg) from retry_err


def _rebuild_after_retry(err: Exception, message: str) -> BaseException:
    payload = getattr(err, "failure", None)
    if payload is not None:
        try:
            return type(err)(payload)
        except Exception:  # noqa: BLE001 — fall through to standard handling
            pass
    try:
        return type(err)(message)
    except Exception:  # noqa: BLE001 — exotic constructor; preserve type without invoking it
        rebuilt = type(err).__new__(type(err))
        rebuilt.args = err.args
        return rebuilt


async def interruptible_sleep(
    shutdown_event: asyncio.Event | None, delay: float
) -> bool:
    """Sleep for `delay` seconds, racing against *shutdown_event*.

    Returns True iff the shutdown event fired before `delay` elapsed; returns
    False if the full delay elapsed normally or no `shutdown_event` was
    configured.
    """
    if shutdown_event is None:
        await asyncio.sleep(delay)
        return False
    sleep_task = asyncio.ensure_future(asyncio.sleep(delay))
    shutdown_task = asyncio.ensure_future(shutdown_event.wait())
    done, pending = await asyncio.wait(
        {sleep_task, shutdown_task}, return_when=asyncio.FIRST_COMPLETED
    )
    for task in pending:
        task.cancel()
    return shutdown_task in done


def _mask_secrets(text: str) -> str:
    """Mask secrets in error messages."""
    from agent.secrets_masker import mask_secrets as _ms

    return _ms(text)
