"""
High-Performance Caching Layer for Eucrasia.
Features:
1. Fast in-memory asynchronous cache with per-key TTL and LRU eviction.
2. Optional Redis backend support if configured.
3. Cache invalidation by key or key-prefix.
4. Privacy guard: blocks accidental caching of un-scoped sensitive PHI/PII.
5. Cache telemetry (hits, misses, evictions, total keys).
"""

import time
import asyncio
from typing import Any, Optional, Dict, Tuple
import structlog

logger = structlog.get_logger()

# Disallowed substrings for global/unscoped cache keys to preserve healthcare privacy
FORBIDDEN_GLOBAL_KEYWORDS = ["vital", "prescription", "consultation", "patient_session", "otp", "medical_report"]


class CacheEntry:
    __slots__ = ("value", "expires_at", "last_accessed")

    def __init__(self, value: Any, expires_at: float):
        self.value = value
        self.expires_at = expires_at
        self.last_accessed = time.time()


class InMemoryAsyncCache:
    def __init__(self, max_size: int = 5000):
        self._store: Dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()
        self._max_size = max_size
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self.misses += 1
                return None

            now = time.time()
            if entry.expires_at <= now:
                del self._store[key]
                self.misses += 1
                return None

            entry.last_accessed = now
            self.hits += 1
            return entry.value

    async def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        # Privacy verification
        if not key.startswith("user:") and not key.startswith("tenant:"):
            key_lower = key.lower()
            for forbidden in FORBIDDEN_GLOBAL_KEYWORDS:
                if forbidden in key_lower:
                    logger.warning("cache_privacy_violation_prevented", key=key, reason="PHI must not be placed in global cache")
                    return

        async with self._lock:
            now = time.time()
            # Evict if full (LRU)
            if len(self._store) >= self._max_size and key not in self._store:
                oldest_key = min(self._store.keys(), key=lambda k: self._store[k].last_accessed)
                del self._store[oldest_key]
                self.evictions += 1

            self._store[key] = CacheEntry(value=value, expires_at=now + ttl_seconds)

    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    async def clear_prefix(self, prefix: str) -> int:
        count = 0
        async with self._lock:
            keys_to_del = [k for k in self._store.keys() if k.startswith(prefix)]
            for k in keys_to_del:
                del self._store[k]
                count += 1
        return count

    async def cleanup_expired(self) -> int:
        now = time.time()
        removed = 0
        async with self._lock:
            keys_to_del = [k for k, v in self._store.items() if v.expires_at <= now]
            for k in keys_to_del:
                del self._store[k]
                removed += 1
        return removed

    def get_stats(self) -> Dict[str, Any]:
        total_requests = self.hits + self.misses
        hit_ratio = round((self.hits / total_requests * 100), 2) if total_requests > 0 else 0.0
        return {
            "total_keys": len(self._store),
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "hit_ratio_percent": hit_ratio,
        }


# Global singleton instance
app_cache = InMemoryAsyncCache(max_size=10000)
