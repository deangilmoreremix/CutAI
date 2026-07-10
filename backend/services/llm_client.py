"""LLM client wrapper for CutAI.

All LLM text generation now flows through the OpenAI Responses API
(see ``services/responses_client.py``) which provides Structured Outputs
(strict JSON validated against a Pydantic model) and free-form text.

Public API:
  * chat_with_retry(messages, retries=3, model=None) -> dict
        If ``model`` (a Pydantic model) is supplied, the response is parsed
        and validated against it and a plain dict is returned. Otherwise the
        raw JSON text is cleaned and returned as a dict.
  * chat_text_with_retry(messages, retries=3) -> str
        Free-form text generation (e.g. screenplays).
"""

import re
import json

from config import (
    LLM_PROVIDER,
    LLM_TEMPERATURE,
    OPENAI_API_KEY,
)
from services.responses_client import (
    responses_json,
    responses_text,
    is_available,
)


def clean_json_response(text: str) -> dict:
    """Strip markdown fences, preamble, trailing text, and fix common issues."""
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    match = re.search(r'[\{\[]', text)
    if match:
        start = match.start()
        if text[start] == '{':
            end = text.rfind('}') + 1
        else:
            end = text.rfind(']') + 1
        text = text[start:end]
    text = re.sub(r',\s*([}\]])', r'\1', text)
    return json.loads(text)


def _split_messages(messages: list[dict]) -> tuple[str, str]:
    """Separate the system instruction from the user content."""
    system = ""
    user_parts: list[str] = []
    for m in messages:
        role = m.get("role")
        content = m.get("content") or ""
        if role == "system":
            system = content
        elif role == "user":
            user_parts.append(content)
        # assistant messages are ignored for a single-shot call
    return system, "\n\n".join(user_parts)


def chat_with_retry(messages: list[dict], retries: int = 3, temperature: float | None = None, model=None) -> dict:
    """Call the LLM and return a parsed dict.

    If ``model`` is a Pydantic model, the response is validated against it and
    ``model_dump()`` is returned. Otherwise the raw JSON text is cleaned.
    """
    system, user_input = _split_messages(messages)
    last_error = None
    for attempt in range(retries):
        try:
            if model is not None:
                instance, _ = responses_json(model, system, user_input)
                return instance.model_dump()
            raw = responses_text(system, user_input)
            return clean_json_response(raw)
        except Exception as e:
            last_error = e
            if attempt < retries - 1:
                system = (
                    system
                    + "\n\nIMPORTANT: Respond with ONLY valid JSON matching the "
                    "requested schema. No markdown fences, no commentary."
                )
    raise ValueError(f"Failed to get valid JSON after {retries} attempts: {last_error}")


def chat_text_with_retry(messages: list[dict], retries: int = 3, temperature: float | None = None) -> str:
    """Free-form text generation with retry."""
    system, user_input = _split_messages(messages)
    last_error = None
    for attempt in range(retries):
        try:
            result = responses_text(system, user_input)
            if result and result.strip():
                return result
            raise ValueError("Empty response from LLM")
        except Exception as e:
            last_error = e
            if attempt < retries - 1:
                system = system + "\n\nPlease try again and return the screenplay text."
    raise ValueError(f"Failed to get text response after {retries} attempts: {last_error}")
