# FactFinder AI

Autonomous, citation-based research agent powered by **Agentic RAG** (Retrieval-Augmented Generation). Features a FastAPI backend with multi-step reasoning, LLM-driven planning, hybrid search (semantic + keyword), and a custom HTML/CSS/JS frontend. Supports optional LLM synthesis (OpenAI GPT-4o or Google Gemini), external search APIs (Tavily/SerpAPI), vector databases (Qdrant/Pinecone), and PostgreSQL with pgvector for metadata and session logging.

## Architecture

### Agentic RAG Pipeline
- **Agent**: Orchestrates multi-step reasoning with explicit state management and self-correction loops.
- **Retriever**: Hybrid search combining semantic (vector DB) and keyword (web search) retrieval; logs queries and sources to PostgreSQL for analytics.
- **Tools**: Modular components for summarization, chunking, and LLM-based planning.
- **Orchestrator**: LangGraph-style state machine with iterative evidence gathering, self-correction, and step-by-step progress tracking.

### Components
- **Backend**: FastAPI with async endpoints (`/research`, `/ingest`, `/health`); serves static frontend; supports CORS.
- **Frontend**: Custom HTML/CSS/JS UI with real-time research, citation rendering, and step-by-step visualization (including planned actions).
- **Search**: DuckDuckGo (default) + optional Tavily/SerpAPI for real-time web search.
- **LLM**: Unified abstraction for OpenAI GPT-4o and Google Gemini; used for synthesis, planning, and question answering.
- **Vector DB**: Qdrant or Pinecone for semantic search and evidence reuse.
- **Metadata DB**: PostgreSQL with pgvector extension for query/source logging and session tracking.

## Features
- Multi-step agentic reasoning with explicit state and self-correction
- Hybrid retrieval: semantic (vector DB) + keyword (web search)
- LLM-driven synthesis and per-step planning
- Real-time external search integration (Tavily/SerpAPI)
- Citation-based answers with inline references
- Step-by-step progress visualization in UI (evidence counts + planned actions)
- Vector ingestion endpoint for warm-start and evidence reuse
- Session and user tracking with PostgreSQL logging
- Fully containerized with Docker and docker-compose

## Quick Start

### Local Development (Windows PowerShell)

```powershell
# 1. Clone and set up environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Configure environment variables
copy .env.example .env
# Edit .env to add API keys (optional but recommended for full features)

# 3. Start the backend (serves both API and static frontend)
uvicorn backend.app.main:app --reload --port 8000

# 4. Open browser
# Navigate to http://localhost:8000
```

### Docker Deployment

```powershell
# Build and run with docker-compose
docker-compose up --build

# Access the app at http://localhost:8000
```

To use your own API keys with Docker, uncomment the `env_file` section in `docker-compose.yml` and ensure your `.env` file is present.

## Environment Variables

Create a `.env` file in the project root (copy from `.env.example`):

### LLM Configuration (Optional)
```bash
# OpenAI (for GPT-4o synthesis and embeddings)
OPENAI_API_KEY=your-openai-key
OPENAI_MODEL=gpt-4o  # or gpt-4o-mini

# Google Gemini (alternative LLM)
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-1.5-pro-latest
```

### External Search APIs (Optional)
```bash
# Tavily (recommended for real-time search)
TAVILY_API_KEY=your-tavily-key

# SerpAPI (alternative)
SERPAPI_API_KEY=your-serpapi-key
```

### Vector Database (Optional)
```bash
# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=your-qdrant-key

# Pinecone
PINECONE_API_KEY=your-pinecone-key
PINECONE_ENV=us-west1-gcp
PINECONE_INDEX=factfinder
```

### PostgreSQL with pgvector (Optional)
```bash
# For query/source logging and session tracking
PG_DSN=postgresql://user:password@localhost:5432/factfinder
```

Run the migration to set up tables:
```powershell
psql -U user -d factfinder -f migrations/001_init_pgvector.sql
```

### Research Controls
```bash
HTTP_TIMEOUT=15          # Timeout per HTTP request (seconds)
MAX_PAGES=8              # Max pages to fetch per query
USER_AGENT=FactFinderAI/0.1 (+https://example.com)
```

## API Endpoints

### `POST /research`
Main research endpoint; returns answer, citations, chunks, steps, and optional error.

**Request:**
```json
{
  "query": "What are the latest developments in fusion energy?",
  "max_pages": 8,
  "use_llm": true,
  "user_id": "alice",          // optional
  "session_id": "sess-xyz123"  // optional; auto-generated in UI
}
```

**Response:**
```json
{
  "answer": "Recent breakthroughs include...",
  "citations": [
    {"id": 1, "title": "...", "url": "...", "snippet": "..."}
  ],
  "chunks": [
    {"citation_id": 1, "text": "..."}
  ],
  "query": "What are the latest developments in fusion energy?",
  "steps": [
    {"step": 1, "evidence_count": 4, "plan": "Gather evidence and synthesize"}
  ],
  "error": null
}
```

### `POST /ingest`
Ingest documents into the vector database for semantic search.

**Request:**
```json
{
  "documents": [
    {
      "text": "Full document text...",
      "title": "Document Title",
      "url": "https://example.com/doc",
      "snippet": "Brief summary"
    }
  ]
}
```

**Response:**
```json
{
  "ingested": 1
}
```

### `GET /health`
Health check endpoint.

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, routes, static serving
│   │   ├── models.py            # Pydantic request/response models
│   │   └── services/
│   │       ├── agent.py         # Agentic orchestrator entry point
│   │       ├── retriever.py     # Hybrid retrieval (semantic + keyword)
│   │       ├── tools.py         # Summarization, chunking, planning
│   │       ├── orchestrator.py  # Base orchestrator
│   │       ├── langgraph_orchestrator.py  # LangGraph-style state machine
│   │       ├── search.py        # DuckDuckGo search
│   │       ├── external_search.py  # Tavily/SerpAPI integration
│   │       ├── fetch.py         # Async HTTP fetch + extraction
│   │       ├── rank.py          # Heuristic ranking and deduplication
│   │       ├── summarize.py     # Extractive + LLM synthesis
│   │       ├── llm.py           # Unified LLM abstraction (OpenAI/Gemini)
│   │       ├── vectordb.py      # Qdrant/Pinecone client
│   │       ├── metadata_db.py   # PostgreSQL/pgvector logging
│   │       ├── utils.py         # Text chunking utilities
│   │       └── pipeline.py      # High-level research pipeline
├── frontend/
│   └── static/
│       ├── index.html           # UI structure
│       ├── style.css            # Styling
│       └── app.js               # Frontend logic, fetch /research
├── tests/
│   ├── test_ranker.py
│   ├── test_summarize.py
│   └── test_orchestrator.py     # Orchestrator step and plan tests
├── migrations/
│   └── 001_init_pgvector.sql    # PostgreSQL schema with pgvector
├── Dockerfile                   # Container image definition
├── docker-compose.yml           # Docker orchestration
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
└── README.md
```

## Usage

### Research Query
1. Open the frontend at `http://localhost:8000`.
2. Enter a research question.
3. Optionally:
   - Check "Use LLM synthesis" for AI-powered answers.
   - Adjust "Max pages" (2–20).
   - Provide a User ID (e.g., your username).
   - Session ID is auto-generated and persisted in browser localStorage.
4. Click "Search".
5. View:
   - **Answer**: Synthesized response with inline citations `[^1]`.
   - **Citations**: Full bibliography with URLs.
   - **Steps**: Evidence gathering progress with planned actions (if LLM enabled).

### Vector Ingestion
Use the `/ingest` endpoint to preload documents into the vector database:

```powershell
curl -X POST http://localhost:8000/ingest `
  -H "Content-Type: application/json" `
  -d '{
    "documents": [
      {
        "text": "Your document content here...",
        "title": "Sample Document",
        "url": "https://example.com/sample"
      }
    ]
  }'
```

## Testing

Run unit tests:
```powershell
pytest -q
```

Current coverage:
- Ranker scoring and deduplication
- Extractive summarization
- Orchestrator step tracking and plan presence

## Notes

- **Responsible Use**: Respects standard HTTP headers and timeouts. Use responsibly and comply with target sites' terms of service.
- **Best Results**: Provide specific, focused queries; keep MAX_PAGES between 6–12 for optimal speed/quality balance.
- **LLM Optional**: The system works with extractive summarization by default; LLM keys are optional but recommended for best synthesis and planning.
- **Session Tracking**: User and session IDs enable query/source logging for analytics and debugging; fully optional.

## Next Steps

- Add browser-based rendering (Playwright) for JavaScript-heavy pages
- Implement advanced vector search strategies (MMR, hybrid ranking)
- Add PDF export with Zotero CSL formatting
- Expand test coverage (integration tests, E2E scenarios)
- Add architecture diagram and API documentation (OpenAPI/Swagger)
