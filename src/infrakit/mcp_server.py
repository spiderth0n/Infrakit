"""Minimal MCP server over stdio (newline-delimited JSON-RPC 2.0)."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from . import __version__
from .core import ConfirmationRequired, Infrakit, InfrakitError, list_modules

PROTOCOL_VERSION = "2024-11-05"

_PATH = {"type": "string", "description": "Directory containing .tf files (for example examples/aws)."}
_VARS = {
    "type": "object",
    "description": "Input variables passed as -var key=value.",
    "additionalProperties": True,
}
_DRY = {"type": "boolean", "description": "Only show the commands that would run.", "default": False}
_CONFIRM = {
    "type": "boolean",
    "description": "Must be true to proceed. This changes real infrastructure.",
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_modules",
        "description": "List the reusable Infrakit modules (static_site, vm_web, dns, postgres) and their variables.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "plan",
        "description": "Run init and plan in a directory and return a summary of resource changes. Never changes infrastructure.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": _PATH, "vars": _VARS, "dry_run": _DRY},
            "required": ["path"],
        },
    },
    {
        "name": "apply",
        "description": "Apply the configuration. Requires confirm=true.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": _PATH, "confirm": _CONFIRM, "vars": _VARS, "dry_run": _DRY},
            "required": ["path", "confirm"],
        },
    },
    {
        "name": "status",
        "description": "Show the resources currently tracked in the state of a directory.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": _PATH, "dry_run": _DRY},
            "required": ["path"],
        },
    },
    {
        "name": "destroy",
        "description": "Destroy all resources in a directory. Requires confirm=true.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": _PATH, "confirm": _CONFIRM, "vars": _VARS, "dry_run": _DRY},
            "required": ["path", "confirm"],
        },
    },
]


class McpServer:
    def __init__(self, kit: Infrakit | None = None) -> None:
        self.kit = kit or Infrakit()

    def call_tool(self, name: str, args: dict[str, Any]) -> Any:
        dry = bool(args.get("dry_run", False))
        if name == "list_modules":
            return {"modules": list_modules()}
        if name not in {"plan", "apply", "status", "destroy"}:
            raise InfrakitError(f"unknown tool: {name}")
        path = args.get("path")
        if not isinstance(path, str) or not path:
            raise InfrakitError("'path' is required")
        variables = args.get("vars")
        if variables is not None and not isinstance(variables, dict):
            raise InfrakitError("'vars' must be an object")
        if name == "plan":
            return self.kit.plan(path, variables, dry_run=dry)
        if name == "status":
            return self.kit.status(path, dry_run=dry)
        confirm = args.get("confirm")
        if confirm is not True:
            raise ConfirmationRequired(f"{name} requires confirm=true (got {confirm!r})")
        fn = self.kit.apply if name == "apply" else self.kit.destroy
        return fn(path, confirm=True, variables=variables, dry_run=dry)

    def handle(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        mid = msg.get("id")
        if mid is None:  # notification: never answer
            return None

        def ok(result: Any) -> dict[str, Any]:
            return {"jsonrpc": "2.0", "id": mid, "result": result}

        def err(code: int, message: str) -> dict[str, Any]:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}

        params = msg.get("params") or {}
        if method == "initialize":
            return ok(
                {
                    "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "infrakit", "version": __version__},
                }
            )
        if method == "ping":
            return ok({})
        if method == "tools/list":
            return ok({"tools": TOOLS})
        if method == "tools/call":
            name = params.get("name", "")
            try:
                data = self.call_tool(name, params.get("arguments") or {})
                return ok({"content": [{"type": "text", "text": json.dumps(data, indent=2)}]})
            except InfrakitError as exc:
                return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
        return err(-32601, f"method not found: {method}")

    def serve(self, stdin: TextIO, stdout: TextIO) -> None:
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                if not isinstance(msg, dict):
                    raise ValueError("not an object")
            except ValueError:
                reply: dict[str, Any] | None = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "parse error"},
                }
            else:
                reply = self.handle(msg)
            if reply is not None:
                stdout.write(json.dumps(reply) + "\n")
                stdout.flush()


def main() -> None:
    McpServer().serve(sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
