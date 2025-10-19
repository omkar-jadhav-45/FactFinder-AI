-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- User queries
CREATE TABLE IF NOT EXISTS queries (
    id SERIAL PRIMARY KEY,
    user_id TEXT,
    query TEXT NOT NULL,
    session_id TEXT,
    created_at TIMESTAMP DEFAULT now()
);

-- Retrieved sources
CREATE TABLE IF NOT EXISTS sources (
    id SERIAL PRIMARY KEY,
    session_id TEXT,
    url TEXT NOT NULL,
    title TEXT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT now()
);

-- Example: add a vector column for semantic search (if needed)
-- ALTER TABLE sources ADD COLUMN embedding vector(1536);
