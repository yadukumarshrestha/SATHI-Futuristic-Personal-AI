# SATHI — Futuristic Personal AI

**SATHI** is an independent, lightweight personal AI assistant built with a modular, privacy-first architecture. This is a clean-room implementation inspired by general personal-assistant concepts; it is not a fork of J.A.R.V.I.S.

## Phase 1 foundation
- Local-only dashboard at `127.0.0.1:8765`
- Python standard-library backend (no mandatory runtime dependencies)
- Optional local Ollama model connection
- SQLite conversation history
- Default-deny policy for unregistered and sensitive actions
- Basic automated tests

## Requirements
- Python 3.11+
- Optional: Ollama running at `http://127.0.0.1:11434`
- Suggested lightweight model: `ollama pull qwen2.5:3b`

## Run locally
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
python -m sathi
```
Open http://127.0.0.1:8765

The development server binds to localhost only. Do not expose it to your LAN or the public internet.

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
  static/index.html
  static/styles.css
  static/app.js
tests/
```

## Security principles
- Localhost-only binding by default.
- No shell execution or arbitrary code execution in the starter.
- Unknown actions are denied by default.
- Sensitive actions require explicit user approval before a future tool may execute them.
- Never commit API keys, passwords, or personal secrets.
- This is an early development foundation, not a security-certified product.

## Roadmap
1. Core + dashboard + local model connection (current)
2. Intent router and modular tool registry
3. Optional Nepali/English voice input and output
4. User-controlled long-term memory and preferences
5. Browser/search integrations
6. Approval UI, audit log and settings
7. Packaging, cross-platform testing and release

## License
MIT
