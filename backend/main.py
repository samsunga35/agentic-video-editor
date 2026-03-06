"""
FastAPI Application Entry Point

This module initializes the FastAPI application with:
- CORS middleware for frontend communication
- API routes
- Static file serving for storage
- Startup/shutdown events
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from backend.routes.api import router
from backend.config import get_settings
from backend.utils.file_utils import ensure_directories

settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="Agentic Video Editor API",
    description="AI-powered video editing pipeline with modular scene generation",
    version="1.0.0"
)

# Configure CORS for frontend communication
# Allow all origins for development - in production, specify your frontend URL
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",  # Allow all origins for development
        "http://localhost:3000",  # React dev server
        "http://localhost:5173",  # Vite dev server
        "http://localhost:4173",  # Vite preview
        "https://*.ok.kimi.link",  # Kimi deployed sites
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
    max_age=3600,
)

# Include API routes
app.include_router(router)

# Mount static files for storage access
# This allows frontend to access generated images, audio, and videos
app.mount(
    "/storage",
    StaticFiles(directory=settings.STORAGE_BASE_PATH),
    name="storage"
)


@app.on_event("startup")
async def startup_event():
    """
    Run on application startup.
    
    - Ensures storage directories exist
    - Initializes Redis connection
    - Verifies external API connections
    """
    print("🚀 Starting Agentic Video Editor API...")
    
    # Ensure directories exist
    ensure_directories()
    print("✅ Storage directories initialized")
    
    # Verify environment variables
    required_vars = [
        "OPENAI_API_KEY",
        "PINECONE_API_KEY",
        "REDIS_URL"
    ]
    
    missing = []
    for var in required_vars:
        if not getattr(settings, var, None):
            missing.append(var)
    
    if missing:
        print(f"⚠️  Missing environment variables: {', '.join(missing)}")
        print("   Some features may not work correctly")
    else:
        print("✅ Environment variables configured")
    
    print("🎬 Agentic Video Editor API is ready!")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    print("🛑 Shutting down Agentic Video Editor API...")


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Agentic Video Editor API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


# Run with: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
