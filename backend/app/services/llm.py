import os
import httpx

OPENAI_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-pro-latest")

# A neutral, behaviour-focused system prompt to encourage concise, conversational,
# and evidence-forward answers. This avoids impersonation while making responses
# feel assistant-like (concise, cites sources when available, admits uncertainty).
DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, conversational research assistant. Answer clearly and concisely, "
    "use a friendly tone, and cite evidence when available using the citation markers provided. "
    "If information is uncertain or unavailable, state that and explain how confident you are."
)


async def openai_chat(messages, model=OPENAI_MODEL, api_key=OPENAI_KEY):
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": messages, "temperature": 0.2}
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        # Defensive access: handle both string and structured content
        msg = data["choices"][0].get("message", {})
        content = msg.get("content")
        if isinstance(content, str):
            return content
        # Some responses may be a dict with 'parts' or list — try best-effort
        if isinstance(content, list):
            return "\n".join(str(p) for p in content)
        return str(content)


async def gemini_chat(messages, model=GEMINI_MODEL, api_key=GEMINI_KEY):
    # Gemini's generateContent expects 'contents' where each content item has role & parts
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    contents = []
    for m in messages:
        # messages are expected as dicts with 'role' and 'content'
        role = m.get("role", "user")
        text = m.get("content", "")
        contents.append({"role": role, "parts": [{"text": text}]})
    payload = {"contents": contents}
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        # Defensive extraction of text
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            # Fallback: stringify response
            return str(data)


async def llm_chat(messages):
    """Send a chat-style message list to the configured LLM provider.

    Ensures a helpful system prompt exists (if the caller didn't provide one).
    Returns the assistant text as a string.
    """
    if not isinstance(messages, list):
        raise ValueError("messages must be a list of {role,content} objects")

    # Ensure a system message is present so the assistant behaves conversationally.
    has_system = any(m.get("role") == "system" for m in messages)
    if not has_system:
        messages = [{"role": "system", "content": DEFAULT_SYSTEM_PROMPT}] + messages

    if GEMINI_KEY:
        return await gemini_chat(messages)
    elif OPENAI_KEY:
        return await openai_chat(messages)
    else:
        raise RuntimeError("No LLM API key configured.")


async def openai_chat_stream(messages, model=OPENAI_MODEL, api_key=OPENAI_KEY):
    """Async generator yielding content tokens from OpenAI Chat Completions stream."""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": messages, "temperature": 0.2, "stream": True}
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line:
                    continue
                if line.startswith("data: "):
                    data_str = line[len("data: "):].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        obj = httpx.Response(200, json=None)  # placeholder to appease types
                        import json as _json
                        chunk = _json.loads(data_str)
                        choices = chunk.get("choices", [])
                        if not choices:
                            continue
                        delta = choices[0].get("delta") or {}
                        content = delta.get("content")
                        if content:
                            yield content
                    except Exception:
                        # ignore malformed lines
                        continue


async def gemini_chat_stream(messages, model=GEMINI_MODEL, api_key=GEMINI_KEY):
    """Best-effort streaming for Gemini: fallback to single non-streaming chunk."""
    # Fallback: call non-streaming and yield once
    text = await gemini_chat(messages, model=model, api_key=api_key)
    yield text


async def llm_chat_stream(messages):
    """Async generator yielding tokens from configured provider."""
    # Ensure system prompt exists, like llm_chat
    has_system = any(m.get("role") == "system" for m in messages)
    if not has_system:
        messages = [{"role": "system", "content": DEFAULT_SYSTEM_PROMPT}] + messages

    if GEMINI_KEY:
        async for tok in gemini_chat_stream(messages):
            yield tok
    elif OPENAI_KEY:
        async for tok in openai_chat_stream(messages):
            yield tok
    else:
        raise RuntimeError("No LLM API key configured.")
