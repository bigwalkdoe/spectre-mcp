from __future__ import annotations

import re

from spectre_mcp.models.services import JournalEntry, ServiceFailureDiagnostics, ServiceStatus
from spectre_mcp.security.command_runner import CommandRunner
from spectre_mcp.security.permissions import permissions
from spectre_mcp.security.redactor import redact_text

SERVICE_NAME_RE = re.compile(r"^[A-Za-z0-9_.@:-]+$")


def _validate_service(name: str) -> str:
    if not SERVICE_NAME_RE.match(name):
        raise ValueError(f"Invalid service name: {name}")
    if not permissions.service_allowed(name):
        raise PermissionError(f"Service not allowed: {name}")
    return name


def service_status(name: str) -> ServiceStatus:
    _validate_service(name)
    runner = CommandRunner()
    res = runner.run("systemctl", ["show", name, "--no-pager",
        "-p", "Id", "-p", "LoadState", "-p", "ActiveState", "-p", "SubState",
        "-p", "Description", "-p", "MainPID", "-p", "MemoryCurrent",
        "-p", "TasksCurrent", "-p", "ActiveEnterTimestamp"])
    if res.returncode != 0 and not res.stdout:
        return ServiceStatus(name=name, loaded=False, active=False, state="unknown", sub_state="unknown", error=res.stderr or "systemctl failed")
    props = {}
    for line in res.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            props[k] = v
    loaded = props.get("LoadState") == "loaded"
    active_state = props.get("ActiveState", "unknown")
    return ServiceStatus(
        name=name,
        loaded=loaded,
        active=active_state == "active",
        state=active_state,
        sub_state=props.get("SubState", "unknown"),
        description=props.get("Description") or None,
        main_pid=int(props["MainPID"]) if props.get("MainPID", "0").isdigit() and props.get("MainPID") not in ("", "0") else None,
        memory_bytes=int(props["MemoryCurrent"]) if props.get("MemoryCurrent", "").isdigit() else None,
        tasks=int(props["TasksCurrent"]) if props.get("TasksCurrent", "").isdigit() else None,
        since=props.get("ActiveEnterTimestamp") or None,
        error=None if loaded else props.get("LoadState"),
    )


def journal_search(service: str | None = None, query: str | None = None, lines: int = 100, since: str | None = None) -> list[JournalEntry]:
    lines = max(1, min(lines, 1000))
    args = ["--no-pager", "-o", "short-iso", "-n", str(lines)]
    if service:
        svc = _validate_service(service)
        args += ["-u", svc]
    if since:
        # validate since simple
        if not re.match(r"^[A-Za-z0-9 :._-]+$", since):
            raise ValueError("Invalid since value")
        args += ["--since", since]
    if query:
        if not re.match(r"^[A-Za-z0-9 _.,:/-]+$", query):
            raise ValueError("Invalid query")
        args += ["-g", query]
    runner = CommandRunner()
    res = runner.run("journalctl", args)
    entries = []
    for line in res.stdout.splitlines():
        # Format: timestamp host unit[pid]: message (short-iso includes timestamp host message maybe)
        entries.append(JournalEntry(message=redact_text(line)))
    return entries


def service_failure_diagnostics(name: str) -> ServiceFailureDiagnostics:
    _validate_service(name)
    status = service_status(name)
    entries = journal_search(service=name, lines=50)
    likely = None
    remediation = None
    if not status.active:
        likely = "Service is not active"
        remediation = f"Inspect journal logs and run systemctl status {name}; restart if appropriate after root cause."
    if any("permission denied" in e.message.lower() for e in entries):
        likely = "Permission denied errors detected"
        remediation = "Check file permissions and service user configuration."
    return ServiceFailureDiagnostics(
        service=name,
        status=status,
        recent_failures=entries[-20:],
        likely_cause=likely,
        recommended_remediation=remediation,
    )
