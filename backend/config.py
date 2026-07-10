"""CutAI configuration settings.

Production stack:
  * LLM:        OpenAI Responses API (Structured Outputs, streaming)
  * Images:     OpenAI Images v2 API (gpt-image-2) and/or muapi (image + video)
  * Database:   Supabase Postgres (accessed via SQLAlchemy async + asyncpg)

All provider keys are read from environment variables (see .env.example).
"""

from dotenv import load_dotenv
load_dotenv()

import os

# Server
HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", "8000"))

# Database — Supabase Postgres (asyncpg driver).
# Supabase pooled connection string looks like:
#   postgresql://user:password@host:6543/postgres
# Prefix with +asyncpg for the async SQLAlchemy engine:
#   postgresql+asyncpg://user:password@host:6543/postgres
# Falls back to local SQLite for offline development.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./cutai.db")
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# Provider switches
# LLM_PROVIDER: "openai" (Responses API) — the only supported LLM.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
# IMAGE_PROVIDER: "openai" (gpt-image-2) or "muapi" (muapi image + video).
IMAGE_PROVIDER = os.getenv("IMAGE_PROVIDER", "openai")
# Generate a short video clip per scene via muapi (image-to-video).
ENABLE_VIDEO = os.getenv("ENABLE_VIDEO", "true").lower() == "true"

# OpenAI (Responses API — Structured Outputs, streaming, native tools)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_LLM_MODEL = os.getenv("OPENAI_LLM_MODEL", "gpt-4o")
OPENAI_IMAGE_MODEL = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2")
# Optional persistent vector store id for the per-project "style bible" (file_search)
OPENAI_VECTOR_STORE_ID = os.getenv("OPENAI_VECTOR_STORE_ID", "")
# Enable the Conversations API for persistent per-project narrative continuity
CONVERSATIONS_ENABLED = os.getenv("CONVERSATIONS_ENABLED", "true").lower() == "true"

# muapi (unified image + video generation API)
MUAPI_API_KEY = os.getenv("MUAPI_API_KEY", "")
MUAPI_BASE_URL = os.getenv("MUAPI_BASE_URL", "https://api.muapi.ai/api/v1")
# Text-to-image endpoint (e.g. flux-dev-image, gpt4o-text-to-image, hidream-i1-dev)
MUAPI_IMAGE_ENDPOINT = os.getenv("MUAPI_IMAGE_ENDPOINT", "flux-dev-image")
# Image-to-video endpoint (e.g. seedance-2-image-to-video, kling-image-to-video)
MUAPI_VIDEO_ENDPOINT = os.getenv("MUAPI_VIDEO_ENDPOINT", "seedance-2-image-to-video")

# Paths
GENERATED_FRAMES_DIR = "generated/frames"

# CORS — localhost for dev, plus Vercel/Netlify for production.
# Add extra origins via CORS_ORIGINS (comma-separated).
_extra_origins = os.getenv("CORS_ORIGINS", "")
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "https://cut-ai-nbx8.vercel.app",
]
if _extra_origins:
    ALLOWED_ORIGINS.extend(
        origin.strip() for origin in _extra_origins.split(",") if origin.strip()
    )
ALLOWED_ORIGIN_REGEX = r"https://(.*\.)?(vercel|netlify)\.app$"
