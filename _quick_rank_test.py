from backend.app.services.rank import rank_results

results = [
  {"title": "Capital One | Credit Cards, Checking, Savings & Auto Loans", "url": "https://www.capitalone.com/", "snippet": "Capital One site"},
  {"title": "Wikipedia - New Delhi", "url": "https://en.wikipedia.org/wiki/New_Delhi", "snippet": "New Delhi is the capital of India."},
  {"title": "Reddit discussion about capitals", "url": "https://www.reddit.com/r/something", "snippet": "crowd opinions"},
  {"title": "Quora answer", "url": "https://www.quora.com/somequestion", "snippet": "mixed content"},
]

print([r.get('url') for r in rank_results(results, k=4)])
