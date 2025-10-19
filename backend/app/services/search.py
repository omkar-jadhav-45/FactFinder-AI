import asyncio
import time
from typing import List
from ..utils.logging import get_logger

logger = get_logger(__name__)

# Prefer the new ddgs package; fall back to duckduckgo_search if necessary
try:
    from ddgs import DDGS  # type: ignore
except Exception:  # pragma: no cover
    from duckduckgo_search import DDGS  # type: ignore

async def web_search(query: str, max_results: int = 10, language: str = "english", add_lang_hint: bool = True) -> List[dict]:
    """
    Search the web with language filtering.
    Supported languages: english, hindi, marathi
    """
    loop = asyncio.get_running_loop()
    
    # Map language to DuckDuckGo region codes
    region_map = {
        "english": "us-en",  # United States - English
        "hindi": "in-en",    # India - English (will get Hindi content from Indian sites)
        "marathi": "in-en"   # India - English (will get Marathi content from Indian sites)
    }
    
    region = region_map.get(language.lower(), "us-en")
    
    # Add language-specific keywords to improve results
    if add_lang_hint:
        if language.lower() == "hindi":
            query = f"{query} hindi"
        elif language.lower() == "marathi":
            query = f"{query} marathi"
    
    def _search():
            start = time.perf_counter()
            with DDGS() as ddgs:
                try:
                    results = list(ddgs.text(query=query, region=region, max_results=max_results, safesearch="moderate"))
                except TypeError:
                    results = list(ddgs.text(keywords=query, region=region, max_results=max_results, safesearch="moderate"))
            duration = (time.perf_counter() - start) * 1000
            logger.info(f"ddg.search query='{query[:60]}' region={region} max={max_results} took={duration:.1f}ms count={len(results)}")
            return results
    try:
        return await loop.run_in_executor(None, _search)
    except Exception as e:
        # Robust fallback: on any search failure, return an empty list so caller can try alternatives
        logger.error(f"ddg.search failed: {e}")
        return []
