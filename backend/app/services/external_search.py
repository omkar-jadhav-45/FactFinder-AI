import os
import httpx

TAVILY_KEY = os.getenv("TAVILY_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_API_KEY")

async def tavily_search(query, max_results=10):
    url = "https://api.tavily.com/search"
    headers = {"Authorization": f"Bearer {TAVILY_KEY}"}
    params = {"query": query, "num": max_results}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(url, params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        # Normalize to DuckDuckGo-like format
        return [{
            "title": r.get("title", ""),
            "href": r.get("url", ""),
            "snippet": r.get("description", "")
        } for r in data.get("results", [])]

async def serpapi_search(query, max_results=10):
    url = "https://serpapi.com/search.json"
    params = {"q": query, "api_key": SERPAPI_KEY, "num": max_results, "engine": "google"}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        # Normalize to DuckDuckGo-like format
        results = []
        for r in data.get("organic_results", []):
            results.append({
                "title": r.get("title", ""),
                "href": r.get("link", ""),
                "snippet": r.get("snippet", "")
            })
        return results

async def external_search(query, max_results=10):
    if TAVILY_KEY:
        return await tavily_search(query, max_results)
    elif SERPAPI_KEY:
        return await serpapi_search(query, max_results)
    else:
        return None  # Fallback to local search
