import asyncio
import httpx
import trafilatura
import os
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential

USER_AGENT = os.getenv("USER_AGENT", "FactFinderAI/0.1 (+https://example.com)")
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))

@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=0.7, min=0.5, max=4))
async def fetch_url(url: str, accept_language: Optional[str] = None) -> Optional[str]:
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}
    if accept_language:
        headers["Accept-Language"] = accept_language
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=headers, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        html = resp.text
        text = await asyncio.get_running_loop().run_in_executor(None, trafilatura.extract, html)
        return text or None
