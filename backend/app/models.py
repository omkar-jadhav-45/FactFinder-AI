from typing import List, Optional, Any, Literal
from pydantic import BaseModel, Field, HttpUrl

class ResearchRequest(BaseModel):
    query: str = Field(..., description="Research query or question")
    max_pages: int = Field(8, ge=1, le=20)
    use_llm: bool = Field(False, description="Enable LLM synthesis if API key present")
    language: Literal["english", "hindi", "marathi"] = Field("english", description="Preferred language: english, hindi, or marathi")
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    style: Literal[
        "balanced",
        "concise",
        "formal",
        "step-by-step",
        "teacher",
        "skeptical",
        "executive-summary"
    ] = Field("balanced", description="Answer style/tone preference")
    brand_voice: Optional[str] = Field(None, description="Optional brand voice guidelines to shape tone and phrasing")
    history: Optional[List["ChatMessage"]] = Field(None, description="Optional prior chat messages for multi-turn context")

class Citation(BaseModel):
    id: int
    title: str
    url: HttpUrl
    snippet: Optional[str] = None

class ResearchChunk(BaseModel):
    citation_id: int
    text: str

class ResearchResult(BaseModel):
    answer: str
    citations: List[Citation]
    chunks: List[ResearchChunk] = []
    query: str
    steps: List[Any] = []
    error: Optional[str] = None

class IngestDocument(BaseModel):
    text: str
    title: Optional[str] = None
    url: Optional[HttpUrl] = None
    snippet: Optional[str] = None

class IngestRequest(BaseModel):
    documents: List[IngestDocument]


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str
