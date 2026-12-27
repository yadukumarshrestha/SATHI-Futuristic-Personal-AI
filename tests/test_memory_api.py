import json
import threading
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen

from sathi import server as server_module
from sathi.memory.store import MemoryStore


def test_memory_dashboard_api_crud(tmp_path, monkeypatch):
    monkeypatch.setattr(server_module, "memory", MemoryStore(tmp_path / "api.sqlite3"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
    port = httpd.server_address[1]
    monkeypatch.setattr(server_module.config, "PORT", port)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    def post(payload):
        request = Request(
            base + "/api/memories",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": base,
            },
            method="POST",
        )
        with urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    try:
        status, saved = post({
            "action": "save",
            "category": "preference",
            "content": "Prefers Nepali replies",
        })
        assert status == 201
        memory_id = saved["id"]

        with urlopen(base + "/api/memories", timeout=3) as response:
            listed = json.loads(response.read().decode("utf-8"))
        assert listed["memories"][0]["id"] == memory_id

        with urlopen(base + "/api/memories?q=Nepali", timeout=3) as response:
            searched = json.loads(response.read().decode("utf-8"))
        assert len(searched["memories"]) == 1

        status, updated = post({
            "action": "update",
            "id": memory_id,
            "content": "Prefers concise Nepali replies",
        })
        assert status == 200
        assert updated["id"] == memory_id

        status, deleted = post({"action": "delete", "id": memory_id})
        assert status == 200
        assert deleted["id"] == memory_id

        with urlopen(base + "/api/memories", timeout=3) as response:
            empty = json.loads(response.read().decode("utf-8"))
        assert empty["memories"] == []
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=3)
