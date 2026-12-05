"""Registry surface tests: exactly 47 unique tools with annotations and output schemas."""

from __future__ import annotations

from fastmcp import Client

from spectre_mcp.server import mcp

EXPECTED_NAMES = {
    # 26 infra tools
    "host_cpu_memory",
    "host_disk_usage",
    "host_os_info",
    "host_network_interfaces",
    "docker_daemon_health",
    "docker_containers",
    "docker_container_health",
    "docker_container_inspect",
    "docker_container_logs",
    "docker_images",
    "docker_volumes",
    "service_status",
    "journal_search",
    "service_failure_diagnostics",
    "listening_ports",
    "firewall_status",
    "ssh_config_audit",
    "tls_cert_expiry",
    "security_baseline",
    "backup_status",
    "backup_age",
    "backup_destination_verification",
    "restic_status",
    "incident_diagnose",
    "backup_audit",
    "infrastructure_report",
    # 21 suite tools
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
}

SUITE_READ_ONLY = {
    "spectre_status",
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
}

SUITE_MUTATING = {
    "spectre_action_run",
    "spectre_workflow_run",
    "spectre_config_set",
    "spectre_schedule_add",
    "spectre_schedule_remove",
}


async def test_registry_lists_exactly_47_unique_tools() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
    names = [t.name for t in tools]
    assert len(names) == 47, f"expected 47 tools, got {len(names)}: {sorted(names)}"
    assert set(names) == EXPECTED_NAMES, f"missing: {EXPECTED_NAMES - set(names)}, extra: {set(names) - EXPECTED_NAMES}"


async def test_all_tools_have_output_schemas() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
    for tool in tools:
        schema = tool.output_schema
        assert schema is not None, f"{tool.name} has no output schema"
        assert schema.get("type") == "object", f"{tool.name} output schema is not an object"
        assert schema.get("properties"), f"{tool.name} output schema has no properties"
        assert "ok" in schema["properties"], f"{tool.name} output schema lacks ok property"


async def test_all_tools_have_annotations() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
    for tool in tools:
        assert tool.annotations is not None, f"{tool.name} has no annotations"
        assert tool.annotations.read_only_hint is not None, f"{tool.name} lacks read_only_hint"


async def test_suite_read_tools_are_read_only() -> None:
    async with Client(mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
    for name in SUITE_READ_ONLY:
        assert tools[name].annotations.read_only_hint is True, f"{name} must be read_only"


async def test_suite_act_tools_are_not_read_only() -> None:
    async with Client(mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
    for name in SUITE_MUTATING:
        assert tools[name].annotations.read_only_hint is False, f"{name} must not be read_only"
    assert tools["spectre_health"].annotations.read_only_hint is False


async def test_all_tools_have_descriptions() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
    for tool in tools:
        assert tool.description, f"{tool.name} has no description"