"""infrakit command line: plan / apply / destroy / status, plus modules, dashboard and mcp."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import __version__
from .core import ConfirmationRequired, Infrakit, InfrakitError, find_binary, list_modules


def _parse_vars(items: list[str] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for item in items or []:
        if "=" not in item:
            raise InfrakitError(f"--var expects key=value, got {item!r}")
        key, value = item.split("=", 1)
        if value in ("true", "false"):
            out[key] = value == "true"
        else:
            out[key] = value
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="infrakit", description=__doc__)
    p.add_argument("--version", action="version", version=f"infrakit {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp: argparse.ArgumentParser, *, mutating: bool = False, with_vars: bool = True) -> None:
        sp.add_argument("path", nargs="?", default=".", help="directory with .tf files")
        sp.add_argument("--dry-run", action="store_true", help="print commands, run nothing")
        if with_vars:
            sp.add_argument("--var", action="append", metavar="KEY=VALUE", help="input variable")
        if mutating:
            sp.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")

    common(sub.add_parser("plan", help="init + plan, save plan JSON for the dashboard"))
    common(sub.add_parser("apply", help="apply changes (asks for confirmation)"), mutating=True)
    common(sub.add_parser("destroy", help="destroy everything (asks for confirmation)"), mutating=True)
    common(sub.add_parser("status", help="list resources in state"), with_vars=False)
    sub.add_parser("modules", help="list bundled modules")
    d = sub.add_parser("dashboard", help="serve the PWA dashboard")
    d.add_argument("path", nargs="?", default=None, help="directory whose .infrakit/ data to show")
    d.add_argument("--port", type=int, default=8000)
    d.add_argument("--host", default="127.0.0.1")
    sub.add_parser("mcp", help="run the MCP server on stdio")
    return p


def _confirm(args: argparse.Namespace, verb: str) -> bool:
    if args.yes or args.dry_run:
        return True
    if not sys.stdin.isatty():
        raise ConfirmationRequired(f"{verb} needs --yes when not run interactively")
    answer = input(f"{verb} real infrastructure in {args.path}? type 'yes' to continue: ")
    if answer.strip() != "yes":
        raise ConfirmationRequired("cancelled")
    return True


def _print(data: Any) -> None:
    print(json.dumps(data, indent=2))


def run(argv: list[str] | None = None, kit: Infrakit | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "modules":
            _print(list_modules())
            return 0
        if args.command == "mcp":
            from .mcp_server import main as mcp_main

            mcp_main()
            return 0
        if args.command == "dashboard":
            from pathlib import Path

            from .server import make_server

            data_dir = Path(args.path).resolve() if args.path else None
            httpd = make_server(args.port, data_dir, args.host)
            print(f"Dashboard on http://{args.host}:{args.port}  (Ctrl+C to stop)")
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass
            return 0

        kit = kit or Infrakit()
        if args.command == "plan":
            _print(kit.plan(args.path, _parse_vars(args.var), dry_run=args.dry_run))
        elif args.command == "status":
            _print(kit.status(args.path, dry_run=args.dry_run))
        else:
            confirm = _confirm(args, args.command)
            fn = kit.apply if args.command == "apply" else kit.destroy
            _print(fn(args.path, confirm=confirm, variables=_parse_vars(args.var), dry_run=args.dry_run))
        return 0
    except InfrakitError as exc:
        print(f"infrakit: {exc}", file=sys.stderr)
        return 2


def main() -> None:
    if find_binary() is None:
        print("note: tofu/terraform not found; only --dry-run, modules and dashboard will work", file=sys.stderr)
    sys.exit(run())


if __name__ == "__main__":
    main()
