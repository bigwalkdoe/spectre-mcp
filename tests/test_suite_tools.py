"""Tests for the suite-backed tool surface in `spectre-mcp`."""

from __future__ import annotations

import pytest
from fastmcp import Client

from spectre_mcp.clients.suite_api import SuiteApiUnavailableError
from spectre_mcp.server import mcp
from spectre_mcp.tools import suite as suite_tools


async def test_registry_lists_47_tools() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
    names = [t.name for t in tools]
    assert len(tools) == 47
    assert len(set(names)) == 47
    for required in (
        "spectre_status",
        "spectre_health",
        "spectre_actions_list",
        "spectre_action_show",
        "spectre_actions_verify",
        "spectre_runs",
        "spectre_workflows_list",
        "spectre_workflow_history",
        "spectre_events",
        "spectre_reports_list",
        "spectre_report_get",
        "spectre_security_summary",
        "spectre_config_show",
        "spectre_config_get",
        "spectre_schedule_list",
        "spectre_version",
        "spectre_action_run",
        "spectre_workflow_run",
        "spectre_config_set",
        "spectre_schedule_add",
        "spectre_schedule_remove",
    ):
        assert required in names, f"missing suite tool: {required}"


async def test_spectre_health_not_read_only() -> None:
    async with Client(mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
    assert tools["spectre_health"].annotations.read_only_hint is False
    assert tools["spectre_status"].annotations.read_only_hint is True


async def test_spectre_action_run_preview_without_confirm() -> None:
    class FakeClient:
        async def action_show(self, job: str) -> dict:
            return {"ok": True, "job": job, "mutates": True, "sudo": True, "summary": "deploy monitoring", "group": "deploy-monitoring"}

        async def action_run(self, **kwargs: object) -> dict:
            raise AssertionError("preview must not execute")

    import spectre_mcp.tools.suite as mod

    original = mod._client
    mod._client = FakeClient()  # type: ignore[assignment]
    try:
        result = await suite_tools.spectre_action_run(job="deploy-monitoring", confirm=False)
    finally:
        mod._client = original  # type: ignore[assignment]
    assert result["status"] == "confirmation_required"
    assert result["ok"] is False
    assert "gates" in result


async def test_spectre_action_run_refused_when_mutations_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeClient:
        async def action_show(self, job: str) -> dict:
            return {"ok": True, "job": job, "mutates": True, "sudo": False, "summary": "x", "group": "g"}

    import spectre_mcp.tools.suite as mod

    monkeypatch.setattr(mod, "allow_mutations", lambda: False)
    original = mod._client
    mod._client = FakeClient()  # type: ignore[assignment]
    try:
        result = await suite_tools.spectre_action_run(job="some-job", confirm=True)
    finally:
        mod._client = original  # type: ignore[assignment]
    assert result["status"] == "refused"


async def test_unconfigured_client_returns_suite_unavailable() -> None:
    async def boom(**kwargs: object) -> dict:
        raise SuiteApiUnavailableError("suite api unreachable")

    import spectre_mcp.tools.suite as mod

    original = mod._client
    mod._client = type("C", (), {"version": staticmethod(boom)})()  # type: ignore[assignment]
    try:
        result = await suite_tools.spectre_version()
    finally:
        mod._client = original  # type: ignore[assignment]
    assert result["ok"] is False
    assert result["status"] == "suite_unavailable"
