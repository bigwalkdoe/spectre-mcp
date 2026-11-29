from __future__ import annotations

import threading

from spectre_mcp.config import settings

_semaphore = threading.Semaphore(settings.max_concurrency)


class ConcurrencyGuard:
    def __enter__(self):
        _semaphore.acquire()
        return self

    def __exit__(self, *exc):
        _semaphore.release()
        return False


def acquire():
    return ConcurrencyGuard()