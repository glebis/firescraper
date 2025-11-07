"""
Scraper endpoints for triggering news collection and WebSocket status updates
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Body
from typing import Dict
import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path to import src modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from models import ScraperStatus, ScraperStartRequest

router = APIRouter()

# Global state for scraper status
scraper_state: Dict = {
    "status": "idle",
    "progress": 0,
    "message": "",
    "started_at": None,
    "completed_at": None
}

# WebSocket connections manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@router.get("/status", response_model=ScraperStatus)
async def get_scraper_status():
    """Get current scraper status"""
    return ScraperStatus(**scraper_state)

@router.post("/start", response_model=dict)
async def start_scraper(request: ScraperStartRequest = Body(...)):
    """Start the scraping process"""
    global scraper_state

    if scraper_state["status"] == "running":
        raise HTTPException(status_code=409, detail="Scraper is already running")

    # Update status
    scraper_state = {
        "status": "running",
        "progress": 0,
        "message": "Starting scraper...",
        "started_at": datetime.utcnow().isoformat(),
        "completed_at": None
    }

    # Broadcast to WebSocket clients
    await manager.broadcast(scraper_state)

    # Run scraper in background
    asyncio.create_task(run_scraper(request.hours_back))

    return {"status": "success", "message": "Scraper started"}

@router.post("/stop", response_model=dict)
async def stop_scraper():
    """Stop the scraping process (if running)"""
    global scraper_state

    if scraper_state["status"] != "running":
        raise HTTPException(status_code=400, detail="Scraper is not running")

    scraper_state["status"] = "idle"
    scraper_state["message"] = "Scraper stopped by user"
    scraper_state["completed_at"] = datetime.utcnow().isoformat()

    await manager.broadcast(scraper_state)

    return {"status": "success", "message": "Scraper stopped"}

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time scraper status updates"""
    await manager.connect(websocket)

    try:
        # Send initial status
        await websocket.send_json(scraper_state)

        # Keep connection alive
        while True:
            # Wait for any client message (ping/pong)
            await websocket.receive_text()
            await websocket.send_json(scraper_state)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

async def run_scraper(hours_back: int = 24):
    """Run the scraper pipeline"""
    global scraper_state

    try:
        # Import main scraper function
        from src.main import run_pipeline

        # Update progress
        scraper_state["progress"] = 10
        scraper_state["message"] = "Loading configuration..."
        await manager.broadcast(scraper_state)

        # Run the pipeline (this is a blocking call)
        # We'll execute it in a thread pool to avoid blocking the event loop
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, run_pipeline)

        # Scraping completed
        scraper_state["status"] = "completed"
        scraper_state["progress"] = 100
        scraper_state["message"] = "Scraping completed successfully"
        scraper_state["completed_at"] = datetime.utcnow().isoformat()

    except Exception as e:
        scraper_state["status"] = "error"
        scraper_state["message"] = f"Error: {str(e)}"
        scraper_state["completed_at"] = datetime.utcnow().isoformat()

    # Broadcast final status
    await manager.broadcast(scraper_state)

    # Reset to idle after 5 seconds
    await asyncio.sleep(5)
    scraper_state["status"] = "idle"
    scraper_state["progress"] = 0
    scraper_state["message"] = ""
    await manager.broadcast(scraper_state)
