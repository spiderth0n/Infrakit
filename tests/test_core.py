import json

import pytest

from infrakit.core import ConfirmationRequired, Infrakit, InfrakitError, find_binary, list_modules
from infrakit.summary import classify, summarize_plan, summarize_state

from .conftest import PLAN, STATE


def test_classify():
    assert classify(["delete", "create"]) == "replace"
    assert classify(["create"]) == "create"
    assert classify([]) == "no-op"


def test_summaries():
    p = summarize_plan(PLAN)
    assert p["counts"]["create"] == 1 and p["counts"]["replace"] == 1 and p["counts"]["no-op"] == 1
    assert p["outputs"] == ["site_url"]
    s = summarize_state(STATE)
    assert s["count"] == 2


def test_plan_runs_init_plan_show_and_writes_json(kit, runner, tf_dir):
    out = kit.plan(tf_dir, {"offline_plan": True, "region": "eu-west-1"})
    assert [c[1] for c in runner.calls] == ["init", "plan", "show"]
    assert "offline_plan=true" in runner.calls[1]
    assert "region=eu-west-1" in runner.calls[1]
    assert out["summary"]["counts"]["create"] == 1
    saved = json.loads((tf_dir / ".infrakit" / "plan.json").read_text())
    assert saved["format_version"] == "1.2"


def test_plan_dry_run_runs_nothing(kit, runner, tf_dir):
    out = kit.plan(tf_dir, dry_run=True)
    assert runner.calls == [] and out["dry_run"] is True and len(out["commands"]) == 3


def test_apply_and_destroy_require_confirm(kit, runner, tf_dir):
    with pytest.raises(ConfirmationRequired):
        kit.apply(tf_dir)
    with pytest.raises(ConfirmationRequired):
        kit.destroy(tf_dir, confirm="yes")  # truthy but not exactly True
    assert runner.calls == []


def test_apply_and_destroy_with_confirm(kit, runner, tf_dir):
    kit.apply(tf_dir, confirm=True)
    kit.destroy(tf_dir, confirm=True)
    assert [c[1] for c in runner.calls] == ["init", "apply", "init", "destroy"]
    assert "-auto-approve" in runner.calls[1]


def test_status_summarises_state(kit, tf_dir):
    out = kit.status(tf_dir)
    assert out["summary"]["count"] == 2
    assert (tf_dir / ".infrakit" / "state.json").is_file()


def test_failure_is_reported(tf_dir):
    from .conftest import FakeRunner

    kit = Infrakit(binary="tofu", runner=FakeRunner(rc=1), allowed_roots=[tf_dir.parent])
    with pytest.raises(InfrakitError, match="exit 1"):
        kit.plan(tf_dir)


def test_missing_binary(tf_dir, monkeypatch):
    monkeypatch.delenv("INFRAKIT_BIN", raising=False)
    monkeypatch.setattr("shutil.which", lambda _: None)
    assert find_binary() is None
    kit = Infrakit(runner=lambda *a: (0, "", ""), allowed_roots=[tf_dir.parent])
    with pytest.raises(InfrakitError, match="neither"):
        kit.plan(tf_dir)
    assert kit.plan(tf_dir, dry_run=True)["dry_run"] is True  # dry-run needs no binary


def test_path_validation(kit, tmp_path):
    with pytest.raises(InfrakitError):
        kit.plan(tmp_path / "missing")
    other = tmp_path.parent / "elsewhere"
    other.mkdir(exist_ok=True)
    (other / "main.tf").write_text("")
    with pytest.raises(InfrakitError, match="outside"):
        kit.plan(other)


def test_bad_variable_name(kit, tf_dir):
    with pytest.raises(InfrakitError):
        kit.plan(tf_dir, {"bad name; rm": "x"})


def test_list_modules_finds_the_four_modules():
    names = {m["name"] for m in list_modules()}
    assert {"static_site", "vm_web", "dns", "postgres"} <= names
    pg = next(m for m in list_modules() if m["name"] == "postgres")
    assert any(v["name"] == "name" and v["required"] for v in pg["variables"])
    assert any(v["name"] == "engine_version" and not v["required"] for v in pg["variables"])
