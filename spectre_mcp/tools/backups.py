from __future__ import annotations

from typing import Annotated

from pydantic import Field

from spectre_mcp.audit.logger import audit_wrap
from spectre_mcp.integrations.backups import (
    backup_age as _backup_age,
)
from spectre_mcp.integrations.backups import (
    backup_destination_verification as _backup_destination_verification,
)
from spectre_mcp.integrations.backups import (
    backup_status as _backup_status,
)
from spectre_mcp.integrations.backups import (
    restic_status as _restic_status,
)
from spectre_mcp.models.backups import BackupStatus, ResticStatus


@audit_wrap("backup_status")
def backup_status() -> list[BackupStatus]:
    return _backup_status()


@audit_wrap("backup_age")
def backup_age(name: str | None = None) -> list[BackupStatus]:
    return _backup_age(name=name)


@audit_wrap("backup_destination_verification")
def backup_destination_verification(destination: Annotated[str, Field(min_length=1, max_length=4096)]) -> dict:
    return _backup_destination_verification(destination)


@audit_wrap("restic_status")
def restic_status() -> ResticStatus:
    return _restic_status()
