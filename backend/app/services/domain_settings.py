from typing import Dict, List, Set
from threading import RLock


_lock = RLock()
_state = {
    "blocklist": set(),  # type: Set[str]
    # Keep prioritization default True to preserve previous behavior
    "prefer_high_trust": True,  # .gov/.edu/.org boost
}


def get_domain_settings() -> Dict:
    with _lock:
        return {
            "blocklist": sorted(_state["blocklist"]),
            "prefer_high_trust": bool(_state["prefer_high_trust"]),
        }


def set_domain_settings(blocklist: List[str] = None, prefer_high_trust: bool = None) -> Dict:
    with _lock:
        if blocklist is not None:
            _state["blocklist"] = set(d.strip().lower() for d in blocklist if d and d.strip())
        if prefer_high_trust is not None:
            _state["prefer_high_trust"] = bool(prefer_high_trust)
        return get_domain_settings()


def add_blocked_domain(domain: str) -> Dict:
    if not domain:
        return get_domain_settings()
    with _lock:
        _state["blocklist"].add(domain.strip().lower())
        return get_domain_settings()


def remove_blocked_domain(domain: str) -> Dict:
    if not domain:
        return get_domain_settings()
    with _lock:
        _state["blocklist"].discard(domain.strip().lower())
        return get_domain_settings()


def reset_domain_settings():
    # For tests
    with _lock:
        _state["blocklist"] = set()
        _state["prefer_high_trust"] = True