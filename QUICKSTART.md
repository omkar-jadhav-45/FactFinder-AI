# 🚀 Quick Start Guide

## Starting the Application

### Windows (Easy Way)
**Double-click** `start_backend.bat` to start the server, then open your browser to:
```
http://127.0.0.1:8000
```

### Manual Start (All Platforms)

1. **Start the backend:**
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

2. **Open your browser:**
```
http://127.0.0.1:8000
```

3. **Submit a research query** and see results!

---

## ✅ Validation & Health Checks

### Validate Your Setup
```powershell
python validate_setup.py
```
Should show: **7/7 checks passed**

### Test Backend Connectivity
```powershell
# Health check
curl http://127.0.0.1:8000/health

# Search diagnostics
curl "http://127.0.0.1:8000/diag/search?q=test&max_results=3"
```

### 🔑 Configure API keys (Windows PowerShell)

LLM answers require an API key for OpenAI or Gemini.

- Option A: Use a .env file (recommended)
  1. Copy `.env.example` to `.env`
  2. Fill in at least `OPENAI_API_KEY` or `GEMINI_API_KEY`
  3. Restart the backend (it auto-loads `.env`)

- Option B: Set key in current PowerShell session
  ```powershell
  $env:OPENAI_API_KEY = "sk-..."  # or
  $env:GEMINI_API_KEY = "AIza..."
  ```

Verify:
- http://127.0.0.1:8000/health should return {"status":"ok"}
- http://127.0.0.1:8000/settings/metadata shows whether keys are detected

---

## 🔧 Troubleshooting

### "Error: Cannot connect to backend"
**Solution:** Start the backend server first:
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Port 8000 already in use
```powershell
# Find and kill the process using port 8000 (Windows)
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Or use a different port
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```

### Missing packages
```powershell
pip install -r requirements.txt
```

### Search not returning results
- Check logs in the terminal where uvicorn is running
- Visit http://127.0.0.1:8000/diag/search?q=test to test ddgs connectivity
- Ensure you have internet connectivity

---

## 📊 Features

✅ **Multi-language support** - English, Hindi, Marathi
✅ **LLM synthesis** - OpenAI/Gemini integration (optional)
✅ **Domain filtering** - Block noisy sources via `/settings/domains`
✅ **Metadata logging** - Track queries/sources with PostgreSQL (optional)
✅ **Production-ready** - Comprehensive validation, error handling, and logging

---

## 🎨 Configuration

### Environment Variables (`.env` file)

```env
# LLM (optional)
OPENAI_API_KEY=your-key
GEMINI_API_KEY=your-key

# Search (optional - ddgs is default)
TAVILY_API_KEY=your-key
SERPAPI_API_KEY=your-key

# Vector DB (optional)
QDRANT_URL=your-url
PINECONE_API_KEY=your-key

# PostgreSQL (optional)
PG_DSN=postgresql://user:password@localhost:5432/factfinder
ENABLE_METADATA_LOGGING=false

# Logging
LOG_LEVEL=INFO
```

### Local development: permissive CORS

If you serve the frontend separately (e.g., VS Code Live Server) and want to allow all origins for quick local development, set:

```powershell
$env:ALLOW_ALL_ORIGINS = '1'
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

This sets the backend to accept requests from any origin. Do NOT use in production.

### Runtime Settings API

**Block a domain:**
```powershell
curl -X POST http://127.0.0.1:8000/settings/domains/block `
  -H "Content-Type: application/json" `
  -d '{"domain": "example.com"}'
```

**Toggle metadata logging:**
```powershell
curl -X POST http://127.0.0.1:8000/settings/metadata `
  -H "Content-Type: application/json" `
  -d '{"enabled": true}'
```

---

## 📁 Project Structure

```
backend/
  app/
    main.py              # FastAPI app + endpoints
    models.py            # Pydantic models
    services/
      search.py          # DuckDuckGo search
      retriever.py       # Hybrid retrieval
      rank.py            # Result ranking
      agent.py           # Agentic orchestration
      llm.py             # LLM synthesis
frontend/
  static/
    index.html           # UI
    app.js              # Frontend logic
    style.css           # Styling
tests/                   # Unit tests
validate_setup.py        # Pre-flight validation
start_backend.bat        # Quick start script (Windows)
```

---

## 🧪 Testing

```powershell
# Run all tests
python -m pytest -q

# Run with integration tests (requires API keys)
$env:RUN_INTEGRATION="1"; python -m pytest -q
```

---

## 📚 Documentation

- **UI_IMPROVEMENTS.md** - Visual design enhancements
- **VISUAL_CHANGES.md** - Typography and spacing guide
- **UX_GUIDE.md** - User experience walkthrough
- **ENHANCEMENT_SUMMARY.md** - Complete change log

---

## 🎯 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve frontend UI |
| `/health` | GET | Health check |
| `/diag/search` | GET | Test search connectivity |
| `/research` | POST | Main research endpoint |
| `/settings/metadata` | GET/POST | Metadata logging settings |
| `/settings/domains` | GET/POST | Domain filtering settings |
| `/settings/domains/block` | POST | Block a domain |
| `/settings/domains/unblock` | POST | Unblock a domain |

---

**Ready to research? Start the backend and open http://127.0.0.1:8000** 🚀
