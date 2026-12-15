import json
from pathlib import Path

import pytest

from infrakit.core import Infrakit

PLAN = {
    "format_version": "1.2",
    "resource_changes": [
        {"address": "aws_s3_bucket.a", "type": "aws_s3_bucket", "name": "a",
         "change": {"actions": ["create"]}},
        {"address": "module.web.aws_instance.web", "type": "aws_instance", "name": "web",
         "module_address": "module.web", "change": {"actions": ["delete", "create"]}},
        {"address": "aws_route53_record.x", "type": "aws_route53_record", "name": "x",
         "change": {"actions": ["no-op"]}},
    ],
    "output_changes": {"site_url": {}},
}
STATE = {
    "format_version": "1.0",
    "values": {
        "outputs": {"ip": {}},
        "root_module": {
            "resources": [{"address": "aws_s3_bucket.a", "mode": "managed", "type": "aws_s3_bucket",
                           "name": "a", "provider_name": "aws"}],
            "child_modules": [{"address": "module.web", "resources": [
                {"address": "module.web.aws_instance.web", "mode": "managed",
                 "type": "aws_instance", "name": "web", "provider_name": "aws"}]}],
        },
    },
}


class FakeRunner:
    """Records commands and answers like tofu would; no binary, no cloud."""

    def __init__(self, rc: int = 0):
        self.calls: list[list[str]] = []
        self.rc = rc

    def __call__(self, cmd: list[str], cwd: Path):
        self.calls.append(cmd)
        if self.rc:
            return self.rc, "", "boom"
        if cmd[1] == "show" and len(cmd) > 3:
            return 0, json.dumps(PLAN), ""
        if cmd[1] == "show":
            return 0, json.dumps(STATE), ""
        return 0, "ok", ""


@pytest.fixture
def tf_dir(tmp_path):
    d = tmp_path / "stack"
    d.mkdir()
    (d / "main.tf").write_text('output "x" { value = 1 }\n')
    return d


@pytest.fixture
def runner():
    return FakeRunner()


@pytest.fixture
def kit(runner, tf_dir):
    return Infrakit(binary="tofu", runner=runner, allowed_roots=[tf_dir.parent])
