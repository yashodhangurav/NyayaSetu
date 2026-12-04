"""Database Configuration, Declarative Base, and Session Management using SQLAlchemy 2.

Development defaults to SQLite (`sqlite+aiosqlite`) so the API runs without an
external database server. Point `DATABASE_URL` at PostgreSQL/Psycopg 3 to use
PostGIS and pgvector in production.
"""

import asyncio
import sys
import time
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Optional
from urllib.parse import parse_qsl, urlsplit

from sqlalchemy import DateTime, event, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import text

from app.core.config import settings
from app.core.logging import logger


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy 2 ORM models in NyaySetu."""

    def to_dict(self) -> Dict[str, Any]:
        """Convert model instance attributes to a serializable dictionary."""
        result = {}
        for key in self.__mapper__.c.keys():
            val = getattr(self, key)
            if isinstance(val, (datetime, uuid.UUID)):
                result[key] = str(val)
            else:
                result[key] = val
        return result

    def __repr__(self) -> str:
        ident = getattr(self, "id", None)
        return f"<{self.__class__.__name__}(id={ident})>"


class TimestampMixin:
    """Standard audit timestamps mixin applied across models."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


def _ensure_sqlite_dir(database_url: str) -> None:
    """Create the parent directory for file-backed SQLite databases if missing."""
    try:
        parsed = make_url(database_url)
        if parsed.drivername.startswith("sqlite") and parsed.database and parsed.database != ":memory:":
            Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass


def _configure_sqlite_pragmas(target_engine: AsyncEngine) -> None:
    """Enable WAL mode, foreign keys, and busy timeout on SQLite connections."""
    if target_engine.dialect.name != "sqlite":
        return

    @event.listens_for(target_engine.sync_engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
        finally:
            cursor.close()


def build_postgres_connect_args(url: str) -> Dict[str, Any]:
    """Build Psycopg 3 connection options (including TLS for managed Cloud SQL / Supabase)."""
    connect_args: Dict[str, Any] = {}
    if url.startswith("sqlite"):
        return connect_args

    parsed = urlsplit(url)
    query = {k.lower(): v for k, v in parse_qsl(parsed.query, keep_blank_values=True)}
    hostname = (parsed.hostname or "").lower()

    is_local_host = hostname in ("", "localhost", "127.0.0.1", "::1") or "/cloudsql/" in url
    if not is_local_host and "sslmode" not in query and "host" not in query:
        connect_args["sslmode"] = "require"

    return connect_args


def _build_engine(database_url: str) -> AsyncEngine:
    """Create an async SQLAlchemy engine tuned for either SQLite or PostgreSQL."""
    is_sqlite_url = database_url.startswith("sqlite")
    kwargs: Dict[str, Any] = {"echo": settings.DB_ECHO}
    if is_sqlite_url:
        _ensure_sqlite_dir(database_url)
    else:
        # PostgreSQL connection pool tuning (SQLite ignores/does not support these).
        kwargs.update(
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_timeout=settings.DB_POOL_TIMEOUT,
            pool_pre_ping=True,
            connect_args=build_postgres_connect_args(database_url),
        )

    created = create_async_engine(database_url, **kwargs)
    _configure_sqlite_pragmas(created)
    return created


def _create_initial_engine() -> AsyncEngine:
    """Build the initial engine, falling back to local SQLite if external driver/URL fails."""
    try:
        return _build_engine(settings.DATABASE_URL)
    except Exception as exc:
        if settings.is_sqlite or not settings.LOCAL_DATABASE_FALLBACK:
            raise
        logger.warning(
            f"External database engine initialization failed ({exc}); "
            "falling back to local SQLite database."
        )
        settings.DATABASE_URL = settings.local_sqlite_url
        settings.DATABASE_URL_SYNC = settings.local_sqlite_sync_url
        return _build_engine(settings.DATABASE_URL)


# Async database engine. Uses local SQLite by default or falls back to it automatically.
engine: AsyncEngine = _create_initial_engine()

# Centralized session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Register Cloud Firestore mirror hooks (active only when FIRESTORE_ENABLED=true outside tests)
from app.integrations.firebase_firestore import register_firestore_sync_listeners

register_firestore_sync_listeners()

_fallback_lock = asyncio.Lock()
_sqlite_schema_initialized = False


async def _create_sqlite_schema() -> None:
    """Create all ORM tables in the local SQLite database."""
    global _sqlite_schema_initialized
    from app.core.models import Base as ModelsBase

    async with engine.begin() as conn:
        await conn.run_sync(ModelsBase.metadata.create_all)
    _sqlite_schema_initialized = True


async def switch_to_local_sqlite(reason: str = "") -> None:
    """Switch active engine and session factory to the local SQLite database."""
    global engine, _sqlite_schema_initialized

    async with _fallback_lock:
        if settings.is_sqlite:
            if not _sqlite_schema_initialized:
                await _create_sqlite_schema()
            return

        old_engine = engine
        settings.DATABASE_URL = settings.local_sqlite_url
        settings.DATABASE_URL_SYNC = settings.local_sqlite_sync_url
        engine = _build_engine(settings.DATABASE_URL)
        AsyncSessionLocal.configure(bind=engine)
        _sqlite_schema_initialized = False

        try:
            await old_engine.dispose()
        except Exception:
            pass

        await _create_sqlite_schema()
        detail = f" ({reason})" if reason else ""
        logger.warning(f"Switched to local SQLite database at {settings.DATABASE_URL}{detail}")


async def _ensure_connected_or_fallback() -> None:
    """If using an external DB and it is unreachable, transparently switch to local SQLite."""
    if settings.is_sqlite or not settings.LOCAL_DATABASE_FALLBACK:
        return

    try:
        async with AsyncSessionLocal() as probe_session:
            await asyncio.wait_for(probe_session.execute(text("SELECT 1")), timeout=2.5)
    except Exception as exc:
        await switch_to_local_sqlite(f"external database unavailable: {exc}")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI route dependency yielding an isolated async database session with automatic commit & rollback."""
    await _ensure_connected_or_fallback()
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except SQLAlchemyError as err:
            await session.rollback()
            logger.error(f"Database transaction error: {str(err)}", exc_info=True)
            raise
        except Exception as err:
            await session.rollback()
            logger.error(f"Unexpected error inside DB session: {str(err)}", exc_info=True)
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Context manager for standalone scripts, background tasks, and migrations."""
    await _ensure_connected_or_fallback()
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def initialize_database() -> None:
    """Initialize local SQLite or verify external database connectivity with automatic fallback.

    If `USE_LOCAL_DATABASE` is enabled, or if the configured external database
    cannot be reached when `LOCAL_DATABASE_FALLBACK` is enabled, the engine
    switches to local SQLite (`backend/nyaysetu.db`) and creates all ORM tables.
    """
    if not settings.is_sqlite:
        if settings.USE_LOCAL_DATABASE:
            await switch_to_local_sqlite("USE_LOCAL_DATABASE is enabled")
            return
        try:
            async with AsyncSessionLocal() as probe_session:
                await asyncio.wait_for(probe_session.execute(text("SELECT 1")), timeout=3.0)
            return
        except Exception as exc:
            if not settings.LOCAL_DATABASE_FALLBACK:
                raise
            await switch_to_local_sqlite(f"external database unreachable: {exc}")
            return

    await _create_sqlite_schema()
    logger.info(f"SQLite schema ready at {settings.DATABASE_URL}")


init_db_schema = initialize_database


async def check_db_health() -> Dict[str, Any]:
    """Execute a health check against the configured database."""
    start_time = time.perf_counter()
    database_dialect = engine.dialect.name
    health_status: Dict[str, Any] = {
        "status": "disconnected",
        "latency_ms": None,
        "dialect": "sqlite" if settings.is_sqlite else "psycopg3",
        "extensions": {},
        "error": None,
    }

    try:
        async with AsyncSessionLocal() as session:
            # 1. Basic ping with timeout
            await asyncio.wait_for(session.execute(text("SELECT 1")), timeout=1.5)
            latency = (time.perf_counter() - start_time) * 1000
            health_status["status"] = "connected"
            health_status["latency_ms"] = round(latency, 2)

            if database_dialect == "postgresql":
                # 2. Check for required extensions (PostGIS, pgvector, uuid-ossp)
                ext_query = text(
                    "SELECT extname, extversion FROM pg_extension "
                    "WHERE extname IN ('postgis', 'vector', 'uuid-ossp');"
                )
                result = await asyncio.wait_for(session.execute(ext_query), timeout=1.5)
                ext_map = {row[0]: row[1] for row in result.fetchall()}
                health_status["extensions"] = {
                    "postgis": ext_map.get("postgis", "not_installed"),
                    "vector": ext_map.get("vector", "not_installed"),
                    "uuid-ossp": ext_map.get("uuid-ossp", "not_installed"),
                }
            else:
                health_status["extensions"] = {
                    "postgis": "not_applicable",
                    "vector": "not_applicable",
                    "uuid-ossp": "not_applicable",
                }
            if settings.FIRESTORE_ENABLED:
                from app.integrations.firebase_firestore import check_firestore_health

                fs_health = check_firestore_health()
                health_status["extensions"]["firestore"] = str(fs_health.get("status", "unknown"))
    except (asyncio.TimeoutError, TimeoutError):
        health_status["status"] = "unreachable"
        health_status["error"] = "Database connection timed out"
    except OperationalError as op_err:
        health_status["status"] = "unreachable"
        health_status["error"] = "Connection refused or host unreachable"
        logger.debug(f"Database operational probe notice: {op_err}")
    except DBAPIError as db_err:
        health_status["status"] = "error"
        health_status["error"] = str(db_err.orig) if hasattr(db_err, "orig") else str(db_err)
        logger.debug(f"Database probe DBAPI error: {db_err}")
    except Exception as exc:
        health_status["status"] = "error"
        health_status["error"] = str(exc)
        logger.debug(f"Database probe general exception: {exc}")

    return health_status
