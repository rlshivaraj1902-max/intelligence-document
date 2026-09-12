from fastapi import FastAPI
from app.api.documents import router as documents_router

app = FastAPI(
    title="LLM Document Intelligence API",
    version="1.0.0",
)


@app.get("/")
def root():
    return {
        "message": "LLM Document Intelligence API is running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy"
    }


app.include_router(
    documents_router,
    prefix="/api/documents",
    tags=["Documents"],
)