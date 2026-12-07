"""Minimal HTTP health check for Render Free keep-alive pings."""

from __future__ import annotations

import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class HealthRequestHandler(BaseHTTPRequestHandler):
    """Return a lightweight health response without logging requests."""

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API.
        if self.path.split("?", 1)[0] != "/health":
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        body = b"ok\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        """Disable request logging; no request contents are needed."""


def start_health_server(port: int | None = None) -> ThreadingHTTPServer:
    """Start a background health server on ``PORT`` (Render/Uppcoder) or 8000."""
    if port is None:
        port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), HealthRequestHandler)
    thread = threading.Thread(
        target=server.serve_forever,
        name="health-server",
        daemon=True,
    )
    thread.start()
    return server


def stop_health_server(server: ThreadingHTTPServer) -> None:
    server.shutdown()
    server.server_close()
