"""
Database engine, session factory, and base class.
Uses async SQLAlchemy 2.0 with asyncpg.
"""

import re

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


def _normalize_db_url(url: str) -> str:
    """Make managed-Postgres URLs (Render/Heroku) work with our async engine.

    They hand out ``postgres://`` / ``postgresql://`` (the sync/libpq form); we
    run asyncpg, so force the ``+asyncpg`` driver and drop the libpq-only
    ``sslmode`` query param that asyncpg doesn't understand.
    """
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    url = re.sub(r"[?&]sslmode=[^&]*", "", url)
    return url


DATABASE_URL = _normalize_db_url(settings.DATABASE_URL)

# ── Engine ────────────────────────────────────────────────────
engine_kwargs = {"echo": settings.DEBUG, "pool_pre_ping": True}
if "sqlite" not in DATABASE_URL:
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20

engine = create_async_engine(DATABASE_URL, **engine_kwargs)

# ── Session Factory ───────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── Declarative Base ──────────────────────────────────────────
class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass


# ── Dependency ────────────────────────────────────────────────
async def get_db() -> AsyncSession:  # type: ignore[return]
    """FastAPI dependency that yields an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
