from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class BackupStatus(BaseModel):
    name: str
    source: str
    destination: str
    last_run: datetime | None = None
    last_success: datetime | None = None
    age_hours: float | None = None
    status: str
    error: str | None = None


class ResticStatus(BaseModel):
    repository: str
    reachable: bool
    snapshots: int = 0
    last_snapshot: str | None = None
    size_bytes: int | None = None
    error: str | None = None