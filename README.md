# SATHI — Futuristic Personal AI

**SATHI** is an independent, lightweight personal AI assistant built with a modular, privacy-first architecture. This is a clean-room implementation inspired by general personal-assistant concepts; it is not a fork of J.A.R.V.I.S.

## Current version: 0.3.0

### Included
- Local-only dashboard at `127.0.0.1:8765`
- Python standard-library backend (no mandatory runtime dependencies)
- Optional local Ollama model connection
- SQLite conversation history, restored when the dashboard is reopened
- User-controlled long-term memories stored locally in SQLite
- Explicit `/remember`, `/memories`, and `/forget ID` commands; saved memories are added as context to local AI chats
- Local Host and same-origin checks to reduce DNS-rebinding and cross-origin request risks
- Basic browser security headers and request-size/type validation
- Safe local command registry: `/help`, `/time`, and `/calc` (arithmetic only; no Python evaluation)
- Default-deny policy for unregistered and sensitive actions
- Automated tests for memory, permissions, and request guards

## Requirements
- Python 3.11+
- Optional: Ollama running at `http://127.0.0.1:11434`
- Default lightweight model: `ollama pull qwen2.5:1.5b`
- Short-response tuning and Nepali-language instructions for more consistent Devanagari replies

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
  static/index.html
  static/styles.css
  static/app.js
tests/
  test_memory.py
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
1. Core + dashboard + local model connection (implemented; runtime verification pending)
2. Intent router and modular tool registry (starter safe-command registry implemented)
3. Optional Nepali/English voice input and output
4. User-controlled long-term memory and preferences (basic local commands implemented)
5. Browser/search integrations
6. Approval UI, audit log and settings
7. Packaging, cross-platform testing and release

## License
MIT
