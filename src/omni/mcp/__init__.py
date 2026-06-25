"""OMNI-as-MCP-Server (peer to OpenClaw).

Exposes OMNI's crypto/robotics/jobs tools via the Model Context Protocol.
OpenClaw (and any other MCP client) can launch OMNI as a stdio child:

    mcp_servers: { omni: { command: "python", args: ["-m","omni","mcp","serve"] } }
"""
