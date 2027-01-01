"""Start the frozen service with an empty workspace and check that the dashboard and its API answer."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    exe = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "backend" / "research-hub-backend" / ("research-hub-backend.exe" if os.name == "nt" else "research-hub-backend")
    with tempfile.TemporaryDirectory(prefix="research-hub-smoke-", ignore_cleanup_errors=True) as tmp:
        log = Path(tmp) / "serve.log"
        env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
        started = time.time()
        with log.open("w", encoding="utf-8") as out:
            proc = subprocess.Popen([str(exe), "serve", "--port", "0", "--no-browser", "--no-watch", "--demo", "--exit-with-stdin",
                                     "--data", str(Path(tmp) / "ws")], env=env, stdin=subprocess.PIPE, stdout=out, stderr=out)
        try:
            url = None
            for _ in range(240):
                m = re.search(r"Dashboard:\s*(http://127\.0\.0\.1:\d+/)", log.read_text(encoding="utf-8", errors="replace"))
                if m:
                    url = m.group(1)
                    break
                if proc.poll() is not None:
                    raise RuntimeError("service exited:\n" + log.read_text(encoding="utf-8", errors="replace"))
                time.sleep(0.5)
            print(f"Service answered after {time.time() - started:.1f} s")
            if not url:
                raise RuntimeError("service did not start:\n" + log.read_text(encoding="utf-8", errors="replace"))
            page = urllib.request.urlopen(url + "zh/", timeout=20).read().decode("utf-8")
            assert "Research Hub" in page and "/static/js/app.js" in page, page[:500]
            token = re.search(r'name="hub-token" content="([^"]+)"', page).group(1)
            assert urllib.request.urlopen(url + "static/js/mock.js", timeout=20).status == 200
            req = urllib.request.Request(url + "api/state", headers={"X-Hub-Token": token})
            state = json.loads(urllib.request.urlopen(req, timeout=20).read())
            assert state["rqs"], "demo data missing"
            print(f"Frozen service OK: {url} ({len(state['papers'])} demo papers)")
        finally:
            # closing stdin must stop the service by itself (the desktop app relies on this)
            proc.stdin.close()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise RuntimeError("service did not exit when its stdin closed")
            print("Service exited when stdin closed")


if __name__ == "__main__":
    main()
