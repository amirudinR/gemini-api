"""Login-based web backends for non-Gemini providers (DeepSeek, ChatGPT).

Reverse-engineered from the providers' own web UIs (same trick as the Gemini
web backend): we speak the same HTTP protocol their website uses, so a logged-in
browser session is all that is needed. No paid API keys.

Each provider stores its captured session in  auth/<provider>.json :
    deepseek -> {"cookies": "...", "authorization": "..."}
    chatgpt  -> {"cookies": "...", "access_token": "...", "oai_did": "..."}
Run:  python gemini_web2api.py --login <provider>
"""

import asyncio
import base64
import json
import os
import struct
import subprocess
import threading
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


# ─── Background login (dashboard-driven) ─────────────────────────────────────

PROVIDER_DEFS = {
    "deepseek": {"url": "https://chat.deepseek.com", "label": "DeepSeek"},
    "chatgpt": {"url": "https://chatgpt.com", "label": "ChatGPT"},
    "claude": {"url": "https://claude.ai", "label": "Claude"},
    "grok": {"url": "https://grok.com", "label": "Grok"},
    "kimi": {"url": "https://kimi.moonshot.cn", "label": "Kimi"},
    "glm": {"url": "https://chatglm.cn", "label": "GLM"},
    "qwen": {"url": "https://chat.qwen.ai", "label": "Qwen"},
    "manus": {"url": "https://manus.im", "label": "Manus"},
}

_LOGIN_STATE = {}
_LOGIN_CANCEL = set()


class _LoginCancelled(Exception):
    pass


def cancel_login(provider: str) -> None:
    _LOGIN_CANCEL.add(provider)


def login_state() -> dict:
    return dict(_LOGIN_STATE)


def login_providers() -> list:
    return [
        {"name": n, "label": v["label"], "url": v["url"]}
        for n, v in PROVIDER_DEFS.items()
    ]


def login_status() -> dict:
    out = {}
    for p in PROVIDER_DEFS:
        a = load_auth(p)
        if p == "deepseek":
            out[p] = bool(a.get("authorization"))
        elif p == "chatgpt":
            out[p] = bool(a.get("access_token"))
        elif p == "claude":
            out[p] = bool(a.get("claude_api_key") or a.get("cookies"))
        else:
            out[p] = bool(a.get("cookies") or a.get("authorization"))
    return out


def start_login(provider: str) -> None:
    if provider not in PROVIDER_DEFS:
        raise ValueError(f"unknown provider: {provider}")
    if _LOGIN_STATE.get(provider, {}).get("status") == "running":
        return
    _LOGIN_STATE[provider] = {"status": "running", "msg": "opening browser..."}
    threading.Thread(target=_login_worker, args=(provider,), daemon=True).start()


def _login_worker(provider: str) -> None:
    try:
        data = asyncio.run(_auto_login(provider))
        if data:
            save_auth(provider, data)
            _LOGIN_STATE[provider] = {"status": "done", "msg": "session saved"}
        else:
            _LOGIN_STATE[provider] = {
                "status": "error",
                "msg": "could not capture session (log in and use the site, then wait)",
            }
    except _LoginCancelled:
        _LOGIN_STATE[provider] = {"status": "cancelled", "msg": "cancelled"}
    except Exception as e:
        _LOGIN_STATE[provider] = {"status": "error", "msg": str(e)}
    finally:
        _LOGIN_CANCEL.discard(provider)


def _default_chrome_profile():
    local = os.environ.get("LOCALAPPDATA") or ""
    p = os.path.join(local, "Google", "Chrome", "User Data")
    return p if os.path.isdir(p) else None


def _chrome_path():
    cands = (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    )
    for p in cands:
        if os.path.isfile(p):
            return p
    return None


def _chrome_running():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq chrome.exe", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return "chrome.exe" in out.stdout
    except Exception:
        return True


async def _auto_login(provider: str):
    try:
        import nodriver as uc
    except ImportError:
        raise RuntimeError("install nodriver:  pip install nodriver")

    spec = PROVIDER_DEFS[provider]
    port = int(os.environ.get("GEMINI_LOGIN_PORT", "9222"))
    attached = False
    browser = None
    for attempt in range(2):
        try:
            browser = await uc.start(host="127.0.0.1", port=port)
            attached = True
            break
        except Exception:
            browser = None
        if attempt == 0 and not _chrome_running():
            path = _chrome_path()
            profile = _default_chrome_profile()
            if path and profile:
                try:
                    subprocess.Popen(
                        [
                            path,
                            f"--remote-debugging-port={port}",
                            f"--user-data-dir={profile}",
                        ],
                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                    )
                except Exception:
                    pass
                await asyncio.sleep(4)
        elif attempt == 0:
            raise RuntimeError(
                "Chrome sedang berjalan tanpa port debug. Tutup Chrome dulu, "
                "lalu jalankan chrome_debug.bat, lalu coba login lagi."
            )
    if browser is None:
        raise RuntimeError(
            f"tidak bisa terhubung ke Chrome (port {port}). "
            "Tutup Chrome lalu jalankan chrome_debug.bat, lalu coba lagi."
        )
    page = None
    try:
        page = await browser.get(spec["url"])
        captured = {"auth": "", "ls": ""}

        async def on_req(evt):
            url = getattr(evt, "url", "")
            headers = getattr(evt, "headers", {})
            if not url or captured["auth"]:
                return
            a = headers.get("authorization") or headers.get("Authorization")
            if a:
                captured["auth"] = a

        try:
            await page.add_handler(uc.cdp.network.RequestWillBeSent, on_req)
            await page.send(uc.cdp.network.enable())
        except Exception:
            pass

        if provider == "claude":
            try:
                captured["ls"] = (
                    await page.evaluate("localStorage.getItem('claude_api_key')||''")
                    or ""
                )
            except Exception:
                captured["ls"] = ""

        deadline = time.time() + 300
        done = False
        fails = 0
        while time.time() < deadline and not done:
            if provider in _LOGIN_CANCEL:
                raise _LoginCancelled()
            try:
                c = {x.name: x.value for x in await page.cookies.all()}
                fails = 0
            except Exception:
                fails += 1
                c = {}
                if fails >= 2:
                    raise _LoginCancelled()
            if provider == "chatgpt" and c.get("__Secure-next-auth.session-token"):
                done = True
            elif provider == "claude" and (captured["ls"] or c.get("sessionKey")):
                done = True
            elif provider in ("deepseek", "grok", "kimi", "glm", "qwen", "manus"):
                if captured["auth"]:
                    done = True
                elif c and _looks_logged_in(c):
                    done = True
            else:
                done = True
            if not done:
                await asyncio.sleep(3)

        c = {}
        try:
            c = {x.name: x.value for x in await page.cookies.all()}
        except Exception:
            if not (captured["auth"] or captured["ls"]):
                raise _LoginCancelled()
        data: dict = {"cookies": c}
        if captured["auth"]:
            data["authorization"] = captured["auth"]
        if captured["ls"]:
            data["claude_api_key"] = captured["ls"]
        if provider == "chatgpt":
            try:
                data["access_token"] = (
                    await page.evaluate(
                        "fetch('/api/auth/session').then(r=>r.json()).then(d=>d.accessToken||'')"
                    )
                    or ""
                )
                data["oai_did"] = c.get("oai-did", "")
            except Exception:
                pass

        ok = bool(
            data.get("access_token")
            or data.get("authorization")
            or data.get("claude_api_key")
            or c
        )
        return data if ok else None
    finally:
        try:
            if attached and page is not None:
                await page.close()
        except Exception:
            pass
        try:
            await browser.stop()
        except Exception:
            pass


def _looks_logged_in(c: dict) -> bool:
    markers = (
        "session",
        "token",
        "auth",
        "login",
        "sid",
        "tokenid",
        "jwt",
        "access",
        "user",
        "csrf",
    )
    return any(any(m in k.lower() for m in markers) for k in c)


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


# ─── Claude web backend ───────────────────────────────────────────────────────

CLAUDE_BASE = "https://claude.ai"


def claude_web_chat(messages, model: str, timeout: int = 300):
    """Claude web chat via claude.ai/api/chat (login session)."""
    if not _HTTPX:
        raise RuntimeError("httpx required: pip install httpx")
    auth = load_auth("claude")
    key = auth.get("claude_api_key", "")
    cookies = auth.get("cookies") or {}
    if not key and not cookies:
        raise RuntimeError(
            "claude web session missing. Run login from the dashboard or: "
            "python gemini_web2api.py --login claude"
        )
    headers = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36",
        "content-type": "application/json",
        "accept": "text/event-stream",
        "origin": CLAUDE_BASE,
        "referer": f"{CLAUDE_BASE}/",
    }
    if key:
        headers["authorization"] = f"Bearer {key}"
    if cookies:
        headers["cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())

    body = {
        "model": model or "claude-sonnet-4-5",
        "messages": [
            {"role": m.get("role", "user"), "content": m.get("content", "")}
            for m in messages
            if isinstance(m.get("content"), str)
        ],
        "system": "",
    }
    r = _HTTPX.post(
        f"{CLAUDE_BASE}/api/chat", json=body, headers=headers, timeout=timeout
    )
    if r.status_code in (401, 403, 429, 500):
        raise RuntimeError(f"claude backend rejected: HTTP {r.status_code}")
    r.raise_for_status()
    return _parse_claude_sse(r.text), None


def _parse_claude_sse(raw: str) -> str:
    out = []
    for line in raw.splitlines():
        if not line.startswith("data: "):
            continue
        p = line[6:]
        if p == "[DONE]":
            break
        try:
            o = json.loads(p)
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict) and o.get("type") == "content_block_delta":
            d = o.get("delta")
            if isinstance(d, dict):
                out.append(d.get("text", ""))
    return "".join(out)


WEB_BACKENDS = {
    "deepseek_web": deepseek_web_chat,
    "chatgpt_web": chatgpt_web_chat,
    "claude_web": claude_web_chat,
}


def call_web_backend(backend: str, messages, model: str, timeout: int = 180):
    fn = WEB_BACKENDS.get(backend)
    if not fn:
        return None
    return fn(messages, model, timeout)
