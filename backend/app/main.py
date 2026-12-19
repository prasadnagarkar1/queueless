"""
QueueLess - main FastAPI application.

Run with:  uvicorn app.main:app --reload --port 8000
API docs:  http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import auth, doctors, public, queue, stats

# Create tables if they don't exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="QueueLess API",
    description="Smart queue management system for clinics.",
    version="1.0.0",
)

# Allow the React app (running on a different port) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(queue.router)
app.include_router(public.router)
app.include_router(stats.router)


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "ok"}
