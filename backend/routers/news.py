"""
News endpoints for reading and updating news items
"""
from fastapi import APIRouter, HTTPException, Path, Body
from typing import List
from models import NewsDate, NewsResponse, NewsItem, UpdateNewsRequest
from services import FileService

router = APIRouter()

@router.get("/dates", response_model=List[NewsDate])
async def get_news_dates():
    """Get all available dates with news count and themes"""
    try:
        dates = FileService.get_available_news_dates()
        return dates
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading news dates: {str(e)}")

@router.get("/{date}", response_model=NewsResponse)
async def get_news_by_date(
    date: str = Path(..., description="Date in YYYY-MM-DD format")
):
    """Get all news for a specific date"""
    try:
        news_items = FileService.parse_news_file(date)
        if not news_items:
            raise HTTPException(status_code=404, detail=f"No news found for date {date}")

        return NewsResponse(date=date, news=news_items)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading news: {str(e)}")

@router.put("/{date}", response_model=dict)
async def update_news(
    date: str = Path(..., description="Date in YYYY-MM-DD format"),
    news_items: List[NewsItem] = Body(..., description="Updated news items")
):
    """Update news items for a specific date"""
    try:
        success = FileService.update_news_file(date, news_items)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update news file")

        return {"status": "success", "message": f"Updated {len(news_items)} news items"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating news: {str(e)}")

@router.delete("/{date}")
async def delete_news_item(
    date: str = Path(..., description="Date in YYYY-MM-DD format"),
    url: str = Body(..., embed=True, description="URL of news item to delete")
):
    """Delete a specific news item by URL"""
    try:
        news_items = FileService.parse_news_file(date)
        filtered_items = [item for item in news_items if item.url != url]

        if len(filtered_items) == len(news_items):
            raise HTTPException(status_code=404, detail="News item not found")

        FileService.update_news_file(date, filtered_items)
        return {"status": "success", "message": "News item deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting news: {str(e)}")
