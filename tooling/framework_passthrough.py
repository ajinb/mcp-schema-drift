"""What two agent frameworks hand to the model when a server's schemas were emptied.

Needs a local install of the affected release; pass its binary and an allowed directory.
    uv run -p 3.12 --with openai-agents --with langchain-mcp-adapters --with langchain-core \\
        python tooling/framework_passthrough.py <mcp-server-filesystem binary> <dir>
Versions on 2026-12-15: openai-agents 0.27.0, langchain-mcp-adapters 0.3.2, mcp 1.30.0.
"""
import asyncio, json, sys
P = {"command": sys.argv[1], "args": [sys.argv[2]]}

async def openai_agents():
    from agents.mcp import MCPServerStdio, MCPUtil
    async with MCPServerStdio(params=P, client_session_timeout_seconds=30) as s:
        tools = await s.list_tools()
        print("openai-agents", len(tools), json.dumps(MCPUtil.to_function_tool(tools[0], s, False).params_json_schema))

async def langchain():
    from langchain_mcp_adapters.client import MultiServerMCPClient
    from langchain_core.utils.function_calling import convert_to_openai_tool
    tools = await MultiServerMCPClient({"fs": {**P, "transport": "stdio"}}).get_tools()
    print("langchain-mcp-adapters", len(tools), json.dumps(convert_to_openai_tool(tools[0])["function"]["parameters"]))

for f in (openai_agents, langchain): asyncio.run(f())
