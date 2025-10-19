import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from backend.app.services.rank import score_result, rank_results

def test_score_prefers_longer_title_and_snippet():
    a = {"title": "Short", "snippet": "tiny", "url": "https://example.com"}
    b = {"title": "A much longer title for testing", "snippet": "This is a longer snippet with more context.", "url": "https://example.com/b"}
    assert score_result(b) > score_result(a)

def test_rank_deduplicates():
    results = [
        {"title": "One", "url": "https://example.com/a"},
        {"title": "One dup", "url": "https://example.com/a"},
        {"title": "Two", "url": "https://example.com/b"},
    ]
    ranked = rank_results(results, k=5)
    urls = [r.get("href") or r.get("url") for r in ranked]
    assert len(urls) == len(set(urls))
