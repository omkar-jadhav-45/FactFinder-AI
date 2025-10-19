from typing import List

def chunk_text(text: str, max_len: int = 800) -> List[str]:
    words = text.split()
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        if len(' '.join(cur)) > max_len:
            chunks.append(' '.join(cur))
            cur = []
    if cur:
        chunks.append(' '.join(cur))
    return chunks
