import pytest
from fastmcp import Client

from spectre_mcp.server import mcp


@pytest.mark.asyncio
async def test_invalid_tail_rejected():
    async with Client(mcp) as client:
        with pytest.raises(Exception):  # noqa: B017
            await client.call_tool("docker_container_logs", {"identifier": "abc", "tail": 0})


@pytest.mark.asyncio
async def test_invalid_service_name_rejected():
    async with Client(mcp) as client:
        with pytest.raises(Exception):  # noqa: B017
            await client.call_tool("service_status", {"service_name": "bad;rm"})


@pytest.mark.asyncio
async def test_invalid_port_rejected():
    async with Client(mcp) as client:
        with pytest.raises(Exception):  # noqa: B017
            await client.call_tool("tls_cert_expiry", {"host": "example.com", "port": 0})