"""Lightweight HTTP server to view the Quantum FRQI Chaos Lab in any browser."""

from __future__ import annotations

import functools
import http.server
import socket
import socketserver
import sys
import webbrowser
from pathlib import Path


WEB_DIR = Path(__file__).parent / "web"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass


def _is_port_free(port: int) -> bool:
    for host in ("127.0.0.1", "::1"):
        family = socket.AF_INET6 if ":" in host else socket.AF_INET
        try:
            with socket.socket(family, socket.SOCK_STREAM) as s:
                s.settimeout(0.2)
                if s.connect_ex((host, port)) == 0:
                    return False
        except OSError:
            pass
    return True


def serve(port: int = 8765, open_browser: bool = False) -> None:
    handler = functools.partial(QuietHandler, directory=str(WEB_DIR))
    socketserver.TCPServer.allow_reuse_address = True
    for candidate in range(port, port + 20):
        if not _is_port_free(candidate):
            continue
        try:
            with socketserver.TCPServer(("127.0.0.1", candidate), handler) as httpd:
                url = f"http://127.0.0.1:{candidate}/"
                print(f"Quantum FRQI Chaos Lab serving at {url} (Ctrl+C to stop)")
                sys.stdout.flush()
                if open_browser:
                    webbrowser.open(url)
                httpd.serve_forever()
                return
        except OSError:
            continue
    raise RuntimeError(f"Could not bind any port in {port}..{port + 19}")


if __name__ == "__main__":
    open_flag = "--open" in sys.argv
    serve(port=8765, open_browser=open_flag)
