from __future__ import annotations

from typing import Annotated

from pydantic import Field

from spectre_mcp.audit.logger import audit_wrap
from spectre_mcp.integrations.systemd import (
    journal_search as _journal_search,
)
from spectre_mcp.integrations.systemd import (
    service_failure_diagnostics as _service_failure_diagnostics,
)
from spectre_mcp.integrations.systemd import (
    service_status as _service_status,
)
from spectre_mcp.models.services import JournalEntry, ServiceFailureDiagnostics, ServiceStatus


@audit_wrap("service_status")
def service_status(service_name: Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.@:-]+$")]) -> ServiceStatus:
    return _service_status(service_name)


@audit_wrap("journal_search")
def journal_search(service: Annotated[str | None, Field(default=None, max_length=128)] = None, query: Annotated[str | None, Field(default=None, max_length=256)] = None, lines: Annotated[int, Field(ge=1, le=1000)] = 100, since: Annotated[str | None, Field(default=None, max_length=64)] = None) -> list[JournalEntry]:
    return _journal_search(service=service, query=query, lines=lines, since=since)


@audit_wrap("service_failure_diagnostics")
def service_failure_diagnostics(service_name: Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.@:-]+$")]) -> ServiceFailureDiagnostics:
    return _service_failure_diagnostics(service_name)
