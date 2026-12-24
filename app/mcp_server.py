"""MCP server (stdio, JSON-RPC 2.0) exposing employee tools backed by Postgres/SQLite.

Implements the MCP handshake (initialize), tools/list and tools/call so any
MCP client (Claude Desktop, Cursor, the bundled scripts/mcp_client_demo.py)
can connect. Run:  python -m app.mcp_server
"""
import json
import sys

from .db import EmployeeDB
from .tools import TOOLS, call_tool

db = EmployeeDB()


def handle(request: dict):
    method, req_id = request.get("method"), request.get("id")
    params = request.get("params") or {}
    if method == "initialize":
        result = {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "hr-it-helpdesk-mcp", "version": "1.0.0"},
        }
    elif method == "notifications/initialized":
        return None
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        output = call_tool(db, params.get("name", ""), params.get("arguments") or {})
        result = {"content": [{"type": "text", "text": json.dumps(output)}],
                  "isError": "error" in output}
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            response = handle(json.loads(line))
        except Exception as exc:  # keep server alive on bad input
            response = {"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": str(exc)}}
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
