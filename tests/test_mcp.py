import io
import json

import pytest

from infrakit.mcp_server import TOOLS, McpServer


@pytest.fixture
def server(kit):
    return McpServer(kit)


def rpc(server, method, params=None, mid=1):
    return server.handle({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})


def call(server, name, **args):
    res = rpc(server, "tools/call", {"name": name, "arguments": args})["result"]
    return res, res["content"][0]["text"]


def test_initialize_and_list(server):
    init = rpc(server, "initialize", {"protocolVersion": "2024-11-05"})["result"]
    assert init["serverInfo"]["name"] == "infrakit" and "tools" in init["capabilities"]
    names = [t["name"] for t in rpc(server, "tools/list")["result"]["tools"]]
    assert names == ["list_modules", "plan", "apply", "status", "destroy"] == [t["name"] for t in TOOLS]


def test_notification_gets_no_reply(server):
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_unknown_method(server):
    assert rpc(server, "nope")["error"]["code"] == -32601


def test_list_modules_tool(server):
    res, text = call(server, "list_modules")
    assert "isError" not in res and "static_site" in text


def test_plan_tool(server, tf_dir):
    res, text = call(server, "plan", path=str(tf_dir))
    assert "isError" not in res and json.loads(text)["summary"]["counts"]["create"] == 1


@pytest.mark.parametrize("tool", ["apply", "destroy"])
def test_confirm_required(server, runner, tf_dir, tool):
    for extra in ({}, {"confirm": False}, {"confirm": "true"}):
        res, text = call(server, tool, path=str(tf_dir), **extra)
        assert res["isError"] is True and "confirm=true" in text
    assert runner.calls == []
    res, _ = call(server, tool, path=str(tf_dir), confirm=True)
    assert "isError" not in res and runner.calls


def test_status_tool_and_dry_run(server, runner, tf_dir):
    res, text = call(server, "status", path=str(tf_dir))
    assert json.loads(text)["summary"]["count"] == 2
    runner.calls.clear()
    res, text = call(server, "apply", path=str(tf_dir), confirm=True, dry_run=True)
    assert json.loads(text)["dry_run"] is True and runner.calls == []


def test_bad_arguments(server):
    assert call(server, "plan")[0]["isError"] is True
    assert call(server, "teleport", path="x")[0]["isError"] is True


def test_stdio_loop(server):
    stdin = io.StringIO(
        '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n'
        "garbage\n"
        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
        '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
    )
    out = io.StringIO()
    server.serve(stdin, out)
    lines = [json.loads(ln) for ln in out.getvalue().splitlines()]
    assert [m.get("id") for m in lines] == [1, None, 2]
    assert lines[1]["error"]["code"] == -32700
