import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from backend.app.services.summarize import extractive_summary

def test_extractive_summary_basic():
    chunks = [(1, "This is a sentence that is definitely longer than sixty characters to pass the filter.")]
    out = extractive_summary(chunks)
    assert "[^1]" in out
