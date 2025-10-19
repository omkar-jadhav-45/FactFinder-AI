import os
import sys
import asyncio
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from backend.app.main import app
from fastapi.testclient import TestClient

from backend.app.services.retriever import Retriever
from backend.app.services import external_search as ext_search_module
from backend.app.services import search as ddg_search_module
from backend.app.services import tools as tools_module

client = TestClient(app)


def test_health():
    r = client.get('/health')
    assert r.status_code == 200
    assert r.json().get('status') == 'ok'


def _async_return(value):
    async def _inner(*args, **kwargs):
        return value
    return _inner


def test_research_llm_fallback_english(monkeypatch):
    # Prevent any real embedding or external web calls
    monkeypatch.setattr(Retriever, 'embed', _async_return(None))
    monkeypatch.setattr(ext_search_module, 'external_search', _async_return([]))
    monkeypatch.setattr(ddg_search_module, 'web_search', _async_return([]))

    # Mock the summarizer (Toolset.summarize is async)
    async def fake_summarize(self, chunks, use_llm=False, question=None, language='english'):
        return f'LLM fallback answer ({language})'

    monkeypatch.setattr(tools_module.Toolset, 'summarize', fake_summarize)

    payload = {"query": "What is CRISPR?", "max_pages": 2, "use_llm": True, "language": "english"}
    r = client.post('/research', json=payload)
    assert r.status_code == 200
    data = r.json()
    assert 'answer' in data and 'LLM fallback answer (english)' in data['answer']


def test_research_llm_fallback_hindi(monkeypatch):
    monkeypatch.setattr(Retriever, 'embed', _async_return(None))
    monkeypatch.setattr(ext_search_module, 'external_search', _async_return([]))
    monkeypatch.setattr(ddg_search_module, 'web_search', _async_return([]))

    async def fake_summarize(self, chunks, use_llm=False, question=None, language='hindi'):
        return f'LLM fallback answer ({language})'

    monkeypatch.setattr(tools_module.Toolset, 'summarize', fake_summarize)

    payload = {"query": "भारत की राजधानी क्या है?", "max_pages": 2, "use_llm": True, "language": "hindi"}
    r = client.post('/research', json=payload)
    assert r.status_code == 200
    data = r.json()
    assert 'answer' in data and 'LLM fallback answer (hindi)' in data['answer']

