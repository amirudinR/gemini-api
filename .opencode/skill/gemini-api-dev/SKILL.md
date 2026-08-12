---
name: gemini-api-dev
description: Development skill for the gemini-api project (Gemini Web -> OpenAI-compatible API). Use whenever working on this repo: adding or changing models, editing the monitoring dashboard (web/), modifying API routes, restarting the server, testing backends, or troubleshooting requests. Trigger on any mention of MODELS, dashboard, /v1 endpoints, keygen/revoke, web/ files, or server restart in this project.
---

# gemini-api development guide

Free, single-Python-file bridge that turns Google Gemini's web interface into an OpenAI-compatible API (`/v1/chat/completions`, `/v1/models`, `/v1/responses`, Google-native `:generateContent`). Plus a monitoring dashboard at `/dashboard`.

## Project layout

- `gemini_web2api.py` — the main single-file server (what actually runs, ~1100 lines).
- `gemini_web2api/` — modular pip package mirror (server.py, gemini.py, models.py, config.py, tools.py, multimodal.py). Kept roughly in sync by hand.
- `web/` — dashboard frontend: `index.html`, `style.css`, `app.js`. **Loaded into memory ONCE at server start.** After editing these, you MUST restart the server.
- `config.json` — runtime config (gitignored). `config.example.json` — template.
- `Dockerfile` — must `COPY web/ ./web/` or the dashboard breaks in Docker.
- `tests/test_modular_sync.py` — sync test for the modular package.
- `.bat` scripts — local Windows launchers.

## Run / restart (Windows, local)

The server runs as `pythonw.exe gemini_web2api.py` on `127.0.0.1:8082` (host in config.json is 127.0.0.1 = local only). Dashboard: `http://127.0.0.1:8082/dashboard`.

```powershell
# kill old (find PID on :8082), then:
Start-Process -FilePath "C:\Users\Amir\AppData\Local\Programs\Python\Python311\pythonw.exe" `
  -ArgumentList "gemini_web2api.py" -WorkingDirectory "D:\Projek\api gpt\gemini-web2api" `
  -WindowStyle Hidden -RedirectStandardOutput "server.log" -RedirectStandardError "server.err.log"
```

Restart is REQUIRED after ANY change to `gemini_web2api.py` or `web/*` (assets are read once at import). Verify with `py -m py_compile gemini_web2api.py` first.

## Architecture

- `MODELS` dict → `{name: {mode, think, desc, backend?}}`. Modes: 1=flash, 2=thinking, 3=pro, 5=auto, 6=flash-lite. `mode` maps to the Gemini web backend. `think` = thinking depth (0 deepest, 4 shallowest), override via `model@think=N`.
- **NO silent masking (hard rule).** A model with a `backend` that is not configured (no `api_key`, or no web login) must ERROR, never fall back to Gemini. Real Gemini models (no `backend`) go to Gemini web. Unknown names error via `_resolve_model`.
- Multi-backend: `CONFIG["backends"]` = per-provider OpenAI-compatible API backends (`api_key`/`base_url`, or `no_key` for local services like g4f). `CONFIG["model_backends"]` overrides which backend a model uses. `_complete()` routes; `_backend_cfg()` returns backend only if active; `_active_models()` lists only models that can actually respond (used by `/v1/models`, `/api/status`, dashboard).
- Login-based web backends live in `web_backends.py` (`deepseek_web`, `chatgpt_web`): reverse-engineered web-UI protocols, sessions captured via `python gemini_web2api.py --login <deepseek|chatgpt>` (nodriver browser automation) into `auth/<provider>.json`. Active only when auth file has the right field (`authorization` for deepseek, `access_token` for chatgpt). Dashboard shows login status via `/api/status -> logins`.
- HTTP: `ThreadingMixIn + HTTPServer`. Handler routes: `/v1/chat/completions`, `/v1/responses`, `/v1beta/models`, `:generateContent`, `/v1/models`, `/dashboard`, `/static/style.css`, `/static/app.js`, `/api/status`, `/api/keys`, `/api/keygen` (POST), `/api/keyrevoke` (POST), `/api/test` (POST).
- Auth: `api_keys` in config. Empty list = open. Non-empty → `/v1/*` requires `Authorization: Bearer <key>` / `x-api-key` / `?key=`.
- API key CRUD: `handle_keygen` (creates `sk-gemini-<hex>`, persists to config.json), `handle_keyrevoke`, `handle_keys`. Keys persist across restarts via `persist_api_keys()`.

## Dashboard rules

- Views: Grid / List / Flow / Detail. `Flow` shows an animated flowing track = model works (air mengalir). Test buttons per model + "Test All" (concurrent, max 4 parallel — via `runAll()`).
- Provider filter + "Top 10 best" (sort tested-OK by latency). Provider badge is derived from model name prefix in `prov()`.
- Keep the state model: `results{m}`, `view`, `limit`, `provider`, `selected`. All render functions live in `app.js`; re-render is full re-render after each test.
- Do NOT embed CSS/JS in Python — they live in `web/`. Python only holds a tiny fallback HTML string.

## Models discipline (important)

- **Real only, no fake aliases.** Provider models (`gpt-*`, `claude-*`, `deepseek-*`, `glm-*`, `qwen*`, `kimi-*`, `grok-*`, `llama-*`, `mistral-*`, `o1/o3/o4*`) are allowed ONLY because they route to a real backend (API key or web login). They appear in `/v1/models` + dashboard ONLY when that backend is active. Without it they error with a clear message — never silent Gemini fallback (user rejected that as "penipuan").
- When adding a model: edit `MODELS` in BOTH `gemini_web2api.py` AND `gemini_web2api/models.py` (identical structure), set `backend` + `provider_model` (the real upstream model id), then restart + verify `/api/status` count.
- New web providers (login-based) go in `web_backends.py`: a `xxx_web_chat(messages, model, timeout)` returning `(text, tool_calls)`, registered in `WEB_BACKENDS`, a `login_xxx()` (nodriver) saving `auth/xxx.json`, a `login_status()` entry, and `_web_active()` handling in `gemini_web2api.py`.
- g4f is GPLv3 — run it as a SEPARATE service, never import or copy its code (keeps this repo MIT). `DeepSeek`/`ChatGPT` PoW solvers here are best-effort reimplementations; if the upstream changes the hash, requests fail with a clear error.

## Gotchas

- Pyright/LSP shows pre-existing noise in `gemini_web2api.py` (untyped CONFIG dict `__setitem__` errors, `httpx` unresolved when not installed, config.py `None` vs str). These are NOT caused by edits — don't chase them.
- Config path is `./config.json` or `~/.config/gemini-api/config.json`. Never commit config.json (gitignored) or any log (`*.log`, `pyw.err`).
- Repo is a fresh git history owned by `Amirudin`, remote = `https://github.com/amirudinR/gemini-api.git`, branch `main`. One `Initial commit` so far — commit style is plain, short messages.
