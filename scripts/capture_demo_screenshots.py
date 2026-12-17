#!/usr/bin/env python3
"""Capture Playwright Chrome screenshot of the TaoPulse Audit observatory."""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DEMO_DIR = DOCS_DIR / "demo"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def main() -> int:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page.goto(f"{base_url}/index.html", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(300)
            out_path = DEMO_DIR / "audit_dashboard.png"
            page.screenshot(path=str(out_path), full_page=True)
            print(f"[ok] Saved {out_path} ({out_path.stat().st_size} bytes)")
            browser.close()
        httpd.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
