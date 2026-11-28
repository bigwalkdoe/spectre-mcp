from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

from spectre_mcp.config import settings
from spectre_mcp.models.backups import BackupStatus, ResticStatus
from spectre_mcp.security.command_runner import CommandRunner
from spectre_mcp.security.path_guard import safe_resolve

BACKUP_AGE_THRESHOLD_HOURS = 24


def _dir_status(path_str: str) -> BackupStatus:
    name = Path(path_str).name or path_str
    try:
        p = safe_resolve(path_str)
    except Exception as e:
        return BackupStatus(name=name, source=path_str, destination=path_str, status="error", error=str(e))
    if not p.exists():
        return BackupStatus(name=name, source=path_str, destination=path_str, status="missing", error="destination does not exist")
    # newest mtime
    newest = None
    for root, _, files in os.walk(p):
        for f in files:
            fp = Path(root) / f
            try:
                m = fp.stat().st_mtime
                if newest is None or m > newest:
                    newest = m
            except OSError:
                continue
    last_run = datetime.fromtimestamp(newest, tz=UTC) if newest else None
    age_hours = (time.time() - newest) / 3600.0 if newest else None
    status = "ok"
    if newest is None:
        status = "empty"
    elif age_hours is not None and age_hours > BACKUP_AGE_THRESHOLD_HOURS:
        status = "stale"
    return BackupStatus(
        name=name,
        source=path_str,
        destination=path_str,
        last_run=last_run,
        last_success=last_run,
        age_hours=round(age_hours, 2) if age_hours is not None else None,
        status=status,
    )


def backup_status() -> list[BackupStatus]:
    dirs = settings.backup_directories or []
    if not dirs:
        # default: check common backup dirs if exist
        for cand in ["/var/backups", "/backup", "/backups"]:
            if Path(cand).exists():
                dirs = dirs + [cand]
    if not dirs:
        return []
    return [_dir_status(d) for d in dirs]


def backup_age(name: str | None = None) -> list[BackupStatus]:
    statuses = backup_status()
    if name:
        return [s for s in statuses if s.name == name]
    return statuses


def backup_destination_verification(destination: str) -> dict:
    try:
        p = safe_resolve(destination)
    except Exception as e:
        return {"exists": False, "writable": False, "error": str(e)}
    exists = p.exists()
    writable = os.access(p, os.W_OK) if exists else False
    non_empty = any(p.iterdir()) if exists and p.is_dir() else False
    return {"path": str(p), "exists": exists, "writable": writable, "non_empty": non_empty}


def restic_status() -> ResticStatus:
    repo = settings.restic_repository
    if not repo:
        return ResticStatus(repository="", reachable=False, error="restic repository not configured")
    runner = CommandRunner()
    if settings.restic_password_file:
        pass  # password file handled by restic env; we won't pass secret
    # Use restic snapshots --json
    args = ["-r", repo, "snapshots", "--json"]
    res = runner.run("restic", args)
    if res.returncode != 0:
        return ResticStatus(repository=repo, reachable=False, error=res.stderr or "restic failed")
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return ResticStatus(repository=repo, reachable=True, error="invalid json output")
    snapshots = len(data) if isinstance(data, list) else 0
    last = None
    if isinstance(data, list) and data:
        last = data[-1].get("time")
    # stats
    stats_res = runner.run("restic", ["-r", repo, "stats", "--json"])
    size = None
    if stats_res.returncode == 0:
        try:
            s = json.loads(stats_res.stdout)
            size = s.get("total_size") or s.get("snapshots_size")
        except Exception:
            pass
    return ResticStatus(repository=repo, reachable=True, snapshots=snapshots, last_snapshot=last, size_bytes=size)
