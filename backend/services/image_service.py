"""Image/video generation dispatcher for CutAI.

Picks the provider configured via ``IMAGE_PROVIDER`` and (optionally) produces
a short video clip per scene using muapi's image-to-video models.

All functions are defensive: a failure returns ``None`` so the generation
pipeline can continue and simply skip the visual for that scene.
"""

from config import IMAGE_PROVIDER, ENABLE_VIDEO, MUAPI_API_KEY

from services import image_openai, image_muapi


def generate_frame(scene) -> tuple[str | None, str | None]:
    """Generate a storyboard frame (and optional video) for a scene.

    Args:
        scene: a ``models.schemas.Scene`` instance.

    Returns:
        (frame_path_or_url, video_url_or_none)
    """
    prompt = ""
    if getattr(scene, "shots", None):
        prompt = scene.shots[0].sd_prompt or scene.shots[0].description
    if not prompt:
        prompt = scene.description

    try:
        if IMAGE_PROVIDER == "openai":
            frame = image_openai.generate_image(prompt)
            return frame, None
        if IMAGE_PROVIDER == "muapi":
            frame = image_muapi.generate_image(prompt)
            video = None
            if ENABLE_VIDEO and frame and MUAPI_API_KEY:
                try:
                    video = image_muapi.image_to_video(frame, prompt)
                except Exception:
                    video = None
            return frame, video
    except Exception:
        return None, None
    return None, None


def regenerate_frame(scene, custom_prompt: str | None = None) -> tuple[str | None, str | None]:
    """Regenerate a scene's frame (and video) — same as generate_frame but with
    an optional custom prompt override."""
    if custom_prompt:
        class _Tmp:
            description = custom_prompt
            shots = []
        return generate_frame(_Tmp())
    return generate_frame(scene)
