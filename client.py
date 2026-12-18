"""The only place that talks to Groq. Handles retry, timeout and rate limits."""

import time

from config import settings
from utils.secrets import get_secret


class AIUnavailable(RuntimeError):
    """Raised when there is no key or Groq cannot be reached."""


_client = None


def has_key() -> bool:
    return bool(get_secret("GROQ_API_KEY"))


def _get_client():
    global _client
    if _client is None:
        key = get_secret("GROQ_API_KEY")
        if not key:
            raise AIUnavailable("GROQ_API_KEY is missing")
        from groq import Groq
        _client = Groq(api_key=key, timeout=30.0, max_retries=0)
    return _client


def ask(messages: list, tools: list | None = None, json_mode: bool = False, retries: int = 3):
    """Send a chat request and return the assistant message object.

    - tools: OpenAI-style tool definitions (the model may answer with tool_calls)
    - json_mode: force a JSON object answer (not combined with tools)
    """
    import groq

    kwargs = {
        "model": settings.GROQ_MODEL,
        "messages": messages,
        "temperature": settings.AI_TEMPERATURE,
        "max_tokens": settings.AI_MAX_TOKENS,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    elif json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    client = _get_client()
    last_error = None
    for attempt in range(retries):
        try:
            resp = client.chat.completions.create(**kwargs)
            return resp.choices[0].message
        except (groq.RateLimitError, groq.APITimeoutError, groq.APIConnectionError, groq.InternalServerError) as e:
            last_error = e
            time.sleep(2 ** attempt)  # 1 s, 2 s, 4 s
        except groq.APIStatusError as e:
            raise AIUnavailable(f"Groq error {e.status_code}: {str(e)[:120]}") from e
    raise AIUnavailable(f"Groq unavailable after {retries} tries: {type(last_error).__name__}")
