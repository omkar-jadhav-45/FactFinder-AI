import sys, os
import asyncio

# Ensure backend package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.services.langgraph_orchestrator import LangGraphOrchestrator


class DummyRetriever:
    async def retrieve(self, query, max_pages=8, user_id=None, session_id=None, language="english"):
        # Return a couple of mock docs
        return [
            {"title": "Doc A", "url": "https://example.com/a", "snippet": "A"},
            {"title": "Doc B", "url": "https://example.com/b", "snippet": "B"},
        ]

    async def fetch_content(self, url, language="english"):
        # Always return a simple page content string
        return f"Content for {url}. This is enough to be chunked."


class DummyToolsWithPlan:
    def chunk(self, text, max_len=900):
        # Return a fixed number of chunks regardless of input for predictable counts
        return ["chunk-1", "chunk-2"]

    async def summarize(self, chunks, use_llm=False, question=None, language="english"):
        return "Answer from dummy summarize"

    async def plan(self, context, question, language="english"):
        return "Plan: gather evidence and synthesize"


class DummyToolsNoPlan(DummyToolsWithPlan):
    async def plan(self, context, question, language="english"):
        # Simulate no LLM/plan available
        raise RuntimeError("No LLM available")


def test_orchestrator_steps_with_plan():
    orch = LangGraphOrchestrator(DummyRetriever(), DummyToolsWithPlan())
    res = asyncio.run(orch.run("test query", max_steps=2, max_pages=3, use_llm=False))

    assert isinstance(res, dict)
    assert res.get("answer") == "Answer from dummy summarize"
    steps = res.get("steps")
    assert isinstance(steps, list) and len(steps) >= 1

    first = steps[0]
    # 2 docs x 2 chunks per doc
    assert first.get("evidence_count") == 4
    # tool plan may be used or orchestrator-generated plan string exists
    assert isinstance(first.get("plan"), str)


def test_orchestrator_steps_no_plan():
    orch = LangGraphOrchestrator(DummyRetriever(), DummyToolsNoPlan())
    res = asyncio.run(orch.run("test query", max_steps=1, max_pages=2, use_llm=False))

    steps = res.get("steps")
    assert isinstance(steps, list) and len(steps) == 1

    first = steps[0]
    # Plan key exists and is a string (orchestrator populates plan even if tool plan fails)
    assert "plan" in first and isinstance(first.get("plan"), str)
