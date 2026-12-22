#!/usr/bin/env python3
"""scripts/shared/store_offload.py — the single-worker executor for turn-path store offload.

Turn-path `StateStore` connection operations are submitted to one dedicated single worker
(`run_store_call`) instead of the default multi-worker pool, and the writers that call it stay
synchronous definitions. Two consequences follow from exactly one worker:

- the event loop runs no store call (the threading boundary in
  `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`);
- submissions complete in submission order, so a gathered tool group's offloaded store calls
  execute in the plan order the scheduler decided. With a multi-worker pool the completion
  order is scheduling-dependent and plan order is not observable.

Call sites must await the result and must never run a store operation inside the worker, so a
worker run cannot wait on itself. Failure behavior is unchanged: whatever the sync operation
raises surfaces at the awaiting call site.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any

_STORE_OFFLOAD_EXECUTOR = ThreadPoolExecutor(
    max_workers=1, thread_name_prefix="store-offload"
)


async def run_store_call[R](func: Callable[..., R], /, *args: Any, **kwargs: Any) -> R:
    """Run one store operation on the dedicated single worker and await its result.

    Call sites must await the result and must never run a store operation inside the worker, so a
    worker run cannot wait on itself. The operation itself stays synchronous; only the executing
    thread changes.
    """
    return await asyncio.get_running_loop().run_in_executor(
        _STORE_OFFLOAD_EXECUTOR, partial(func, *args, **kwargs)
    )
