import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base
from app.routers import auth, transcripts, analytics
from app.services.ml_pipeline import ml_pipeline

# Automatically create database tables for SQLite (for Postgres, migrations can also run)
try:
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")
except Exception as e:
    print(f"Warning: Database tables could not be automatically created: {e}")

# Preload ML models
ml_pipeline.load_models()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Clinical Documentation Intelligence System (CDIS) Backend API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Policy configuration
# Allows connection from local development server (Vite default is localhost:5173) and any other client
origins = [
    "http://localhost",
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
    "*" # Dynamic fallback for arbitrary deployment ports
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(transcripts.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)

@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "models_loaded": {
            "quality_model": ml_pipeline.quality_model is not None,
            "gap_model": ml_pipeline.gap_model is not None,
            "risk_model": ml_pipeline.risk_model is not None
        }
    }
