"""Local-only HTTP server and API routes."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import json
import mimetypes

from . import config
from .ai.ollama import chat as ollama_chat, is_available
from .memory.store import MemoryStore

STATIC_DIR = Path(__file__).parent / "static"
SYSTEM_PROMPT = (
    "You are SATHI, a helpful, careful personal AI assistant. "
    "Use Nepali or English according to the user. Never claim an action succeeded "
    "unless a connected tool confirms it. Never ask for passwords or API keys."
)
memory = MemoryStore(config.DB_PATH)


class Handler(BaseHTTPRequestHandler):
    server_version = "SATHI/0.1"

    def _send(self, status, body, content_type="application/json; charset=utf-8"):
        encoded = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def _json(self, status, payload):
        self._send(status, json.dumps(payload, ensure_ascii=False))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self._json(200, {
                "ok": True,
                "assistant": "SATHI",
                "version": "0.1.0",
                "ollama_available": is_available(config.OLLAMA_URL),
                "model": config.OLLAMA_MODEL,
            })
            return
        if path == "/api/history":
            self._json(200, {"messages": memory.recent_messages(30)})
            return

        relative = "index.html" if path == "/" else path.lstrip("/")
        target = (STATIC_DIR / relative).resolve()
        if STATIC_DIR.resolve() not in target.parents:
            self._json(403, {"error": "Forbidden"})
            return
        if not target.is_file():
            self._json(404, {"error": "Not found"})
            return
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self._send(200, target.read_bytes(), content_type + "; charset=utf-8")

    def do_POST(self):
        if urlparse(self.path).path != "/api/chat":
            self._json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 20000:
                self._json(400, {"error": "Message size must be between 2 and 20000 bytes."})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            message = str(payload.get("message", "")).strip()
            if not message or len(message) > 4000:
                self._json(400, {"error": "Please enter a message (up to 4000 characters)."})
                return
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self._json(400, {"error": "Invalid request."})
            return

        memory.add_message("user", message)
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + memory.recent_messages(12)
        try:
            answer = ollama_chat(config.OLLAMA_URL, config.OLLAMA_MODEL, messages)
            if not answer:
                answer = "The local model returned an empty response. Please try again."
            memory.add_message("assistant", answer)
            self._json(200, {"reply": answer, "provider": "ollama", "model": config.OLLAMA_MODEL})
        except Exception:
            answer = (
                "म अहिले local AI model सँग जोडिन सकिनँ। Ollama चलिरहेको छ र model "
                "pull गरिएको छ कि छैन जाँच गर्नुहोस्। SATHI को आधारभूत सेवा भने चलिरहेको छ।"
            )
            memory.add_message("assistant", answer)
            self._json(200, {"reply": answer, "provider": "offline-fallback"})

    def log_message(self, fmt, *args):
        print("[SATHI]", fmt % args)


def run():
    server = ThreadingHTTPServer((config.HOST, config.PORT), Handler)
    print(f"SATHI is running locally: http://{config.HOST}:{config.PORT}")
    print("Local-only development server. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping SATHI...")
    finally:
        server.server_close()
