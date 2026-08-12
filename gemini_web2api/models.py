"""Model definitions and mapping from Gemini frontend JS source."""

# MODE_CATEGORY enum from 028-6eb337387583.js:
#   1=FAST, 2=THINKING, 3=PRO, 4=AUTO, 5=FAST_DYNAMIC_THINKING, 6=FLASH_LITE

MODELS = {
    "gemini-3.6-flash": {
        "mode": 1,
        "think": 4,
        "desc": "Latest all-around model (Gemini 3.6 Flash)",
    },
    "gemini-3.5-flash": {
        "mode": 1,
        "think": 4,
        "desc": "Alias for gemini-3.6-flash (backend upgraded)",
    },
    "gemini-3.5-flash-thinking": {
        "mode": 2,
        "think": 0,
        "desc": "Deep thinking mode, longest output (~20k chars)",
    },
    "gemini-3.1-pro": {
        "mode": 3,
        "think": 4,
        "desc": "Pro model (requires cookie for real routing)",
    },
    "gemini-3.1-pro-enhanced": {
        "mode": 3,
        "think": 4,
        "extra": {"31": 2, "80": 3},
        "desc": "Pro with enhanced output (experimental)",
    },
    "gemini-auto": {
        "mode": 4,
        "think": 4,
        "desc": "Auto model selection",
    },
    "gemini-3.5-flash-thinking-lite": {
        "mode": 5,
        "think": 0,
        "desc": "Dynamic thinking with adaptive depth",
    },
    "gemini-flash-lite": {
        "mode": 6,
        "think": 4,
        "desc": "Lightweight fast model",
    },
    "gemini-3.5-flash-lite": {
        "mode": 6,
        "think": 4,
        "desc": "Fast lightweight Gemini model",
    },
    "gemini-3.1-flash-lite": {
        "mode": 6,
        "think": 4,
        "desc": "Fast lightweight Gemini model",
    },
    "gemini-3-flash-preview": {
        "mode": 1,
        "think": 4,
        "desc": "Preview Gemini flash model",
    },
    "gemini-omni-flash-preview": {
        "mode": 1,
        "think": 4,
        "desc": "Omni multimodal Gemini model",
    },
    "gemini-2.5-flash": {
        "mode": 1,
        "think": 4,
        "desc": "Older Gemini flash model",
    },
    "gemini-2.5-pro": {
        "mode": 3,
        "think": 4,
        "desc": "Older Gemini pro model",
    },
    "deepseek-chat": {
        "backend": "deepseek_web",
        "mode": 1,
        "think": 4,
        "desc": "via DeepSeek API",
    },
    "deepseek-v3": {
        "backend": "deepseek_web",
        "mode": 1,
        "think": 4,
        "desc": "via DeepSeek API",
    },
    "deepseek-reasoner": {
        "backend": "deepseek_web",
        "mode": 2,
        "think": 0,
        "desc": "via DeepSeek API",
    },
    "deepseek-r1": {
        "backend": "deepseek_web",
        "mode": 2,
        "think": 0,
        "desc": "via DeepSeek API",
    },
    "deepseek-v4-pro": {
        "backend": "deepseek_web",
        "mode": 2,
        "think": 0,
        "desc": "via DeepSeek API",
    },
    "deepseek-v4-flash": {
        "backend": "deepseek_web",
        "mode": 1,
        "think": 4,
        "desc": "via DeepSeek API",
    },
    "glm-4.7": {
        "backend": "glm",
        "mode": 1,
        "think": 4,
        "desc": "via GLM API",
    },
    "glm-4.6": {
        "backend": "glm",
        "mode": 1,
        "think": 4,
        "desc": "via GLM API",
    },
    "glm-5.2": {
        "backend": "glm",
        "mode": 2,
        "think": 0,
        "desc": "via GLM API",
    },
    "glm-4-flash": {
        "backend": "glm",
        "mode": 6,
        "think": 4,
        "desc": "via GLM API",
    },
    "kimi-k2": {
        "backend": "kimi",
        "mode": 1,
        "think": 4,
        "desc": "via Kimi API",
    },
    "kimi-k3": {
        "backend": "kimi",
        "mode": 2,
        "think": 0,
        "desc": "via Kimi API",
    },
    "kimi-latest": {
        "backend": "kimi",
        "mode": 1,
        "think": 4,
        "desc": "via Kimi API",
    },
    "moonshot-v1-128k": {
        "backend": "kimi",
        "mode": 1,
        "think": 4,
        "desc": "via Kimi API",
    },
    "qwen-plus": {
        "backend": "qwen",
        "mode": 1,
        "think": 4,
        "desc": "via Qwen API",
    },
    "qwen-max": {
        "backend": "qwen",
        "mode": 1,
        "think": 4,
        "desc": "via Qwen API",
    },
    "qwen3.8-max": {
        "backend": "qwen",
        "mode": 2,
        "think": 0,
        "desc": "via Qwen API",
    },
    "qwen-turbo": {
        "backend": "qwen",
        "mode": 6,
        "think": 4,
        "desc": "via Qwen API",
    },
    "gpt-4o": {
        "backend": "chatgpt_web",
        "mode": 1,
        "think": 4,
        "desc": "via OpenAI API",
    },
    "gpt-4o-mini": {
        "backend": "chatgpt_web",
        "mode": 6,
        "think": 4,
        "desc": "via OpenAI API",
    },
    "gpt-5": {
        "backend": "chatgpt_web",
        "mode": 2,
        "think": 0,
        "desc": "via OpenAI API",
    },
    "gpt-5.6": {
        "backend": "chatgpt_web",
        "mode": 2,
        "think": 0,
        "desc": "via OpenAI API",
    },
    "gpt-5.6-mini": {
        "backend": "chatgpt_web",
        "mode": 6,
        "think": 4,
        "desc": "via OpenAI API",
    },
    "o1": {
        "backend": "chatgpt_web",
        "mode": 2,
        "think": 0,
        "desc": "via OpenAI API",
    },
    "o3-mini": {
        "backend": "chatgpt_web",
        "mode": 2,
        "think": 4,
        "desc": "via OpenAI API",
    },
    "gpt-4.1": {
        "backend": "chatgpt_web",
        "mode": 1,
        "think": 4,
        "desc": "via OpenAI API",
    },
    "claude-sonnet-5": {
        "backend": "claude_web",
        "mode": 2,
        "think": 0,
        "desc": "via Anthropic API",
    },
    "claude-opus-5": {
        "backend": "claude_web",
        "mode": 3,
        "think": 4,
        "desc": "via Anthropic API",
    },
    "claude-3-5-sonnet": {
        "backend": "claude_web",
        "mode": 2,
        "think": 0,
        "desc": "via Anthropic API",
    },
    "claude-haiku-4-5": {
        "backend": "claude_web",
        "mode": 6,
        "think": 4,
        "desc": "via Anthropic API",
    },
    "grok-4.20": {
        "backend": "grok",
        "mode": 2,
        "think": 0,
        "desc": "via xAI API",
    },
    "grok-3": {
        "backend": "grok",
        "mode": 2,
        "think": 0,
        "desc": "via xAI API",
    },
    "llama-3.3-70b": {
        "backend": "groq",
        "mode": 1,
        "think": 4,
        "desc": "via Groq API",
    },
    "llama-3.1-405b": {
        "backend": "groq",
        "mode": 1,
        "think": 4,
        "desc": "via Groq API",
    },
    "mistral-large": {
        "backend": "mistral",
        "mode": 1,
        "think": 4,
        "desc": "via Mistral API",
    },
    "llama-3-70b": {
        "backend": "meta",
        "mode": 1,
        "think": 4,
        "desc": "via Meta (Together) API",
    },
    "llama-3.1-8b": {
        "backend": "meta",
        "mode": 6,
        "think": 4,
        "desc": "via Meta (Together) API",
    },
    "llama-4-maverick": {
        "backend": "meta",
        "mode": 1,
        "think": 4,
        "desc": "via Meta (Together) API",
    },
    "grok-4.5": {
        "backend": "grok",
        "mode": 2,
        "think": 0,
        "desc": "via xAI API",
    },
    "grok-latest": {
        "backend": "grok",
        "mode": 2,
        "think": 0,
        "desc": "via xAI API",
    },
    "mistral-medium": {
        "backend": "mistral",
        "mode": 1,
        "think": 4,
        "desc": "via Mistral API",
    },
    "mistral-small": {
        "backend": "mistral",
        "mode": 6,
        "think": 4,
        "desc": "via Mistral API",
    },
    "deepseek-v3.2": {
        "backend": "deepseek_web",
        "mode": 1,
        "think": 4,
        "desc": "via DeepSeek API",
    },
    "qwen3.8-plus": {
        "backend": "qwen",
        "mode": 1,
        "think": 4,
        "desc": "via Qwen API",
    },
    "qwen3.8-flash": {
        "backend": "qwen",
        "mode": 6,
        "think": 4,
        "desc": "via Qwen API",
    },
    "glm-4.5": {
        "backend": "glm",
        "mode": 1,
        "think": 4,
        "desc": "via GLM API",
    },
    "kimi-k2.7": {
        "backend": "kimi",
        "mode": 1,
        "think": 4,
        "desc": "via Kimi API",
    },
    "claude-3-7-sonnet": {
        "backend": "claude_web",
        "mode": 2,
        "think": 0,
        "desc": "via Anthropic API",
    },
    "claude-haiku-4": {
        "backend": "claude_web",
        "mode": 6,
        "think": 4,
        "desc": "via Anthropic API",
    },
}


def resolve_model(model_name: str, default: str = "gemini-3.6-flash"):
    """Resolve model name to (name, mode_id, think_mode, error, extra_fields).

    Unknown model names fall back to default rather than erroring,
    since upstream clients may request arbitrary model identifiers.
    """
    think_override = None
    if "@think=" in model_name:
        model_name, think_str = model_name.rsplit("@think=", 1)
        try:
            think_override = int(think_str)
        except ValueError:
            return None, None, None, f"Invalid think level: {think_str}", None
    cfg = MODELS.get(model_name)
    if not cfg:
        from .gemini import log

        log(f"Unknown model '{model_name}', falling back to '{default}'")
        model_name = default
        cfg = MODELS[default]
    mode_id = cfg["mode"]
    think_mode = think_override if think_override is not None else cfg["think"]
    extra = cfg.get("extra")
    return model_name, mode_id, think_mode, None, extra
