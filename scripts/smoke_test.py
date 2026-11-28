#!/usr/bin/env python3
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastmcp import Client

from spectre_mcp.server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print(f"Tools: {len(tools)}")
        for t in tools:
            print(" -", t.name)
        # call a few safe tools
        res = await client.call_tool("host_os_info", {})
        print("host_os_info:", res.data if hasattr(res, "data") else res)
        res = await client.call_tool("host_cpu_memory", {})
        print("host_cpu_memory ok")
        res = await client.call_tool("security_baseline", {})
        print("security_baseline ok")
    print("SMOKE TEST PASSED")


if __name__ == "__main__":
    asyncio.run(main())
