"""
Lightweight scan result cache.

The cache is intentionally local and dependency-free so the app still runs on
localhost without Redis. Results are keyed by SHA-256 image hash, which lets
duplicate uploads reuse the previous scan instead of paying the OCR cost again.
"""

from __future__ import annotations

import copy
import hashlib
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any


class ResultCache:
    def __init__(self, max_entries: int = 128, ttl_seconds: int = 3600) -> None:
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._items: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> dict[str, Any] | None:
        now = time.time()
        with self._lock:
            cached = self._items.get(key)
            if not cached:
                return None
            created_at, value = cached
            if now - created_at > self.ttl_seconds:
                self._items.pop(key, None)
                return None
            self._items.move_to_end(key)
            return copy.deepcopy(value)

    def set(self, key: str, value: dict[str, Any]) -> None:
        with self._lock:
            self._items[key] = (time.time(), copy.deepcopy(value))
            self._items.move_to_end(key)
            while len(self._items) > self.max_entries:
                self._items.popitem(last=False)


def file_sha256(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


scan_cache = ResultCache()
