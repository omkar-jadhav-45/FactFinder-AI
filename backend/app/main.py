import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import ValidationError, BaseModel
from .models import ResearchRequest, ResearchResult, IngestRequest
from .services.pipeline import run_research
from .services.vectordb import VectorDB
from .services.retriever import Retriever
from .services.tools import Toolset
from .services.agent import Agent
from .services.summarize import synthesize_with_llm_stream
from .services.metadata_db import get_logging_enabled_default, get_logging_enabled_effective, set_logging_enabled
from .services.domain_settings import get_domain_settings, set_domain_settings, add_blocked_domain, remove_blocked_domain
from .services.search import web_search
import time

load_dotenv()
app = FastAPI(title="FactFinder AI API", version="0.1.0")

# Serve static frontend with proper path handling
frontend_path = Path(__file__).parent.parent.parent / 'frontend' / 'static'
if not frontend_path.exists():
    # Fallback for different project structures
    frontend_path = Path(__file__).parent.parent.parent / 'frontend' / 'static'

# Only mount if directory exists
if frontend_path.exists() and frontend_path.is_dir():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")
    
    @app.get("/")
    async def root():
        index_path = frontend_path / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path))
        return {"message": "FactFinder AI API", "docs": "/docs"}
else:
    @app.get("/")
    async def root():
        return {
            "message": "FactFinder AI API",
            "status": "running",
            "docs": "/docs",
            "health": "/health"
        }

# Allowed dev origins (VS Code Live Server and backend-served UI)
allow_all = os.getenv('ALLOW_ALL_ORIGINS', '0') == '1'
if allow_all:
    # Development convenience: allow any origin (not for production)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    origins = [
        os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:8000"),
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/diag/search")
async def diag_search(q: str = "diagnostic", max_results: int = 3, language: str = "english"):
    start = time.perf_counter()
    results = await web_search(q, max_results=max_results, language=language)
    duration_ms = (time.perf_counter() - start) * 1000
    return {
        "provider": "ddgs/duckduckgo",
        "query": q,
        "language": language,
        "duration_ms": round(duration_ms, 1),
        "count": len(results),
        "sample": results[:min(3, len(results))],
    }


@app.get("/settings/metadata")
async def get_metadata_logging():
    return {
        "default": get_logging_enabled_default(),
        "effective": get_logging_enabled_effective(),
        "dsn_present": bool(os.getenv("PG_DSN")),
    }


class TogglePayload(BaseModel):
    enabled: bool


@app.post("/settings/metadata")
async def set_metadata_logging(payload: TogglePayload):
    set_logging_enabled(bool(payload.enabled))
    return {"effective": get_logging_enabled_effective()}


# Domain settings models and endpoints
class DomainSettingsPayload(BaseModel):
    blocklist: list[str] | None = None
    prefer_high_trust: bool | None = None


@app.get("/settings/domains")
async def get_domains_settings():
    return get_domain_settings()


@app.post("/settings/domains")
async def update_domains_settings(payload: DomainSettingsPayload):
    return set_domain_settings(blocklist=payload.blocklist, prefer_high_trust=payload.prefer_high_trust)


class DomainEntryPayload(BaseModel):
    domain: str


@app.post("/settings/domains/block")
async def block_domain(payload: DomainEntryPayload):
    return add_blocked_domain(payload.domain)


@app.post("/settings/domains/unblock")
async def unblock_domain(payload: DomainEntryPayload):
    return remove_blocked_domain(payload.domain)


@app.post("/research", response_model=ResearchResult)
async def research(req: ResearchRequest):
    try:
        result = await run_research(req)
        return result
    except ValidationError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest")
async def ingest(payload: IngestRequest):
    try:
        # Simple ingest: embed and upsert into vector DB with metadata
        vectordb = VectorDB()
        retriever = Retriever()
        vectors = []
        metas = []
        for doc in payload.documents:
            emb = await retriever.embed(doc.text)
            if not emb:
                continue
            vectors.append(emb)
            metas.append({
                'title': doc.title or '',
                'url': str(doc.url) if doc.url else '',
                'snippet': doc.snippet or '',
                'source': 'ingest'
            })
        if vectors:
            await vectordb.upsert(vectors, metas)
        return {"ingested": len(vectors)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/research/stream")
async def research_stream(req: ResearchRequest):
    """Stream the assistant's answer tokens as they arrive, using the same evidence pipeline.

    Note: This endpoint streams only the answer text. The client should fetch citations separately if needed.
    """
    try:
        # Reuse the pipeline steps for retrieval but stream the synthesis
        agent = Agent()
        # Manually run the first part to collect evidence quickly
        retriever = agent.retriever
        tools = agent.tools
        docs = await retriever.retrieve(req.query, max_pages=req.max_pages, user_id=req.user_id, session_id=req.session_id, language=req.language)

        # If no docs, stream LLM-only response
        async def streamer():
            import asyncio as _asyncio
            if not docs:
                async for tok in synthesize_with_llm_stream([], req.query, language=req.language, style=req.style, history=req.history or [], brand_voice=req.brand_voice):
                    yield f"data: {tok}\n\n"
                yield "data: [DONE]\n\n"
                return

            # Fetch pages concurrently
            fetch_tasks = [retriever.fetch_content(d['url'], language=req.language) for d in docs]
            pages = await _asyncio.gather(*fetch_tasks, return_exceptions=True)
            chunks = []
            for i, (doc, page) in enumerate(zip(docs, pages), start=1):
                if isinstance(page, Exception) or not page:
                    continue
                for ch in tools.chunk(page):
                    chunks.append((i, ch))

            # Stream synthesis over collected chunks
            async for tok in synthesize_with_llm_stream(chunks, req.query, language=req.language, style=req.style, history=req.history or [], brand_voice=req.brand_voice):
                yield f"data: {tok}\n\n"
            yield "data: [DONE]\n\n"

        # Stream as text/event-stream (SSE)
        return StreamingResponse(
            streamer(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
    except ValidationError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
