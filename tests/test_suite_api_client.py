"""Tests for the Spectre suite API client and act policy."""

from __future__ import annotations

import httpx
import pytest

from spectre_mcp.clients.suite_api import SuiteApiClient, SuiteApiError, SuiteApiTooOldError, SuiteApiUnavailableError
from spectre_mcp.security.suite_policy import evaluate


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/version":
        return httpx.Response(200, json={"version": "1.1.1", "api": "0.3.0", "python": "3.12.16", "platform": "Linux 6.1"})
    if request.url.path == "/api/monitoring/health":
        return httpx.Response(200, json={"ok": True, "metrics": {"collect-metrics": {}}, "thresholds": {"check-thresholds": {}}})
    return httpx.Response(404, json={"detail": "not found"})


def _client() -> SuiteApiClient:
    return SuiteApiClient(base_url="http://suite.test", api_key="test-key", transport=httpx.MockTransport(_handler))


async def test_client_get_returns_parsed_json() -> None:
    client = _client()
    try:
        data = await client.get("/api/monitoring/health")
        assert data["ok"] is True
        assert data["metrics"]["collect-metrics"] == {}
    finally:
        await client.aclose()


async def test_client_version_current_passes() -> None:
    client = _client()
    try:
        data = await client.version()
        assert data["version"] == "1.1.1"
    finally:
        await client.aclose()


async def test_client_version_below_surface_raises() -> None:
    def old_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"version": "1.0.0", "api": "0.2.0", "python": "3.12.16", "platform": "Linux 6.1"})

    client = SuiteApiClient(base_url="http://suite.test", api_key="test-key", transport=httpx.MockTransport(old_handler))
    try:
        with pytest.raises(SuiteApiTooOldError):
            await client.version()
    finally:
        await client.aclose()


async def test_client_unavailable_raises() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("suite api unreachable")

    client = SuiteApiClient(base_url="http://suite.test", api_key="test-key", transport=httpx.MockTransport(boom))
    try:
        with pytest.raises(SuiteApiUnavailableError):
            await client.get("/api/health")
    finally:
        await client.aclose()


async def test_client_maps_http_status_error() -> None:
    def not_found(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"detail": "Not found"})

    client = SuiteApiClient(base_url="http://suite.test", api_key="test-key", transport=httpx.MockTransport(not_found))
    try:
        with pytest.raises(SuiteApiError):
            await client.get("/api/does-not-exist")
    finally:
        await client.aclose()


async def test_client_mutation_methods_use_suite_routes() -> None:
    seen: list[tuple[str, str, dict[str, str]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, dict(request.url.params)))
        return httpx.Response(200, json={"ok": True})

    client = SuiteApiClient(base_url="http://suite.test", api_key="test-key", transport=httpx.MockTransport(handler))
    try:
        await client.config_set(key="log_level", value="DEBUG", profile="default", confirm=True)
        await client.schedule_add(name="nightly", schedule="0 3 * * *", workflow="backup", confirm=True)
        await client.schedule_remove(name="nightly", confirm=True)
        await client.workflow_run(name="backup", confirm=True)
    finally:
        await client.aclose()
    assert seen == [
        ("PUT", "/api/config/log_level", {"value": "DEBUG", "profile": "default"}),
        ("POST", "/api/schedule", {"name": "nightly", "schedule": "0 3 * * *", "workflow": "backup"}),
        ("DELETE", "/api/schedule/nightly", {}),
        ("POST", "/api/workflows/backup", {}),
    ]
