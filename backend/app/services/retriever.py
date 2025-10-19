

from .search import web_search
from .fetch import fetch_url
from .rank import rank_results
from .external_search import external_search
from .vectordb import VectorDB
from .metadata_db import MetadataDB
import numpy as np
import os


class Retriever:
    def __init__(self):
        self.vectordb = VectorDB()
        self.metadb = MetadataDB()

    async def embed(self, text):
        # Use OpenAI or Gemini for embedding (OpenAI default)
        from .llm import OPENAI_KEY, OPENAI_MODEL, GEMINI_KEY
        if OPENAI_KEY:
            import httpx
            url = "https://api.openai.com/v1/embeddings"
            headers = {"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type": "application/json"}
            payload = {"model": "text-embedding-3-small", "input": text}
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                return data["data"][0]["embedding"]
        # Add Gemini or other embedding providers as needed
        return None

    async def retrieve(self, query, max_pages=8, user_id=None, session_id=None, language="english"):
        """Hybrid: semantic (vector DB) + keyword search. Log queries/sources."""
        # 1. Log query
        if user_id:
            await self.metadb.log_query(user_id, query, session_id)
        # 2. Semantic search (if vector DB enabled)
        docs = []
        query_vec = await self.embed(query)
        if query_vec is not None:
            vec_results = await self.vectordb.search(query_vec, top_k=max_pages)
            for r in vec_results:
                meta = r.get("payload") or r.get("metadata") or {}
                docs.append({
                    'title': meta.get('title', ''),
                    'url': meta.get('url', ''),
                    'snippet': meta.get('snippet', ''),
                })
        # 3. Keyword search (external or fallback)
        raw = await external_search(query, max_results=max_pages*2)
        if not raw:
            # First attempt: language-aware DDG with hint
            raw = await web_search(query, max_results=max_pages*2, language=language, add_lang_hint=True)
        if not raw:
            # Second attempt: remove lang hint to avoid over-constraining
            raw = await web_search(query, max_results=max_pages*2, language=language, add_lang_hint=False)
        if not raw and language.lower() != "english":
            # Final attempt: default to English region
            raw = await web_search(query, max_results=max_pages*2, language="english", add_lang_hint=False)
        ranked = rank_results(raw, k=max_pages)
        for r in ranked:
            url = r.get('href') or r.get('url')
            if not url:
                continue
            docs.append({
                'title': r.get('title', ''),
                'url': url,
                'snippet': r.get('body') or r.get('snippet', '') or r.get('snippet', ''),
            })
        # Deduplicate by URL
        seen = set()
        deduped = []
        for d in docs:
            if d['url'] and d['url'] not in seen:
                deduped.append(d)
                seen.add(d['url'])
        # 4. Log sources
        if user_id and session_id:
            for d in deduped:
                await self.metadb.log_retrieved_source(session_id, d['url'], d['title'], d)
        return deduped[:max_pages]

    async def fetch_content(self, url, language="english"):
        # Map language to appropriate Accept-Language header
        lang_map = {
            "english": "en-US,en;q=0.9",
            "hindi": "hi-IN,hi;q=0.9,en;q=0.3",
            "marathi": "mr-IN,mr;q=0.9,hi;q=0.5,en;q=0.3",
        }
        accept_language = lang_map.get(language.lower(), "en-US,en;q=0.9")
        return await fetch_url(url, accept_language=accept_language)
