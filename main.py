from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import logging
from infra.redis_manager import RedisManager
from infra.supabase_client import SupabaseManager
from routes.interview import router as interview_router
from routes.video import router as video_router

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("HireOrbit")

app = FastAPI(title="HireOrbit Core — Production", version="5.3")

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(interview_router, prefix="/api/interview", tags=["Interview"])
app.include_router(video_router, prefix="/api/video", tags=["Video"])

# Static Files
try:
    os.makedirs("static", exist_ok=True)
except Exception:
    pass
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse("static/NexaHire-Admin.html")

@app.get("/interview")
async def interview_page():
    return FileResponse("static/NexaHire-Interview.html")

@app.get("/health")
async def health():
    redis = RedisManager()
    supabase = SupabaseManager()
    
    return {
        "status": "online",
        "redis": "connected" if not redis.is_mock else "mock_mode",
        "supabase": "connected" if supabase.client else "error",
        "version": "5.3"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
