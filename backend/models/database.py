"""SQLAlchemy async engine and session.

Uses Supabase Postgres in production (postgresql+asyncpg://...) and falls back
to local SQLite for offline development. Tables are created via
``Base.metadata.create_all`` on startup (Supabase permits DDL over the
connection); for team/production workflows run ``supabase-migrations.sql``
through the Supabase SQL editor instead.
"""

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from config import DATABASE_URL


def _make_url(url: str) -> str:
    """Normalize a Supabase Postgres URL for the async driver.

    Supabase dashboards hand out ``postgresql://...`` (sync) or a pooled
    ``6543`` connection. SQLAlchemy needs the ``+asyncpg`` dialect suffix.
    """
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url[len("postgresql://"):]
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url[len("postgres://"):]
    return url


engine = create_async_engine(_make_url(DATABASE_URL), echo=False)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def init_db():
    """Create all tables if they don't exist."""
    async with engine.begin() as conn:
        from models.db_models import Project, Script, Scene, Shot  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """Dependency for FastAPI route injection."""
    async with async_session() as session:
        yield session
