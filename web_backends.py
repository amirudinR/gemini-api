"""Login-based web backends for non-Gemini providers (DeepSeek, ChatGPT).

Reverse-engineered from the providers' own web UIs (same trick as the Gemini
web backend): we speak the same HTTP protocol their website uses, so a logged-in
browser session is all that is needed. No paid API keys.

Each provider stores its captured session in  auth/<provider>.json :
    deepseek -> {"cookies": "...", "authorization": "..."}
    chatgpt  -> {"cookies": "...", "access_token": "...", "oai_did": "..."}
Run:  python gemini_web2api.py --login <provider>
"""

import base64
import json
import os
import struct
import time
import uuid

_HTTPX = None
try:
    import httpx

    _HTTPX = httpx
except ImportError:
    pass

AUTH_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "auth")
_AUTH_CACHE = {}


def auth_path(provider: str) -> str:
    return os.path.join(AUTH_DIR, f"{provider}.json")


def load_auth(provider: str) -> dict:
    if provider in _AUTH_CACHE:
        return _AUTH_CACHE[provider]
    try:
        with open(auth_path(provider), encoding="utf-8") as f:
            data = json.load(f)
    except OSError:
        data = {}
    _AUTH_CACHE[provider] = data
    return data


def save_auth(provider: str, data: dict) -> None:
    os.makedirs(AUTH_DIR, exist_ok=True)
    with open(auth_path(provider), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    _AUTH_CACHE[provider] = data


def login_status() -> dict:
    return {
        "deepseek": bool(load_auth("deepseek").get("authorization")),
        "chatgpt": bool(load_auth("chatgpt").get("access_token")),
    }


# ─── Browser login helpers (nodriver, optional) ──────────────────────────────


async def _nodriver_login(provider: str, url: str) -> dict:
    try:
        import nodriver as uc
    except ImportError:
        raise RuntimeError(
            "nodriver is required for --login. Install it:  pip install nodriver"
        )
    browser = await uc.start()
    page = await browser.get(url)
    print(f"[login] Log in to {url} in the opened browser window.")
    print("[login] When logged in, press Enter here...")
    input()
    cookies = {c.name: c.value for c in await page.cookies.all()}
    await browser.stop()
    return cookies


def login_deepseek() -> dict:
    """Capture a DeepSeek web session. Returns auth dict."""
    import asyncio

    async def _run():
        cookies = await _nodriver_login("deepseek", "https://chat.deepseek.com")
        if not cookies:
            raise RuntimeError("no cookies captured")
        # The web API expects a token; grab the most likely candidates.
        auth = ""
        for k in ("auth_token", "access_token", "user_token"):
            if cookies.get(k):
                auth = cookies[k]
                break
        return {
            "cookies": "; ".join(f"{k}={v}" for k, v in cookies.items()),
            "authorization": auth,
        }

    data = asyncio.run(_run())
    save_auth("deepseek", data)
    return data


def login_chatgpt() -> dict:
    """Capture a ChatGPT web session (cookies + access token)."""
    import asyncio

    async def _run():
        try:
            import nodriver as uc
        except ImportError:
            raise RuntimeError("install nodriver:  pip install nodriver")
        browser = await uc.start()
        page = await browser.get("https://chatgpt.com")
        print("[login] Log in to chatgpt.com in the opened browser window.")
        print("[login] When logged in, press Enter here...")
        input()
        cookies = {c.name: c.value for c in await page.cookies.all()}
        access = ""
        try:
            token = await page.evaluate(
                "fetch('/api/auth/session').then(r=>r.json()).then(d=>d.accessToken||'')"
            )
            access = token or ""
        except Exception:
            access = ""
        await browser.stop()
        return {
            "cookies": cookies,
            "access_token": access,
            "oai_did": cookies.get("oai-did", ""),
        }

    data = asyncio.run(_run())
    save_auth("chatgpt", data)
    return data


# ─── DeepSeek web backend ─────────────────────────────────────────────────────

DEEPSEEK_BASE = "https://chat.deepseek.com/api/v0"


def _ds_pow_solve(challenge: dict) -> str:
    """Solve DeepSeek proof-of-work challenge.

    Best-effort pure-Python SHA3 PoW. The exact construction was reverse
    engineered from the web UI's WASM solver; if this does not match the
    current server, requests will fail with an x-ds-pow error.
    """
    try:
        import hashlib
    except ImportError:
        raise RuntimeError("hashlib missing")
    prefix = f"{challenge['salt']}_{challenge['expire_at']}_".encode()
    target = float(challenge.get("difficulty", 1e-5))
    for nonce in range(100_000_000):
        h = hashlib.sha3_256(prefix + str(nonce).encode()).digest()
        value = struct.unpack(">d", h[:8])[0]
        if value < target:
            answer = value
            break
    else:
        raise RuntimeError("deepseek PoW: no solution found")
    result = {
        "algorithm": challenge.get("algorithm"),
        "challenge": challenge.get("challenge"),
        "salt": challenge.get("salt"),
        "answer": answer,
        "signature": challenge.get("signature"),
        "target_path": challenge.get("target_path", ""),
    }
    return base64.b64encode(json.dumps(result).encode()).decode()


def deepseek_web_chat(messages, model: str, timeout: int = 180):
    """DeepSeek web chat completion. Returns (text, tool_calls)."""
    if not _HTTPX:
        raise RuntimeError("httpx required: pip install httpx")
    auth = load_auth("deepseek")
    authorization = auth.get("authorization")
    if not authorization:
        raise RuntimeError(
            "deepseek web session missing. Run: python gemini_web2api.py --login deepseek"
        )
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "origin": "https://chat.deepseek.com",
        "referer": "https://chat.deepseek.com/",
        "authorization": authorization,
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36",
    }
    if auth.get("cookies"):
        headers["cookie"] = auth["cookies"]

    prompt = messages[-1]["content"] if messages else ""
    if isinstance(prompt, list):
        prompt = " ".join(c.get("text", "") for c in prompt if isinstance(c, dict))

    # proof-of-work
    r = _HTTPX.post(
        f"{DEEPSEEK_BASE}/chat/create_pow_challenge",
        json={"target_path": "/api/v0/chat/completion"},
        headers=headers,
        timeout=timeout,
    )
    r.raise_for_status()
    pw = r.json().get("data", {}).get("biz_data", {}).get("challenge")
    if pw:
        headers["x-ds-pow-response"] = _ds_pow_solve(pw)

    session = _HTTPX.post(
        f"{DEEPSEEK_BASE}/chat_session/create", headers=headers, timeout=timeout
    )
    session.raise_for_status()
    sid = session.json().get("data", {}).get("biz_data", {}).get("id")

    body = {
        "chat_session_id": sid or str(uuid.uuid4()),
        "prompt": prompt,
        "thinking_enabled": "r1" in model or "reasoner" in model,
        "search_enabled": False,
        "client_stream_id": f"{time.strftime('%Y%m%d')}-{uuid.uuid4().hex[:16]}",
    }
    r = _HTTPX.post(
        f"{DEEPSEEK_BASE}/chat/completion", json=body, headers=headers, timeout=timeout
    )
    r.raise_for_status()
    text = _parse_deepseek_sse(r.text)
    return text, None


def _parse_deepseek_sse(raw: str) -> str:
    out = []
    for line in raw.splitlines():
        if not line.startswith("data: "):
            continue
        payload = line[6:]
        if payload == "[DONE]":
            break
        try:
            obj = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            v = obj.get("v")
            if isinstance(v, dict):
                frags = v.get("response", {}).get("fragments") or []
                for f in frags:
                    if isinstance(f, dict) and f.get("content"):
                        out.append(f["content"])
            elif isinstance(v, str):
                out.append(v)
        elif isinstance(obj, list):
            for f in obj:
                if isinstance(f, dict) and f.get("content"):
                    out.append(f["content"])
    return "".join(out)


# ─── ChatGPT web backend (OpenaiChat-style) ──────────────────────────────────

CHATGPT_BASE = "https://chatgpt.com"


def chatgpt_web_chat(messages, model: str, timeout: int = 300):
    """ChatGPT web chat completion via backend-api/conversation.

    Best-effort direct port. Sessions that require turnstile/arkose
    challenges (proof-of-work) will fail with a clear error until a solver
    is added; a plain logged-in free account usually works.
    """
    if not _HTTPX:
        raise RuntimeError("httpx required: pip install httpx")
    auth = load_auth("chatgpt")
    access = auth.get("access_token")
    if not access:
        raise RuntimeError(
            "chatgpt web session missing. Run: python gemini_web2api.py --login chatgpt"
        )
    cookies = auth.get("cookies") or {}
    cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
    headers = {
        "authorization": f"Bearer {access}",
        "content-type": "application/json",
        "origin": CHATGPT_BASE,
        "referer": f"{CHATGPT_BASE}/",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36",
    }
    if cookie_str:
        headers["cookie"] = cookie_str
        headers["oai-language"] = "en-US"

    # chat-requirements gate
    req = _HTTPX.post(
        f"{CHATGPT_BASE}/backend-api/sentinel/chat-requirements",
        json={"p": None},
        headers=headers,
        timeout=timeout,
    )
    req.raise_for_status()
    creq = req.json()
    if creq.get("turnstile", {}).get("required"):
        raise RuntimeError(
            "chatgpt requires turnstile challenge (anti-bot). Login-based access is blocked "
            "for this session; use the openai API backend instead."
        )
    chat_token = creq.get("token")

    msgs = []
    for m in messages:
        c = m.get("content", "")
        msgs.append(
            {
                "id": str(uuid.uuid4()),
                "author": {"role": m.get("role", "user")},
                "content": {"content_type": "text", "parts": [c]},
                "metadata": {"serialization_metadata": {"custom_symbol_offsets": []}},
                "create_time": time.time(),
            }
        )

    body = {
        "action": "next",
        "messages": msgs,
        "parent_message_id": str(uuid.uuid4()),
        "model": model,
        "timezone_offset_min": -480,
        "conversation_mode": {"kind": "primary_assistant"},
        "history_and_training_disabled": True,
        "supports_buffering": True,
        "supported_encodings": ["v1"],
    }
    h = dict(headers)
    h["accept"] = "text/event-stream"
    h["openai-sentinel-chat-requirements-token"] = chat_token or ""
    r = _HTTPX.post(
        f"{CHATGPT_BASE}/backend-api/conversation",
        json=body,
        headers=h,
        timeout=timeout,
    )
    if r.status_code in (401, 403, 429):
        raise RuntimeError(f"chatgpt backend rejected: HTTP {r.status_code}")
    r.raise_for_status()
    text = _parse_chatgpt_sse(r.text)
    return text, None


def _parse_chatgpt_sse(raw: str) -> str:
    out = []
    for line in raw.splitlines():
        if not line.startswith("data: "):
            continue
        payload = line[6:]
        if payload == "[DONE]":
            break
        try:
            obj = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        if obj.get("type") == "response.text.delta":
            out.append(obj.get("delta", ""))
        else:
            v = obj.get("v")
            if isinstance(v, str) and "/content" in obj.get("p", ""):
                out.append(v)
    return "".join(out)


WEB_BACKENDS = {
    "deepseek_web": deepseek_web_chat,
    "chatgpt_web": chatgpt_web_chat,
}


def call_web_backend(backend: str, messages, model: str, timeout: int = 180):
    fn = WEB_BACKENDS.get(backend)
    if not fn:
        return None
    return fn(messages, model, timeout)
