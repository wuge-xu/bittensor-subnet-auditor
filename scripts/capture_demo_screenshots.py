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

            full_path = DEMO_DIR / "audit_dashboard.png"
            page.screenshot(path=str(full_path), full_page=True)
            print(f"[ok] Saved {full_path} ({full_path.stat().st_size} bytes)")

            top_path = DEMO_DIR / "dashboard_top.png"
            page.screenshot(path=str(top_path), full_page=False)
            print(f"[ok] Saved {top_path} ({top_path.stat().st_size} bytes)")

            finney_btn = page.locator('button[data-filter="finney"]')
            if finney_btn.count() > 0:
                finney_btn.click()
                page.wait_for_timeout(200)
                grid = page.locator("#subnet-grid")
                if grid.count() > 0:
                    grid.scroll_into_view_if_needed()
                    page.wait_for_timeout(200)
                finney_path = DEMO_DIR / "dashboard_finney.png"
                page.screenshot(path=str(finney_path), full_page=False)
                print(f"[ok] Saved {finney_path} ({finney_path.stat().st_size} bytes)")

            all_btn = page.locator('button[data-filter="all"]')
            if all_btn.count() > 0:
                all_btn.click()
                page.wait_for_timeout(150)
            raw_json = page.locator("#raw-json")
            if raw_json.count() > 0:
                raw_json.locator("..").scroll_into_view_if_needed()
                page.wait_for_timeout(200)
                payload_path = DEMO_DIR / "dashboard_payload.png"
                page.screenshot(path=str(payload_path), full_page=False)
                print(f"[ok] Saved {payload_path} ({payload_path.stat().st_size} bytes)")

            browser.close()
        httpd.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
