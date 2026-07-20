"""runtime/crawler/infrastructure/cache.py
Async URL cache (sqlite-backed) for crawl responses.

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_DB_PATH = Path.home() / ".cache" / "37mesh_crawler" / "url_cache.sqlite"


class AsyncURLCache:
    """SQLite-backed URL cache for crawl responses.

    Stores keyed-by-hash rows of (url, content_blob, headers, status,
    created_at, expires_at, fingerprint). Adapts crawl4ai's
    AsyncDatabaseManager to a single-file sqlite store with no external
    deps (aiofiles / asyncpg / etc.).
    """

    def __init__(
        self,
        db_path: Optional[str] = None,
        default_ttl_seconds: int = 86400,
    ) -> None:
        self.db_path = Path(db_path or DEFAULT_DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.default_ttl = default_ttl_seconds
        self._lock = asyncio.Lock()
        self._initialised = False

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        if self._initialised:
            return
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS url_cache (
                    url_hash TEXT PRIMARY KEY,
                    url TEXT NOT NULL,
                    content_blob TEXT,
                    headers TEXT,
                    status_code INTEGER,
                    created_at REAL NOT NULL,
                    expires_at REAL,
                    fingerprint TEXT
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_url_cache_url ON url_cache(url)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_url_cache_expires ON url_cache(expires_at)"
            )
            conn.commit()
        self._initialised = True

    @staticmethod
    def _hash_url(url: str) -> str:
        return hashlib.sha256(url.encode("utf-8")).hexdigest()

    async def get(self, url: str) -> Optional[Dict[str, Any]]:
        async with self._lock:
            return await asyncio.to_thread(self._get_sync, url)

    def _get_sync(self, url: str) -> Optional[Dict[str, Any]]:
        self._init_db()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM url_cache WHERE url_hash = ?",
                (self._hash_url(url),),
            ).fetchone()
        if row is None:
            return None
        if row["expires_at"] and time.time() > row["expires_at"]:
            return None
        return {
            "url": row["url"],
            "content": row["content_blob"],
            "headers": json.loads(row["headers"] or "{}"),
            "status_code": row["status_code"],
            "created_at": row["created_at"],
            "fingerprint": row["fingerprint"],
        }

    async def set(
        self,
        url: str,
        content: str,
        headers: Dict[str, str],
        status_code: int,
        ttl_seconds: Optional[int] = None,
        fingerprint: Optional[str] = None,
    ) -> None:
        async with self._lock:
            await asyncio.to_thread(
                self._set_sync,
                url,
                content,
                headers,
                status_code,
                ttl_seconds,
                fingerprint,
            )

    def _set_sync(
        self,
        url: str,
        content: str,
        headers: Dict[str, str],
        status_code: int,
        ttl_seconds: Optional[int],
        fingerprint: Optional[str],
    ) -> None:
        self._init_db()
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        now = time.time()
        expires_at = now + ttl if ttl > 0 else None
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO url_cache
                (url_hash, url, content_blob, headers, status_code, created_at, expires_at, fingerprint)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._hash_url(url),
                    url,
                    content,
                    json.dumps(headers),
                    status_code,
                    now,
                    expires_at,
                    fingerprint,
                ),
            )
            conn.commit()

    async def delete(self, url: str) -> bool:
        async with self._lock:
            return await asyncio.to_thread(self._delete_sync, url)

    def _delete_sync(self, url: str) -> bool:
        self._init_db()
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM url_cache WHERE url_hash = ?",
                (self._hash_url(url),),
            )
            conn.commit()
            return cur.rowcount > 0

    async def cleanup_expired(self) -> int:
        async with self._lock:
            return await asyncio.to_thread(self._cleanup_expired_sync)

    def _cleanup_expired_sync(self) -> int:
        self._init_db()
        now = time.time()
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM url_cache WHERE expires_at IS NOT NULL AND expires_at < ?",
                (now,),
            )
            conn.commit()
            return cur.rowcount

    async def stats(self) -> Dict[str, Any]:
        async with self._lock:
            return await asyncio.to_thread(self._stats_sync)

    def _stats_sync(self) -> Dict[str, Any]:
        self._init_db()
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM url_cache").fetchone()[0]
            expired = conn.execute(
                "SELECT COUNT(*) FROM url_cache WHERE expires_at IS NOT NULL AND expires_at < ?",
                (time.time(),),
            ).fetchone()[0]
        return {
            "total_entries": total,
            "expired_entries": expired,
            "db_path": str(self.db_path),
        }
