import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from infrakit import cli
from infrakit.core import repo_root
from infrakit.server import make_server

ROOT = repo_root()


def test_cli_plan_dry_run(capsys, kit, tf_dir):
    assert cli.run(["plan", str(tf_dir), "--dry-run", "--var", "offline_plan=true"], kit=kit) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["dry_run"] and "offline_plan=true" in out["commands"][1]


def test_cli_apply_needs_yes_when_not_interactive(capsys, kit, runner, tf_dir):
    assert cli.run(["apply", str(tf_dir)], kit=kit) == 2
    assert "--yes" in capsys.readouterr().err and runner.calls == []
    assert cli.run(["apply", str(tf_dir), "--yes"], kit=kit) == 0
    assert any(c[1] == "apply" for c in runner.calls)


def test_cli_destroy_dry_run_and_status(capsys, kit, runner, tf_dir):
    assert cli.run(["destroy", str(tf_dir), "--dry-run"], kit=kit) == 0
    assert runner.calls == []
    assert cli.run(["status", str(tf_dir)], kit=kit) == 0
    assert "\"count\": 2" in capsys.readouterr().out


def test_cli_modules(capsys):
    assert cli.run(["modules"]) == 0
    assert "static_site" in capsys.readouterr().out


def test_cli_bad_path(capsys, kit):
    assert cli.run(["plan", "/nonexistent-dir"], kit=kit) == 2


def test_example_aws_uses_all_modules():
    text = (ROOT / "examples/aws/main.tf").read_text()
    for m in ("static_site", "vm_web", "dns", "postgres"):
        assert f"modules/{m}" in text
    assert (ROOT / "examples/docker-compose/docker-compose.yml").is_file()


def test_pwa_files_present_and_valid():
    web = ROOT / "web"
    manifest = json.loads((web / "manifest.webmanifest").read_text())
    assert manifest["display"] == "standalone" and manifest["start_url"]
    for icon in manifest["icons"]:
        assert (web / icon["src"]).is_file()
    html = (web / "index.html").read_text()
    assert 'name="viewport"' in html and "manifest.webmanifest" in html
    assert "serviceWorker" in (web / "app.js").read_text()
    assert "caches" in (web / "sw.js").read_text()
    for sample in ("sample-plan.json", "sample-state.json"):
        json.loads((web / sample).read_text())


def test_dashboard_server_serves_ui_and_data(tmp_path):
    (tmp_path / ".infrakit").mkdir()
    (tmp_path / ".infrakit" / "plan.json").write_text('{"resource_changes": []}')
    httpd = make_server(0, tmp_path)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        assert b"Infrakit" in urllib.request.urlopen(base + "/").read()
        assert json.loads(urllib.request.urlopen(base + "/data/plan.json").read()) == {
            "resource_changes": []
        }
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(base + "/data/state.json")
        assert exc.value.code == 404
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_replin_manifest_matches_mcp_tools():
    from infrakit.mcp_server import TOOLS

    m = json.loads(Path(ROOT / "replin/sample-manifest.json").read_text())
    assert [t["name"] for t in m["tools"]] == [t["name"] for t in TOOLS]
