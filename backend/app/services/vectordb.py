import os
import httpx

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENV = os.getenv("PINECONE_ENV")
PINECONE_INDEX = os.getenv("PINECONE_INDEX")

class VectorDB:
    def __init__(self):
        self.qdrant = QDRANT_URL is not None
        self.pinecone = PINECONE_API_KEY is not None

    async def upsert(self, vectors, metadatas):
        if self.qdrant:
            return await self._qdrant_upsert(vectors, metadatas)
        elif self.pinecone:
            return await self._pinecone_upsert(vectors, metadatas)
        else:
            return None

    async def search(self, query_vector, top_k=5):
        if self.qdrant:
            return await self._qdrant_search(query_vector, top_k)
        elif self.pinecone:
            return await self._pinecone_search(query_vector, top_k)
        else:
            return []

    async def _qdrant_upsert(self, vectors, metadatas):
        url = f"{QDRANT_URL}/collections/factfinder/points?wait=true"
        headers = {"api-key": QDRANT_API_KEY} if QDRANT_API_KEY else {}
        points = [{"id": i, "vector": v, "payload": m} for i, (v, m) in enumerate(zip(vectors, metadatas))]
        payload = {"points": points}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.put(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()

    async def _qdrant_search(self, query_vector, top_k):
        url = f"{QDRANT_URL}/collections/factfinder/points/search"
        headers = {"api-key": QDRANT_API_KEY} if QDRANT_API_KEY else {}
        payload = {"vector": query_vector, "limit": top_k}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json().get("result", [])

    async def _pinecone_upsert(self, vectors, metadatas):
        url = f"https://{PINECONE_INDEX}-{PINECONE_ENV}.svc.pinecone.io/vectors/upsert"
        headers = {"Api-Key": PINECONE_API_KEY, "Content-Type": "application/json"}
        points = [{"id": str(i), "values": v, "metadata": m} for i, (v, m) in enumerate(zip(vectors, metadatas))]
        payload = {"vectors": points}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()

    async def _pinecone_search(self, query_vector, top_k):
        url = f"https://{PINECONE_INDEX}-{PINECONE_ENV}.svc.pinecone.io/query"
        headers = {"Api-Key": PINECONE_API_KEY, "Content-Type": "application/json"}
        payload = {"vector": query_vector, "topK": top_k, "includeMetadata": True}
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json().get("matches", [])
