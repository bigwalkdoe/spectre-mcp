from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from spectre_mcp.config import settings
from spectre_mcp.security.redactor import redact_object


class AuditLogger:
    def __init__(self, path: Path | None = None):
        self.path = path or settings.audit_log_path
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass

    def record(self, tool: str, arguments: Any, status: str, duration_ms: float, error: str | None = None) -> None:
        entry = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "request_id": str(uuid.uuid4()),
            "tool": tool,
            "arguments": redact_object(arguments),
            "status": status,
            "duration_ms": round(duration_ms, 2),
        }
        if error:
            entry["error"] = redact_object(error)
        try:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception:
            # Never fail tool invocation due to audit logging.
            pass
        try:
            from spectre_mcp.metrics import TOOL_CALLS, TOOL_DURATION

            TOOL_CALLS.labels(tool=tool, status=status).inc()
            TOOL_DURATION.labels(tool=tool).observe(duration_ms / 1000.0)
        except Exception:
            pass


_audit = AuditLogger()


def audit_record(tool, arguments, status, duration_ms, error=None):
    _audit.record(tool, arguments, status, duration_ms, error)


class audit_wrap:
    """Decorator factory for auditing tool functions."""

    def __init__(self, tool_name: str):
        self.tool_name = tool_name

    def __call__(self, func):
        import functools

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            from spectre_mcp.concurrency import acquire

            start = time.perf_counter()
            with acquire():
                try:
                    result = func(*args, **kwargs)
                    audit_record(self.tool_name, kwargs if kwargs else {"args": args}, "success", (time.perf_counter() - start) * 1000)
                    return result
                except Exception as e:
                    audit_record(self.tool_name, kwargs if kwargs else {"args": args}, "error", (time.perf_counter() - start) * 1000, str(e))
                    raise

        return wrapper