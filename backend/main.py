from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router
import uvicorn
import logging
import os
import asyncio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AutoCase Legal Research API",
    description="AI-powered legal research platform with Dynamic RAG",
    version="2.0.0"
)

# CORS — allow frontend origin (set FRONTEND_URL env var in production)
FRONTEND_URL = os.getenv("FRONTEND_URL", "*")
origins = ["*"] if FRONTEND_URL == "*" else [
    FRONTEND_URL,
    "http://localhost:3000",
    "http://localhost:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1", tags=["legal"])


@app.on_event("startup")
async def warm_up():
    """
    Pre-warm models in the background AFTER the server binds to its port.
    This prevents Render's port-scan timeout.
    """
    async def _warm():
        await asyncio.sleep(2)  # let the port bind first
        try:
            logger.info("Pre-warming embedding model...")
            from rag.embeddings.embedding_service import embedding_service
            embedding_service.generate_embedding("warmup")
            logger.info("Embedding model ready.")
        except Exception as e:
            logger.warning(f"Warm-up failed (non-fatal): {e}")

    asyncio.create_task(_warm())


@app.get("/")
async def root():
    return {
        "message": "AutoCase Legal Research API",
        "version": "2.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
