
# Agentic RAG pipeline using modular agent, retriever, tools, orchestrator
from .agent import Agent
from ..models import ResearchRequest, ResearchResult, Citation, ResearchChunk

async def run_research(req: ResearchRequest) -> ResearchResult:
    agent = Agent()
    result = await agent.run(
        req.query,
        max_steps=4,
        max_pages=req.max_pages,
        use_llm=req.use_llm,
        user_id=req.user_id,
        session_id=req.session_id,
        language=req.language,
        style=req.style,
        brand_voice=req.brand_voice,
        history=req.history or [],
    )
    # Convert dict result to ResearchResult
    citations = [Citation(**c) for c in result['citations']]
    chunks = [ResearchChunk(**ch) for ch in result['chunks']]
    return ResearchResult(
        answer=result['answer'],
        citations=citations,
        chunks=chunks,
        query=req.query,
        steps=result.get('steps', []),
        error=result.get('error')
    )
