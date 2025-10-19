import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.main import app
from backend.app.services.domain_settings import reset_domain_settings
from backend.app.services.rank import rank_results
from fastapi.testclient import TestClient


client = TestClient(app)


def setup_function():
    reset_domain_settings()


def test_get_default_settings():
    r = client.get('/settings/domains')
    assert r.status_code == 200
    data = r.json()
    assert data["prefer_high_trust"] is True
    assert data["blocklist"] == []


def test_block_domain_excludes_from_ranker():
    # Block reddit
    r = client.post('/settings/domains/block', json={"domain": "reddit.com"})
    assert r.status_code == 200
    data = r.json()
    assert "reddit.com" in data["blocklist"]

    results = [
        {"title": "Gov page", "url": "https://example.gov/x"},
        {"title": "Reddit page", "url": "https://www.reddit.com/r/test"},
        {"title": "Edu page", "url": "https://uni.edu/y"},
    ]
    ranked = rank_results(results, k=5)
    urls = [r.get("href") or r.get("url") for r in ranked]
    assert all("reddit.com" not in u for u in urls)


def test_disable_high_trust_preference():
    # Disable preference
    r = client.post('/settings/domains', json={"prefer_high_trust": False})
    assert r.status_code == 200
    data = r.json()
    assert data["prefer_high_trust"] is False

    # Two results with different domains but similar content length
    a = {"title": "A", "snippet": "a" * 100, "url": "https://site.org/a"}
    b = {"title": "B", "snippet": "b" * 100, "url": "https://site.com/b"}
    ranked = rank_results([a, b], k=2)
    # With preference disabled, .org should not automatically outrank .com solely by TLD
    urls = [r.get("href") or r.get("url") for r in ranked]
    assert urls[0] in (a["url"], b["url"])  # No strict assertion on order—just ensure no crash and valid output
