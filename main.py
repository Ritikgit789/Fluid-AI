import os
import uvicorn
from fastapi import FastAPI
from dotenv import load_dotenv

# Load environment variables first before importing application modules
load_dotenv(override=True)

from app.utils.logger import setup_logger
from app.api.routes import router



# Initialize logging
logger = setup_logger()
logger.info("FastAPI application is starting...")

app = FastAPI(
    title="Fluid AI Autonomous Agent API",
    description="An autonomous AI agent that plans, writes, reviews, and generates styled Word documents.",
    version="1.0.0"
)

# Root status check endpoint
@app.get("/")
def read_root():
    return {
        "status": "online",
        "message": "Fluid AI Document Generator Agent API is running.",
        "endpoints": {
            "agent": "POST /agent",
            "download": "GET /download/{filename}"
        }
    }

# Include routing
app.include_router(router)

if __name__ == "__main__":
    logger.info("Starting Fluid AI Agent server...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
