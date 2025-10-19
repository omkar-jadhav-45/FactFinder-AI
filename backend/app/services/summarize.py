import os
from typing import List, Tuple
import os
from .utils import chunk_text
from .llm import llm_chat, llm_chat_stream

# Optional tiktoken-based tokenizer for better token estimates; fallback to heuristic
try:
    import tiktoken  # type: ignore
    _ENCODING_NAME_PREF = os.getenv("TIKTOKEN_ENCODING", "o200k_base")
    try:
        _ENCODING = tiktoken.get_encoding(_ENCODING_NAME_PREF)
    except Exception:
        _ENCODING = tiktoken.get_encoding("cl100k_base")
except Exception:  # pragma: no cover - best-effort import
    tiktoken = None
    _ENCODING = None


def _approx_token_len(text: str) -> int:
    if not text:
        return 0
    if _ENCODING is not None:
        try:
            return len(_ENCODING.encode(text))
        except Exception:
            pass
    # Fallback heuristic: ~4 chars per token
    return max(1, len(text) // 4)


def _trim_history_by_tokens(history, max_tokens: int = 1200):
    """Return a trimmed list of {role,content} messages within a token budget.

    - Includes only 'user' and 'assistant' roles
    - Accumulates from the end (most recent) until the budget is reached
    - Returns messages in chronological order
    """
    if not isinstance(history, list) or max_tokens <= 0:
        return []
    acc = []
    used = 0
    for m in reversed(history):
        r = m.get("role")
        c = m.get("content")
        if r not in ("user", "assistant") or not isinstance(c, str) or not c:
            continue
        tlen = _approx_token_len(c)
        # Add a small per-message overhead
        overhead = 4
        if used + tlen + overhead > max_tokens:
            break
        acc.append({"role": r, "content": c})
        used += tlen + overhead
    acc.reverse()
    return acc

def extractive_summary(chunks: List[Tuple[int, str]], max_sentences: int = 6, language: str = "english") -> str:
    """Extract key sentences from chunks, filtering for the specified language."""
    sentences = []
    for cid, text in chunks:
        for s in text.split('.'):
            s = s.strip()
            # Basic language filtering - check if text contains expected character sets
            if len(s) > 60 and is_valid_language(s, language):
                sentences.append((cid, s))
            if len(sentences) >= max_sentences:
                break
        if len(sentences) >= max_sentences:
            break
    out = []
    for cid, s in sentences[:max_sentences]:
        out.append(f"{s.strip()}. [^{cid}]")
    return "\n\n".join(out) if out else "No content extracted."

def is_valid_language(text: str, language: str) -> bool:
    """Check if text is likely in the specified language."""
    if language.lower() == "english":
        # English should primarily use ASCII/Latin characters
        latin_chars = sum(1 for c in text if ord(c) < 128)
        return (latin_chars / len(text)) > 0.7 if text else False
    elif language.lower() == "hindi":
        # Hindi uses Devanagari script (U+0900 to U+097F)
        devanagari_chars = sum(1 for c in text if 0x0900 <= ord(c) <= 0x097F)
        return (devanagari_chars / len(text)) > 0.2 if text else False
    elif language.lower() == "marathi":
        # Marathi also uses Devanagari script
        devanagari_chars = sum(1 for c in text if 0x0900 <= ord(c) <= 0x097F)
        return (devanagari_chars / len(text)) > 0.2 if text else False
    return True  # Default to accepting content

async def synthesize_with_llm(chunks: List[Tuple[int, str]], question: str, language: str = "english", style: str | None = None, history=None, brand_voice: str | None = None) -> str:
    # Use Gemini or OpenAI for synthesis if configured, else fallback
    language_names = {
        "english": "English",
        "hindi": "Hindi",
        "marathi": "Marathi"
    }
    lang_name = language_names.get(language.lower(), "English")
    
    try:
        context = "\n\n".join([f"[{cid}] {txt}" for cid, txt in chunks[:10]]) if chunks else "(No web evidence available)"
        style_instructions = {
            None: "Aim for a balanced, clear answer.",
            "balanced": "Aim for a balanced, clear answer.",
            "concise": "Be as concise as possible while preserving key facts.",
            "formal": "Use a professional and formal tone.",
            "step-by-step": "Explain step by step, using short numbered steps before the final answer.",
            "teacher": "Adopt a patient teacher's tone. Use simple analogies and check understanding.",
            "skeptical": "Be cautiously skeptical. Note assumptions and point out uncertainties.",
            "executive-summary": "Lead with a brief executive summary, then 2–3 concise bullet points.",
        }
        tone = style_instructions.get(style, style_instructions[None])
        brand = (brand_voice or "").strip()
        brand_hint = f" Follow this brand voice: {brand}." if brand else ""
        prompt = (
            f"You are a research assistant. Given the following evidence chunks (with citation numbers), "
            f"write a well-cited answer IN {lang_name} ONLY. "
            f"{tone}{brand_hint} Use [^n] for citations.\n\n"
            f"Question: {question}\n\nEvidence:\n{context}\n\nAnswer:"
        )
        messages = [
            {"role": "system", "content": f"You are a helpful research assistant. Always respond in {lang_name}."}
        ]
        # Token-based history truncation
        trimmed = _trim_history_by_tokens(history or [], max_tokens=1200)
        messages.extend(trimmed)
        messages.append({"role": "user", "content": prompt})
        return await llm_chat(messages)
    except Exception:
        return extractive_summary(chunks or [], language=language)


async def synthesize_with_llm_stream(chunks: List[Tuple[int, str]], question: str, language: str = "english", style: str | None = None, history=None, brand_voice: str | None = None):
    """Async generator that yields answer tokens, using the same instruction set as synthesize_with_llm."""
    language_names = {
        "english": "English",
        "hindi": "Hindi",
        "marathi": "Marathi"
    }
    lang_name = language_names.get(language.lower(), "English")

    context = "\n\n".join([f"[{cid}] {txt}" for cid, txt in chunks[:10]]) if chunks else "(No web evidence available)"
    style_instructions = {
        None: "Aim for a balanced, clear answer.",
        "balanced": "Aim for a balanced, clear answer.",
        "concise": "Be as concise as possible while preserving key facts.",
        "formal": "Use a professional and formal tone.",
        "step-by-step": "Explain step by step, using short numbered steps before the final answer.",
        "teacher": "Adopt a patient teacher's tone. Use simple analogies and check understanding.",
        "skeptical": "Be cautiously skeptical. Note assumptions and point out uncertainties.",
        "executive-summary": "Lead with a brief executive summary, then 2–3 concise bullet points.",
    }
    tone = style_instructions.get(style, style_instructions[None])
    brand = (brand_voice or "").strip()
    brand_hint = f" Follow this brand voice: {brand}." if brand else ""
    prompt = (
        f"You are a research assistant. Given the following evidence chunks (with citation numbers), "
        f"write a well-cited answer IN {lang_name} ONLY. "
        f"{tone}{brand_hint} Use [^n] for citations.\n\n"
        f"Question: {question}\n\nEvidence:\n{context}\n\nAnswer:"
    )
    messages = [
        {"role": "system", "content": f"You are a helpful research assistant. Always respond in {lang_name}."}
    ]
    trimmed = _trim_history_by_tokens(history or [], max_tokens=1200)
    messages.extend(trimmed)
    messages.append({"role": "user", "content": prompt})

    async for token in llm_chat_stream(messages):
        yield token
