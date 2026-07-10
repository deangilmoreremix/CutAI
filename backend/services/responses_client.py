"""OpenAI Responses API client for CutAI.

Single integration point for all "agentic" LLM features:
  * Structured Outputs (text.format json_schema) — strict, validated JSON
  * Streaming text + partial images (response.output_text.delta / image events)
  * Native tools - web_search, file_search, and custom function calling
  * Multi-turn continuity via previous_response_id
  * Persistent per-project context via the Conversations API
  * In-the-same-turn image generation via the image_generation tool

Falls back gracefully to the non-Responses Groq path elsewhere; this module
requires an OPENAI_API_KEY. If absent, callers should degrade to llm_client.chat().
"""

import json
import re
import base64
import uuid
import os

from config import (
    OPENAI_API_KEY,
    OPENAI_LLM_MODEL,
    OPENAI_IMAGE_MODEL,
    OPENAI_VECTOR_STORE_ID,
    CONVERSATIONS_ENABLED,
)
from openai import OpenAI


_client = None


def is_available() -> bool:
    return bool(OPENAI_API_KEY)


def _client_instance() -> OpenAI:
    global _client
    if _client is None:
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not set; Responses API unavailable.")
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


# ---------------------------------------------------------------------------
# Schema conversion - Pydantic model -> strict Structured Outputs schema
# ---------------------------------------------------------------------------

def pydantic_to_strict_schema(model) -> dict:
    """Convert a Pydantic model to an OpenAI Structured Outputs json_schema.

    Recursively enforces ``additionalProperties: false`` and ``required`` on
    every object so the schema is strict-compatible.
    """
    raw = model.model_json_schema()

    def _make(node):
        if not isinstance(node, dict):
            return node
        node = dict(node)
        if node.get("type") == "object" or "properties" in node:
            props = node.get("properties", {})
            node["additionalProperties"] = False
            # Every property must be required for strict mode
            node["required"] = list(props.keys())
        for key, val in list(node.items()):
            if isinstance(val, dict):
                node[key] = _make(val)
            elif isinstance(val, list):
                node[key] = [_make(item) if isinstance(item, dict) else item for item in val]
        return node

    cleaned = _make(raw)
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", model.__name__)[:64]
    return {
        "type": "json_schema",
        "name": name,
        "strict": True,
        "schema": cleaned,
    }


# ---------------------------------------------------------------------------
# Conversations API - persistent per-project narrative context
# ---------------------------------------------------------------------------

def create_conversation(metadata: dict | None = None) -> str | None:
    """Create a persistent conversation object. Returns its id or None if disabled."""
    if not CONVERSATIONS_ENABLED or not is_available():
        return None
    try:
        client = _client_instance()
        resp = client.conversations.create(metadata=metadata or {})
        return getattr(resp, "id", None)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Structured Outputs - strict JSON validated against a Pydantic model
# ---------------------------------------------------------------------------

def responses_json(
    model,
    instructions: str,
    user_input: str,
    *,
    previous_response_id: str | None = None,
    conversation: str | None = None,
    tools: list | None = None,
) -> tuple[object, str | None]:
    """Run a Responses call with Structured Outputs and return (model, response_id).

    The returned response_id can be fed back via ``previous_response_id`` to
    chain edits (e.g. "tighten scene 3") without regenerating from scratch.
    """
    client = _client_instance()
    kwargs = dict(
        model=OPENAI_LLM_MODEL,
        instructions=instructions,
        input=user_input,
        text={"format": pydantic_to_strict_schema(model)},
        store=True,
    )
    if tools:
        kwargs["tools"] = tools
    if conversation:
        kwargs["conversation"] = conversation
    elif previous_response_id:
        kwargs["previous_response_id"] = previous_response_id

    resp = client.responses.create(**kwargs)
    text = resp.output_text
    data = json.loads(text)
    instance = model(**data)
    return instance, getattr(resp, "id", None)


# ---------------------------------------------------------------------------
# Free-form text - non-structured Responses calls (screenplay writing, etc.)
# ---------------------------------------------------------------------------

def responses_text(
    instructions: str,
    user_input: str,
    *,
    previous_response_id: str | None = None,
    conversation: str | None = None,
) -> str:
    """Run a Responses call without Structured Outputs and return the text.

    Use this for creative generation (screenplays) where forcing JSON would
    degrade output quality.
    """
    client = _client_instance()
    kwargs = dict(
        model=OPENAI_LLM_MODEL,
        instructions=instructions,
        input=user_input,
        store=True,
    )
    if conversation:
        kwargs["conversation"] = conversation
    elif previous_response_id:
        kwargs["previous_response_id"] = previous_response_id
    resp = client.responses.create(**kwargs)
    return resp.output_text or ""


# ---------------------------------------------------------------------------
# Streaming - text deltas + partial images + tool usage
# ---------------------------------------------------------------------------

def responses_stream(
    instructions: str,
    user_input: str,
    *,
    tools: list | None = None,
    previous_response_id: str | None = None,
    conversation: str | None = None,
    image_size: str = "1024x1024",
    image_quality: str = "high",
    image_background: str = "auto",
    partial_images: int = 2,
) -> object:
    """Stream a Responses call.

    Yields event dicts:
      {"type": "text", "delta": str}
      {"type": "image", "b64": str, "partial": bool}   (partial=True = low-res preview)
      {"type": "tool", "name": str, "status": "in_progress"|"completed"}
      {"type": "error", "message": str}
      {"type": "done", "response_id": str}
    """
    client = _client_instance()
    kwargs = dict(
        model=OPENAI_LLM_MODEL,
        instructions=instructions,
        input=user_input,
        stream=True,
        store=True,
    )
    if tools:
        kwargs["tools"] = tools
    if conversation:
        kwargs["conversation"] = conversation
    elif previous_response_id:
        kwargs["previous_response_id"] = previous_response_id

    # Configure image generation tool if present
    for tool in (tools or []):
        if isinstance(tool, dict) and tool.get("type") == "image_generation":
            tool.setdefault("size", image_size)
            tool.setdefault("quality", image_quality)
            tool.setdefault("background", image_background)
            tool.setdefault("output_format", "png")
            tool["partial_images"] = partial_images

    stream = client.responses.create(**kwargs)
    response_id = None

    for event in stream:
        etype = getattr(event, "type", None)

        if etype == "response.output_text.delta":
            delta = getattr(event, "delta", "")
            if delta:
                yield {"type": "text", "delta": delta}

        elif etype == "response.partial_image":
            # Low-res preview while the final image renders
            b64 = getattr(event, "partial_image_b64", None)
            if b64:
                yield {"type": "image", "b64": b64, "partial": True}

        elif etype == "response.image_generation_call.completed":
            b64 = getattr(event, "result", None)
            if b64:
                yield {"type": "image", "b64": b64, "partial": False}

        elif etype == "response.output_item.added":
            item = getattr(event, "item", None)
            if item is not None and getattr(item, "type", None) == "function_call":
                yield {"type": "tool", "name": getattr(item, "name", ""), "status": "in_progress"}

        elif etype == "response.completed":
            resp = getattr(event, "response", None)
            if resp is not None:
                response_id = getattr(resp, "id", None)
                # Surface any generated images from the final output items
                for item in getattr(resp, "output", []) or []:
                    if getattr(item, "type", None) == "image_generation_call":
                        b64 = getattr(item, "result", None)
                        if b64:
                            yield {"type": "image", "b64": b64, "partial": False}

        elif etype == "error":
            err = getattr(event, "error", None)
            msg = getattr(err, "message", str(err)) if err else "stream error"
            yield {"type": "error", "message": msg}

    yield {"type": "done", "response_id": response_id}


# ---------------------------------------------------------------------------
# Function calling - custom tools the model can invoke (e.g. read project scenes)
# ---------------------------------------------------------------------------

def responses_with_functions(
    instructions: str,
    user_input: str,
    tools: list[dict],
    handlers: dict[str, callable],
    *,
    conversation: str | None = None,
    previous_response_id: str | None = None,
    max_turns: int = 5,
) -> tuple[str, str | None]:
    """Run a Responses call that may invoke custom functions.

    ``tools`` is a list of OpenAI function-tool dicts (with strict json_schema).
    ``handlers`` maps tool name -> callable(args_dict) -> str result.

    Returns (final_text, response_id). Function results are fed back via
    function_call_output items and the loop repeats until no more calls fire.
    """
    client = _client_instance()
    input_items = user_input if isinstance(user_input, list) else user_input
    response_id = None

    for _ in range(max_turns):
        kwargs = dict(
            model=OPENAI_LLM_MODEL,
            instructions=instructions,
            input=input_items,
            tools=tools,
            store=True,
        )
        if conversation:
            kwargs["conversation"] = conversation
        elif response_id:
            kwargs["previous_response_id"] = response_id

        resp = client.responses.create(**kwargs)
        response_id = getattr(resp, "id", None)

        calls = [o for o in resp.output if getattr(o, "type", None) == "function_call"]
        if not calls:
            return resp.output_text, response_id

        # Append prior outputs + function results for the next turn
        input_items = list(resp.output)
        for call in calls:
            name = getattr(call, "name", "")
            try:
                args = json.loads(getattr(call, "arguments", "{}") or "{}")
            except json.JSONDecodeError:
                args = {}
            handler = handlers.get(name)
            result = handler(args) if handler else f"No handler for {name}"
            input_items.append(
                {
                    "type": "function_call_output",
                    "call_id": getattr(call, "call_id", ""),
                    "output": str(result),
                }
            )

    return "", response_id


# ---------------------------------------------------------------------------
# Native tool builders
# ---------------------------------------------------------------------------

def web_search_tool() -> dict:
    return {"type": "web_search"}


def file_search_tool(vector_store_id: str | None = None) -> dict | None:
    vs = vector_store_id or OPENAI_VECTOR_STORE_ID
    if not vs:
        return None
    return {"type": "file_search", "vector_store_ids": [vs]}


def image_generation_tool(
    size: str = "1024x1024",
    quality: str = "high",
    background: str = "auto",
) -> dict:
    """image_generation tool for in-the-same-turn storyboard frames."""
    return {
        "type": "image_generation",
        "size": size,
        "quality": quality,
        "background": background,
        "output_format": "png",
        "partial_images": 2,
    }


def save_b64_image(b64: str, directory: str, prefix: str) -> str | None:
    """Decode a base64 PNG and save it. Returns the file path or None."""
    try:
        os.makedirs(directory, exist_ok=True)
        data = base64.b64decode(b64)
        fname = f"{prefix}_{uuid.uuid4().hex[:12]}.png"
        path = os.path.join(directory, fname)
        with open(path, "wb") as f:
            f.write(data)
        return path
    except Exception:
        return None
