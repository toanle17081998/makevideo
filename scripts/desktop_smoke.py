"""Check the real Electron shell with Chromium's debugging protocol (local test only)."""
import os
import queue
import re
import subprocess
import threading
from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    # Recent Electron versions fetch their binary lazily on first require/launch.
    resolved = subprocess.check_output(["node", "-p", "require('electron')"], cwd=ROOT, text=True)
    executable = Path(resolved.strip().splitlines()[-1])
    if not executable.exists():
        raise RuntimeError("This smoke test currently supports Windows Electron installations")
    environment = os.environ.copy()
    environment.pop("ELECTRON_RUN_AS_NODE", None)
    process = subprocess.Popen(
        [str(executable), "--remote-debugging-port=9231", "--remote-debugging-address=127.0.0.1",
         str(ROOT / "apps/desktop/main.cjs"),
         "--user-data-dir=" + str(ROOT / "workspace/temp/electron-smoke-profile")],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=environment)
    endpoints = queue.Queue()

    def read_output():
        for line in iter(process.stdout.readline, b""):
            match = re.search(rb"DevTools listening on (ws://\S+)", line)
            if match:
                endpoints.put(match.group(1).decode())

    threading.Thread(target=read_output, daemon=True).start()
    try:
        endpoint = endpoints.get(timeout=25)
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(endpoint)
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.wait_for_event("page", timeout=20000)
            page.wait_for_url("http://127.0.0.1:8765/", timeout=20000)
            expect(page.get_by_role("button", name="Xuất MP4", exact=True)).to_be_visible()
            assert page.evaluate("typeof require === 'undefined' && typeof process === 'undefined'")
            page.screenshot(path=str(ROOT / "docs/screenshots/desktop.png"))
            page.close()
            browser.close()
        process.wait(timeout=15)
        # The desktop reused the development backend; exiting must not kill that backend.
        response = httpx.get("http://127.0.0.1:8765/api/v1/settings", trust_env=False, timeout=5)
        response.raise_for_status()
        print("Electron smoke passed: UI loaded; Node APIs isolated; existing backend preserved.")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
