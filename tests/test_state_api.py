import json
import threading
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

from sathi import server as server_module
from sathi.memory.store import MemoryStore
from sathi.state import LocalStateStore


def test_settings_and_audit_api(tmp_path, monkeypatch):
    monkeypatch.setattr(server_module, "memory", MemoryStore(tmp_path / "memory.sqlite3"))
    monkeypatch.setattr(server_module, "local_state", LocalStateStore(tmp_path / "state.sqlite3"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
    port = httpd.server_address[1]
    monkeypatch.setattr(server_module.config, "PORT", port)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    def post(path, payload):
        request = Request(
            base + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Origin": base},
            method="POST",
        )
        with urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    try:
        with urlopen(base + "/api/settings", timeout=3) as response:
            initial = json.loads(response.read().decode("utf-8"))
        assert initial["settings"]["voice_language"] == "ne-NP"

        status, saved = post("/api/settings", {
            "settings": {"voice_language": "en-US", "voice_autospeak": True}
        })
        assert status == 200
        assert saved["settings"]["voice_autospeak"] is True

        with urlopen(base + "/api/audit", timeout=3) as response:
            audit = json.loads(response.read().decode("utf-8"))
        assert audit["events"][0]["event_type"] == "settings.updated"

        try:
            post("/api/settings", {"settings": {"ollama_url": "https://bad.example"}})
            assert False, "Unknown setting should be rejected"
        except Exception as exc:
            assert getattr(exc, "code", None) == 400
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
