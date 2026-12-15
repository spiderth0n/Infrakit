"""Tiny static server for the PWA dashboard, plus /data/*.json from a working directory."""

from __future__ import annotations

import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .core import STATE_DIR, repo_root

DATA_FILES = {"/data/plan.json": "plan.json", "/data/state.json": "state.json"}


def web_dir() -> Path:
    return repo_root() / "web"


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, data_dir: Path | None = None, **kwargs) -> None:
        self.data_dir = data_dir
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:  # noqa: N802 (stdlib name)
        route = self.path.split("?", 1)[0]
        if route in DATA_FILES:
            target = self.data_dir / STATE_DIR / DATA_FILES[route] if self.data_dir else None
            if not target or not target.is_file():
                self.send_error(404, "no data yet - run infrakit plan or status")
                return
            body = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


def make_server(port: int, data_dir: Path | None, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    handler = functools.partial(DashboardHandler, directory=str(web_dir()), data_dir=data_dir)
    return ThreadingHTTPServer((host, port), handler)
