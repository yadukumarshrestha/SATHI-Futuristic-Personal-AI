"""Optional Ollama client using only the standard library."""
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


class OllamaError(RuntimeError):
    pass


def chat(base_url: str, model: str, messages: list[dict], timeout: int = 90) -> str:
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0.3,
            "num_ctx": 2048,
            "num_predict": 180,
        },
    }).encode("utf-8")
    request = Request(
        f"{base_url}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result.get("message", {}).get("content", "").strip()
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        raise OllamaError(str(exc)) from exc


def is_available(base_url: str, timeout: int = 2) -> bool:
    try:
        with urlopen(f"{base_url}/api/tags", timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False
