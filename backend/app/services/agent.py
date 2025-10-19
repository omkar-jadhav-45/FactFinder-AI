
from .retriever import Retriever
from .tools import Toolset
from .langgraph_orchestrator import LangGraphOrchestrator

class Agent:
    def __init__(self, retriever=None, tools=None, orchestrator=None):
        self.retriever = retriever or Retriever()
        self.tools = tools or Toolset()
        # Use LangGraphOrchestrator for explicit state management and self-correction
        self.orchestrator = orchestrator or LangGraphOrchestrator(self.retriever, self.tools)

    async def run(self, query, max_steps=4, max_pages=8, use_llm=False, user_id=None, session_id=None, language="english", style="balanced", brand_voice=None, history=None):
        """Run multi-step agentic RAG reasoning with explicit state and correction."""
        return await self.orchestrator.run(
            query,
            max_steps=max_steps,
            max_pages=max_pages,
            use_llm=use_llm,
            user_id=user_id,
            session_id=session_id,
            language=language,
            style=style,
            brand_voice=brand_voice,
            history=history or [],
        )
