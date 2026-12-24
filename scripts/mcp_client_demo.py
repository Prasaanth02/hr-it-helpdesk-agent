"""Minimal MCP client demo: spawns the MCP server over stdio and calls a tool.

Usage: python scripts/mcp_client_demo.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

proc = subprocess.Popen([sys.executable, "-m", "app.mcp_server"], cwd=ROOT,
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)


def rpc(payload):
    proc.stdin.write(json.dumps(payload) + "\n")
    proc.stdin.flush()
    if "id" not in payload:
        return None
    return json.loads(proc.stdout.readline())


print(rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
           "params": {"protocolVersion": "2024-11-05"}}))
rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})
print(rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))
print(rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
           "params": {"name": "get_leave_balance",
                      "arguments": {"employee_id": "E102"}}}))
proc.terminate()
