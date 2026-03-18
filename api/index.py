import sys
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Add root to sys.path
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(root_dir)

# Import routers from the root path
from routes.interview import router as interview_router
from routes.video import router as video_router
from infra.redis_manager import RedisManager
from infra.supabase_client import SupabaseManager

app = FastAPI(title="HireOrbit Core — Vercel", version="5.3")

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

# Health Check (Redundant routes for Vercel)
@app.get("/api/health")
@app.get("/health")
async def health():
    try:
        redis = RedisManager()
        supabase = SupabaseManager()
        return {
            "status": "online",
            "redis": "connected" if not redis.is_mock else "mock_mode",
            "supabase": "connected" if supabase.client else "error",
            "version": "5.3 (Vercel)"
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

# Static serving backups
@app.get("/")
@app.get("/api")
async def root():
    path = os.path.join(root_dir, "static/NexaHire-Admin.html")
    if os.path.exists(path):
        return FileResponse(path)
    return {"error": "Admin UI not found"}

@app.get("/interview")
@app.get("/api/interview")
async def interview_page():
    path = os.path.join(root_dir, "static/NexaHire-Interview.html")
    if os.path.exists(path):
        return FileResponse(path)
    return {"error": "Interview UI not found"}
