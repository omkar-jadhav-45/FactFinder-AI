from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

payload = {
  "query": "What is the capital of India?",
  "max_pages": 3,
  "use_llm": False,
  "language": "english",
  "user_id": "debug",
  "session_id": "sess-test"
}

resp = client.post('/research', json=payload)
print(resp.status_code)
print(resp.json())
