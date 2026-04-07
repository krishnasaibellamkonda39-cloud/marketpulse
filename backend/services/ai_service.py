"""
Centralized AI service — Groq backend.
All endpoints should call generate_text() or generate_structured_text()
instead of invoking any AI SDK directly.
"""

import os
import logging
from typing import Optional
from groq import Groq, GroqError

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Client initialisation
# ---------------------------------------------------------------------------

_GROQ_API_KEY = os.getenv("GROQ_API_KEY")
_GROQ_MODEL   = os.getenv("GROQ_MODEL", "llama3-8b-8192")

if not _GROQ_API_KEY:
    logger.warning(
        "GROQ_API_KEY is not set. AI endpoints will return errors at runtime."
    )

_client: Optional[Groq] = Groq(api_key=_GROQ_API_KEY) if _GROQ_API_KEY else None


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def _get_client() -> Groq:
    """Return the shared Groq client, raising clearly if unconfigured."""
    if _client is None:
        raise RuntimeError(
            "GROQ_API_KEY environment variable is missing. "
            "Set it in your .env file and restart the server."
        )
    return _client


def generate_text(
    prompt: str,
    *,
    system_prompt: Optional[str] = None,
    model: Optional[str] = None,
    max_tokens: int = 1024,
    temperature: float = 0.7,
) -> str:
    """
    Send a prompt to Groq and return the text response.

    Args:
        prompt:        The user-facing prompt.
        system_prompt: Optional system instruction prepended to the conversation.
        model:         Override the default model for this call.
        max_tokens:    Maximum tokens in the response.
        temperature:   Sampling temperature (0 = deterministic, 1 = creative).

    Returns:
        Generated text string.

    Raises:
        RuntimeError: API key missing or Groq returned an error.
    """
    client = _get_client()

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        response = client.chat.completions.create(
            model=model or _GROQ_MODEL,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return response.choices[0].message.content

    except GroqError as exc:
        logger.error("Groq API error: %s", exc)
        raise RuntimeError(f"AI generation failed: {exc}") from exc
    except Exception as exc:
        logger.exception("Unexpected error during AI generation")
        raise RuntimeError(f"Unexpected AI error: {exc}") from exc


async def generate_text_async(
    prompt: str,
    *,
    system_prompt: Optional[str] = None,
    model: Optional[str] = None,
    max_tokens: int = 1024,
    temperature: float = 0.7,
) -> str:
    """
    Async-compatible wrapper for FastAPI async routes.
    Runs the blocking Groq call in a thread pool so the event loop stays free.
    """
    import asyncio
    import functools

    loop = asyncio.get_event_loop()
    fn = functools.partial(
        generate_text,
        prompt,
        system_prompt=system_prompt,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return await loop.run_in_executor(None, fn)
