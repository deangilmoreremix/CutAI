"""OpenAI Images v2 API (gpt-image-2) — image creation and editing.

Generation:  client.images.generate(model="gpt-image-2", prompt=..., ...)
Editing:     client.images.edit(model="gpt-image-2", image=<file>, prompt=..., ...)

Results are downloaded and saved locally under ``generated/frames`` so the
URLs don't expire and both the web UI and PDF export can use them.
"""

import os
import uuid
import base64

from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_IMAGE_MODEL, GENERATED_FRAMES_DIR


_client = None


def _client_instance() -> OpenAI:
    global _client
    if _client is None:
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not set; image generation unavailable.")
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


def _save(data_b64: str | None, url: str | None) -> str | None:
    """Persist an image (b64 or remote URL) and return the local relative path."""
    os.makedirs(GENERATED_FRAMES_DIR, exist_ok=True)
    fname = f"{uuid.uuid4().hex[:12]}.png"
    path = os.path.join(GENERATED_FRAMES_DIR, fname)
    if data_b64:
        with open(path, "wb") as f:
            f.write(base64.b64decode(data_b64))
        return path
    if url:
        import httpx

        resp = httpx.get(url, timeout=60, follow_redirects=True)
        resp.raise_for_status()
        with open(path, "wb") as f:
            f.write(resp.content)
        return path
    return None


def generate_image(prompt: str, size: str = "1024x1024", quality: str = "high") -> str | None:
    """Text-to-image. Returns a local relative path or None on failure."""
    client = _client_instance()
    resp = client.images.generate(
        model=OPENAI_IMAGE_MODEL,
        prompt=prompt,
        n=1,
        size=size,
        quality=quality,
        output_format="png",
    )
    item = resp.data[0]
    return _save(getattr(item, "b64_json", None), getattr(item, "url", None))


def edit_image(prompt: str, image_path: str, size: str = "1024x1024", quality: str = "high") -> str | None:
    """Image-to-image edit from a local image file. Returns a local relative path."""
    client = _client_instance()
    with open(image_path, "rb") as img:
        resp = client.images.edit(
            model=OPENAI_IMAGE_MODEL,
            image=img,
            prompt=prompt,
            n=1,
            size=size,
            quality=quality,
            output_format="png",
        )
    item = resp.data[0]
    return _save(getattr(item, "b64_json", None), getattr(item, "url", None))
