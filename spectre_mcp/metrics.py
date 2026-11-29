from __future__ import annotations

try:
    from prometheus_client import Counter, Histogram, start_http_server

    _AVAILABLE = True
except Exception:  # pragma: no cover
    _AVAILABLE = False

    class _Noop:
        def inc(self, *a, **k):
            pass

        def observe(self, *a, **k):
            pass

    def Counter(*a, **k):  # type: ignore
        return _Noop()

    def Histogram(*a, **k):  # type: ignore
        return _Noop()
    start_http_server = None  # type: ignore


TOOL_CALLS = Counter("spectre_tool_calls_total", "Total tool invocations", ["tool", "status"])
TOOL_DURATION = Histogram("spectre_tool_duration_seconds", "Tool duration in seconds", ["tool"])


def start_metrics_server(port: int) -> bool:
    if not _AVAILABLE or start_http_server is None:
        return False
    try:
        start_http_server(port)
        return True
    except Exception:
        return False