import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from backend.app.main import app
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_research_live_ddg_or_fallback():
    if not os.getenv("RUN_INTEGRATION"):
        pytest.skip("RUN_INTEGRATION not set")

    client = TestClient(app)
    r = client.post('/research', json={
        "query": "What is CRISPR?",
        "max_pages": 3,
        "use_llm": False,
        "language": "english"
    })
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data.get('answer'), str)
    # Should have either citations/chunks if fetch succeeded or a graceful message if not
    assert 'error' in data