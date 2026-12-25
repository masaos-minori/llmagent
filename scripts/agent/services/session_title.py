"""scripts/agent/services/session_title.py

SessionTitleService — generate and persist a session title via LLM.

The service owns title generation and persistence given the target the calling
flow captured: the target arrives as a required keyword argument, so a service
call without one is impossible by signature and the service never decides
which session to write. Staleness of the target is judged by
``set_generated_title``, which also keeps an existing title.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import TYPE_CHECKING

import httpx
from shared.json_utils import extract_llm_content, parse_http_json
from shared.llm_client import build_llm_url

from agent.services.exceptions import SessionTitleGenerationError
from agent.services.models import SessionTarget, SessionTitleResult

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)

_TITLE_PROMPT = "Summarise the following user message in one short phrase (8 words max, no punctuation at the end): {text}"

# Bounds the first_input text substituted into the prompt: what the LLM sees.
# Independent of the stored title length limit; a code constant,
# not configuration.
_TITLE_PROMPT_INPUT_MAX_CHARS = 200


class SessionTitleService:
    """Generate a short LLM-based title and persist it to a caller-supplied target."""

    @staticmethod
    def _save(ctx: AgentContext, title: str, target: SessionTarget) -> None:
        """Write ``title`` to the target the calling flow captured; never log the text.

        The target arrives from the caller - the service never resolves which
        session to write. ``set_generated_title`` writes nothing when the target
        no longer names the live session and generation, or has a title.
        """
        persisted = ctx.session.set_generated_title(title, target=target)
        if persisted is False:
            logger.info(
                "Session title discarded: session %s generation %s is not current or "
                "already titled",
                target.session_id,
                target.generation,
            )
        else:
            logger.info(
                "Session title generated: session=%s",
                target.session_id,
            )

    async def generate(
        self, ctx: AgentContext, first_input: str, *, target: SessionTarget
    ) -> SessionTitleResult:
        """Call the chat LLM to produce a short title and persist it.

        ``target`` is required keyword-only: the (session id, generation) pair
        the calling flow captured, passed straight to ``set_generated_title``. The service
        never resolves which session to write.

        Raises SessionTitleGenerationError on any failure.
        Uses cfg.llm.title_llm_temperature and cfg.llm.title_llm_max_tokens.
        """
        if ctx.services_required.http is None:
            raise SessionTitleGenerationError("HTTP client not configured")
        prompt = _TITLE_PROMPT.format(text=first_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])
        try:
            resp = await ctx.services_required.http.post(
                # Derived per request from the live ctx.cfg: a reload can change llm_url,
                # while ctx.conv.llm_url keeps the startup value.
                build_llm_url(ctx.cfg.llm.llm_url),
                json={
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": ctx.cfg.llm.title_llm_temperature,
                    "max_tokens": ctx.cfg.llm.title_llm_max_tokens,
                    "stream": False,
                },
            )
            resp.raise_for_status()
            data = parse_http_json(resp)
            title = extract_llm_content(data)
            if not title:
                raise SessionTitleGenerationError(
                    "LLM returned empty content — try adjusting your prompt"
                )
            self._save(ctx, title, target)
            return SessionTitleResult(title=title)
        except SessionTitleGenerationError:
            raise
        except (httpx.HTTPStatusError, httpx.RequestError) as e:
            raise SessionTitleGenerationError(str(e)) from e
        except ValueError as e:
            raise SessionTitleGenerationError(f"Response parse error: {e}") from e
        except sqlite3.Error as e:
            raise SessionTitleGenerationError(f"DB error: {e}") from e
        except (RuntimeError, OSError) as e:
            raise SessionTitleGenerationError(f"Unexpected error: {e}") from e
