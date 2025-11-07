#!/bin/bash
# Run FastAPI backend server

cd "$(dirname "$0")/backend"
uvicorn main:app --reload --host 0.0.0.0 --port 8000
