"""muapi image + video generation.

muapi exposes a single unified REST API: ``https://api.muapi.ai/api/v1``.

Flow (submit-then-poll):
  1. POST /api/v1/{endpoint}  with ``x-api-key`` + JSON body -> {"request_id": "..."}
  2. GET  /api/v1/predictions/{request_id}/result  -> poll until status "completed"
     -> {"outputs": ["https://cdn.muapi.ai/...", ...]}

Text-to-image endpoints include ``flux-dev-image``, ``gpt4o-text-to-image``,
``hidream-i1-dev``, etc. Image-to-video endpoints (e.g. ``seedance-2-image-to-video``)
accept a reference image URL. Exact endpoint names/params follow muapi's live
catalog: https://api.muapi.ai/openapi.json
"""

import time

import httpx

from config import MUAPI_API_KEY, MUAPI_BASE_URL, MUAPI_IMAGE_ENDPOINT, MUAPI_VIDEO_ENDPOINT


def _headers() -> dict:
    if not MUAPI_API_KEY:
        raise RuntimeError("MUAPI_API_KEY is not set; muapi generation unavailable.")
    return {"x-api-key": MUAPI_API_KEY, "Content-Type": "application/json"}


def _submit(endpoint: str, payload: dict, timeout: float = 30) -> str:
    resp = httpx.post(
        f"{MUAPI_BASE_URL}/{endpoint}",
        headers=_headers(),
        json=payload,
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    request_id = data.get("request_id")
    if not request_id:
        raise RuntimeError(f"muapi did not return a request_id: {data}")
    return request_id


def _poll(request_id: str, timeout: float = 300, interval: float = 3) -> list[str]:
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = httpx.get(
            f"{MUAPI_BASE_URL}/predictions/{request_id}/result",
            headers=_headers(),
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status")
        if status == "completed":
            outputs = data.get("outputs") or []
            if outputs:
                return outputs
            raise RuntimeError("muapi task completed with no outputs")
        if status in ("failed", "cancelled"):
            raise RuntimeError(f"muapi task {status}: {data.get('error')}")
        time.sleep(interval)
    raise RuntimeError("muapi task timed out while polling")


def generate_image(prompt: str, endpoint: str = MUAPI_IMAGE_ENDPOINT, **params) -> str | None:
    """Text-to-image. Returns the first output URL or None on failure."""
    payload = {"prompt": prompt, **params}
    request_id = _submit(endpoint, payload)
    outputs = _poll(request_id)
    return outputs[0] if outputs else None


def image_to_video(image_url: str, prompt: str = "", endpoint: str = MUAPI_VIDEO_ENDPOINT, **params) -> str | None:
    """Image-to-video from a reference image URL. Returns the output URL or None."""
    payload = {
        "prompt": prompt,
        "image_urls": [image_url],
        "image": image_url,
        **params,
    }
    request_id = _submit(endpoint, payload)
    outputs = _poll(request_id)
    return outputs[0] if outputs else None
