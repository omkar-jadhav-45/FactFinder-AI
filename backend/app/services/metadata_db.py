import os
import asyncpg

PG_DSN = os.getenv("PG_DSN")  # e.g. postgresql://user:pass@host:port/dbname
ENABLE_METADATA_LOGGING = os.getenv("ENABLE_METADATA_LOGGING", "false").lower() in ("1", "true", "yes")

# Runtime override (module-level) so we can toggle without restarting the app.
_RUNTIME_OVERRIDE = None  # None means "use env default"; otherwise bool

def set_logging_enabled(enabled: bool):
    global _RUNTIME_OVERRIDE
    _RUNTIME_OVERRIDE = bool(enabled)

def get_logging_enabled_default() -> bool:
    return ENABLE_METADATA_LOGGING

def get_logging_enabled_effective() -> bool:
    # If runtime override is set, use it; else fallback to env default
    global _RUNTIME_OVERRIDE
    return _RUNTIME_OVERRIDE if _RUNTIME_OVERRIDE is not None else ENABLE_METADATA_LOGGING


class MetadataDB:
    def __init__(self):
        self.dsn = PG_DSN
        # Enable only if explicitly allowed and DSN provided
        self.enabled = bool(self.dsn) and get_logging_enabled_effective()
        self.pool = None

    async def connect(self):
        if not self.enabled:
            return
        if not self.pool:
            try:
                self.pool = await asyncpg.create_pool(dsn=self.dsn, min_size=1, max_size=5)
            except Exception:
                # Disable on failure to avoid repeated errors
                self.enabled = False
                self.pool = None

    async def log_query(self, user_id, query, session_id=None):
        if not self.enabled:
            return
        try:
            await self.connect()
            if not self.pool:
                return
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO queries (user_id, query, session_id) VALUES ($1, $2, $3)
                    """,
                    user_id,
                    query,
                    session_id,
                )
        except Exception:
            # Swallow errors to avoid disrupting the research flow
            self.enabled = False

    async def log_retrieved_source(self, session_id, url, title, metadata):
        if not self.enabled:
            return
        try:
            await self.connect()
            if not self.pool:
                return
            async with self.pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO sources (session_id, url, title, metadata) VALUES ($1, $2, $3, $4)
                    """,
                    session_id,
                    url,
                    title,
                    metadata,
                )
        except Exception:
            self.enabled = False

    async def get_session_history(self, user_id):
        if not self.enabled:
            return []
        try:
            await self.connect()
            if not self.pool:
                return []
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    "SELECT * FROM queries WHERE user_id=$1 ORDER BY created_at DESC LIMIT 50",
                    user_id,
                )
                return [dict(r) for r in rows]
        except Exception:
            self.enabled = False
            return []
