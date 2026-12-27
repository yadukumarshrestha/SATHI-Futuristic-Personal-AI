# SATHI — Futuristic Personal AI

**SATHI** is an independent, lightweight personal AI assistant with a futuristic HUD-inspired command-center dashboard and a modular, privacy-first architecture. This is a clean-room implementation inspired by general personal-assistant concepts; it is not a fork of J.A.R.V.I.S.

## Current version: 0.6.0

### Included
- Responsive JARVIS-inspired HUD dashboard with sidebar navigation, animated neural core, chat workspace, memory vault, voice settings, permission gate and audit log\n- Local-only dashboard at `127.0.0.1:8765`
- Python standard-library backend (no mandatory runtime dependencies)
- Optional local Ollama model connection
- SQLite conversation history, restored when the dashboard is reopened
- User-controlled long-term memories stored locally in SQLite
- Memory dashboard to add, search, edit, and delete saved memories
- Optional browser voice input (Nepali/English) and speech output, started only by the user
- Explicit `/remember`, `/memories`, `/memory-search`, `/memory-update`, and `/forget ID` commands
- Saved memories are added as context to local AI chats; memories are never automatically inferred or saved
- Secret-pattern checks reject common password, API-key, token, and credential labels
- Memory records can be searched, updated, listed, and deleted by the user
- Local Host and same-origin checks to reduce DNS-rebinding and cross-origin request risks
- Basic browser security headers and request-size/type validation
- Safe command registry: `/help`, `/time`, `/calc`, and read-only `/search` (arithmetic only; no Python evaluation)
- Read-only web search through DuckDuckGo HTML with Bing RSS fallback; queries are sent to the search providers and arbitrary user-supplied URLs are never fetched
- Default-deny policy for unregistered and sensitive actions
- Local settings API for voice language and reply speech preference
- Privacy-conscious audit log for explicit tool commands, memory changes, and settings updates; message text and search queries are not recorded
- Automated tests for memory storage, dashboard API CRUD, settings, audit events, permissions, and request guards

## Requirements
- Python 3.11+
- Optional: Ollama running at `http://127.0.0.1:11434`
- Default lightweight model: `ollama pull qwen2.5:1.5b`

## Run locally
```bash
python -m venv .venv
# Windows
.venv\\Scripts\\activate
pip install -r requirements.txt
python -m sathi
```
Open http://127.0.0.1:8765

The development server binds to localhost only. Do not expose it to your LAN or the public internet. The local Host/Origin checks are defense-in-depth, not a replacement for authentication if the architecture changes.

## Run tests
```bash
pip install pytest
python -m pytest -q
```

## Voice controls
The dashboard offers optional Nepali (`ne-NP`) and English (`en-US`) voice input in supported browsers, plus spoken assistant replies when **Speak replies** is enabled. When speech recognition finishes, the recognized text is automatically submitted to SATHI; no extra Send click is needed. Microphone access starts only after the user presses the microphone button. Voice recognition is provided by the browser and may send audio to its speech service; it is not guaranteed to be offline. Speech output uses the browser's available voices, so voice quality and Nepali voice availability depend on the device and browser. Text input remains available when voice features are unsupported.

## Web search
Use an explicit command in the chat:

```text
/search Nepal latest news
/search Python 3.15 features
```
Search tries DuckDuckGo first and falls back to Bing's public RSS search feed if DuckDuckGo blocks the request. Both require an internet connection and receive the search terms. It returns up to five titles, links, and snippets. These public HTML/RSS interfaces are unofficial and may change. SATHI does not automatically open result pages; check important claims at the original source.

## Memory commands
```text
/remember preference: prefers Nepali replies
/memories
/memory-search Nepali
/memory-update 1: prefers concise Nepali replies
/forget 1
```
Memories are saved only when the user explicitly invokes `/remember`. Do not store passwords, API keys, tokens, or secrets. The SQLite database is stored locally at `data/sathi.sqlite3` by default.

## Architecture
```text
User (voice/text)
      |
SATHI Dashboard
      |
Core Orchestrator
  |      |       |
AI Router Memory Security
  |              |
Ollama       Tool Permission Gate
                 |
         Reviewed Tool Registry
```

## Project structure
```text
sathi/
  __main__.py
  config.py
  server.py
  ai/ollama.py
  memory/store.py
  security/permissions.py
  security/request_guard.py
  tools/registry.py
  tools/web_search.py
  state.py
  static/index.html
  static/styles.css
  static/app.js
tests/
  test_memory.py
  test_memory_api.py
  test_web_search.py
  test_permissions.py
  test_request_guard.py
```

## Security principles
- Localhost-only binding by default.
- No shell execution or arbitrary code execution in the starter.
- Unknown actions are denied by default.
- Sensitive actions require explicit user approval before a future tool may execute them.
- Never commit API keys, passwords, or personal secrets.
- This is an early development foundation, not a security-certified product.

## Roadmap
1. Core + dashboard + local model connection (implementation; runtime verification pending)
2. Intent router and modular tool registry (safe-command registry implemented)
3. User-controlled long-term memory and preferences (commands + dashboard implemented; verify locally)
4. Optional Nepali/English browser voice input and output (initial implementation; browser/device testing required)
5. Read-only web search integration (initial implementation; provider/network testing required)
6. Approval UI, audit log and settings (audit/settings backend and dashboard panels implemented; approval queue remains a protected placeholder until sensitive tools exist)
7. Packaging, cross-platform testing and release

## License
MIT
