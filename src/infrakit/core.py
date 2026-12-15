"""Core actions: shell out to OpenTofu (preferred) or Terraform. Everything supports dry-run."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .summary import summarize_plan, summarize_state

STATE_DIR = ".infrakit"
VAR_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# A runner takes (command, cwd) and returns (returncode, stdout, stderr). Tests inject a fake one.
Runner = Callable[[list[str], Path], tuple[int, str, str]]


class InfrakitError(Exception):
    """A user-facing error (bad path, missing binary, failed command, missing confirmation)."""


class ConfirmationRequired(InfrakitError):
    """apply/destroy were called without explicit confirmation."""


def default_runner(cmd: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=3600, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def repo_root() -> Path:
    """Directory holding modules/ (INFRAKIT_HOME, or searched upward from this file)."""
    env = os.environ.get("INFRAKIT_HOME")
    if env:
        return Path(env).resolve()
    for parent in Path(__file__).resolve().parents:
        if (parent / "modules").is_dir():
            return parent
    return Path.cwd()


def find_binary() -> str | None:
    """INFRAKIT_BIN, then tofu, then terraform."""
    override = os.environ.get("INFRAKIT_BIN")
    if override:
        return override
    return shutil.which("tofu") or shutil.which("terraform")


def _first_comment_line(readme: Path) -> str:
    if not readme.exists():
        return ""
    lines = [ln.strip() for ln in readme.read_text(encoding="utf-8").splitlines()]
    body = [ln for ln in lines if ln and not ln.startswith("#") and not ln.startswith("|")]
    return body[0] if body else ""


def _variables(module_dir: Path) -> list[dict[str, Any]]:
    text = (module_dir / "variables.tf").read_text(encoding="utf-8") if (
        module_dir / "variables.tf"
    ).exists() else ""
    out = []
    for m in re.finditer(r'variable\s+"([^"]+)"\s*\{(.*?)^\}', text, re.S | re.M):
        body = m.group(2)
        desc = re.search(r'description\s*=\s*"([^"]*)"', body)
        out.append(
            {
                "name": m.group(1),
                "description": desc.group(1) if desc else "",
                "required": not re.search(r"^\s*default\s*=", body, re.M),
            }
        )
    return out


def list_modules(root: Path | None = None) -> list[dict[str, Any]]:
    base = (root or repo_root()) / "modules"
    mods = []
    if base.is_dir():
        for d in sorted(p for p in base.iterdir() if p.is_dir() and any(p.glob("*.tf"))):
            mods.append(
                {
                    "name": d.name,
                    "path": str(d),
                    "description": _first_comment_line(d / "README.md"),
                    "variables": _variables(d),
                }
            )
    return mods


class Infrakit:
    def __init__(
        self,
        binary: str | None = None,
        runner: Runner | None = None,
        allowed_roots: list[Path] | None = None,
    ) -> None:
        self.binary = binary or find_binary()
        self.runner = runner or default_runner
        env_work = os.environ.get("INFRAKIT_WORKDIR")
        self.allowed_roots = [
            p.resolve()
            for p in (allowed_roots or [Path(env_work) if env_work else Path.cwd(), repo_root()])
        ]

    # ----- helpers
    def resolve_dir(self, path: str | Path) -> Path:
        p = Path(path).expanduser().resolve()
        if not p.is_dir() or not any(p.glob("*.tf")):
            raise InfrakitError(f"{path} is not a directory containing .tf files")
        if not any(p == r or r in p.parents for r in self.allowed_roots):
            raise InfrakitError(f"{path} is outside the allowed directories")
        return p

    @staticmethod
    def _var_args(variables: dict[str, Any] | None) -> list[str]:
        args: list[str] = []
        for key, value in (variables or {}).items():
            if not VAR_NAME.match(key):
                raise InfrakitError(f"invalid variable name: {key!r}")
            rendered = value if isinstance(value, str) else json.dumps(value)
            if isinstance(value, bool):
                rendered = "true" if value else "false"
            args += ["-var", f"{key}={rendered}"]
        return args

    def _exec(self, cmd: list[str], cwd: Path, *, check: bool = True) -> tuple[int, str, str]:
        rc, out, err = self.runner(cmd, cwd)
        if check and rc != 0:
            tail = (err or out).strip()[-1500:]
            raise InfrakitError(f"{' '.join(cmd[:2])} failed (exit {rc}): {tail}")
        return rc, out, err

    def _bin(self, dry_run: bool) -> str:
        if self.binary:
            return self.binary
        if dry_run:
            return "tofu"
        raise InfrakitError("neither 'tofu' nor 'terraform' found on PATH (set INFRAKIT_BIN or use dry-run)")

    def _run_steps(self, steps: list[list[str]], cwd: Path, dry_run: bool) -> dict[str, Any]:
        result: dict[str, Any] = {"dry_run": dry_run, "directory": str(cwd)}
        result["commands"] = [" ".join(s) for s in steps]
        if dry_run:
            return result
        logs = []
        for step in steps:
            _, out, err = self._exec(step, cwd)
            logs.append((out or err).strip()[-800:])
        result["output_tail"] = logs[-1] if logs else ""
        return result

    # ----- actions
    def plan(
        self,
        path: str | Path,
        variables: dict[str, Any] | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        cwd = self.resolve_dir(path)
        b = self._bin(dry_run)
        planfile = f"{STATE_DIR}/plan.tfplan"
        steps = [
            [b, "init", "-input=false", "-no-color"],
            [b, "plan", "-input=false", "-no-color", f"-out={planfile}", *self._var_args(variables)],
            [b, "show", "-json", planfile],
        ]
        if dry_run:
            return self._run_steps(steps, cwd, True)
        (cwd / STATE_DIR).mkdir(exist_ok=True)
        for step in steps[:2]:
            self._exec(step, cwd)
        _, out, _ = self._exec(steps[2], cwd)
        try:
            plan_json = json.loads(out)
        except json.JSONDecodeError as exc:
            raise InfrakitError(f"could not parse plan JSON: {exc}") from exc
        (cwd / STATE_DIR / "plan.json").write_text(json.dumps(plan_json), encoding="utf-8")
        return {
            "dry_run": False,
            "directory": str(cwd),
            "commands": [" ".join(s) for s in steps],
            "plan_json": str(cwd / STATE_DIR / "plan.json"),
            "summary": summarize_plan(plan_json),
        }

    def apply(
        self,
        path: str | Path,
        confirm: bool = False,
        variables: dict[str, Any] | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        if confirm is not True:
            raise ConfirmationRequired("apply changes real infrastructure: pass confirm=true")
        cwd = self.resolve_dir(path)
        b = self._bin(dry_run)
        steps = [
            [b, "init", "-input=false", "-no-color"],
            [b, "apply", "-input=false", "-no-color", "-auto-approve", *self._var_args(variables)],
        ]
        return self._run_steps(steps, cwd, dry_run)

    def destroy(
        self,
        path: str | Path,
        confirm: bool = False,
        variables: dict[str, Any] | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        if confirm is not True:
            raise ConfirmationRequired("destroy deletes real infrastructure: pass confirm=true")
        cwd = self.resolve_dir(path)
        b = self._bin(dry_run)
        steps = [
            [b, "init", "-input=false", "-no-color"],
            [b, "destroy", "-input=false", "-no-color", "-auto-approve", *self._var_args(variables)],
        ]
        return self._run_steps(steps, cwd, dry_run)

    def status(self, path: str | Path, dry_run: bool = False) -> dict[str, Any]:
        cwd = self.resolve_dir(path)
        b = self._bin(dry_run)
        step = [b, "show", "-json"]
        if dry_run:
            return self._run_steps([step], cwd, True)
        rc, out, err = self._exec(step, cwd, check=False)
        if rc != 0:
            raise InfrakitError(f"{b} show failed (exit {rc}): {(err or out).strip()[-500:]}")
        try:
            state_json = json.loads(out)
        except json.JSONDecodeError as exc:
            raise InfrakitError(f"could not parse state JSON: {exc}") from exc
        (cwd / STATE_DIR).mkdir(exist_ok=True)
        (cwd / STATE_DIR / "state.json").write_text(json.dumps(state_json), encoding="utf-8")
        return {
            "dry_run": False,
            "directory": str(cwd),
            "commands": [" ".join(step)],
            "state_json": str(cwd / STATE_DIR / "state.json"),
            "summary": summarize_state(state_json),
        }
