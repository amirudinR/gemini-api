# gemini-api

<p align="center">
  <img src="logo.png" width="200" alt="gemini-api logo">
</p>

Free, cross-platform bridge that turns Google Gemini's web interface into an OpenAI-compatible API. Zero cost, single Python file, no API billing — perfect for local AI tooling and experiments.

## Features

- **OpenAI Compatible**: Drop-in replacement for `/v1/chat/completions` and `/v1/models`
- **Responses API**: `/v1/responses` for OpenAI Codex / agents
- **Google Native API**: `/v1beta/models` for Gemini CLI compatibility
- **Streaming**: SSE streaming support
- **Tool Calling**: Full function calling in OpenAI format
- **Multiple Models**: Flash, Extended Thinking (longest output), Pro, Auto, Lite
- **Thinking Depth**: Adjustable via `@think=N` suffix (0 = deepest, 4 = shallowest)
- **Web Search**: Built-in internet access (Gemini's native search)
- **Monitoring Dashboard**: `/dashboard` — live status, request log, one-click per-model health test
- **Optional API Keys**: no auth when `api_keys` is empty, Bearer auth when configured
- **Cross-Platform**: Pure Python, single optional dependency (`httpx` for streaming)

## Quick Start

```bash
pip install httpx
python gemini_web2api.py
```

Server starts at `http://localhost:8081/v1`.

## Client Configuration

Works with Cherry Studio, ChatBox, Cursor, Codex, or any OpenAI SDK:

| Field | Value |
|-------|-------|
| Base URL | `http://localhost:8081/v1` |
| API Key | any `api_keys` value from `config.json`; anything if not configured |
| Model | `gemini-3.6-flash` |

### OpenAI Python SDK

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8081/v1", api_key="sk-your-key")
resp = client.chat.completions.create(
    model="gemini-3.6-flash",
    messages=[{"role": "user", "content": "Explain quantum computing"}]
)
print(resp.choices[0].message.content)
```

### Gemini CLI

```bash
export GEMINI_API_KEY=none
export GOOGLE_GEMINI_BASE_URL=http://localhost:8081
gemini
```

## Monitoring Dashboard

Open `http://localhost:8081/dashboard` in a browser to get a live view of the server:

- **Stats**: total requests, error count, model count, uptime
- **Model Status**: grid of every model with a per-model **Test** button (sends a live request and reports pass/fail + latency) and a **Test All** sweep
- **Recent Requests**: rolling table of the last 100 requests with status codes
- **Config**: current host, port, auth, cookie and proxy settings

Auto-refreshes every 5 seconds. No extra dependencies — it is served by the same Python server.

## Available Models

| Model | Description | Output |
|-------|-------------|--------|
| `gemini-3.6-flash` | All-around model (latest) | ~12k chars |
| `gemini-3.5-flash` | Alias for gemini-3.6-flash | ~12k chars |
| `gemini-3.5-flash-thinking` | Extended thinking, longest output | **~20k chars** |
| `gemini-3.5-flash-thinking-lite` | Adaptive thinking depth | ~15k chars |
| `gemini-3.1-pro` | Advanced math & code (needs cookie) | ~12k chars |
| `gemini-auto` | Auto model selection | varies |
| `gemini-flash-lite` | Fastest answers, lightweight | ~10k chars |

### Thinking Depth

Append `@think=N` to any model name:

```
gemini-3.6-flash@think=0   # deepest
gemini-3.6-flash@think=2   # medium
gemini-3.6-flash@think=4   # shallowest
```

## Configuration

Create `config.json` in the same directory:

```json
{
  "port": 8081,
  "host": "0.0.0.0",
  "retry_attempts": 3,
  "retry_delay_sec": 2,
  "request_timeout_sec": 180,
  "default_model": "gemini-3.6-flash",
  "api_keys": ["sk-your-key"],
  "cookie_file": null,
  "proxy": null,
  "log_requests": true,
  "temporary_chats": false
}
```

Set `temporary_chats` to `true` to use Gemini Web temporary chats instead of persisting conversations to the account history.

When `api_keys` is `[]`, authentication is disabled. When one or more keys are set, `/v1/*` endpoints require `Authorization: Bearer <key>` or `x-api-key: <key>`.

## Optional: Cookie for Pro

Anonymous access works for all models, but `gemini-3.1-pro` routes to Flash without authentication. For real Pro routing you need a **Gemini Advanced** account cookie:

```bash
python gemini_web2api.py --cookie-file cookie.txt
```

Create `cookie.txt` from the Gemini web cookies (`SID`, `HSID`, `SSID`, `APISID`, `SAPISID`, `__Secure-1PSID`):

```
SID=your_sid_value; HSID=your_hsid_value; SSID=your_ssid_value; APISID=your_apisid_value; SAPISID=your_sapisid_value; __Secure-1PSID=your_1psid_value
```

Authenticated accounts may also need `auth_user` (the `/u/<index>/` part of the Gemini URL) and the page XSRF token (`SNlM0e` from page source, passed as `xsrf_token`). If authenticated requests return HTTP 400 with an `xsrf` error, refresh Gemini Web and update `xsrf_token`.

## Docker

```bash
cp config.example.json config.json
docker build -t gemini-api .
docker run -d --name gemini-api -p 8081:8081 -v ./config.json:/app/config.json gemini-api
```

Or use Docker Compose:

```bash
cp config.example.json config.json
docker compose up -d
```

> **Note**: If you get empty responses (`content: null`) on Docker's default bridge network, switch to host networking: `docker run --network host ...`. This is caused by Gemini's upstream rejecting requests from certain Docker NAT IP ranges.

## Proxy

If `gemini.google.com` is not directly reachable, configure a proxy (Clash, V2Ray, Shadowsocks):

- CLI: `python gemini_web2api.py --proxy http://127.0.0.1:7890`
- config: `{"proxy": "http://127.0.0.1:7890"}`
- env: `HTTPS_PROXY` (auto-detected)

## Tool Calling

```python
resp = client.chat.completions.create(
    model="gemini-3.6-flash",
    messages=[{"role": "user", "content": "What's the weather in Tokyo?"}],
    tools=[{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather for a city",
            "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}
        }
    }]
)
```

## Limitations

- **No image/multimodal input**: Gemini's image upload uses a proprietary streaming RPC protocol that cannot be replicated over standard HTTP. Image inputs are ignored with a note.
- **Not real Pro/Ultra**: without a paid-subscription cookie, `gemini-3.1-pro` routes to the Flash model. The "Pro" label is a UI preference, not a backend switch.
- **Single-turn**: each request is an independent conversation; multi-turn context is simulated by including previous messages in the prompt.
- **Rate limits**: Google may throttle high-frequency requests. The server retries automatically, but sustained heavy use may be blocked.

## Requirements

- Python 3.8+
- `httpx` (`pip install httpx`) — used for streaming requests
- Network access to `gemini.google.com` (proxy/VPN may be needed in some regions)

## License

MIT
