import os
import sys
import traceback
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from routers import tryon, wardrobe, auth, favorites
from database import connect_to_mongo, close_mongo_connection
import cloudinary_config

try:
    sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
    sys.stderr.reconfigure(line_buffering=True, encoding="utf-8")
except Exception:
    pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()

app = FastAPI(
    title="try fit AI virtual dressing assistant API",
    description="AI-powered virtual try-on application with MongoDB integration",
    version="1.0.0",
    lifespan=lifespan
)

# Allow frontend to connect (development only - open to any origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    try:
        response = await call_next(request)
        if response.status_code >= 400:
            print(f"[{response.status_code}] {request.method} {request.url.path}")
        return response
    except Exception as exc:
        print(f"[500 ERROR] {request.method} {request.url.path}: {exc}")
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"detail": f"Server error: {str(exc)}"}
        )

# Include routers
app.include_router(tryon.router, prefix="/api")
app.include_router(wardrobe.router, prefix="/api")
app.include_router(favorites.router, prefix="/api")
app.include_router(auth.router)

# Serve local fallback uploads under /uploads
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.get("/")
async def root():
    return {
        "message": "try fit AI virtual dressing assistant API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "database": "connected"}
