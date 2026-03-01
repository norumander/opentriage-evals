"""Minimal HTTP server to serve the eval results viewer.

Uses only stdlib ``http.server`` — no dependencies required.
"""

from __future__ import annotations

import json
import os
import webbrowser
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

VIEWER_DIR = Path(__file__).resolve().parent.parent.parent / "viewer"
RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"


class _ViewerHandler(SimpleHTTPRequestHandler):
    """Serve viewer static files + results JSON."""

    def __init__(self, *args, results_dir: Path = RESULTS_DIR, **kwargs):
        self._results_dir = results_dir
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == "/api/results":
            self._serve_results()
        elif self.path == "/api/history":
            self._serve_history()
        else:
            super().do_GET()

    def _serve_results(self):
        results_file = self._results_dir / "results.json"
        data = results_file.read_text() if results_file.exists() else "[]"
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data.encode())

    def _serve_history(self):
        history_file = self._results_dir / "eval-history.jsonl"
        entries = []
        if history_file.exists():
            for line in history_file.read_text().splitlines():
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(entries).encode())

    def log_message(self, format, *args):
        # Quieter logging
        pass


def serve_viewer(
    port: int = 8787,
    results_dir: Path | str | None = None,
    open_browser: bool = True,
) -> None:
    """Start the viewer HTTP server.

    Args:
        port: Port to listen on (default 8787).
        results_dir: Directory containing results.json.
        open_browser: Whether to open the browser automatically.
    """
    rdir = Path(results_dir) if results_dir else RESULTS_DIR

    # Change to viewer dir so static files are served correctly
    os.chdir(VIEWER_DIR)

    handler = partial(_ViewerHandler, results_dir=rdir)
    server = HTTPServer(("127.0.0.1", port), handler)

    url = f"http://127.0.0.1:{port}"
    print(f"Serving eval viewer at {url}")
    print("Press Ctrl+C to stop.\n")

    if open_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()
