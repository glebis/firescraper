"""
FastAPI backend for Firescraper web interface
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import news, posts, scraper

app = FastAPI(
    title="Firescraper API",
    description="API for managing news scraping and social media posts",
    version="1.0.0"
)

# CORS configuration for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(news.router, prefix="/api/news", tags=["news"])
app.include_router(posts.router, prefix="/api/posts", tags=["posts"])
app.include_router(scraper.router, prefix="/api/scraper", tags=["scraper"])

@app.get("/")
async def root():
    return {
        "message": "Firescraper API",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
