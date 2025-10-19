from typing import List, Dict
import re
from .domain_settings import get_domain_settings

_DEF_BAD = re.compile(r"\b(login|sign\s*up|subscribe|cookie|privacy|terms|advert|ads?)\b", re.I)
# Additional low-signal domains patterns (kept conservative)
_LOW_SIGNAL_HOSTS = [
    "pinterest.",
    "quora.",
    "facebook.",
    "instagram.",
    "tiktok.",
    "reddit.com",  # already penalized below
]

def score_result(r: Dict) -> float:
    score = 0.0
    title = r.get("title") or ""
    snippet = r.get("body") or r.get("snippet") or ""
    url = r.get("href") or r.get("url") or ""
    settings = get_domain_settings()
    prefer_high_trust = settings.get("prefer_high_trust", True)
    blocklist = settings.get("blocklist", [])
    # Skip scoring if blocked domain
    host = (url or "").lower()
    if any(b in host for b in blocklist):
        return -9999.0
    # Prioritize .gov/.edu/.org domains (toggle)
    if prefer_high_trust and any(domain in url for domain in (".gov", ".edu", ".org")):
        score += 0.5
    # Deprioritize Reddit by default (can be enforced via blocklist too)
    if "reddit.com" in host:
        score -= 0.7
    # Deprioritize low-signal social aggregators broadly
    if any(h in host for h in _LOW_SIGNAL_HOSTS):
        score -= 0.5
    if title:
        score += min(len(title) / 50.0, 1.0)
    else:
        score -= 0.3  # missing title is a weak signal
    if snippet:
        score += min(len(snippet) / 120.0, 1.0)
    else:
        score -= 0.2
    if _DEF_BAD.search(title + " " + snippet):
        score -= 0.5
    if any(url.endswith(ext) for ext in (".pdf",)):
        score += 0.2
    return score


def rank_results(results: List[Dict], k: int) -> List[Dict]:
    # Pre-score and filter out blocked results (score_result returns -9999 for blocked)
    scored: List[tuple[float, Dict]] = []
    for r in results:
        s = score_result(r)
        if s <= -9000.0:
            # Blocked domain – skip entirely
            continue
        scored.append((s, r))

    ranked = sorted(scored, key=lambda t: t[0], reverse=True)
    seen = set()
    dedup = []
    for _, r in ranked:
        url = r.get("href") or r.get("url")
        if not url or url in seen:
            continue
        seen.add(url)
        dedup.append(r)
        if len(dedup) >= k:
            break
    return dedup
