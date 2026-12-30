#!/usr/bin/env python3
"""
AdValorem Starknet Streamable HTTP MCP Server v2.2.0
Exposes all 13 read-only tools from mcp/server.py over Streamable HTTP (POST /mcp)
for ChatGPT Plugin Directory, Claude Connectors, Cursor, and remote MCP clients.
Zero external dependencies (Python 3.10+ stdlib only).

Usage:
  PORT=8787 python3 mcp/http_server.py
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server import TOOLS, call_tool

PROTOCOL_VERSION = "2025-03-26"

# Add explicit OpenAI / MCP tool annotations required by ChatGPT Plugin Directory
ANNOTATED_TOOLS = [
    {
        **t,
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    }
    for t in TOOLS
]

SERVER_CARD = {
    "serverInfo": {
        "name": "advalorem-starknet-mcp",
        "version": "2.2.0",
        "title": "AdValorem Starknet MCP",
        "description": "Live Starknet Mainnet 2.00% STRK & BTC staking pools, validator/delegator leaderboard, Hyperliquid funding scanner, AVNU Paymaster swap quotes, AgentNet, and Civic RWA/UBI vaults.",
        "websiteUrl": "https://starknet.advalorem.io/",
    },
    "transport": {"type": "streamable-http", "endpoint": "/mcp"},
    "authentication": {"required": False},
    "toolsCount": len(ANNOTATED_TOOLS),
}


def handle_rpc(req: dict) -> dict | None:
    rid = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    try:
        if method == "initialize":
            res = {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": "advalorem-starknet-mcp",
                    "version": "2.2.0",
                },
            }
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": ANNOTATED_TOOLS}
        elif method == "tools/call":
            out = call_tool(params["name"], params.get("arguments") or {})
            res = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
        else:
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        if rid is None:
            return None
        return {"jsonrpc": "2.0", "id": rid, "result": res}
    except Exception as exc:
        if rid is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "error": {"code": -32000, "message": str(exc)},
        }


class MCPHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send_json(self, code: int, payload: dict | list | None):
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept, Mcp-Session-Id, Authorization")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(204, None)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/health", "/mcp/health"):
            self._send_json(200, {"ok": True, "server": "advalorem-starknet-mcp", "version": "2.2.0", "tools": len(ANNOTATED_TOOLS)})
        elif path in ("/.well-known/mcp/server-card.json", "/mcp/server-card.json"):
            self._send_json(200, SERVER_CARD)
        elif path == "/mcp":
            self._send_json(200, SERVER_CARD)
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/mcp":
            self._send_json(404, {"error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}})
            return

        if isinstance(payload, list):
            responses = [r for r in (handle_rpc(item) for item in payload) if r is not None]
            self._send_json(200 if responses else 202, responses if responses else None)
            return

        resp = handle_rpc(payload)
        if resp is None:
            self._send_json(202, None)
        else:
            self._send_json(200, resp)

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[advalorem-starknet-mcp] {self.address_string()} - {fmt % args}\n")


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8787"))
    httpd = ThreadingHTTPServer((host, port), MCPHandler)
    sys.stderr.write(f"AdValorem Starknet Streamable HTTP MCP v2.2.0 listening on http://{host}:{port}/mcp\n")
    httpd.serve_forever()
