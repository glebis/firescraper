"""
Pydantic models for API requests and responses
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class NewsItem(BaseModel):
    """Single news item"""
    title: str
    source: str
    url: str
    published_at: str
    relevance: float = Field(..., ge=0, le=1)
    summary: str
    content: str
    facts: List[str]
    theme: str

class NewsDate(BaseModel):
    """Date with available news"""
    date: str
    count: int
    themes: List[str]

class NewsResponse(BaseModel):
    """Response with news for a specific date"""
    date: str
    news: List[NewsItem]

class Post(BaseModel):
    """Social media post"""
    theme: str
    content: str
    hashtags: List[str]
    date: str

class PostsResponse(BaseModel):
    """Response with posts for a specific date"""
    date: str
    type: str  # "long" or "short"
    posts: List[Post]

class UpdateNewsRequest(BaseModel):
    """Request to update a news item"""
    title: Optional[str] = None
    summary: Optional[str] = None
    content: Optional[str] = None
    facts: Optional[List[str]] = None

class UpdatePostRequest(BaseModel):
    """Request to update a post"""
    content: Optional[str] = None
    hashtags: Optional[List[str]] = None

class ScraperStatus(BaseModel):
    """Scraper execution status"""
    status: str  # "idle", "running", "completed", "error"
    progress: int = 0
    message: str = ""
    started_at: Optional[str] = None
    completed_at: Optional[str] = None

class ScraperStartRequest(BaseModel):
    """Request to start scraper"""
    hours_back: int = Field(default=24, ge=1, le=168)  # 1 hour to 7 days
