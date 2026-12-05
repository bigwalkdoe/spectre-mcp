"""Spectre suite-backed tools: thin MCP layer over the suite API client."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from spectre_mcp.clients.suite_api import SuiteApiClient, SuiteApiError, SuiteApiUnavailableError, resolve_api_key
from spectre_mcp.config import settings
from spectre_mcp.security.suite_policy import allow_mutations, allow_sudo, evaluate, is_root

_client: SuiteApiClient | None = None


def set_suite_client(client: SuiteApiClient | None) -> None:
    """Inject the suite API client (tests) or clear it (use settings-backed default)."""
    global _client
    _client = client


def _get_client() -> SuiteApiClient:
    global _client
    if _client is None:
        _client = SuiteApiClient(
            base_url=settings.api_url,
            api_key=resolve_api_key(settings.api_key, settings.api_key_file),
            connect_timeout_seconds=float(settings.api_connect_timeout_seconds),
        )
    return _client


async def _guarded(call: Callable[[], Awaitable[dict[str, Any]]]) -> dict[str, Any]:
    try:
        return dict(await call())
    except SuiteApiUnavailableError as exc:
        return {"ok": False, "status": "suite_unavailable", "reason": str(exc)}
    except SuiteApiError as exc:
        return {"ok": False, "status": "error", "reason": str(exc)}


# --------------------------------------------------------------------- reads


async def spectre_status(agent: str | None = None) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.status(agent=agent)

    return await _guarded(_run)


async def spectre_health() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.health()

    return await _guarded(_run)


async def spectre_actions_list(group: str | None = None, include_runs: bool = True) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.actions_list(group=group, include_runs=include_runs)

    return await _guarded(_run)


async def spectre_action_show(job: str) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.action_show(job)

    return await _guarded(_run)


async def spectre_actions_verify() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.actions_verify()

    return await _guarded(_run)


async def spectre_runs(limit: int = 20, job: str | None = None) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.runs(limit=limit, job=job)

    return await _guarded(_run)


async def spectre_workflows_list() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.workflows_list()

    return await _guarded(_run)


async def spectre_workflow_history(limit: int = 20, workflow: str | None = None) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.workflow_history(limit=limit, workflow=workflow)

    return await _guarded(_run)


async def spectre_events(event_type: str | None = None, limit: int = 20) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.events(event_type=event_type, limit=limit)

    return await _guarded(_run)


async def spectre_reports_list(report_type: str | None = None, limit: int = 20) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.reports_list(report_type=report_type, limit=limit)

    return await _guarded(_run)


async def spectre_report_get(report_id: int) -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.report_get(report_id=report_id)

    return await _guarded(_run)


async def spectre_security_summary() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.security_summary()

    return await _guarded(_run)


async def spectre_config_show() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.config_show()

    return await _guarded(_run)


async def spectre_config_get(key: str, profile: str = "default") -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.config_get(key=key, profile=profile)

    return await _guarded(_run)


async def spectre_schedule_list() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.schedule_list()

    return await _guarded(_run)


async def spectre_version() -> dict[str, Any]:
    client = _get_client()

    async def _run() -> dict[str, Any]:
        return await client.version()

    return await _guarded(_run)


# ---------------------------------------------------------------------- acts


async def spectre_action_run(job: str, args: list[str] | None = None, confirm: bool = False, timeout_seconds: int | None = None) -> dict[str, Any]:
    client = _get_client()

    async def _meta() -> dict[str, Any]:
        return await client.action_show(job)

    meta = await _guarded(_meta)
    if not meta.get("ok"):
        return meta
    decision = evaluate(
        confirm=confirm,
        mutates=bool(meta.get("mutates")),
        sudo=bool(meta.get("sudo")),
        mutations_enabled=allow_mutations(),
        sudo_enabled=allow_sudo(),
        root=is_root(),
    )
    if decision.status == "confirmation_required":
        preview = dict(meta)
        preview["ok"] = False
        preview["status"] = "confirmation_required"
        preview["gates"] = {"mutations_enabled": allow_mutations(), "sudo_enabled": allow_sudo(), "root": is_root()}
        preview["reason"] = decision.reason
        return preview
    if decision.status == "refused":
        reason = decision.reason or "refused"
        if meta.get("sudo") and not is_root():
            reason = f"{job} needs root, and this process is not root; run: sudo spectre run {job}"
        return {"ok": False, "status": "refused", "job": job, "reason": reason}
    async def _run() -> dict[str, Any]:
        return await client.action_run(job=job, args=args, confirm=True, timeout_seconds=timeout_seconds)
    return await _guarded(_run)


async def spectre_workflow_run(name: str, confirm: bool = False) -> dict[str, Any]:
    client = _get_client()

    async def _defs() -> dict[str, Any]:
        return await client.workflows_list()

    defs = await _guarded(_defs)
    workflow = None
    workflows = defs.get("workflows") if isinstance(defs, dict) else None
    if isinstance(workflows, dict):
        workflow = workflows.get(name)
    decision = evaluate(confirm=confirm, mutates=True, sudo=False, mutations_enabled=allow_mutations(), sudo_enabled=allow_sudo(), root=is_root())
    if decision.status == "confirmation_required":
        return {
            "ok": False,
            "status": "confirmation_required",
            "workflow": name,
            "preview": {"name": name, "description": (workflow or {}).get("description") if workflow else None, "steps": (workflow or {}).get("steps") or []},
            "reason": decision.reason,
            "gates": {"mutations_enabled": allow_mutations()},
        }
    if decision.status == "refused":
        return {"ok": False, "status": "refused", "workflow": name, "reason": decision.reason}
    async def _run() -> dict[str, Any]:
        return await client.workflow_run(name=name, confirm=True)
    return await _guarded(_run)


async def spectre_config_set(key: str, value: str, profile: str = "default", confirm: bool = False) -> dict[str, Any]:
    client = _get_client()
    decision = evaluate(confirm=confirm, mutates=True, sudo=False, mutations_enabled=allow_mutations(), sudo_enabled=allow_sudo(), root=is_root())
    if decision.status == "confirmation_required":
        return {
            "ok": False,
            "status": "confirmation_required",
            "preview": {"key": key, "profile": profile, "value": value},
            "reason": decision.reason,
            "gates": {"mutations_enabled": allow_mutations()},
        }
    if decision.status == "refused":
        return {"ok": False, "status": "refused", "reason": decision.reason}
    async def _run() -> dict[str, Any]:
        return await client.config_set(key=key, value=value, profile=profile, confirm=True)
    return await _guarded(_run)


async def spectre_schedule_add(name: str, schedule: str, workflow: str, confirm: bool = False) -> dict[str, Any]:
    client = _get_client()
    decision = evaluate(confirm=confirm, mutates=True, sudo=False, mutations_enabled=allow_mutations(), sudo_enabled=allow_sudo(), root=is_root())
    if decision.status == "confirmation_required":
        return {
            "ok": False,
            "status": "confirmation_required",
            "preview": {"name": name, "schedule": schedule, "workflow": workflow},
            "reason": decision.reason,
            "gates": {"mutations_enabled": allow_mutations()},
        }
    if decision.status == "refused":
        return {"ok": False, "status": "refused", "reason": decision.reason}
    async def _run() -> dict[str, Any]:
        return await client.schedule_add(name=name, schedule=schedule, workflow=workflow, confirm=True)
    return await _guarded(_run)


async def spectre_schedule_remove(name: str, confirm: bool = False) -> dict[str, Any]:
    client = _get_client()
    decision = evaluate(confirm=confirm, mutates=True, sudo=False, mutations_enabled=allow_mutations(), sudo_enabled=allow_sudo(), root=is_root())
    if decision.status == "confirmation_required":
        return {
            "ok": False,
            "status": "confirmation_required",
            "preview": {"name": name},
            "reason": decision.reason,
            "gates": {"mutations_enabled": allow_mutations()},
        }
    if decision.status == "refused":
        return {"ok": False, "status": "refused", "reason": decision.reason}
    async def _run() -> dict[str, Any]:
        return await client.schedule_remove(name=name, confirm=True)
    return await _guarded(_run)
