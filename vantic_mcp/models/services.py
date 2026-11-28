from __future__ import annotations

from pydantic import BaseModel


class ServiceStatus(BaseModel):
    name: str
    loaded: bool
    active: bool
    state: str
    sub_state: str
    description: str | None = None
    main_pid: int | None = None
    memory_bytes: int | None = None
    tasks: int | None = None
    since: str | None = None
    error: str | None = None


class JournalEntry(BaseModel):
    timestamp: str | None = None
    unit: str | None = None
    priority: str | None = None
    message: str


class ServiceFailureDiagnostics(BaseModel):
    service: str
    status: ServiceStatus
    recent_failures: list[JournalEntry] = []
    likely_cause: str | None = None
    recommended_remediation: str | None = None