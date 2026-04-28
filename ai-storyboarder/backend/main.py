"""AI Storyboarder — AI Film Director & Storyboard Engine. FastAPI entry point."""

import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os

from contextlib import asynccontextmanager

from config import ALLOWED_ORIGINS, ALLOWED_ORIGIN_REGEX, GENERATED_FRAMES_DIR
from models.database import init_db
from routers import projects, scripts, scenes, storyboard

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    logger.info("AI Storyboarder backend starting up...")

    # Validate critical environment variables
    from config import LLM_PROVIDER, IMAGE_PROVIDER, GROQ_API_KEY, REPLICATE_API_TOKEN
    if LLM_PROVIDER == "groq" and not GROQ_API_KEY:
        logger.error("GROQ_API_KEY not set but LLM_PROVIDER=groq")
        raise RuntimeError("GROQ_API_KEY environment variable is required")
    if IMAGE_PROVIDER == "replicate" and not REPLICATE_API_TOKEN:
        logger.error("REPLICATE_API_TOKEN not set but IMAGE_PROVIDER=replicate")
        raise RuntimeError("REPLICATE_API_TOKEN environment variable is required")

    await init_db()
    logger.info("Database initialized successfully")
    logger.info(f"LLM Provider: {LLM_PROVIDER}, Image Provider: {IMAGE_PROVIDER}")
    yield
    logger.info("AI Storyboarder backend shutting down...")


app = FastAPI(
    title="AI Storyboarder",
    description="AI Film Director & Storyboard Engine",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow frontend dev server + Vercel production domains
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

# Ensure generated frames directory exists
os.makedirs(GENERATED_FRAMES_DIR, exist_ok=True)

# Serve generated images as static files
app.mount("/generated", StaticFiles(directory="generated"), name="generated")


# Routers
app.include_router(projects.router)
app.include_router(scripts.router)
app.include_router(scenes.router)
app.include_router(storyboard.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "status": "error"},
    )

@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    from config import LLM_PROVIDER, IMAGE_PROVIDER, GROQ_API_KEY, REPLICATE_API_TOKEN

    # Check API key availability
    groq_status = "configured" if GROQ_API_KEY else "missing"
    replicate_status = "configured" if REPLICATE_API_TOKEN else "missing"

    return {
        "status": "ok",
        "service": "AI Storyboarder",
        "version": "0.1.0",
        "llm_provider": LLM_PROVIDER,
        "image_provider": IMAGE_PROVIDER,
        "groq_api_key": groq_status,
        "replicate_api_token": replicate_status,
    }

@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with service availability testing."""
    from config import LLM_PROVIDER, IMAGE_PROVIDER
    from services.llm_client import chat
    from services.vram_manager import vram_manager

    health_data = {
        "status": "ok",
        "service": "AI Storyboarder",
        "version": "0.1.0",
        "checks": {}
    }

    # Test LLM connectivity (lightweight)
    try:
        if LLM_PROVIDER == "groq":
            # Just test the API key configuration, don't make actual calls
            from config import GROQ_API_KEY
            health_data["checks"]["llm"] = "configured" if GROQ_API_KEY else "api_key_missing"
        else:
            health_data["checks"]["llm"] = "local_mode"
    except Exception as e:
        health_data["checks"]["llm"] = f"error: {str(e)}"

    # Test database connectivity
    try:
        from models.database import get_session
        async with get_session() as session:
            from sqlalchemy import text
            await session.execute(text("SELECT 1"))
        health_data["checks"]["database"] = "connected"
    except Exception as e:
        health_data["checks"]["database"] = f"error: {str(e)}"
        health_data["status"] = "degraded"

    # VRAM manager status
    try:
        vram_status = await vram_manager.verify_vram_clear()
        health_data["checks"]["vram"] = "ok" if "Cloud-only mode" in vram_status else "unknown"
    except Exception as e:
        health_data["checks"]["vram"] = f"error: {str(e)}"

    return health_data
